"""
数据持久化模块
负责小说数据的保存和加载
"""
import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Optional
from datetime import datetime
from config import config
from models import NovelState, Character, Chapter, ChapterOutline

logger = logging.getLogger(__name__)


def ensure_directories():
    """确保所有必要的目录存在"""
    for dir_path in [
        config.data_dir,
        config.data_dir / "outlines",
        config.data_dir / "characters",
        config.data_dir / "chapters",
        config.output_dir,
        config.logs_dir
    ]:
        dir_path.mkdir(parents=True, exist_ok=True)


def _write_atomic(file_path: Path, write_func) -> Path:
    """原子写入文件，避免中断导致半截文件"""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_file = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(file_path.parent),
            delete=False,
        ) as tmp_file:
            write_func(tmp_file)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
            tmp_path = Path(tmp_file.name)

        tmp_path.replace(file_path)
        return file_path
    except Exception as exc:
        if tmp_file is not None:
            tmp_path = Path(tmp_file.name)
            if tmp_path.exists():
                try:
                    tmp_path.unlink()
                except Exception:
                    logger.warning("清理临时文件失败: %s", tmp_path, exc_info=True)
        raise RuntimeError(f"写入文件失败: {file_path}") from exc


def save_novel_state(novel_state: NovelState) -> Path:
    """
    保存小说状态到 current_novel.json
    
    Args:
        novel_state: 小说状态对象
    
    Returns:
        保存的文件路径
    """
    ensure_directories()
    
    file_path = config.data_dir / "current_novel.json"
    
    # 更新更新时间
    novel_state.updated_at = datetime.now()
    
    _write_atomic(file_path, lambda f: json.dump(
        novel_state.to_dict(),
        f,
        ensure_ascii=False,
        indent=2,
        default=str
    ))
    return file_path


def load_novel_state() -> Optional[NovelState]:
    """
    加载小说状态
    
    Returns:
        小说状态对象，如果文件不存在则返回None
    """
    file_path = config.data_dir / "current_novel.json"
    
    if not file_path.exists():
        return None
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return NovelState.from_dict(data)
    except Exception as e:
        logger.warning("加载小说状态失败: %s", e)
        return None


def save_chapter(chapter: Chapter, novel_state: Optional[NovelState] = None) -> Path:
    """
    保存单章到 chapters/ 目录
    
    Args:
        chapter: 章节对象
        novel_state: 可选的小说状态（用于同时更新主文件）
    
    Returns:
        保存的文件路径
    """
    ensure_directories()
    
    # 保存到独立文件
    file_path = config.data_dir / "chapters" / f"chapter_{chapter.chapter_number:03d}.json"
    
    _write_atomic(file_path, lambda f: json.dump(
        chapter.model_dump(),
        f,
        ensure_ascii=False,
        indent=2,
        default=str
    ))
    # 同时保存为txt格式（方便阅读）
    txt_path = config.data_dir / "chapters" / f"chapter_{chapter.chapter_number:03d}.txt"
    def _write_txt(file_obj):
        file_obj.write(f"第{chapter.chapter_number}章 {chapter.title}\n\n")
        file_obj.write(chapter.content)

    _write_atomic(txt_path, _write_txt)
    
    # 如果提供了novel_state，更新主文件
    if novel_state:
        novel_state.add_chapter(chapter)
        save_novel_state(novel_state)
    
    try:
        from web.database import execute_query, fetch_one
        novel_id = None
        if novel_state and hasattr(novel_state, 'id'):
            novel_id = novel_state.id
        if not novel_id:
            novels_row = fetch_one("SELECT id FROM novels ORDER BY rowid DESC LIMIT 1")
            novel_id = novels_row['id'] if novels_row else None
        
        if novel_id:
            existing = fetch_one(
                "SELECT id FROM chapters WHERE novel_id = ? AND chapter_number = ?",
                (novel_id, chapter.chapter_number)
            )
            if existing:
                execute_query(
                    "UPDATE chapters SET title = ?, content = ?, word_count = ? WHERE novel_id = ? AND chapter_number = ?",
                    (chapter.title, chapter.content, len(chapter.content), novel_id, chapter.chapter_number)
                )
            else:
                import uuid
                execute_query(
                    "INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count) VALUES (?, ?, ?, ?, ?, ?)",
                    (str(uuid.uuid4()), novel_id, chapter.chapter_number, chapter.title, chapter.content, len(chapter.content))
                )
    except Exception as e:
        logging.warning(f"同步章节到数据库失败: {e}")
    
    return file_path


def load_chapter(chapter_number: int) -> Optional[Chapter]:
    """
    加载指定章节
    
    Args:
        chapter_number: 章节号
    
    Returns:
        章节对象，如果不存在则返回None
    """
    file_path = config.data_dir / "chapters" / f"chapter_{chapter_number:03d}.json"
    
    if not file_path.exists():
        return None
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return Chapter(**data)
    except Exception as e:
        logger.warning("加载章节失败: %s", e)
        return None


def save_character(character: Character) -> Path:
    """
    保存人物卡到 characters/ 目录
    
    Args:
        character: 人物对象
    
    Returns:
        保存的文件路径
    """
    ensure_directories()
    
    file_path = config.data_dir / "characters" / f"{character.name}.json"
    
    _write_atomic(file_path, lambda f: json.dump(
        character.model_dump(),
        f,
        ensure_ascii=False,
        indent=2,
        default=str
    ))
    return file_path


def load_character(name: str) -> Optional[Character]:
    """
    加载指定人物卡
    
    Args:
        name: 人物姓名
    
    Returns:
        人物对象，如果不存在则返回None
    """
    file_path = config.data_dir / "characters" / f"{name}.json"
    
    if not file_path.exists():
        return None
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return Character(**data)
    except Exception as e:
        logger.warning("加载人物失败: %s", e)
        return None


def list_characters() -> list:
    """
    列出所有人物卡
    
    Returns:
        人物姓名列表
    """
    char_dir = config.data_dir / "characters"
    if not char_dir.exists():
        return []
    
    return [f.stem for f in char_dir.glob("*.json")]


def save_outline(outline: ChapterOutline) -> Path:
    """
    保存章节大纲到 outlines/ 目录
    
    Args:
        outline: 大纲对象
    
    Returns:
        保存的文件路径
    """
    ensure_directories()
    
    file_path = config.data_dir / "outlines" / f"outline_{outline.chapter_number:03d}.json"
    
    _write_atomic(file_path, lambda f: json.dump(
        outline.model_dump(),
        f,
        ensure_ascii=False,
        indent=2,
        default=str
    ))
    return file_path


def load_outline(chapter_number: int) -> Optional[ChapterOutline]:
    """
    加载指定章节的大纲
    
    Args:
        chapter_number: 章节号
    
    Returns:
        大纲对象，如果不存在则返回None
    """
    file_path = config.data_dir / "outlines" / f"outline_{chapter_number:03d}.json"
    
    if not file_path.exists():
        return None
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return ChapterOutline(**data)
    except Exception as e:
        logger.warning("加载大纲失败: %s", e)
        return None


def list_outlines() -> list:
    """
    列出所有章节大纲
    
    Returns:
        章节号列表
    """
    outline_dir = config.data_dir / "outlines"
    if not outline_dir.exists():
        return []
    
    outlines = []
    for f in outline_dir.glob("outline_*.json"):
        try:
            num = int(f.stem.split('_')[1])
            outlines.append(num)
        except (ValueError, IndexError):
            continue
    
    return sorted(outlines)


def export_to_txt(novel_state: NovelState, output_path: Optional[Path] = None, 
                  start_chapter: int = 1, end_chapter: Optional[int] = None) -> Path:
    """
    导出小说为TXT格式
    
    Args:
        novel_state: 小说状态
        output_path: 输出路径（可选）
        start_chapter: 起始章节
        end_chapter: 结束章节（可选，默认为最后一章）
    
    Returns:
        输出文件路径
    """
    ensure_directories()
    
    if output_path is None:
        title = novel_state.title or "未命名小说"
        output_path = config.output_dir / f"{title}.txt"
    
    # 获取要导出的章节
    chapters_to_export = [
        ch for ch in sorted(novel_state.chapters, key=lambda x: x.chapter_number)
        if start_chapter <= ch.chapter_number <= (end_chapter or float('inf'))
    ]
    
    def _write_txt(writer):
        if novel_state.title:
            writer.write(f"{novel_state.title}\n")
            writer.write("=" * 50 + "\n\n")

        for chapter in chapters_to_export:
            writer.write(f"第{chapter.chapter_number}章 {chapter.title}\n\n")
            writer.write(f"{chapter.content}\n\n")
            writer.write("-" * 50 + "\n\n")

    _write_atomic(output_path, _write_txt)
    
    return output_path


def export_to_markdown(novel_state: NovelState, output_path: Optional[Path] = None,
                       start_chapter: int = 1, end_chapter: Optional[int] = None) -> Path:
    """
    导出小说为Markdown格式
    
    Args:
        novel_state: 小说状态
        output_path: 输出路径（可选）
        start_chapter: 起始章节
        end_chapter: 结束章节（可选）
    
    Returns:
        输出文件路径
    """
    ensure_directories()
    
    if output_path is None:
        title = novel_state.title or "未命名小说"
        output_path = config.output_dir / f"{title}.md"
    
    chapters_to_export = [
        ch for ch in sorted(novel_state.chapters, key=lambda x: x.chapter_number)
        if start_chapter <= ch.chapter_number <= (end_chapter or float('inf'))
    ]
    
    def _write_md(writer):
        if novel_state.title:
            writer.write(f"# {novel_state.title}\n\n")

        for chapter in chapters_to_export:
            writer.write(f"## 第{chapter.chapter_number}章 {chapter.title}\n\n")
            writer.write(f"{chapter.content}\n\n")
            writer.write("---\n\n")

    _write_atomic(output_path, _write_md)
    
    return output_path


def clear_novel_data(confirm: bool = False):
    """
    清空当前小说数据
    
    Args:
        confirm: 确认标志（防止误操作）
    """
    if not confirm:
        raise ValueError("需要确认才能清空数据，请传入 confirm=True")
    
    # 删除主要数据文件
    files_to_delete = [
        config.data_dir / "current_novel.json",
    ]
    
    for file_path in files_to_delete:
        if file_path.exists():
            file_path.unlink()
    
    # 清空子目录
    for subdir in ["chapters", "characters", "outlines"]:
        dir_path = config.data_dir / subdir
        if dir_path.exists():
            for file in dir_path.glob("*"):
                if file.is_file():
                    file.unlink()
    
    logger.info("已清空所有小说数据")
