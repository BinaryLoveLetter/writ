"""
全链路出版服务 - 借鉴autonovel的完整出版流水线

支持：
1. ePub导出（标准ePub 3.0）
2. PDF导出（HTML→PDF）
3. AI封面生成（LLM生成Prompt + 外部绘图API）
4. 有声书脚本生成（说话人标注 + 情感标签）
5. 落地页生成（HTML模板）
"""

import json
import logging
import os
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List
from fastapi import HTTPException

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
_OUTPUT_ROOT = Path(os.environ.get("OUTPUT_DIR") or (_PROJECT_ROOT / "output"))
if not _OUTPUT_ROOT.is_absolute():
    _OUTPUT_ROOT = _PROJECT_ROOT / _OUTPUT_ROOT
OUTPUT_DIR = _OUTPUT_ROOT / "publishing"


def _safe_filename(title: str, novel_id: str, ext: str) -> str:
    import re
    safe_title = re.sub(r'[^\w\u4e00-\u9fff\-]', '_', title)[:30]
    return f"{safe_title}_{novel_id[:8]}.{ext}"


class PublishingService:

    def __init__(self):
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    async def export_epub(self, novel_id: str, include_cover: bool = True) -> str:
        from web.database import fetch_one, fetch_all, async_fetch_one, async_fetch_all, async_execute_query
        from ebooklib import epub

        novel = await async_fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
        if not novel:
            raise HTTPException(status_code=404, detail=f"小说不存在: {novel_id}")

        chapters = await async_fetch_all(
            "SELECT chapter_number, title, content FROM chapters WHERE novel_id = ? ORDER BY chapter_number",
            (novel_id,)
        )
        if not chapters:
            raise HTTPException(status_code=404, detail=f"小说没有章节: {novel_id}")

        book = epub.EpubBook()
        book_id = f"writ-{novel_id}"
        book.set_identifier(book_id)
        book.set_title(novel.get('title', '未命名小说'))
        book.set_language('zh-CN')

        author = novel.get('author', '天章云锦')
        book.add_author(author)

        if novel.get('description'):
            book.add_metadata('DC', 'description', novel['description'])

        spine = ['nav']
        toc = []

        for ch in chapters:
            chapter = epub.EpubHtml(
                title=ch['title'] or f"第{ch['chapter_number']}章",
                file_name=f"ch_{ch['chapter_number']:03d}.xhtml",
                lang='zh-CN'
            )

            content = ch.get('content', '')
            paragraphs = content.split('\n')
            html_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" lang="zh-CN">
<head><title>{ch['title'] or f"第{ch['chapter_number']}章"}</title>
<style>
body {{ font-family: "Noto Serif CJK SC", "Source Han Serif SC", serif;
       line-height: 1.8; margin: 2em; }}
p {{ text-indent: 2em; margin: 0.5em 0; }}
h1 {{ text-align: center; margin: 2em 0 1em; }}
</style></head>
<body>
<h1>{ch['title'] or f"第{ch['chapter_number']}章"}</h1>
{chr(10).join(f'<p>{p.strip()}</p>' for p in paragraphs if p.strip())}
</body></html>"""
            chapter.content = html_content.encode('utf-8')
            book.add_item(chapter)
            spine.append(chapter)
            toc.append(chapter)

        book.toc = toc
        book.spine = spine

        book.add_item(epub.EpubNcx())
        book.add_item(epub.EpubNav())

        output_path = OUTPUT_DIR / _safe_filename(novel.get('title', 'novel'), novel_id, "epub")
        try:
            epub.write_epub(str(output_path), book, {})
        except OSError as e:
            raise HTTPException(status_code=500, detail=f"ePub写入失败: {e}")
        logger.info(f"ePub导出成功: {output_path}")
        return str(output_path)

    async def export_pdf(self, novel_id: str, template: str = "trade_paperback") -> str:
        from web.database import fetch_one, fetch_all

        novel = await async_fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
        if not novel:
            raise HTTPException(status_code=404, detail=f"小说不存在: {novel_id}")

        chapters = await async_fetch_all(
            "SELECT chapter_number, title, content FROM chapters WHERE novel_id = ? ORDER BY chapter_number",
            (novel_id,)
        )
        if not chapters:
            raise HTTPException(status_code=404, detail=f"小说没有章节: {novel_id}")

        html_parts = [f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="UTF-8">
<style>
@page {{ size: A5; margin: 2cm 1.5cm; }}
body {{ font-family: "Noto Serif CJK SC", "Source Han Serif SC", serif;
       line-height: 1.8; font-size: 11pt; color: #333; }}
h1.title {{ text-align: center; font-size: 24pt; margin: 3cm 0 1cm; page-break-before: always; }}
h2.chapter {{ text-align: center; font-size: 16pt; margin: 2cm 0 1cm; page-break-before: always; }}
p {{ text-indent: 2em; margin: 0.3em 0; }}
.cover {{ text-align: center; padding: 5cm 2cm; }}
.cover h1 {{ font-size: 28pt; }}
.cover .author {{ font-size: 14pt; color: #666; margin-top: 2cm; }}
</style></head><body>
<div class="cover">
<h1>{novel.get('title', '未命名小说')}</h1>
<div class="author">{novel.get('author', '天章云锦')}</div>
</div>"""]

        for ch in chapters:
            title = ch['title'] or f"第{ch['chapter_number']}章"
            content = ch.get('content', '')
            paragraphs = content.split('\n')
            html_parts.append(f'<h2 class="chapter">{title}</h2>')
            for p in paragraphs:
                if p.strip():
                    html_parts.append(f'<p>{p.strip()}</p>')

        html_parts.append('</body></html>')
        html_content = '\n'.join(html_parts)

        output_path = OUTPUT_DIR / _safe_filename(novel.get('title', 'novel'), novel_id, "html")
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
        except OSError as e:
            raise HTTPException(status_code=500, detail=f"PDF中间文件写入失败: {e}")

        logger.info(f"PDF中间文件（HTML）导出成功: {output_path}")
        return str(output_path)

    async def generate_cover_prompt(self, novel_id: str) -> Dict:
        from web.database import fetch_one
        novel = await async_fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
        if not novel:
            raise HTTPException(status_code=404, detail=f"小说不存在: {novel_id}")

        title = novel.get('title', '')
        genre = novel.get('genre', '')
        description = novel.get('description', '') or novel.get('world_setting', '')
        protagonist = novel.get('protagonist_name', '')

        from llm_client import get_llm_router
        router = get_llm_router()
        prompt = f"""请为以下小说生成封面设计的AI绘图Prompt。

书名：{title}
题材：{genre}
主角：{protagonist}
简介：{description[:300]}

请生成：
1. cover_prompt: 英文AI绘图Prompt（适合Midjourney/DALL-E/Stable Diffusion，描述封面画面）
2. style: 艺术风格（如"水墨国风"/"赛博朋克"/"古典油画"等）
3. color_palette: 建议配色方案
4. key_elements: 必须包含的关键视觉元素

只输出JSON。"""

        result = await router.async_generate_json("monitoring", prompt, max_tokens=500, temperature=0.7)
        return result

    async def generate_audiobook_script(self, novel_id: str) -> str:
        from web.database import fetch_one, fetch_all

        novel = await async_fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
        if not novel:
            raise HTTPException(status_code=404, detail=f"小说不存在: {novel_id}")

        chapters = await async_fetch_all(
            "SELECT chapter_number, title, content FROM chapters WHERE novel_id = ? ORDER BY chapter_number",
            (novel_id,)
        )
        if not chapters:
            raise HTTPException(status_code=404, detail=f"小说没有章节: {novel_id}")

        script = {
            "metadata": {
                "title": novel.get('title', ''),
                "author": novel.get('author', ''),
                "generated_at": datetime.now().isoformat(),
                "total_chapters": len(chapters)
            },
            "chapters": []
        }

        for ch in chapters:
            content = ch.get('content', '')
            segments = self._parse_speaker_segments(content)
            script["chapters"].append({
                "chapter_number": ch['chapter_number'],
                "title": ch['title'] or f"第{ch['chapter_number']}章",
                "segments": segments
            })

        output_path = OUTPUT_DIR / _safe_filename(novel.get('title', 'novel'), novel_id, "audiobook.json")
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(script, f, ensure_ascii=False, indent=2)
        except OSError as e:
            raise HTTPException(status_code=500, detail=f"有声书脚本写入失败: {e}")

        logger.info(f"有声书脚本导出成功: {output_path}")
        return str(output_path)

    @staticmethod
    def _parse_speaker_segments(content: str) -> List[Dict]:
        segments = []
        dialogue_pattern = re.compile(r'「(.+?)」|["""](.+?)["""]')

        pos = 0
        for match in dialogue_pattern.finditer(content):
            if match.start() > pos:
                narration = content[pos:match.start()].strip()
                if narration:
                    emotion = "neutral"
                    if any(w in narration for w in ['怒', '吼', '喝', '厉声']):
                        emotion = "angry"
                    elif any(w in narration for w in ['笑', '微笑', '轻笑']):
                        emotion = "happy"
                    elif any(w in narration for w in ['哭', '泪', '哽咽']):
                        emotion = "sad"
                    elif any(w in narration for w in ['惊', '骇', '震惊']):
                        emotion = "surprised"
                    segments.append({
                        "type": "narration",
                        "text": narration[:200],
                        "emotion": emotion
                    })

            dialogue = match.group(1) or match.group(2) or ""
            pre_text = content[max(0, match.start() - 20):match.start()]
            speaker = "narrator"
            name_match = re.search(r'([\u4e00-\u9fff]{2,4})(?:说|道|喊|叫|问|答|笑|吼)', pre_text)
            if name_match:
                speaker = name_match.group(1)

            segments.append({
                "type": "dialogue",
                "speaker": speaker,
                "text": dialogue
            })
            pos = match.end()

        if pos < len(content):
            remaining = content[pos:].strip()
            if remaining:
                segments.append({
                    "type": "narration",
                    "text": remaining[:200],
                    "emotion": "neutral"
                })

        return segments
