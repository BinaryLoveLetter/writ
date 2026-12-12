"""
参考数据库API路由
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile, File
from pydantic import BaseModel, Field
from typing import Optional, List
from uuid import uuid4
from pathlib import Path
from collections import defaultdict
import re
import json
import logging
import hmac
import os
import time
from web.database import execute_query, fetch_all, fetch_one, async_fetch_one, async_fetch_all, async_execute_query
from web.api.services.reference_search import smart_search_references, infer_genre
from web.api.services.ref_storage import (
    save_ref_text_to_file, read_ref_text, sample_ref_text,
    delete_ref_files, migrate_existing_to_files, apply_storage_policy,
    get_storage_stats, METADATA_FIELDS,
    read_text_range, get_chapter_index, read_chapter
)
from web.api.services.text_extractor import extract_text, SUPPORTED_EXTENSIONS

logger = logging.getLogger(__name__)

router = APIRouter()
def _env_value(key: str, default: str = "") -> str:
    raw_value = os.environ.get(key, default)
    if raw_value is None:
        return default
    return str(raw_value).strip()


ADMIN_TOKEN = _env_value("ADMIN_TOKEN", "")


def require_reference_admin(request: Request):
    if not ADMIN_TOKEN and not _env_value("AUTH_TOKEN", ""):
        client = getattr(request, "client", None)
        client_host = getattr(client, "host", "") if client else ""
        if client_host in {"127.0.0.1", "::1"}:
            return
        raise HTTPException(status_code=403, detail="管理员令牌未配置")
    auth = request.headers.get("Authorization", "").strip()
    if auth.startswith("Bearer "):
        token = auth[7:]
    elif auth.startswith("Token "):
        token = auth[6:]
    else:
        token = ""
    if not hmac.compare_digest(token.strip(), ADMIN_TOKEN):
        raise HTTPException(status_code=403, detail="需要管理员权限")


def _compute_content_hash(text: str) -> str:
    import hashlib
    t = re.sub(r'\s+', '', text.strip())
    if len(t) <= 6000:
        return hashlib.md5(t.encode('utf-8')).hexdigest()
    head = t[:2000]
    mid = t[len(t)//2 - 1000 : len(t)//2 + 1000]
    tail = t[-2000:]
    return hashlib.md5((head + mid + tail).encode('utf-8')).hexdigest()


def _check_content_duplicate(title: str, new_text: str, title_index: dict = None) -> dict:
    """检查标题重复时是否内容也重复

    策略（快速版，不读取全文）：
    1. 标题不重复 → 直接允许
    2. 标题重复 → 比较字数 + 内容哈希
       - 字数差 > 50% → 不同版本，允许
       - 内容哈希相同 → 确认重复，拦截
       - 字数相近但哈希不同 → 不同版本，允许导入，标题加后缀

    Args:
        title: 新文件解析出的标题
        new_text: 新文件的全文
        title_index: 可选的标题索引 {title: [{id, word_count, content_hash}, ...]}

    Returns:
        {"is_duplicate": True, "reason": str}  — 内容相同，真重复，应拦截
        {"is_duplicate": False, "new_title": str} — 内容不同，允许导入
    """
    if title_index is not None:
        existing_refs = title_index.get(title, [])
    else:
        existing_refs = fetch_all('SELECT id, word_count, content_hash FROM "references" WHERE title = ?', (title,))

    if not existing_refs:
        return {"is_duplicate": False, "new_title": title}

    new_len = len(new_text.strip())
    new_hash = _compute_content_hash(new_text)

    for existing in existing_refs:
        existing_wc = existing.get('word_count', 0) or 0
        if existing_wc > 0 and new_len > 500:
            len_ratio = min(new_len, existing_wc) / max(new_len, existing_wc)
            if len_ratio < 0.5:
                continue

        existing_hash = existing.get('content_hash', '') or ''
        if existing_hash and new_hash == existing_hash:
            return {"is_duplicate": True, "reason": f"标题「{title}」已存在且内容哈希相同，确认为重复"}

    if len(existing_refs) > 0:
        return {"is_duplicate": False, "new_title": f"{title}（另一版本）"}

    return {"is_duplicate": False, "new_title": title}

_analyze_semaphore = None
_MAX_CONCURRENT_ANALYSIS = 2


def _get_analyze_semaphore():
    global _analyze_semaphore
    if _analyze_semaphore is None:
        import threading
        _analyze_semaphore = threading.Semaphore(_MAX_CONCURRENT_ANALYSIS)
    return _analyze_semaphore


class ReferenceCreate(BaseModel):
    title: str
    author: Optional[str] = ""
    plot_types: Optional[str] = ""
    tags: Optional[str] = ""
    summary: Optional[str] = ""
    key_plots: Optional[str] = ""
    style_notes: Optional[str] = ""


class SmartSearchRequest(BaseModel):
    query: str = ""
    plot_types: Optional[List[str]] = []
    tags: Optional[List[str]] = []
    limit: int = 20


class SemanticSearchRequest(BaseModel):
    query: str = ""
    n_results: Optional[int] = None
    top_k: Optional[int] = None
    genre: Optional[str] = None
    min_words: int = 0


class BatchImportItem(BaseModel):
    title: str
    author: Optional[str] = ""
    plot_types: Optional[str] = ""
    tags: Optional[str] = ""
    summary: Optional[str] = ""
    key_plots: Optional[str] = ""
    style_notes: Optional[str] = ""


def _infer_genre_from_path(file_path, root_dir, genre_folder_map) -> str:
    """从文件路径的文件夹名称推断题材

    例如: D:\\小说\\玄幻\\修仙\\凡人修仙传.txt → "玄幻,修仙"
    """
    try:
        rel_path = file_path.relative_to(root_dir)
        parts = [p for p in rel_path.parent.parts if p != "."]

        matched_genres = []
        for part in parts:
            for key, genre in genre_folder_map.items():
                if key in part:
                    if genre not in matched_genres:
                        matched_genres.append(genre)
                    break

        if matched_genres:
            return ",".join(matched_genres[:3])
    except Exception as e:
        logger.warning(f"操作失败: {e}")

    return ""


CHAPTER_PATTERN = re.compile(
    r'^(第[零一二三四五六七八九十百千万\d]+[章节回卷集部篇]|'
    r'Chapter\s*\d+|'
    r'[\d]+[\.、]\s*.+|'
    r'卷[零一二三四五六七八九十百千万\d]+)',
    re.MULTILINE
)


def parse_novel_text(text: str, filename: str = "") -> dict:
    """解析整篇网文，自动提取元数据"""
    result = {
        "title": "",
        "author": "",
        "chapter_count": 0,
        "word_count": len(text),
        "summary": "",
        "key_plots": "",
        "chapters": [],
        "style_notes": ""
    }

    lines = text.strip().split('\n')

    if filename:
        result["title"] = filename.replace('.txt', '').strip()

    for i, line in enumerate(lines[:10]):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith('标题：') or stripped.startswith('标题:'):
            result["title"] = stripped[3:].strip()
        elif stripped.startswith('作者：') or stripped.startswith('作者:'):
            result["author"] = stripped[3:].strip()
        elif stripped.startswith('《') and stripped.endswith('》') and not result["title"]:
            result["title"] = stripped[1:-1].strip()

    if not result["title"] and filename:
        result["title"] = filename.replace('.txt', '').strip()

    chapters = CHAPTER_PATTERN.split(text)
    if len(chapters) > 1:
        chapter_titles = CHAPTER_PATTERN.findall(text)
        result["chapter_count"] = len(chapter_titles)

        for idx, title in enumerate(chapter_titles):
            chapter_text = chapters[idx + 1] if idx + 1 < len(chapters) else ""
            result["chapters"].append({
                "title": title.strip(),
                "word_count": len(chapter_text.strip()),
                "preview": chapter_text.strip()[:200]
            })
    else:
        result["chapter_count"] = 1
        result["chapters"].append({
            "title": "全文",
            "word_count": len(text),
            "preview": text[:200]
        })

    first_chapter_text = ""
    for ch in result["chapters"][:3]:
        first_chapter_text += ch.get("preview", "")

    result["summary"] = first_chapter_text[:1500] if first_chapter_text else text[:1500]
    if len(text) > 1500:
        result["summary"] += "..."

    result["key_plots"] = text[:5000]

    avg_chapter_len = result["word_count"] // max(result["chapter_count"], 1)
    if avg_chapter_len > 3000:
        result["style_notes"] = "长章节风格，每章内容充实"
    elif avg_chapter_len > 1500:
        result["style_notes"] = "中等章节风格，节奏适中"
    else:
        result["style_notes"] = "短章节风格，节奏紧凑"

    if not result.get("plot_types"):
        _, plot_types = infer_genre(text, result["title"])
        result["plot_types"] = plot_types

    return result


@router.get("/")
async def search_references(page: int = Query(default=1, ge=1), page_size: int = Query(default=50, ge=1, le=200)):
    """获取参考小说列表（分页）"""
    offset = (page - 1) * page_size
    references = await async_fetch_all(
        f'SELECT {METADATA_FIELDS} FROM "references" ORDER BY created_at DESC LIMIT ? OFFSET ?',
        (page_size, offset)
    )
    total = await async_fetch_one('SELECT COUNT(*) as count FROM "references"')
    return {
        "success": True,
        "data": {
            "items": references,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": (total['count'] or 0) if total else 0,
                "total_pages": ((total['count'] or 0) + page_size - 1) // page_size if total else 0
            }
        }
    }


@router.get("/analysis-status/{ref_id}")
async def get_analysis_status(ref_id: str):
    """查询参考小说的分析状态"""
    ref = await async_fetch_one('SELECT id, analysis_status, style_notes FROM "references" WHERE id = ?', (ref_id,))
    if not ref:
        raise HTTPException(status_code=404, detail="参考作品不存在")
    return {"success": True, "data": {"id": ref['id'], "analysis_status": ref.get('analysis_status', 'pending'), "style_notes": ref.get('style_notes', '')}}


@router.get("/stats")
async def reference_stats():
    """获取参考数据库统计信息"""
    total = await async_fetch_one('SELECT COUNT(*) as count FROM "references"')
    by_type = await async_fetch_all('SELECT plot_types, COUNT(*) as count FROM "references" GROUP BY plot_types ORDER BY count DESC LIMIT 10')
    total_words = await async_fetch_one('SELECT SUM(word_count) as total FROM "references"')

    return {
        "success": True,
        "data": {
            "total_references": total['count'] if total else 0,
            "total_words": total_words['total'] if total_words and total_words['total'] else 0,
            "by_type": by_type
        }
    }


class DirectoryImportRequest(BaseModel):
    directory: str
    recursive: bool = True
    auto_analyze: bool = True
    max_files: int = Field(default=1000, ge=1, le=10000)


class LinkImportRequest(BaseModel):
    urls: List[str] = Field(..., max_length=10)
    auto_analyze: bool = True


@router.post("/import-links", dependencies=[Depends(require_reference_admin)])
def import_from_links(request: LinkImportRequest):
    """从链接批量导入小说

    支持thunder://迅雷链接和HTTP/HTTPS直链。
    磁力/ed2k链接无法直接下载，会返回提示。
    支持ZIP压缩包自动解压。
    """
    from web.api.services.link_downloader import download_and_import

    results = []
    imported = 0
    failed = 0
    p2p_hint = 0

    for url in request.urls:
        url = url.strip()
        if not url:
            continue

        try:
            import concurrent.futures
            loop = None
            try:
                loop = __import__('asyncio').get_running_loop()
            except RuntimeError:
                pass
            if loop and loop.is_running():
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    result = pool.submit(lambda: __import__('asyncio').run(download_and_import(url))).result()
            else:
                result = __import__('asyncio').run(download_and_import(url))

            if not result["success"]:
                results.append({
                    "url": url[:100],
                    "success": False,
                    "message": result.get("message", "导入失败"),
                    "link_type": result.get("link_type", "unknown")
                })
                if result.get("link_type") in ("magnet", "ed2k"):
                    p2p_hint += 1
                else:
                    failed += 1
                continue

            if result.get("is_archive"):
                for file_info in result["files"]:
                    try:
                        parsed = parse_novel_text(file_info["text"], file_info["filename"])
                        existing = fetch_one('SELECT id FROM "references" WHERE title = ?', (parsed["title"],))
                        if existing:
                            continue

                        ref_id = str(uuid4())
                        storage_path = save_ref_text_to_file(ref_id, file_info["text"])
                        execute_query(
                            'INSERT INTO "references" (id, title, author, plot_types, summary, key_plots, chapter_count, word_count, style_notes, analysis_status, storage_path, storage_type) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                            (ref_id, parsed["title"], parsed["author"], parsed.get("plot_types", ""), parsed["summary"], parsed["key_plots"], parsed["chapter_count"], parsed["word_count"], parsed["style_notes"], "pending", storage_path, "file")
                        )

                        if request.auto_analyze:
                            import asyncio
                            import threading; threading.Thread(target=_auto_analyze, args=(ref_id,), daemon=True).start()

                        imported += 1
                        results.append({
                            "url": url[:100],
                            "filename": file_info["filename"],
                            "success": True,
                            "title": parsed["title"],
                            "reference_id": ref_id
                        })
                    except Exception as e:
                        failed += 1
                        results.append({"url": url[:100], "filename": file_info["filename"], "success": False, "message": str(e)[:100]})
            else:
                parsed = parse_novel_text(result["text"], result["filename"])
                dup_check = _check_content_duplicate(parsed["title"], result["text"])
                if dup_check["is_duplicate"]:
                    results.append({"url": url[:100], "success": False, "message": dup_check["reason"]})
                    failed += 1
                    continue
                parsed["title"] = dup_check["new_title"]

                ref_id = str(uuid4())
                storage_path = save_ref_text_to_file(ref_id, result["text"])
                execute_query(
                    'INSERT INTO "references" (id, title, author, plot_types, summary, key_plots, chapter_count, word_count, style_notes, analysis_status, storage_path, storage_type) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                    (ref_id, parsed["title"], parsed["author"], parsed.get("plot_types", ""), parsed["summary"], parsed["key_plots"], parsed["chapter_count"], parsed["word_count"], parsed["style_notes"], "pending", storage_path, "file")
                )

                if request.auto_analyze:
                    import asyncio
                    import threading; threading.Thread(target=_auto_analyze, args=(ref_id,), daemon=True).start()

                imported += 1
                results.append({
                    "url": url[:100],
                    "success": True,
                    "title": parsed["title"],
                    "format_info": result.get("format_info", ""),
                    "reference_id": ref_id
                })

        except Exception as e:
            failed += 1
            results.append({"url": url[:100], "success": False, "message": str(e)[:200]})

    message = f"链接导入完成：成功{imported}部，失败{failed}部"
    if p2p_hint > 0:
        message += f"，{p2p_hint}个P2P链接需用迅雷下载后本地导入"

    return {
        "success": True,
        "data": {
            "message": message,
            "imported": imported,
            "failed": failed,
            "p2p_hint": p2p_hint,
            "results": results
        }
    }


@router.post("/import-directory", dependencies=[Depends(require_reference_admin)])
def import_from_directory(request: DirectoryImportRequest):
    """从本地目录批量扫描导入小说（支持90G+大规模导入）

    扫描指定目录下的所有支持格式文件（txt/epub/pdf/mobi/azw3/html等），
    自动解析并存储。不将全文载入内存，逐文件流式处理。
    """
    from pathlib import Path as PPath
    import os

    dir_path = PPath(request.directory).resolve()
    if not dir_path.exists():
        raise HTTPException(status_code=400, detail=f"目录不存在: {request.directory}")
    if not dir_path.is_dir():
        raise HTTPException(status_code=400, detail=f"路径不是目录: {request.directory}")
    
    allowed_roots = [PPath.cwd().resolve()]
    data_dir = PPath(_env_value("DATA_DIR", "data")).resolve()
    if data_dir.exists():
        allowed_roots.append(data_dir)
    import_allowed_dir = PPath(_env_value("IMPORT_ALLOWED_DIR", "")).resolve()
    if import_allowed_dir.exists() and import_allowed_dir.is_dir():
        allowed_roots.append(import_allowed_dir)
    
    path_allowed = False
    for root in allowed_roots:
        try:
            dir_path.relative_to(root)
            path_allowed = True
            break
        except ValueError:
            continue
    
    if not path_allowed:
        raise HTTPException(status_code=403, detail="仅允许访问当前工作目录、数据目录或IMPORT_ALLOWED_DIR指定目录下的子目录")

    all_files = []
    if request.recursive:
        for ext in SUPPORTED_EXTENSIONS:
            all_files.extend(dir_path.rglob(f"*{ext}"))
    else:
        for ext in SUPPORTED_EXTENSIONS:
            all_files.extend(dir_path.glob(f"*{ext}"))
    all_files = list(set(all_files))[:request.max_files]

    if not all_files:
        return {"success": True, "data": {"message": f"目录中未找到支持的格式文件({', '.join(sorted(SUPPORTED_EXTENSIONS))})", "imported": 0, "skipped": 0, "failed": 0}}

    imported = 0
    skipped = 0
    failed = 0
    errors = []

    from web.api.services.reference_search import GENRE_TAXONOMY

    genre_folder_map = {}
    for genre in GENRE_TAXONOMY:
        genre_folder_map[genre] = genre
        for sub in GENRE_TAXONOMY[genre]["subtypes"]:
            genre_folder_map[sub] = genre
        for kw in GENRE_TAXONOMY[genre]["keywords"]:
            if len(kw) >= 2:
                genre_folder_map[kw] = genre

    for file_path in all_files:
        try:
            file_size = file_path.stat().st_size
            if file_size > 100 * 1024 * 1024:
                errors.append(f"{file_path.name}: 文件过大({file_size // 1024 // 1024}MB)，跳过")
                skipped += 1
                continue

            text, format_info = extract_text(file_path=str(file_path))

            if not text or len(text.strip()) < 100:
                skipped += 1
                continue

            parsed = parse_novel_text(text, file_path.name)

            folder_genre = _infer_genre_from_path(file_path, dir_path, genre_folder_map)
            if folder_genre and (not parsed.get("plot_types") or parsed["plot_types"] == "其他"):
                parsed["plot_types"] = folder_genre

            dup_check = _check_content_duplicate(parsed["title"], text)
            if dup_check["is_duplicate"]:
                skipped += 1
                continue
            parsed["title"] = dup_check["new_title"]

            ref_id = str(uuid4())
            storage_path = save_ref_text_to_file(ref_id, text)
            execute_query(
                'INSERT INTO "references" (id, title, author, plot_types, summary, key_plots, chapter_count, word_count, style_notes, analysis_status, storage_path, storage_type) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                (ref_id, parsed["title"], parsed["author"], parsed.get("plot_types", ""), parsed["summary"], parsed["key_plots"], parsed["chapter_count"], parsed["word_count"], parsed["style_notes"], "pending", storage_path, "file")
            )

            if request.auto_analyze:
                import asyncio
                import threading; threading.Thread(target=_auto_analyze, args=(ref_id,), daemon=True).start()

            imported += 1

            if imported % 50 == 0:
                logger.info(f"目录导入进度: {imported}/{len(all_files)}")

        except Exception as e:
            failed += 1
            if len(errors) < 20:
                errors.append(f"{file_path.name}: {str(e)[:100]}")

    return {
        "success": True,
        "data": {
            "message": f"目录扫描完成：导入{imported}部，跳过{skipped}部，失败{failed}部",
            "imported": imported,
            "skipped": skipped,
            "failed": failed,
            "total_found": len(all_files),
            "errors": errors[:10]
        }
    }


WATCH_FOLDER = Path(__file__).resolve().parent.parent.parent.parent / "data" / "watch_folder"


@router.post("/scan-watch-folder", dependencies=[Depends(require_reference_admin)])
def scan_watch_folder(batch_size: int = Query(200, description="每批处理文件数，0=全部")):
    from web.api.services.text_extractor import SUPPORTED_EXTENSIONS, IGNORED_EXTENSIONS
    import shutil

    WATCH_FOLDER.mkdir(parents=True, exist_ok=True)
    imported_dir = WATCH_FOLDER / "imported"
    imported_dir.mkdir(parents=True, exist_ok=True)
    skipped_dir = WATCH_FOLDER / "skipped"
    skipped_dir.mkdir(parents=True, exist_ok=True)

    all_files = []
    seen_paths = set()
    ignored_stats = defaultdict(int)
    for f in WATCH_FOLDER.rglob("*"):
        if not f.is_file():
            continue
        if f.parent.name in ("imported", "skipped"):
            continue
        ext = f.suffix.lower()
        resolved = str(f.resolve())
        if ext in IGNORED_EXTENSIONS:
            ignored_stats[ext] += 1
            continue
        if ext in SUPPORTED_EXTENSIONS and resolved not in seen_paths:
            all_files.append(f.resolve())
            seen_paths.add(resolved)

    if ignored_stats:
        logger.info(f"跳过无效文件: {dict(ignored_stats)}")

    if not all_files:
        return {"success": True, "data": {"message": "监听文件夹为空，请将小说文件放入: " + str(WATCH_FOLDER.resolve()), "imported": 0, "skipped": 0, "failed": 0, "remaining": 0, "ignored": dict(ignored_stats)}}

    batch = all_files[:batch_size] if batch_size > 0 else all_files
    remaining = len(all_files) - len(batch) if batch_size > 0 else 0

    imported = 0
    skipped = 0
    failed = 0
    errors = []
    skip_reasons = defaultdict(int)
    type_stats = defaultdict(int)

    from web.api.services.reference_search import GENRE_TAXONOMY
    genre_folder_map = {}
    for genre in GENRE_TAXONOMY:
        genre_folder_map[genre] = genre
        for sub in GENRE_TAXONOMY[genre]["subtypes"]:
            genre_folder_map[sub] = genre

    title_index = {}
    for row in fetch_all('SELECT id, title, word_count, content_hash FROM "references" WHERE title IS NOT NULL'):
        t = row['title']
        if t not in title_index:
            title_index[t] = []
        title_index[t].append({'id': row['id'], 'word_count': row.get('word_count', 0) or 0, 'content_hash': row.get('content_hash', '') or ''})

    for file_path in batch:
        ext = file_path.suffix.lower()
        try:
            file_size = file_path.stat().st_size
            if file_size > 100 * 1024 * 1024:
                errors.append(f"{file_path.name}: 文件过大({file_size // 1024 // 1024}MB)，跳过")
                skipped += 1
                skip_reasons["文件过大"] += 1
                type_stats[ext] = type_stats.get(ext, 0)
                try:
                    dest = skipped_dir / file_path.name
                    if dest.exists():
                        dest = skipped_dir / f"{file_path.stem}_{int(time.time())}{file_path.suffix}"
                    shutil.move(str(file_path), str(dest))
                except Exception as e:
                    logger.warning(f"操作失败: {e}")
                continue

            text, format_info = extract_text(file_path=str(file_path))

            if not text or len(text.strip()) < 100:
                skipped += 1
                skip_reasons["内容过少"] += 1
                try:
                    dest = skipped_dir / file_path.name
                    if dest.exists():
                        dest = skipped_dir / f"{file_path.stem}_{int(time.time())}{file_path.suffix}"
                    shutil.move(str(file_path), str(dest))
                except Exception as e:
                    logger.warning(f"操作失败: {e}")
                continue

            parsed = parse_novel_text(text, file_path.name)

            dup_check = _check_content_duplicate(parsed["title"], text, title_index=title_index)
            if dup_check["is_duplicate"]:
                skipped += 1
                skip_reasons["内容重复"] += 1
                try:
                    dest = skipped_dir / file_path.name
                    if dest.exists():
                        dest = skipped_dir / f"{file_path.stem}_{int(time.time())}{file_path.suffix}"
                    shutil.move(str(file_path), str(dest))
                except Exception as e:
                    logger.warning(f"操作失败: {e}")
                continue
            parsed["title"] = dup_check["new_title"]

            content_hash = _compute_content_hash(text)

            ref_id = str(uuid4())
            storage_path = save_ref_text_to_file(ref_id, text)
            execute_query(
                'INSERT INTO "references" (id, title, author, plot_types, summary, key_plots, chapter_count, word_count, style_notes, analysis_status, storage_path, storage_type, content_hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                (ref_id, parsed["title"], parsed["author"], parsed.get("plot_types", ""), parsed["summary"], parsed["key_plots"], parsed["chapter_count"], parsed["word_count"], parsed["style_notes"], "pending", storage_path, "file", content_hash)
            )

            if parsed["title"] not in title_index:
                title_index[parsed["title"]] = []
            title_index[parsed["title"]].append({'id': ref_id, 'word_count': parsed.get("word_count", 0) or 0, 'content_hash': content_hash})

            try:
                dest = imported_dir / file_path.name
                if dest.exists():
                    dest = imported_dir / f"{file_path.stem}_{int(time.time())}{file_path.suffix}"
                shutil.move(str(file_path), str(dest))
            except Exception as e:
                logger.warning(f"操作失败: {e}")

            imported += 1
            type_stats[ext] = type_stats.get(ext, 0) + 1

        except Exception as e:
            failed += 1
            if len(errors) < 20:
                errors.append(f"{file_path.name}: {str(e)[:100]}")

    msg = f"本批导入{imported}部，跳过{skipped}部，失败{failed}部"
    if remaining > 0:
        msg += f"，还剩{remaining}部待导入（请再次调用继续）"

    return {
        "success": True,
        "data": {
            "message": msg,
            "watch_folder": str(WATCH_FOLDER.resolve()),
            "imported": imported,
            "skipped": skipped,
            "failed": failed,
            "total_found": len(all_files),
            "batch_processed": len(batch),
            "remaining": remaining,
            "errors": errors[:10],
            "ignored": dict(ignored_stats),
            "skip_reasons": dict(skip_reasons),
            "type_stats": dict(type_stats),
        }
    }


@router.get("/watch-folder-path", dependencies=[Depends(require_reference_admin)])
async def get_watch_folder_path():
    """获取监听文件夹路径"""
    WATCH_FOLDER.mkdir(parents=True, exist_ok=True)
    return {"success": True, "data": {"path": str(WATCH_FOLDER.resolve())}}


@router.post("/migrate-to-files", dependencies=[Depends(require_reference_admin)])
def migrate_to_files():
    """将已有的数据库内full_text数据迁移到文件系统"""
    count = migrate_existing_to_files()
    return {"success": True, "data": {"message": f"迁移完成，共处理{count}条记录", "migrated": count}}


@router.get("/storage-stats", dependencies=[Depends(require_reference_admin)])
def storage_stats():
    """获取参考小说存储统计信息"""
    stats = get_storage_stats()
    return {"success": True, "data": stats}


class StoragePolicyRequest(BaseModel):
    policy: str = "compress"
    ref_ids: Optional[List[str]] = None


@router.post("/apply-storage-policy", dependencies=[Depends(require_reference_admin)])
def apply_storage_policy_endpoint(request: StoragePolicyRequest):
    """批量应用存储策略

    policy: "keep" | "compress" | "purge"
    ref_ids: 指定参考ID列表，为空则对所有已分析的参考生效
    """
    if request.policy not in ("keep", "compress", "purge"):
        raise HTTPException(status_code=400, detail="策略必须是 keep/compress/purge 之一")

    if request.ref_ids:
        target_ids = request.ref_ids
    else:
        refs = fetch_all(
            f'SELECT id FROM "references" WHERE storage_type = "file" '
            f'AND storage_path IS NOT NULL AND storage_path != ""'
        )
        target_ids = [r['id'] for r in refs]

    processed = 0
    for ref_id in target_ids:
        try:
            apply_storage_policy(ref_id, request.policy)
            processed += 1
        except Exception as e:
            logger.error(f"应用存储策略失败 {ref_id}: {e}")

    policy_names = {"keep": "保留原文", "compress": "压缩存储", "purge": "删除全文"}
    return {
        "success": True,
        "data": {
            "message": f"已对{processed}部参考小说应用「{policy_names[request.policy]}」策略",
            "processed": processed,
            "policy": request.policy
        }
    }
@router.get("/popular")
async def popular_references(limit: int = Query(default=20, ge=1, le=100)):
    references = await async_fetch_all(
        f'SELECT {METADATA_FIELDS} FROM "references" ORDER BY view_count DESC, rating DESC LIMIT ?',
        (limit,)
    )
    return {"success": True, "data": references}


@router.get("/by-type/{plot_type}")
async def get_by_type(plot_type: str, limit: int = 10):
    references = await async_fetch_all(
        f'SELECT {METADATA_FIELDS} FROM "references" WHERE plot_types LIKE ? LIMIT ?',
        (f'%{plot_type}%', limit)
    )
    return {"success": True, "data": references}


@router.get("/scan-duplicates", dependencies=[Depends(require_reference_admin)])
def scan_duplicates(similarity: float = Query(default=0.85, ge=0.5, le=1.0)):
    """扫描重复的参考小说（标题+内容双重检测）

    检测策略：
    1. 内容指纹匹配：取前2000字计算MD5，完全相同=确定重复
    2. 标准化标题匹配：去除作者、格式后缀、序号等干扰项
    3. 模糊标题相似度：SequenceMatcher，阈值0.85
    4. 内容相似度：对字数相近的进行内容采样对比
    """
    import hashlib
    from difflib import SequenceMatcher
    from web.api.services.ref_storage import read_ref_text

    refs = fetch_all('SELECT id, title, author, word_count, storage_type, created_at FROM "references"')

    def normalize_title(title):
        t = re.sub(r'[《》【】\[\]（）]', '', title)
        t = re.sub(r'作者[：:]\s*\S+', '', t)
        t = re.sub(r'\.(txt|mobi|epub|pdf|azw3|html|htm)$', '', t, flags=re.IGNORECASE)
        t = re.sub(r'\(\d+\)$', '', t)
        t = re.sub(r'[\(（]\d+[\)）]$', '', t)
        t = re.sub(r'^[推荐+！!★☆·\s]+', '', t)
        t = t.strip()
        return t

    ref_data = {}
    for ref in refs:
        text = read_ref_text(ref['id'])
        sample = text.strip()[:2000] if text else ""
        fp = hashlib.md5(sample.encode('utf-8')).hexdigest() if sample else ""
        ref_data[ref['id']] = {
            **ref,
            'content_fingerprint': fp,
            'content_sample': sample[:300],
            'actual_length': len(text) if text else 0
        }

    duplicate_groups = []
    seen_ids = set()

    # === 第1层：内容指纹完全相同 ===
    fp_map = {}
    for rid, data in ref_data.items():
        fp = data['content_fingerprint']
        if fp:
            if fp not in fp_map:
                fp_map[fp] = []
            fp_map[fp].append(data)

    for fp, items in fp_map.items():
        if len(items) > 1:
            group_ids = set(item['id'] for item in items)
            if group_ids & seen_ids:
                continue
            seen_ids |= group_ids

            items_sorted = sorted(items, key=lambda r: r.get('word_count') or 0, reverse=True)

            duplicate_groups.append({
                "normalized_title": normalize_title(items_sorted[0]['title']),
                "match_type": "content_exact",
                "similarity": 1.0,
                "match_detail": f"内容指纹完全相同（前2000字MD5一致）",
                "content_preview": items_sorted[0]['content_sample'][:100],
                "items": items_sorted,
                "suggestion": "keep_first",
                "removable_count": len(items_sorted) - 1
            })

    # === 第2层：标准化标题相同 ===
    norm_map = {}
    for rid, data in ref_data.items():
        nt = normalize_title(data['title'])
        if nt not in norm_map:
            norm_map[nt] = []
        norm_map[nt].append(data)

    for norm_title, items in norm_map.items():
        if len(items) > 1:
            group_ids = set(item['id'] for item in items)
            if group_ids & seen_ids:
                continue
            seen_ids |= group_ids

            items_sorted = sorted(items, key=lambda r: r.get('word_count') or 0, reverse=True)

            duplicate_groups.append({
                "normalized_title": norm_title,
                "match_type": "title_exact",
                "similarity": 1.0,
                "match_detail": f"标准化标题完全相同",
                "content_preview": items_sorted[0]['content_sample'][:100],
                "items": items_sorted,
                "suggestion": "keep_first",
                "removable_count": len(items_sorted) - 1
            })

    # === 第3层：模糊标题相似 ===
    norm_titles = list(norm_map.keys())
    for i in range(len(norm_titles)):
        for j in range(i + 1, len(norm_titles)):
            if norm_map[norm_titles[i]] and norm_map[norm_titles[j]]:
                ratio = SequenceMatcher(None, norm_titles[i], norm_titles[j]).ratio()
                if ratio >= similarity and ratio < 1.0:
                    group_ids = set()
                    for r in norm_map[norm_titles[i]]:
                        group_ids.add(r['id'])
                    for r in norm_map[norm_titles[j]]:
                        group_ids.add(r['id'])

                    if group_ids & seen_ids:
                        continue
                    seen_ids |= group_ids

                    all_items = norm_map[norm_titles[i]] + norm_map[norm_titles[j]]
                    all_sorted = sorted(all_items, key=lambda r: r.get('word_count') or 0, reverse=True)

                    duplicate_groups.append({
                        "normalized_title": f"{norm_titles[i]} / {norm_titles[j]}",
                        "match_type": "title_fuzzy",
                        "similarity": round(ratio, 3),
                        "match_detail": f"标题相似度 {ratio*100:.0f}%，可能是系列或同名不同版",
                        "content_preview": all_sorted[0]['content_sample'][:100],
                        "items": all_sorted,
                        "suggestion": "review",
                        "removable_count": 0
                    })

    # === 第4层：内容相似度（字数接近+内容采样对比）===
    ref_list = list(ref_data.values())
    for i in range(len(ref_list)):
        for j in range(i + 1, len(ref_list)):
            a, b = ref_list[i], ref_list[j]
            if a['id'] in seen_ids and b['id'] in seen_ids:
                continue

            wc_a = a.get('word_count') or a.get('actual_length') or 0
            wc_b = b.get('word_count') or b.get('actual_length') or 0
            if wc_a < 1000 or wc_b < 1000:
                continue

            wc_ratio = min(wc_a, wc_b) / max(wc_a, wc_b)
            if wc_ratio < 0.9:
                continue

            sample_a = a.get('content_sample', '')
            sample_b = b.get('content_sample', '')
            if not sample_a or not sample_b:
                continue

            content_ratio = SequenceMatcher(None, sample_a, sample_b).ratio()
            if content_ratio >= 0.8:
                group_ids = {a['id'], b['id']}
                if group_ids & seen_ids:
                    continue
                seen_ids |= group_ids

                items_sorted = sorted([a, b], key=lambda r: r.get('word_count') or 0, reverse=True)

                duplicate_groups.append({
                    "normalized_title": f"{normalize_title(a['title'])} / {normalize_title(b['title'])}",
                    "match_type": "content_similar",
                    "similarity": round(content_ratio, 3),
                    "match_detail": f"内容相似度 {content_ratio*100:.0f}%，字数比 {wc_ratio*100:.0f}%",
                    "content_preview": items_sorted[0]['content_sample'][:100],
                    "items": items_sorted,
                    "suggestion": "review",
                    "removable_count": 0
                })

    duplicate_groups.sort(key=lambda g: (
        0 if g['match_type'] == 'content_exact' else
        1 if g['match_type'] == 'title_exact' else
        2 if g['match_type'] == 'content_similar' else 3,
        -g['similarity']
    ))

    content_exact = sum(1 for g in duplicate_groups if g['match_type'] == 'content_exact')
    title_exact = sum(1 for g in duplicate_groups if g['match_type'] == 'title_exact')
    content_similar = sum(1 for g in duplicate_groups if g['match_type'] == 'content_similar')
    title_fuzzy = sum(1 for g in duplicate_groups if g['match_type'] == 'title_fuzzy')
    total_removable = sum(g['removable_count'] for g in duplicate_groups
                         if g['match_type'] in ('content_exact', 'title_exact'))

    return {
        "success": True,
        "data": {
            "duplicate_groups": duplicate_groups,
            "stats": {
                "total_refs": len(refs),
                "content_exact_groups": content_exact,
                "title_exact_groups": title_exact,
                "content_similar_groups": content_similar,
                "title_fuzzy_groups": title_fuzzy,
                "total_removable": total_removable
            }
        }
    }


@router.post("/remove-duplicates", dependencies=[Depends(require_reference_admin)])
def remove_duplicates(ref_ids: List[str] = None):
    """批量删除重复的参考小说"""
    if not ref_ids:
        return {"success": True, "data": {"message": "未指定要删除的ID", "removed": 0}}

    removed = 0
    errors = []
    for ref_id in ref_ids:
        ref = fetch_one('SELECT id, title FROM "references" WHERE id = ?', (ref_id,))
        if not ref:
            errors.append(f"{ref_id}: 不存在")
            continue
        delete_ref_files(ref_id)
        execute_query('DELETE FROM "references" WHERE id = ?', (ref_id,))
        removed += 1

    return {
        "success": True,
        "data": {
            "message": f"已删除 {removed} 条重复参考小说",
            "removed": removed,
            "errors": errors
        }
    }


@router.post("/build-vector-index", dependencies=[Depends(require_reference_admin)])
def build_vector_index():
    import torch
    if torch.cuda.is_available():
        try:
            free_mem = torch.cuda.mem_get_info()[0] / (1024**3)
            if free_mem < 2.0:
                logger.warning(f"GPU显存不足({free_mem:.1f}GB)，跳过向量索引构建")
                raise HTTPException(status_code=503, detail=f"GPU显存不足({free_mem:.1f}GB)，至少需要2GB。请释放GPU资源后重试。")
        except RuntimeError:
            pass
    try:
        import subprocess
        import sys
        import json
        import os
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
        env = os.environ.copy()
        env["PYTHONPATH"] = project_root + os.pathsep + env.get("PYTHONPATH", "")
        result = subprocess.run(
            [sys.executable, "-c", "from web.api.services.vector_search import build_index; import json; print(json.dumps(build_index()))"],
            capture_output=True, text=True, timeout=1800, cwd=project_root, env=env
        )
        if result.returncode == 0 and result.stdout.strip():
            data = json.loads(result.stdout.strip())
            return {"success": True, "data": data}
        else:
            err = result.stderr.strip()[-200:] if result.stderr else "未知错误"
            raise HTTPException(status_code=500, detail=f"构建向量索引失败: {err}")
    except HTTPException:
        raise
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=500, detail="构建向量索引超时(30分钟)")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"构建向量索引失败: {str(e)[:100]}")


@router.get("/vector-index-stats", dependencies=[Depends(require_reference_admin)])
def vector_index_stats(check_model: bool = Query(False, description="是否实际加载 embedding 模型做运行时诊断")):
    try:
        from web.api.services.vector_search import get_vector_diagnostics
        return {"success": True, "data": get_vector_diagnostics(check_model=check_model)}
    except Exception as e:
        raise HTTPException(status_code=500, detail="获取索引统计失败")


@router.get("/vector-diagnostics", dependencies=[Depends(require_reference_admin)])
def vector_diagnostics_api(check_model: bool = Query(False, description="是否实际加载 embedding 模型做运行时诊断")):
    try:
        from web.api.services.vector_search import get_comprehensive_diagnostics
        diagnostics = get_comprehensive_diagnostics(check_model=check_model)
        return {
            "success": True,
            "data": diagnostics,
            "content_included": False,
        }
    except Exception as e:
        logger.exception("Failed to load vector diagnostics: %s", e)
        raise HTTPException(status_code=500, detail="获取诊断信息失败")


@router.post("/semantic-search")
def semantic_search_api(request: Optional[SemanticSearchRequest] = None,
                               query: str = Query("", description="搜索查询"),
                               n_results: int = Query(20, description="返回数量"),
                               genre: str = Query(None, description="题材过滤"),
                               min_words: int = Query(0, description="最低字数")):
    """语义搜索参考小说

    使用向量相似度搜索，支持语义匹配（如"废柴逆袭"能找到"弱者翻盘"）。
    """
    if request:
        query = request.query or query
        n_results = request.n_results or request.top_k or n_results
        genre = request.genre or genre
        min_words = request.min_words if request.min_words is not None else min_words
    query = (query or "").strip()
    n_results = max(1, min(int(n_results or 20), 100))
    min_words = max(0, int(min_words or 0))
    if not query:
        raise HTTPException(status_code=400, detail="搜索查询不能为空")

    try:
        from web.api.services.vector_search import semantic_search
        results = semantic_search(query=query, n_results=n_results,
                                  genre=genre, min_words=min_words)
        return {
            "success": True,
            "data": results,
            "meta": {
                "search_mode": "semantic",
                "degraded_to_keyword": False,
                "content_included": False,
            },
        }
    except Exception as e:
        from web.api.services.vector_search import get_vector_diagnostics
        diagnostics = get_vector_diagnostics(check_model=False)
        fallback_results = smart_search_references(
            query=query,
            plot_types=[genre] if genre else None,
            limit=n_results,
            only_analyzed=False,
        )
        return {
            "success": True,
            "data": fallback_results,
            "meta": {
                "search_mode": "keyword",
                "degraded_to_keyword": True,
                "degrade_reason": str(e)[:200] or diagnostics.get("degrade_reason", ""),
                "diagnostics": diagnostics,
                "content_included": False,
            },
        }


@router.get("/genre-taxonomy")
async def get_genre_taxonomy():
    from web.api.services.reference_search import GENRE_TAXONOMY
    return {"success": True, "data": GENRE_TAXONOMY}


@router.post("/batch-classify", dependencies=[Depends(require_reference_admin)])
def batch_classify_genres():
    import time as _time
    start = _time.time()
    rows = fetch_all(
        'SELECT id, title, preview FROM "references" '
        'WHERE plot_types IS NULL OR plot_types = "" OR plot_types = "其他"'
    )
    updated = 0
    for row in rows:
        title = row.get('title') or ''
        preview = row.get('preview') or ''
        if not preview and not title:
            continue
        primary, plot_types = infer_genre(preview, title)
        if plot_types and plot_types != "其他":
            execute_query(
                'UPDATE "references" SET plot_types = ? WHERE id = ?',
                (plot_types, row['id'])
            )
            updated += 1
    elapsed = _time.time() - start
    return {
        "success": True,
        "data": {
            "total_unclassified": len(rows),
            "classified": updated,
            "elapsed_seconds": round(elapsed, 1),
        }
    }


@router.get("/{ref_id}")
async def get_reference(ref_id: str):
    """获取单条参考详情（不含全文，全文通过 /{ref_id}/full-text 获取）"""
    if ref_id in ("smart-search", "add-reference", "batch-import", "upload-txt",
                   "batch-upload-txt", "increment-view", "deep-analyze", "remove-duplicates"):
        raise HTTPException(status_code=404, detail="端点路径错误")
    ref = await async_fetch_one(f'SELECT {METADATA_FIELDS} FROM "references" WHERE id = ?', (ref_id,))
    if not ref:
        raise HTTPException(status_code=404, detail="参考作品不存在")
    return {"success": True, "data": ref}


@router.get("/{ref_id}/full-text")
def get_full_text(ref_id: str, offset: int = Query(default=0, ge=0), limit: int = Query(default=100000, ge=1, le=1000000)):
    """获取参考小说全文（分段读取，支持千万字级大文件）

    Args:
        ref_id: 参考小说ID
        offset: 字符偏移量
        limit: 最大返回字符数（默认10万，最大100万）
    """
    ref = fetch_one(f'SELECT id, title, word_count, storage_type, storage_path FROM "references" WHERE id = ?', (ref_id,))
    if not ref:
        raise HTTPException(status_code=404, detail="参考作品不存在")

    result = read_text_range(ref_id, offset, limit)

    execute_query(
        'UPDATE "references" SET view_count = view_count + 1 WHERE id = ?',
        (ref_id,)
    )

    return {
        "success": True,
        "data": {
            "title": ref["title"],
            **result
        }
    }


@router.get("/{ref_id}/chapters")
def get_chapters(ref_id: str):
    """获取参考小说的章节索引列表

    返回所有章节的标题和字符偏移量，前端可据此实现章节导航。
    首次请求会扫描全文生成索引并缓存，后续请求直接读取缓存。
    """
    ref = fetch_one(f'SELECT id, title, chapter_count FROM "references" WHERE id = ?', (ref_id,))
    if not ref:
        raise HTTPException(status_code=404, detail="参考作品不存在")

    chapters = get_chapter_index(ref_id)

    return {
        "success": True,
        "data": {
            "title": ref["title"],
            "total_chapters": len(chapters),
            "chapters": chapters
        }
    }


@router.get("/{ref_id}/chapters/{chapter_index}")
def get_chapter_text(ref_id: str, chapter_index: int):
    """读取指定章节的文本内容

    支持按章节索引读取，不加载全文到内存。
    适合千万字级长篇小说的逐章阅读。
    """
    ref = fetch_one(f'SELECT id, title FROM "references" WHERE id = ?', (ref_id,))
    if not ref:
        raise HTTPException(status_code=404, detail="参考作品不存在")

    result = read_chapter(ref_id, chapter_index)

    if not result["text"] and result["total_chapters"] == 0:
        return {
            "success": True,
            "data": {
                "title": ref["title"],
                "chapter_title": "全文",
                "text": read_ref_text(ref_id)[:100000] or "暂无内容",
                "chapter_index": 0,
                "total_chapters": 0,
                "prev_index": None,
                "next_index": None
            }
        }

    return {
        "success": True,
        "data": {
            "title": ref["title"],
            "chapter_title": result["title"],
            "text": result["text"],
            "char_offset": result["char_offset"],
            "char_end": result.get("char_end"),
            "chapter_index": result["chapter_index"],
            "total_chapters": result["total_chapters"],
            "prev_index": result["prev_index"],
            "next_index": result["next_index"]
        }
    }


@router.post("/smart-search")
def smart_search(request: SmartSearchRequest):
    results = smart_search_references(
        query=request.query,
        plot_types=request.plot_types,
        tags=request.tags,
        limit=request.limit,
        only_analyzed=False,
    )
    if not request.query and not request.plot_types and not request.tags:
        return {"success": True, "data": results}
    return {"success": True, "data": results}


@router.post("/add-reference", dependencies=[Depends(require_reference_admin)])
async def add_reference(ref: ReferenceCreate):
    if not ref.title:
        raise HTTPException(status_code=400, detail="标题不能为空")
    ref_id = str(uuid4())
    await async_execute_query(
        'INSERT INTO "references" (id, title, author, plot_types, tags, summary, key_plots, style_notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
        (ref_id, ref.title, ref.author, ref.plot_types, ref.tags, ref.summary, ref.key_plots or "", ref.style_notes or "")
    )
    return {"success": True, "data": {"message": "参考作品添加成功", "reference_id": ref_id}}


@router.put("/increment-view/{ref_id}")
async def increment_view(ref_id: str):
    await async_execute_query(
        'UPDATE "references" SET view_count = view_count + 1 WHERE id = ?',
        (ref_id,)
    )
    return {"success": True, "data": {"message": "浏览计数已更新"}}


@router.delete("/{ref_id}", dependencies=[Depends(require_reference_admin)])
def delete_reference(ref_id: str):
    ref = fetch_one(f'SELECT {METADATA_FIELDS} FROM "references" WHERE id = ?', (ref_id,))
    if not ref:
        raise HTTPException(status_code=404, detail="参考作品不存在")
    delete_ref_files(ref_id)
    execute_query('DELETE FROM "references" WHERE id = ?', (ref_id,))
    return {"success": True, "data": {"message": "参考作品已删除"}}


class UpdateTagsRequest(BaseModel):
    plot_types: Optional[str] = None
    tags: Optional[str] = None


@router.put("/{ref_id}/tags", dependencies=[Depends(require_reference_admin)])
async def update_tags(ref_id: str, request: UpdateTagsRequest):
    """更新参考小说的题材标签和自定义标签"""
    ref = await async_fetch_one('SELECT * FROM "references" WHERE id = ?', (ref_id,))
    if not ref:
        raise HTTPException(status_code=404, detail="参考作品不存在")

    updates = []
    params = []
    if request.plot_types is not None:
        updates.append("plot_types = ?")
        params.append(request.plot_types)
    if request.tags is not None:
        updates.append("tags = ?")
        params.append(request.tags)

    if not updates:
        raise HTTPException(status_code=400, detail="至少需要更新一个字段")

    params.append(ref_id)
    await async_execute_query(f'UPDATE "references" SET {", ".join(updates)} WHERE id = ?', params)
    return {"success": True, "data": {"message": "标签更新成功"}}


@router.post("/batch-import", dependencies=[Depends(require_reference_admin)])
def batch_import(items: List[BatchImportItem]):
    """批量导入参考网文（JSON格式）"""
    success_count = 0
    fail_count = 0
    errors = []

    for i, item in enumerate(items):
        try:
            if not item.title:
                errors.append(f"第{i+1}条：标题不能为空")
                fail_count += 1
                continue

            dup_check = _check_content_duplicate(item.title, item.summary or "")
            if dup_check["is_duplicate"]:
                errors.append(f"第{i+1}条：{dup_check['reason']}")
                fail_count += 1
                continue
            item.title = dup_check["new_title"]

            ref_id = str(uuid4())
            execute_query(
                'INSERT INTO "references" (id, title, author, plot_types, tags, summary, key_plots) VALUES (?, ?, ?, ?, ?, ?, ?)',
                (ref_id, item.title, item.author, item.plot_types, item.tags, item.summary, item.key_plots or "")
            )
            success_count += 1
        except Exception as e:
            errors.append(f"第{i+1}条：{str(e)}")
            fail_count += 1

    return {
        "success": True,
        "data": {
            "message": f"导入完成：{success_count}条成功，{fail_count}条失败",
            "success_count": success_count,
            "fail_count": fail_count,
            "errors": errors
        }
    }


MAX_UPLOAD_SIZE = 100 * 1024 * 1024
MAX_BATCH_UPLOAD_COUNT = 20


@router.post("/upload-txt", dependencies=[Depends(require_reference_admin)])
def upload_txt_file(file: UploadFile = File(...)):
    """上传小说文件，支持txt/epub/pdf/mobi/azw3/html等格式，自动解析分章和元数据"""
    ext = Path(file.filename).suffix.lower() if file.filename else ""
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"不支持的格式{ext}，支持: {', '.join(sorted(SUPPORTED_EXTENSIONS))}")

    try:
        content = file.file.read(MAX_UPLOAD_SIZE + 1)
        if len(content) > MAX_UPLOAD_SIZE:
            raise HTTPException(status_code=400, detail=f"文件大小超过限制（最大{MAX_UPLOAD_SIZE // 1024 // 1024}MB）")
        text, format_info = extract_text(file_content=content, filename=file.filename)

        if not text or len(text.strip()) < 50:
            raise HTTPException(status_code=400, detail=f"无法从{format_info}文件中提取有效文本")

        parsed = parse_novel_text(text, file.filename)

        dup_check = _check_content_duplicate(parsed["title"], text)
        if dup_check["is_duplicate"]:
            raise HTTPException(status_code=409, detail=dup_check["reason"])
        parsed["title"] = dup_check["new_title"]

        ref_id = str(uuid4())
        storage_path = save_ref_text_to_file(ref_id, text)
        execute_query(
            'INSERT INTO "references" (id, title, author, plot_types, summary, key_plots, chapter_count, word_count, style_notes, analysis_status, storage_path, storage_type) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
            (ref_id, parsed["title"], parsed["author"], parsed.get("plot_types", ""), parsed["summary"], parsed["key_plots"], parsed["chapter_count"], parsed["word_count"], parsed["style_notes"], "pending", storage_path, "file")
        )

        import asyncio
        import threading; threading.Thread(target=_auto_analyze, args=(ref_id,), daemon=True).start()

        return {
            "success": True,
            "data": {
                "message": f"文件「{file.filename}」({format_info})导入成功，正在自动分析风格...",
                "reference_id": ref_id,
                "title": parsed["title"],
                "author": parsed["author"],
                "word_count": parsed["word_count"],
                "chapter_count": parsed["chapter_count"],
                "style_notes": parsed["style_notes"],
                "analysis_status": "analyzing",
                "format_info": format_info,
                "chapters_preview": parsed["chapters"][:5]
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"上传文件失败: {e}")
        raise HTTPException(status_code=500, detail="文件处理失败")


@router.post("/batch-upload-txt", dependencies=[Depends(require_reference_admin)])
def batch_upload_txt(files: List[UploadFile] = File(...)):
    """批量上传多个小说文件，支持txt/epub/pdf/mobi/azw3/html等格式"""
    if len(files) > MAX_BATCH_UPLOAD_COUNT:
        raise HTTPException(status_code=400, detail=f"单次最多上传{MAX_BATCH_UPLOAD_COUNT}个文件")
    results = []
    success_count = 0
    fail_count = 0

    for file in files:
        ext = Path(file.filename).suffix.lower() if file.filename else ""
        if ext not in SUPPORTED_EXTENSIONS:
            results.append({
                "filename": file.filename,
                "success": False,
                "message": f"不支持{ext}格式"
            })
            fail_count += 1
            continue

        try:
            content = file.file.read()
            text, format_info = extract_text(file_content=content, filename=file.filename)

            if not text or len(text.strip()) < 50:
                results.append({
                    "filename": file.filename,
                    "success": False,
                    "message": f"无法从{format_info}提取有效文本"
                })
                fail_count += 1
                continue

            parsed = parse_novel_text(text, file.filename)

            dup_check = _check_content_duplicate(parsed["title"], text)
            if dup_check["is_duplicate"]:
                results.append({
                    "filename": file.filename,
                    "success": False,
                    "message": dup_check["reason"],
                })
                fail_count += 1
                continue
            parsed["title"] = dup_check["new_title"]

            ref_id = str(uuid4())
            storage_path = save_ref_text_to_file(ref_id, text)
            execute_query(
                'INSERT INTO "references" (id, title, author, plot_types, summary, key_plots, chapter_count, word_count, style_notes, analysis_status, storage_path, storage_type) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                (ref_id, parsed["title"], parsed["author"], parsed.get("plot_types", ""), parsed["summary"], parsed["key_plots"], parsed["chapter_count"], parsed["word_count"], parsed["style_notes"], "pending", storage_path, "file")
            )

            import asyncio
            import threading; threading.Thread(target=_auto_analyze, args=(ref_id,), daemon=True).start()

            results.append({
                "filename": file.filename,
                "success": True,
                "message": f"导入成功({format_info})，正在自动分析风格...",
                "reference_id": ref_id,
                "title": parsed["title"],
                "author": parsed["author"],
                "word_count": parsed["word_count"],
                "chapter_count": parsed["chapter_count"],
                "style_notes": parsed["style_notes"],
                "analysis_status": "analyzing",
                "format_info": format_info
            })
            success_count += 1

        except Exception as e:
            results.append({
                "filename": file.filename,
                "success": False,
                "message": str(e)
            })
            fail_count += 1

    return {
        "success": True,
        "data": {
            "message": f"批量导入完成：{success_count}个成功，{fail_count}个失败",
            "success_count": success_count,
            "fail_count": fail_count,
            "results": results
        }
    }


def _auto_analyze(ref_id: str):
    """后台自动深度分析任务（带并发控制）"""
    sem = _get_analyze_semaphore()
    with sem:
        try:
            _do_deep_analyze(ref_id)
            logger.info(f"参考 {ref_id} 自动深度分析完成")
        except Exception as e:
            logger.error(f"参考 {ref_id} 自动深度分析失败: {e}")


async def _do_deep_analyze(ref_id: str):
    """执行深度分析（可被上传端点和手动端点共用）"""
    from llm_client import LLMClient

    ref = await async_fetch_one(f'SELECT {METADATA_FIELDS} FROM "references" WHERE id = ?', (ref_id,))
    if not ref:
        return None

    samples = sample_ref_text(ref_id, sample_size=3000)
    if not samples:
        return None

    await async_execute_query(
        'UPDATE "references" SET analysis_status = ? WHERE id = ?',
        ("analyzing", ref_id)
    )

    try:
        sample_sections = ""
        for label, text in samples:
            sample_sections += f"\n【{label}片段】\n{text}\n"

        llm_client = LLMClient()

        style_prompt = f"""请对以下小说片段进行深度写作风格分析。

【小说信息】
标题：{ref['title']}
作者：{ref.get('author', '未知')}
类型：{ref.get('plot_types', '未知')}
总字数：{ref.get('word_count', 0)}
章节数：{ref.get('chapter_count', 0)}
{sample_sections}

请从以下6个维度进行详细分析，每个维度给出具体特征和示例：

1. **叙事视角**：第一人称/第三人称/全知视角？视角是否切换？切换频率？
2. **语言风格**：文白比例、口语化程度、修辞手法偏好（比喻/排比/对仗等）、句式特点（长句/短句/长短结合）
3. **节奏特征**：情节推进速度、张弛节奏、高潮分布模式、章节结尾钩子类型
4. **角色塑造**：主要角色原型（如：废柴逆袭/天才崛起/隐世高手）、角色对话风格差异度、角色成长弧线类型
5. **剧情模式**：核心冲突类型、反转频率和方式、伏笔回收周期、爽点分布规律
6. **独特技法**：该作品最突出的写作技巧、可借鉴的创新手法、区别于同类作品的特色
7. **题材分类**：判断这部作品属于哪个题材类型，从以下选项中选择最匹配的（可多选）：玄幻、修仙、都市、言情、科幻、历史、武侠、恐怖、游戏。如果混合题材，按主次排列。

请用JSON格式输出，结构如下：
{{
  "narrative_perspective": "视角描述",
  "language_style": "语言风格描述",
  "rhythm": "节奏特征描述",
  "character_patterns": "角色塑造模式描述",
  "plot_patterns": "剧情模式描述",
  "unique_techniques": "独特技法描述",
  "style_keywords": ["关键词1", "关键词2", "关键词3", "关键词4", "关键词5"],
  "imitation_guide": "给AI模仿此风格的3条核心建议",
  "genre_classification": ["主题材", "副题材"],
  "genre_confidence": 0.9
}}"""

        style_result = await llm_client.async_generate_text(
            prompt=style_prompt,
            system_prompt="你是一位资深文学评论家和网文分析师，擅长从文本中提取写作规律和风格特征。",
            max_tokens=2000,
            temperature=0.3
        )

        try:
            start = style_result.find('{')
            end = style_result.rfind('}') + 1
            if start >= 0 and end > start:
                analysis_data = json.loads(style_result[start:end])
            else:
                analysis_data = {"raw_analysis": style_result}
        except json.JSONDecodeError:
            analysis_data = {"raw_analysis": style_result}

        style_notes = json.dumps(analysis_data, ensure_ascii=False)

        genre_update = ""
        genre_params = []
        if "genre_classification" in analysis_data:
            genres = analysis_data["genre_classification"]
            if isinstance(genres, list) and genres:
                new_plot_types = ",".join(genres[:3])
                genre_update = ", plot_types = ?"
                genre_params.append(new_plot_types)

        await async_execute_query(
            f'UPDATE "references" SET style_notes = ?, analysis_status = ?{genre_update} WHERE id = ?',
            (*genre_params, style_notes, "completed", ref_id)
        )

        apply_storage_policy(ref_id)

        try:
            from web.api.services.ref_storage import extract_and_store_passages, compute_style_fingerprint
            extract_and_store_passages(ref_id)
            fingerprint = compute_style_fingerprint(ref_id)
            if fingerprint:
                analysis_data['style_fingerprint'] = fingerprint
                style_notes = json.dumps(analysis_data, ensure_ascii=False)
                execute_query(
                    'UPDATE "references" SET style_notes = ? WHERE id = ?',
                    (style_notes, ref_id)
                )
        except Exception as pe:
            logger.warning(f"段落提取/指纹计算失败（不影响主流程）: {pe}")

        return analysis_data

    except Exception as e:
        logger.error(f"深度分析失败: {e}")
        await async_execute_query(
            'UPDATE "references" SET analysis_status = ? WHERE id = ?',
            ("failed", ref_id)
        )
        return None


@router.post("/deep-analyze/{ref_id}", dependencies=[Depends(require_reference_admin)])
async def deep_analyze_reference(ref_id: str):
    """AI深度分析参考作品 - 提取写作风格、剧情模式、角色原型、节奏特征"""
    ref = await async_fetch_one(f'SELECT {METADATA_FIELDS} FROM "references" WHERE id = ?', (ref_id,))
    if not ref:
        raise HTTPException(status_code=404, detail="参考作品不存在")

    samples = sample_ref_text(ref_id)
    if not samples:
        raise HTTPException(status_code=400, detail="该参考作品无全文内容，无法深度分析")

    analysis_data = await _do_deep_analyze(ref_id)
    if analysis_data is None:
        raise HTTPException(status_code=500, detail="深度分析失败")

    return {
        "success": True,
        "data": {
            "message": f"《{ref['title']}》深度分析完成",
            "analysis": analysis_data
        }
    }



