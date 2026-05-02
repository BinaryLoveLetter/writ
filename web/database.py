"""
数据库管理 - SQLite
支持直接复制文件夹进行迁移和导入
"""
import sqlite3
from pathlib import Path
from typing import Optional
import json
import logging
import shutil
import threading
from datetime import datetime

logger = logging.getLogger(__name__)

import os
DB_DIR = Path(os.getenv('DB_DIR', 'data'))
DB_PATH = DB_DIR / "novel_writer.db"
BACKUP_DIR = DB_DIR / "backups"
REF_TEXT_DIR = DB_DIR / "reference_texts"

_local = threading.local()


def get_connection():
    """获取当前线程的数据库连接（线程级连接池）"""
    conn = getattr(_local, 'db_connection', None)
    if conn is not None:
        try:
            conn.execute("SELECT 1")
            return conn
        except sqlite3.Error:
            try:
                conn.close()
            except Exception:
                pass
            conn = None
    
    conn = sqlite3.connect(str(DB_PATH), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA cache_size=-64000")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA temp_store=MEMORY")
    conn.execute("PRAGMA foreign_keys=ON")
    _local.db_connection = conn
    return conn


def init_db():
    """初始化数据库表"""
    # 确保目录存在
    DB_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # 小说表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS novels (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            author TEXT,
            genre TEXT,
            description TEXT,
            status TEXT DEFAULT 'draft',
            target_chapters INTEGER DEFAULT 50,
            chapter_length INTEGER DEFAULT 3000,
            writing_style TEXT DEFAULT '',
            world_setting TEXT DEFAULT '',
            plot_structure TEXT DEFAULT '',
            thrill_density TEXT DEFAULT '',
            quality_threshold TEXT DEFAULT '',
            custom_rules TEXT DEFAULT '',
            reference_ids TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 章节表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chapters (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            chapter_number INTEGER,
            title TEXT,
            content TEXT,
            word_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )
    """)
    
    # 章节大纲表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chapter_outlines (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            chapter_number INTEGER,
            title TEXT,
            outline TEXT,
            word_count_target INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )
    """)
    
    # 参考小说表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS "references" (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            author TEXT,
            plot_types TEXT,
            tags TEXT,
            summary TEXT,
            key_plots TEXT,
            full_text TEXT,
            chapter_count INTEGER DEFAULT 0,
            word_count INTEGER DEFAULT 0,
            style_notes TEXT,
            rating REAL DEFAULT 0,
            view_count INTEGER DEFAULT 0,
            analysis_status TEXT DEFAULT 'pending',
            storage_path TEXT,
            storage_type TEXT DEFAULT 'db',
            content_hash TEXT DEFAULT '',
            original_file_path TEXT,
            preview TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # API配置表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS api_config (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            provider TEXT NOT NULL,
            api_key TEXT,
            api_base TEXT,
            models TEXT,
            enabled BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 角色表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS characters (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            name TEXT NOT NULL,
            role TEXT DEFAULT 'supporting',
            description TEXT,
            gender TEXT,
            age TEXT,
            personality TEXT,
            appearance TEXT,
            background TEXT,
            relationships TEXT,
            abilities TEXT,
            surface_goal TEXT DEFAULT '',
            stage_goal TEXT DEFAULT '',
            deep_obsession TEXT DEFAULT '',
            arc_type TEXT DEFAULT '',
            speech_habits TEXT DEFAULT '',
            speech_examples TEXT DEFAULT '',
            power_level TEXT DEFAULT '',
            power_ceiling TEXT DEFAULT '',
            power_cost TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )
    """)
    
    # 小说记忆表（用于长篇连贯性）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS novel_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            novel_id TEXT NOT NULL,
            memory_type TEXT NOT NULL,
            memory_key TEXT NOT NULL,
            memory_data TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
            UNIQUE(novel_id, memory_type, memory_key)
        )
    """)
    
    # 卷/篇结构表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS volumes (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            volume_number INTEGER NOT NULL,
            title TEXT,
            outline TEXT,
            summary TEXT,
            start_chapter INTEGER DEFAULT 0,
            end_chapter INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )
    """)
    
    # 全局故事线追踪表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS story_arcs (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            arc_name TEXT NOT NULL,
            arc_type TEXT DEFAULT 'main',
            description TEXT,
            start_volume INTEGER,
            end_volume INTEGER,
            status TEXT DEFAULT 'active',
            key_events TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )
    """)
    
    # 章节自检结果表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chapter_self_checks (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            chapter_number INTEGER NOT NULL,
            check_result TEXT,
            overall_rating TEXT,
            checked_at TEXT,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS compact_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            novel_id TEXT NOT NULL,
            content TEXT NOT NULL,
            chapter_number INTEGER NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS truth_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            novel_id TEXT NOT NULL,
            file_type TEXT NOT NULL,
            content TEXT NOT NULL,
            delta_log TEXT DEFAULT '[]',
            chapter_number INTEGER DEFAULT 0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
            UNIQUE(novel_id, file_type)
        )
    """)
    
    conn.commit()
    
    _migrate_db()
    
    _create_indexes()
    
    logger.info("✅ 数据库初始化完成")


def _create_indexes():
    """创建数据库索引（在迁移之后执行）"""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_refs_plot_types ON "references"(plot_types)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_refs_title ON "references"(title)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_refs_analysis_status ON "references"(analysis_status)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_novels_genre ON novels(genre)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chapters_novel_id ON chapters(novel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chapters_number ON chapters(novel_id, chapter_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_characters_novel_id ON characters(novel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_memory_novel_type ON novel_memory(novel_id, memory_type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_volumes_novel_id ON volumes(novel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_story_arcs_novel_id ON story_arcs(novel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_self_checks_novel_id ON chapter_self_checks(novel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_self_checks_novel_chapter ON chapter_self_checks(novel_id, chapter_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_outlines_novel_id ON chapter_outlines(novel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_outlines_novel_chapter ON chapter_outlines(novel_id, chapter_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_compact_memory_novel ON compact_memory(novel_id, chapter_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_truth_files_novel_type ON truth_files(novel_id, file_type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_memory_chapter_range ON novel_memory(novel_id, memory_type, chapter_start, chapter_end)')
        conn.commit()
    except Exception as e:
        logger.warning(f"创建索引失败（可忽略）: {e}")


def _migrate_db():
    """数据库迁移：为已有表添加新字段"""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("PRAGMA table_info('references')")
        columns = [col[1] for col in cursor.fetchall()]
        
        if 'full_text' not in columns:
            cursor.execute('ALTER TABLE "references" ADD COLUMN full_text TEXT')
        if 'chapter_count' not in columns:
            cursor.execute('ALTER TABLE "references" ADD COLUMN chapter_count INTEGER DEFAULT 0')
        if 'word_count' not in columns:
            cursor.execute('ALTER TABLE "references" ADD COLUMN word_count INTEGER DEFAULT 0')
        if 'style_notes' not in columns:
            cursor.execute('ALTER TABLE "references" ADD COLUMN style_notes TEXT')
        if 'analysis_status' not in columns:
            cursor.execute('ALTER TABLE "references" ADD COLUMN analysis_status TEXT DEFAULT "pending"')
        if 'storage_path' not in columns:
            cursor.execute('ALTER TABLE "references" ADD COLUMN storage_path TEXT')
        if 'storage_type' not in columns:
            cursor.execute('ALTER TABLE "references" ADD COLUMN storage_type TEXT DEFAULT "db"')
        if 'content_hash' not in columns:
            cursor.execute('ALTER TABLE "references" ADD COLUMN content_hash TEXT DEFAULT ""')
        if 'original_file_path' not in columns:
            cursor.execute('ALTER TABLE "references" ADD COLUMN original_file_path TEXT')
        if 'preview' not in columns:
            cursor.execute('ALTER TABLE "references" ADD COLUMN preview TEXT')
        
        cursor.execute("PRAGMA table_info('chapters')")
        ch_columns = [col[1] for col in cursor.fetchall()]
        if 'updated_at' not in ch_columns:
            cursor.execute('ALTER TABLE chapters ADD COLUMN updated_at TIMESTAMP')
        
        cursor.execute("PRAGMA table_info('novels')")
        novel_columns = [col[1] for col in cursor.fetchall()]
        if 'target_chapters' not in novel_columns:
            cursor.execute('ALTER TABLE novels ADD COLUMN target_chapters INTEGER DEFAULT 50')
        if 'chapter_length' not in novel_columns:
            cursor.execute('ALTER TABLE novels ADD COLUMN chapter_length INTEGER DEFAULT 3000')
        
        cursor.execute("PRAGMA table_info('characters')")
        char_columns = [col[1] for col in cursor.fetchall()]
        char_new_cols = {
            'surface_goal': 'TEXT DEFAULT ""',
            'stage_goal': 'TEXT DEFAULT ""',
            'deep_obsession': 'TEXT DEFAULT ""',
            'arc_type': 'TEXT DEFAULT ""',
            'speech_habits': 'TEXT DEFAULT ""',
            'speech_examples': 'TEXT DEFAULT ""',
            'power_level': 'TEXT DEFAULT ""',
            'power_ceiling': 'TEXT DEFAULT ""',
            'power_cost': 'TEXT DEFAULT ""'
        }
        for col_name, col_type in char_new_cols.items():
            if col_name not in char_columns:
                cursor.execute(f'ALTER TABLE characters ADD COLUMN {col_name} {col_type}')
        
        novel_new_cols = {
            'target_chapters': 'INTEGER DEFAULT 50',
            'chapter_length': 'INTEGER DEFAULT 3000',
            'writing_style': 'TEXT DEFAULT ""',
            'world_setting': 'TEXT DEFAULT ""',
            'plot_structure': 'TEXT DEFAULT ""',
            'thrill_density': 'TEXT DEFAULT ""',
            'quality_threshold': 'TEXT DEFAULT ""',
            'custom_rules': 'TEXT DEFAULT ""',
            'reference_ids': 'TEXT DEFAULT ""'
        }
        cursor.execute("PRAGMA table_info('novels')")
        novel_columns = [col[1] for col in cursor.fetchall()]
        for col_name, col_type in novel_new_cols.items():
            if col_name not in novel_columns:
                cursor.execute(f'ALTER TABLE novels ADD COLUMN {col_name} {col_type}')
        
        cursor.execute("PRAGMA table_info('novel_memory')")
        mem_columns = [col[1] for col in cursor.fetchall()]
        mem_new_cols = {
            'chapter_start': 'INTEGER DEFAULT 0',
            'chapter_end': 'INTEGER DEFAULT 0',
            'priority': 'INTEGER DEFAULT 0',
            'heat': 'INTEGER DEFAULT 0'
        }
        for col_name, col_type in mem_new_cols.items():
            if col_name not in mem_columns:
                cursor.execute(f'ALTER TABLE novel_memory ADD COLUMN {col_name} {col_type}')
        
        conn.commit()
    except Exception as e:
        logger.warning(f"数据库迁移跳过: {e}")


# 便捷函数
def execute_query(query: str, params: tuple = ()):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(query, params)
    conn.commit()
    return cursor.lastrowid


def fetch_one(query: str, params: tuple = ()):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(query, params)
    result = cursor.fetchone()
    return dict(result) if result else None


def fetch_all(query: str, params: tuple = ()):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(query, params)
    results = cursor.fetchall()
    return [dict(row) for row in results]


# ========== 数据库备份和恢复功能 ==========

def backup_database(backup_name: str = None) -> Path:
    if backup_name is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"novel_writer_backup_{timestamp}.db"
    
    backup_path = BACKUP_DIR / backup_name
    
    try:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        
        if DB_PATH.exists():
            source_conn = get_connection()
            dest_conn = sqlite3.connect(str(backup_path))
            source_conn.backup(dest_conn)
            dest_conn.close()
            logger.info(f"数据库备份成功: {backup_path}")
            return backup_path
        else:
            logger.warning("数据库文件不存在，无法备份")
            return None
            
    except Exception as e:
        logger.error(f"数据库备份失败: {e}")
        raise


def restore_database(backup_path: str | Path) -> bool:
    backup_path = Path(backup_path)
    
    if not backup_path.exists():
        logger.error(f"备份文件不存在: {backup_path}")
        return False
    
    try:
        if DB_PATH.exists():
            auto_backup = backup_database("auto_backup_before_restore.db")
            logger.info(f"恢复前自动备份: {auto_backup}")
        
        DB_DIR.mkdir(parents=True, exist_ok=True)
        
        old_conn = getattr(_local, 'db_connection', None)
        if old_conn is not None:
            try:
                old_conn.close()
            except Exception:
                pass
            _local.db_connection = None
        
        source_conn = sqlite3.connect(str(backup_path))
        dest_conn = sqlite3.connect(str(DB_PATH))
        source_conn.backup(dest_conn)
        dest_conn.close()
        source_conn.close()
        
        logger.info(f"数据库恢复成功: {backup_path} -> {DB_PATH}")
        return True
        
    except Exception as e:
        logger.error(f"数据库恢复失败: {e}")
        return False


def list_backups() -> list:
    """
    列出所有备份文件
    
    Returns:
        备份文件列表（按时间排序）
    """
    if not BACKUP_DIR.exists():
        return []
    
    backups = list(BACKUP_DIR.glob("*.db"))
    # 按修改时间排序（最新的在前）
    backups.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    
    return [
        {
            "filename": b.name,
            "path": str(b),
            "size": b.stat().st_size,
            "created_at": datetime.fromtimestamp(b.stat().st_mtime).isoformat()
        }
        for b in backups
    ]


def delete_backup(backup_name: str) -> bool:
    """
    删除指定的备份文件
    
    Args:
        backup_name: 备份文件名
    
    Returns:
        是否成功
    """
    backup_path = BACKUP_DIR / backup_name
    
    if not backup_path.exists():
        logger.warning(f"⚠️ 备份文件不存在: {backup_name}")
        return False
    
    try:
        backup_path.unlink()
        logger.info(f"✅ 备份文件已删除: {backup_name}")
        return True
    except Exception as e:
        logger.error(f"❌ 删除备份失败: {e}")
        return False


def export_database(export_path: str | Path) -> Path:
    """
    导出数据库到指定位置（用于迁移）
    
    Args:
        export_path: 导出目标路径（可以是文件或目录）
    
    Returns:
        导出的文件路径
    """
    export_path = Path(export_path)
    
    if not DB_PATH.exists():
        raise FileNotFoundError(f"数据库文件不存在: {DB_PATH}")
    
    try:
        # 如果目标是目录，则在该目录下创建文件
        if export_path.is_dir():
            target_path = export_path / DB_PATH.name
        else:
            # 确保目标目录存在
            export_path.parent.mkdir(parents=True, exist_ok=True)
            target_path = export_path
        
        # 复制数据库文件
        shutil.copy2(DB_PATH, target_path)
        logger.info(f"✅ 数据库导出成功: {target_path}")
        return target_path
        
    except Exception as e:
        logger.error(f"❌ 数据库导出失败: {e}")
        raise


def import_database(import_path: str | Path) -> bool:
    """
    从外部导入数据库（用于迁移）
    
    Args:
        import_path: 导入的数据库文件路径
    
    Returns:
        是否成功
    """
    import_path = Path(import_path)
    
    if not import_path.exists():
        logger.error(f"❌ 导入文件不存在: {import_path}")
        return False
    
    try:
        # 导入前自动备份当前数据库
        if DB_PATH.exists():
            auto_backup = backup_database("auto_backup_before_import.db")
            logger.info(f"📦 导入前自动备份: {auto_backup}")
        
        # 确保目标目录存在
        DB_DIR.mkdir(parents=True, exist_ok=True)
        
        # 复制文件到数据库位置
        shutil.copy2(import_path, DB_PATH)
        logger.info(f"✅ 数据库导入成功: {import_path} -> {DB_PATH}")
        return True
        
    except Exception as e:
        logger.error(f"❌ 数据库导入失败: {e}")
        return False


def get_database_info() -> dict:
    """
    获取数据库信息
    
    Returns:
        数据库信息字典
    """
    info = {
        "db_path": str(DB_PATH),
        "db_exists": DB_PATH.exists(),
        "db_size": DB_PATH.stat().st_size if DB_PATH.exists() else 0,
        "backup_dir": str(BACKUP_DIR),
        "backup_count": len(list_backups()),
    }
    
    # 获取表信息
    if DB_PATH.exists():
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            info["tables"] = tables
            info["table_count"] = len(tables)
        except Exception as e:
            info["error"] = str(e)
    
    return info
