"""
参考数据库API路由
"""
from fastapi import APIRouter, HTTPException, Query, UploadFile, File
from pydantic import BaseModel
from typing import Optional, List
from uuid import uuid4
import re
import json
import logging
from web.database import execute_query, fetch_all, fetch_one

logger = logging.getLogger(__name__)

router = APIRouter()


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


class BatchImportItem(BaseModel):
    title: str
    author: Optional[str] = ""
    plot_types: Optional[str] = ""
    tags: Optional[str] = ""
    summary: Optional[str] = ""
    key_plots: Optional[str] = ""
    style_notes: Optional[str] = ""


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

    return result


@router.get("/")
async def search_references():
    references = fetch_all('SELECT * FROM "references" ORDER BY created_at DESC LIMIT 20')
    return {"success": True, "data": references}


@router.get("/stats")
async def reference_stats():
    """获取参考数据库统计信息"""
    total = fetch_one('SELECT COUNT(*) as count FROM "references"')
    by_type = fetch_all('SELECT plot_types, COUNT(*) as count FROM "references" GROUP BY plot_types ORDER BY count DESC LIMIT 10')
    total_words = fetch_one('SELECT SUM(word_count) as total FROM "references"')

    return {
        "success": True,
        "data": {
            "total_references": total['count'] if total else 0,
            "total_words": total_words['total'] if total_words and total_words['total'] else 0,
            "by_type": by_type
        }
    }


@router.get("/popular")
async def popular_references(limit: int = Query(default=20, ge=1, le=100)):
    references = fetch_all(
        'SELECT * FROM "references" ORDER BY view_count DESC, rating DESC LIMIT ?',
        (limit,)
    )
    return {"success": True, "data": references}


@router.get("/by-type/{plot_type}")
async def get_by_type(plot_type: str, limit: int = 10):
    references = fetch_all(
        'SELECT * FROM "references" WHERE plot_types LIKE ? LIMIT ?',
        (f'%{plot_type}%', limit)
    )
    return {"success": True, "data": references}


@router.get("/{ref_id}")
async def get_reference(ref_id: str):
    """获取单条参考详情（含全文）"""
    ref = fetch_one('SELECT * FROM "references" WHERE id = ?', (ref_id,))
    if not ref:
        raise HTTPException(status_code=404, detail="参考作品不存在")
    return {"success": True, "data": ref}


@router.post("/smart-search")
async def smart_search(request: SmartSearchRequest):
    if not request.query:
        references = fetch_all('SELECT * FROM "references" ORDER BY created_at DESC LIMIT ?', (request.limit,))
        return {"success": True, "data": references}

    all_references = fetch_all('SELECT * FROM "references"')
    if not all_references:
        return {"success": True, "data": [], "message": "暂无参考数据"}

    results = []
    query_lower = request.query.lower()

    for ref in all_references:
        score = 0.0

        if query_lower in ref['title'].lower():
            score += 0.4
        if ref['summary'] and query_lower in ref['summary'].lower():
            score += 0.3
        if ref.get('key_plots') and query_lower in (ref['key_plots'] or '').lower():
            score += 0.2
        if request.plot_types and ref.get('plot_types'):
            ref_types = ref['plot_types'].split(',')
            matching_types = [t for t in request.plot_types if t in ref_types]
            score += len(matching_types) * 0.1
        if request.tags and ref.get('tags'):
            ref_tags = ref['tags'].split(',')
            matching_tags = [t for t in request.tags if t in ref_tags]
            score += len(matching_tags) * 0.05

        if score > 0:
            results.append({**ref, 'relevance_score': min(score, 1.0)})

    results.sort(key=lambda x: x.get('relevance_score', 0), reverse=True)
    results = results[:request.limit]

    return {"success": True, "data": results}


@router.post("/add-reference")
async def add_reference(ref: ReferenceCreate):
    if not ref.title:
        raise HTTPException(status_code=400, detail="标题不能为空")
    ref_id = str(uuid4())
    execute_query(
        'INSERT INTO "references" (id, title, author, plot_types, tags, summary, key_plots, style_notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
        (ref_id, ref.title, ref.author, ref.plot_types, ref.tags, ref.summary, ref.key_plots or "", ref.style_notes or "")
    )
    return {"success": True, "data": {"message": "参考作品添加成功", "reference_id": ref_id}}


@router.put("/increment-view/{ref_id}")
async def increment_view(ref_id: str):
    execute_query(
        'UPDATE "references" SET view_count = view_count + 1 WHERE id = ?',
        (ref_id,)
    )
    return {"success": True, "data": {"message": "浏览计数已更新"}}


@router.delete("/{ref_id}")
async def delete_reference(ref_id: str):
    ref = fetch_one('SELECT * FROM "references" WHERE id = ?', (ref_id,))
    if not ref:
        raise HTTPException(status_code=404, detail="参考作品不存在")
    execute_query('DELETE FROM "references" WHERE id = ?', (ref_id,))
    return {"success": True, "data": {"message": "参考作品已删除"}}


@router.post("/batch-import")
async def batch_import(items: List[BatchImportItem]):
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

            existing = fetch_one(
                'SELECT id FROM "references" WHERE title = ?',
                (item.title,)
            )
            if existing:
                errors.append(f"第{i+1}条：标题「{item.title}」已存在，跳过")
                fail_count += 1
                continue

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


@router.post("/upload-txt")
async def upload_txt_file(file: UploadFile = File(...)):
    """上传整篇TXT网文，自动解析分章和元数据"""
    if not file.filename.endswith('.txt'):
        raise HTTPException(status_code=400, detail="仅支持.txt文件")

    try:
        content = await file.read()
        text = content.decode('utf-8', errors='ignore')

        parsed = parse_novel_text(text, file.filename)

        existing = fetch_one(
            'SELECT id FROM "references" WHERE title = ?',
            (parsed["title"],)
        )
        if existing:
            raise HTTPException(status_code=409, detail=f"标题「{parsed['title']}」已存在")

        ref_id = str(uuid4())
        execute_query(
            'INSERT INTO "references" (id, title, author, summary, key_plots, full_text, chapter_count, word_count, style_notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
            (ref_id, parsed["title"], parsed["author"], parsed["summary"], parsed["key_plots"], text, parsed["chapter_count"], parsed["word_count"], parsed["style_notes"])
        )

        return {
            "success": True,
            "data": {
                "message": f"文件「{file.filename}」导入成功",
                "reference_id": ref_id,
                "title": parsed["title"],
                "author": parsed["author"],
                "word_count": parsed["word_count"],
                "chapter_count": parsed["chapter_count"],
                "style_notes": parsed["style_notes"],
                "chapters_preview": parsed["chapters"][:5]
            }
        }

    except Exception as e:
        logger.error(f"上传TXT文件失败: {e}")
        raise HTTPException(status_code=500, detail=f"文件处理失败: {str(e)}")


@router.post("/batch-upload-txt")
async def batch_upload_txt(files: List[UploadFile] = File(...)):
    """批量上传多个TXT网文，自动解析分章和元数据"""
    results = []
    success_count = 0
    fail_count = 0

    for file in files:
        if not file.filename.endswith('.txt'):
            results.append({
                "filename": file.filename,
                "success": False,
                "message": "仅支持.txt文件"
            })
            fail_count += 1
            continue

        try:
            content = await file.read()
            text = content.decode('utf-8', errors='ignore')

            parsed = parse_novel_text(text, file.filename)

            existing = fetch_one(
                'SELECT id FROM "references" WHERE title = ?',
                (parsed["title"],)
            )
            if existing:
                results.append({
                    "filename": file.filename,
                    "success": False,
                    "message": f"标题「{parsed['title']}」已存在",
                    "reference_id": existing['id']
                })
                fail_count += 1
                continue

            ref_id = str(uuid4())
            execute_query(
                'INSERT INTO "references" (id, title, author, summary, key_plots, full_text, chapter_count, word_count, style_notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
                (ref_id, parsed["title"], parsed["author"], parsed["summary"], parsed["key_plots"], text, parsed["chapter_count"], parsed["word_count"], parsed["style_notes"])
            )

            results.append({
                "filename": file.filename,
                "success": True,
                "message": "导入成功",
                "reference_id": ref_id,
                "title": parsed["title"],
                "author": parsed["author"],
                "word_count": parsed["word_count"],
                "chapter_count": parsed["chapter_count"],
                "style_notes": parsed["style_notes"]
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


@router.post("/deep-analyze/{ref_id}")
async def deep_analyze_reference(ref_id: str):
    """AI深度分析参考作品 - 提取写作风格、剧情模式、角色原型、节奏特征"""
    try:
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))
        from llm_client import LLMClient

        ref = fetch_one('SELECT * FROM "references" WHERE id = ?', (ref_id,))
        if not ref:
            raise HTTPException(status_code=404, detail="参考作品不存在")

        full_text = ref['full_text'] or ''
        if not full_text:
            raise HTTPException(status_code=400, detail="该参考作品无全文内容，无法深度分析")

        sample_text = full_text[:8000]
        mid_sample = full_text[len(full_text)//2:len(full_text)//2+4000] if len(full_text) > 12000 else ''
        end_sample = full_text[-4000:] if len(full_text) > 8000 else ''

        llm_client = LLMClient()

        style_prompt = f"""请对以下小说片段进行深度写作风格分析。

【小说信息】
标题：{ref['title']}
作者：{ref.get('author', '未知')}
类型：{ref.get('plot_types', '未知')}
总字数：{ref.get('word_count', 0)}
章节数：{ref.get('chapter_count', 0)}

【开头片段】
{sample_text}

【中段片段】
{mid_sample}

【结尾片段】
{end_sample}

请从以下6个维度进行详细分析，每个维度给出具体特征和示例：

1. **叙事视角**：第一人称/第三人称/全知视角？视角是否切换？切换频率？
2. **语言风格**：文白比例、口语化程度、修辞手法偏好（比喻/排比/对仗等）、句式特点（长句/短句/长短结合）
3. **节奏特征**：情节推进速度、张弛节奏、高潮分布模式、章节结尾钩子类型
4. **角色塑造**：主要角色原型（如：废柴逆袭/天才崛起/隐世高手）、角色对话风格差异度、角色成长弧线类型
5. **剧情模式**：核心冲突类型、反转频率和方式、伏笔回收周期、爽点分布规律
6. **独特技法**：该作品最突出的写作技巧、可借鉴的创新手法、区别于同类作品的特色

请用JSON格式输出，结构如下：
{{
  "narrative_perspective": "视角描述",
  "language_style": "语言风格描述",
  "rhythm": "节奏特征描述",
  "character_patterns": "角色塑造模式描述",
  "plot_patterns": "剧情模式描述",
  "unique_techniques": "独特技法描述",
  "style_keywords": ["关键词1", "关键词2", "关键词3", "关键词4", "关键词5"],
  "imitation_guide": "给AI模仿此风格的3条核心建议"
}}"""

        style_result = llm_client.generate_text(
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

        execute_query(
            'UPDATE "references" SET style_notes = ? WHERE id = ?',
            (style_notes, ref_id)
        )

        return {
            "success": True,
            "data": {
                "message": f"《{ref['title']}》深度分析完成",
                "analysis": analysis_data
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"深度分析失败: {e}")
        raise HTTPException(status_code=500, detail=f"深度分析失败: {str(e)}")



