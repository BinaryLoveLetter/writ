import sys
import time
import re
import hashlib
import sqlite3
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, '.')

from web.api.services.text_extractor import extract_text
from web.api.routes.references import parse_novel_text

WATCH_FOLDER = Path('data/watch_folder')
DB_PATH = Path('data/novel_writer.db')

SUPPORTED = {'.txt', '.epub', '.mobi', '.azw3', '.pdf', '.html', '.htm', '.shtml', '.zip'}

def _quick_meta(file_path):
    fp = Path(file_path)
    try:
        file_size = fp.stat().st_size
        if file_size > 100 * 1024 * 1024:
            return None

        with open(fp, 'rb') as f:
            head = f.read(min(file_size, 50000))

        enc = _detect_enc(head)
        try:
            sample = head.decode(enc, errors='ignore')
        except (UnicodeDecodeError, LookupError):
            sample = head.decode('utf-8', errors='ignore')

        title = fp.stem
        author = ""

        m = re.search(r'《(.+?)》', fp.name)
        if m:
            title = m.group(1)
        else:
            for sep in ['作者', '著', 'by', 'BY']:
                if sep in fp.stem:
                    parts = fp.stem.split(sep)
                    if parts[0].strip():
                        title = parts[0].strip()
                    if len(parts) > 1 and parts[1].strip():
                        author = parts[1].strip()
                    break

        if '.mobi' in fp.suffix.lower() or '.epub' in fp.suffix.lower():
            title = re.sub(r'v\d+[\.\d]*', '', title).strip()
            title = re.sub(r'[\[\(【].*?[\]\)】]', '', title).strip()

        t = re.sub(r'\s+', '', sample[:5000])
        content_hash = hashlib.md5(t.encode('utf-8')).hexdigest()

        word_count = len(sample)

        preview = sample[:2000].strip()

        return {
            'title': title[:200],
            'author': author[:100],
            'word_count': word_count,
            'content_hash': content_hash,
            'preview': preview,
            'file_path': str(fp.resolve()),
            'file_size': file_size,
        }
    except Exception as e:
        return {'error': str(e)[:80], 'file_path': str(fp)}


def _detect_enc(data):
    if data[:3] == b'\xef\xbb\xbf':
        return 'utf-8-sig'
    if data[:2] == b'\xff\xfe':
        return 'utf-16-le'
    try:
        data.decode('utf-8')
        return 'utf-8'
    except UnicodeDecodeError:
        pass
    try:
        import chardet
        r = chardet.detect(data)
        if r and r.get('encoding'):
            return r['encoding']
    except (ImportError, Exception):
        pass
    return 'gbk'


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"

    all_files = []
    for f in WATCH_FOLDER.rglob("*"):
        if not f.is_file():
            continue
        if f.parent.name == "imported":
            continue
        ext = f.suffix.lower()
        if ext not in SUPPORTED:
            continue
        if mode == "txt" and ext != ".txt":
            continue
        elif mode == "slow" and ext not in {".epub", ".mobi", ".azw3", ".pdf"}:
            continue
        all_files.append(str(f.resolve()))

    print(f"发现 {len(all_files)} 个文件（轻量模式：只提取元数据）")

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA synchronous=NORMAL')

    hash_set = set()
    title_map = {}
    for row in conn.execute('SELECT title, content_hash FROM "references" WHERE title IS NOT NULL'):
        t = row['title']
        h = row['content_hash'] or ''
        if t not in title_map:
            title_map[t] = set()
        if h:
            title_map[t].add(h)
            hash_set.add(h)

    existing_cols = [col[1] for col in conn.execute("PRAGMA table_info('references')").fetchall()]
    if 'original_file_path' not in existing_cols:
        conn.execute('ALTER TABLE "references" ADD COLUMN original_file_path TEXT')
    if 'preview' not in existing_cols:
        conn.execute('ALTER TABLE "references" ADD COLUMN preview TEXT')
    conn.commit()

    imported = 0
    skipped = 0
    failed = 0
    errors = []
    start = time.time()
    batch_rows = []

    for i, fp_str in enumerate(all_files):
        result = _quick_meta(fp_str)

        if result is None:
            skipped += 1
            try: Path(fp_str).unlink()
            except OSError: pass
            continue

        if 'error' in result:
            failed += 1
            if len(errors) < 30:
                errors.append(f"{Path(result['file_path']).name}: {result['error']}")
            continue

        title = result['title']
        content_hash = result['content_hash']

        existing_hashes = title_map.get(title, set())
        if content_hash in existing_hashes:
            skipped += 1
            try: Path(fp_str).unlink()
            except OSError: pass
            continue

        if title in title_map:
            title = f"{title}（另一版本）"

        ref_id = str(uuid4())
        batch_rows.append((
            ref_id, title, result['author'], "", "", "", "",
            result['word_count'], "", "pending",
            "", "on_demand", content_hash,
            result['file_path'], result['preview']
        ))

        if title not in title_map:
            title_map[title] = set()
        title_map[title].add(content_hash)

        try: Path(fp_str).unlink()
        except OSError: pass

        imported += 1

        if len(batch_rows) >= 500:
            conn.executemany(
                'INSERT INTO "references" (id, title, author, plot_types, summary, key_plots, chapter_count, word_count, style_notes, analysis_status, storage_path, storage_type, content_hash, original_file_path, preview) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                batch_rows
            )
            conn.commit()
            batch_rows = []

        if (i + 1) % 500 == 0:
            elapsed = time.time() - start
            speed = (i + 1) / elapsed
            remaining = (len(all_files) - i - 1) / speed if speed > 0 else 0
            print(f"  {i+1}/{len(all_files)} | 导入:{imported} 跳过:{skipped} 失败:{failed} | {speed:.1f}文件/秒 | 剩余:{remaining/60:.1f}分钟")

    if batch_rows:
        conn.executemany(
            'INSERT INTO "references" (id, title, author, plot_types, summary, key_plots, chapter_count, word_count, style_notes, analysis_status, storage_path, storage_type, content_hash, original_file_path, preview) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
            batch_rows
        )
        conn.commit()

    elapsed = time.time() - start
    r = conn.execute('SELECT COUNT(*) as c FROM "references"').fetchone()
    conn.close()

    print(f"\n完成！耗时{elapsed/60:.1f}分钟")
    print(f"导入:{imported} 跳过:{skipped} 失败:{failed}")
    print(f"数据库总计: {r[0]} 部")
    if errors:
        print(f"错误: {errors[:10]}")


if __name__ == '__main__':
    main()
