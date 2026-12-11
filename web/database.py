"""
数据库管理 - SQLite
支持直接复制文件夹进行迁移和导入
"""
import sqlite3
from pathlib import Path
from typing import Optional
import json
import logging
import threading
from contextlib import closing
from datetime import datetime
from tempfile import TemporaryDirectory
from uuid import uuid4

logger = logging.getLogger(__name__)

import os
_PROJECT_ROOT = Path(__file__).parent.parent.resolve()


def _env_value(key: str, default: str) -> str:
    raw_value = os.getenv(key, default)
    if raw_value is None:
        return default
    value = str(raw_value).strip()
    return value or default


DB_DIR = Path(_env_value("DB_DIR", str(_PROJECT_ROOT / "data")))
if not DB_DIR.is_absolute():
    DB_DIR = _PROJECT_ROOT / DB_DIR
DB_PATH = DB_DIR / "novel_writer.db"
BACKUP_DIR = DB_DIR / "backups"
REF_TEXT_DIR = DB_DIR / "reference_texts"

_local = threading.local()


def get_connection():
    """获取当前线程的数据库连接（线程级连接池）"""
    conn = getattr(_local, 'db_connection', None)
    if conn is not None:
        try:
            if conn.total_changes >= 0:
                return conn
        except Exception:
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
    
    _initialize_database(get_connection())


def _initialize_database(conn: sqlite3.Connection, *, strict_migrations: bool = False) -> None:
    """在明确指定的连接上建表，供正常启动和隔离恢复预演共用。"""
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
            status TEXT DEFAULT '存活',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )
    """)

    # 人物动态状态表（M117：人物状态中心）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS character_dynamic_state (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            novel_id TEXT NOT NULL,
            character_id TEXT NOT NULL,
            character_name TEXT NOT NULL,
            chapter_number INTEGER NOT NULL DEFAULT 0,
            current_goal TEXT DEFAULT '',
            location TEXT DEFAULT '',
            emotional_state TEXT DEFAULT '',
            ability_status TEXT DEFAULT '',
            relationship_changes TEXT DEFAULT '',
            source TEXT DEFAULT 'manual',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
            FOREIGN KEY (character_id) REFERENCES characters(id) ON DELETE CASCADE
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
        CREATE TABLE IF NOT EXISTS chapter_result_contracts (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            chapter_id TEXT,
            chapter_number INTEGER NOT NULL,
            goal TEXT DEFAULT '',
            obstacle TEXT DEFAULT '',
            new_information TEXT DEFAULT '',
            state_change TEXT DEFAULT '',
            cost TEXT DEFAULT '',
            hook TEXT DEFAULT '',
            source TEXT DEFAULT 'heuristic',
            confidence REAL DEFAULT 0,
            missing_fields TEXT DEFAULT '[]',
            audit_json TEXT DEFAULT '{}',
            planned_goal TEXT DEFAULT '',
            planned_obstacle TEXT DEFAULT '',
            planned_new_information TEXT DEFAULT '',
            planned_state_change TEXT DEFAULT '',
            planned_cost TEXT DEFAULT '',
            planned_hook TEXT DEFAULT '',
            plan_source TEXT DEFAULT 'outline_heuristic',
            plan_confidence REAL DEFAULT 0,
            plan_missing_fields TEXT DEFAULT '[]',
            plan_audit_json TEXT DEFAULT '{}',
            plan_locked_at TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
            FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE SET NULL,
            UNIQUE(novel_id, chapter_number)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reference_passages (
            id TEXT PRIMARY KEY,
            reference_id TEXT NOT NULL,
            passage_text TEXT NOT NULL,
            passage_type TEXT NOT NULL,
            emotion_intensity TEXT DEFAULT 'medium',
            style_tags TEXT,
            quality_score REAL DEFAULT 0,
            chapter_source TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (reference_id) REFERENCES "references"(id)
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

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS generation_pipelines (
            id TEXT PRIMARY KEY,
            novel_id TEXT,
            task_id TEXT,
            status TEXT NOT NULL,
            steps TEXT DEFAULT '[]',
            error TEXT,
            created_at REAL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE SET NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS generation_tasks (
            id TEXT PRIMARY KEY,
            novel_id TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            config_json TEXT DEFAULT '{}',
            progress_json TEXT DEFAULT '{}',
            current_chapter INTEGER DEFAULT 0,
            total_chapters INTEGER DEFAULT 0,
            completed_chapters TEXT DEFAULT '[]',
            failed_chapters TEXT DEFAULT '[]',
            progress_percent REAL DEFAULT 0,
            error_message TEXT DEFAULT '',
            started_at TEXT,
            last_update_at TEXT,
            completed_at TEXT,
            lease_owner TEXT DEFAULT '',
            lease_expires_at TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE SET NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS generation_task_events (
            id TEXT PRIMARY KEY,
            task_id TEXT NOT NULL,
            novel_id TEXT,
            event_type TEXT NOT NULL,
            severity TEXT DEFAULT 'info',
            chapter_number INTEGER,
            message TEXT DEFAULT '',
            payload_json TEXT DEFAULT '{}',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (task_id) REFERENCES generation_tasks(id) ON DELETE CASCADE,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE SET NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS narrative_entities (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            canonical_name TEXT NOT NULL,
            aliases TEXT DEFAULT '[]',
            first_seen_chapter INTEGER DEFAULT 0,
            status TEXT DEFAULT 'active',
            metadata TEXT DEFAULT '{}',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
            UNIQUE(novel_id, entity_type, canonical_name)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS narrative_scenes (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            chapter_number INTEGER NOT NULL,
            scene_index INTEGER NOT NULL,
            title TEXT DEFAULT '',
            location_entity_id TEXT DEFAULT '',
            time_label TEXT DEFAULT '',
            participant_entity_ids TEXT DEFAULT '[]',
            summary TEXT DEFAULT '',
            start_offset INTEGER DEFAULT 0,
            end_offset INTEGER DEFAULT 0,
            content_hash TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
            UNIQUE(novel_id, chapter_number, scene_index)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS narrative_evidence (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            chapter_number INTEGER NOT NULL,
            scene_id TEXT NOT NULL,
            start_offset INTEGER DEFAULT 0,
            end_offset INTEGER DEFAULT 0,
            evidence_text TEXT NOT NULL,
            evidence_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
            FOREIGN KEY (scene_id) REFERENCES narrative_scenes(id) ON DELETE CASCADE,
            UNIQUE(novel_id, chapter_number, scene_id, evidence_hash)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS narrative_events (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            chapter_number INTEGER NOT NULL,
            scene_id TEXT DEFAULT '',
            event_type TEXT NOT NULL,
            subject_entity_id TEXT DEFAULT '',
            object_entity_id TEXT DEFAULT '',
            target_entity_id TEXT DEFAULT '',
            event_time_label TEXT DEFAULT '',
            payload TEXT DEFAULT '{}',
            evidence_id TEXT DEFAULT '',
            confidence REAL DEFAULT 1.0,
            source TEXT DEFAULT 'phase_b_heuristic',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
            FOREIGN KEY (scene_id) REFERENCES narrative_scenes(id) ON DELETE SET NULL,
            FOREIGN KEY (evidence_id) REFERENCES narrative_evidence(id) ON DELETE SET NULL,
            UNIQUE(novel_id, chapter_number, scene_id, event_type, subject_entity_id, object_entity_id, target_entity_id, evidence_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS narrative_projections (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            projection_type TEXT NOT NULL,
            entity_id TEXT NOT NULL,
            chapter_number INTEGER NOT NULL,
            state_json TEXT NOT NULL DEFAULT '{}',
            source_event_ids TEXT DEFAULT '[]',
            built_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
            UNIQUE(novel_id, projection_type, entity_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS narrative_context_shadow_audits (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            target_chapter INTEGER NOT NULL,
            legacy_estimated_tokens INTEGER DEFAULT 0,
            legacy_section_count INTEGER DEFAULT 0,
            narrative_estimated_preview_tokens INTEGER DEFAULT 0,
            narrative_projection_count INTEGER DEFAULT 0,
            narrative_retrieval_need_count INTEGER DEFAULT 0,
            narrative_evidence_ref_count INTEGER DEFAULT 0,
            narrative_evidence_coverage REAL DEFAULT 0,
            warning_count INTEGER DEFAULT 0,
            report_json TEXT DEFAULT '{}',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS narrative_go_no_go_snapshots (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            decision TEXT NOT NULL,
            ready INTEGER DEFAULT 0,
            checklist_json TEXT DEFAULT '[]',
            summary_json TEXT DEFAULT '{}',
            thresholds_json TEXT DEFAULT '{}',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS publish_calibrations (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            readiness_score REAL DEFAULT 0,
            readiness_passed INTEGER DEFAULT 0,
            manual_verdict TEXT NOT NULL,
            issue_tags TEXT DEFAULT '[]',
            notes TEXT DEFAULT '',
            reviewer TEXT DEFAULT '',
            readiness_snapshot TEXT DEFAULT '{}',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chapter_revision_snapshots (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            chapter_id TEXT NOT NULL,
            chapter_number INTEGER NOT NULL,
            title TEXT DEFAULT '',
            source TEXT DEFAULT 'low_score_revision_draft',
            before_content TEXT NOT NULL,
            after_content TEXT NOT NULL,
            before_word_count INTEGER DEFAULT 0,
            after_word_count INTEGER DEFAULT 0,
            before_self_check TEXT DEFAULT '{}',
            after_self_check TEXT DEFAULT '{}',
            status TEXT DEFAULT 'applied',
            applied_at TEXT DEFAULT CURRENT_TIMESTAMP,
            rolled_back_at TEXT,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
            FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chapter_revision_batches (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            total_items INTEGER DEFAULT 0,
            completed_count INTEGER DEFAULT 0,
            failed_count INTEGER DEFAULT 0,
            skipped_count INTEGER DEFAULT 0,
            llm_calls_performed INTEGER DEFAULT 0,
            max_llm_calls INTEGER DEFAULT 0,
            auto_apply INTEGER DEFAULT 1,
            rerun_self_check INTEGER DEFAULT 1,
            content_included INTEGER DEFAULT 0,
            lease_owner TEXT DEFAULT '',
            lease_expires_at TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chapter_revision_batch_items (
            id TEXT PRIMARY KEY,
            batch_id TEXT NOT NULL,
            novel_id TEXT NOT NULL,
            chapter_id TEXT DEFAULT '',
            chapter_number INTEGER NOT NULL,
            title TEXT DEFAULT '',
            status_before TEXT DEFAULT '',
            execution_status TEXT DEFAULT 'pending',
            revision_id TEXT DEFAULT '',
            overall_score_before REAL,
            overall_score_after REAL,
            overall_rating_after TEXT DEFAULT '',
            error TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (batch_id) REFERENCES chapter_revision_batches(id) ON DELETE CASCADE,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chapter_revision_batch_events (
            id TEXT PRIMARY KEY,
            batch_id TEXT NOT NULL,
            novel_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            severity TEXT DEFAULT 'info',
            chapter_number INTEGER,
            message TEXT DEFAULT '',
            payload_json TEXT DEFAULT '{}',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (batch_id) REFERENCES chapter_revision_batches(id) ON DELETE CASCADE,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )
    """)
    
    conn.commit()
    
    _migrate_db(conn, strict=strict_migrations)
    
    _create_indexes(conn, strict=strict_migrations)
    
    logger.info("✅ 数据库初始化完成")


def _create_indexes(conn: sqlite3.Connection | None = None, *, strict: bool = False):
    """创建数据库索引（在迁移之后执行）"""
    if conn is None:
        conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_refs_plot_types ON "references"(plot_types)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_refs_title ON "references"(title)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_refs_storage_type ON "references"(storage_type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_novels_genre ON novels(genre)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_novels_created_at ON novels(created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chapters_novel_id ON chapters(novel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chapters_number ON chapters(novel_id, chapter_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_characters_novel_id ON characters(novel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_memory_novel_type ON novel_memory(novel_id, memory_type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_memory_novel_type_key ON novel_memory(novel_id, memory_type, memory_key)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_volumes_novel_id ON volumes(novel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_volumes_novel_number ON volumes(novel_id, volume_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_story_arcs_novel_id ON story_arcs(novel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_self_checks_novel_id ON chapter_self_checks(novel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_self_checks_novel_chapter ON chapter_self_checks(novel_id, chapter_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chapter_result_contracts_novel ON chapter_result_contracts(novel_id, chapter_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chapter_result_contracts_chapter ON chapter_result_contracts(chapter_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_outlines_novel_id ON chapter_outlines(novel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_outlines_novel_chapter ON chapter_outlines(novel_id, chapter_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_passages_ref_type ON reference_passages(reference_id, passage_type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_passages_type_score ON reference_passages(passage_type, quality_score)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_compact_memory_novel ON compact_memory(novel_id, chapter_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_truth_files_novel_type ON truth_files(novel_id, file_type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_memory_chapter_range ON novel_memory(novel_id, memory_type, chapter_start, chapter_end)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_generation_pipelines_novel ON generation_pipelines(novel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_generation_pipelines_task ON generation_pipelines(task_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_generation_pipelines_status ON generation_pipelines(status)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_generation_tasks_novel ON generation_tasks(novel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_generation_tasks_status ON generation_tasks(status)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_generation_tasks_updated ON generation_tasks(updated_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_generation_tasks_lease ON generation_tasks(status, lease_expires_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_generation_task_events_task ON generation_task_events(task_id, created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_generation_task_events_novel ON generation_task_events(novel_id, created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_generation_task_events_type ON generation_task_events(event_type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_narrative_entities_novel_type ON narrative_entities(novel_id, entity_type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_narrative_entities_name ON narrative_entities(novel_id, canonical_name)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_narrative_scenes_chapter ON narrative_scenes(novel_id, chapter_number, scene_index)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_narrative_evidence_scene ON narrative_evidence(scene_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_narrative_evidence_chapter ON narrative_evidence(novel_id, chapter_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_narrative_events_chapter ON narrative_events(novel_id, chapter_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_narrative_events_type ON narrative_events(novel_id, event_type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_narrative_events_subject ON narrative_events(novel_id, subject_entity_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_narrative_projections_type ON narrative_projections(novel_id, projection_type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_narrative_projections_entity ON narrative_projections(novel_id, entity_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_narrative_shadow_audits_novel ON narrative_context_shadow_audits(novel_id, created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_narrative_shadow_audits_chapter ON narrative_context_shadow_audits(novel_id, target_chapter)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_narrative_go_no_go_novel ON narrative_go_no_go_snapshots(novel_id, created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_publish_calibrations_novel ON publish_calibrations(novel_id, created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chapter_revision_snapshots_novel ON chapter_revision_snapshots(novel_id, applied_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chapter_revision_snapshots_chapter ON chapter_revision_snapshots(chapter_id, applied_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chapter_revision_batches_novel ON chapter_revision_batches(novel_id, created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chapter_revision_batches_status ON chapter_revision_batches(status, updated_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chapter_revision_batches_lease ON chapter_revision_batches(status, lease_expires_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chapter_revision_batch_items_batch ON chapter_revision_batch_items(batch_id, chapter_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chapter_revision_batch_events_batch ON chapter_revision_batch_events(batch_id, created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chapter_revision_batch_events_novel ON chapter_revision_batch_events(novel_id, created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chapter_revision_batch_events_type ON chapter_revision_batch_events(event_type)')
        conn.commit()
    except Exception as e:
        if strict:
            raise
        logger.warning(f"创建索引失败（可忽略）: {e}")


class DatabaseMigrationError(RuntimeError):
    """数据库结构不完整或迁移未能原子完成。"""


ColumnSignature = tuple[str, bool, str | None, int]
IndexSignature = tuple[tuple[str, ...], bool, bool]
ForeignKeySignature = tuple[str, str, str, str, str, str]


def _normalize_schema_default(value) -> str | None:
    if value is None:
        return None
    normalized = str(value).strip()
    while len(normalized) >= 2 and normalized.startswith("(") and normalized.endswith(")"):
        normalized = normalized[1:-1].strip()
    if normalized.upper() in {"CURRENT_DATE", "CURRENT_TIME", "CURRENT_TIMESTAMP"}:
        return normalized.upper()
    return normalized


def _table_columns(cursor, table_name: str) -> dict[str, ColumnSignature]:
    return {
        str(row[1]): (
            str(row[2]).strip().upper(),
            bool(row[3]),
            _normalize_schema_default(row[4]),
            int(row[5]),
        )
        for row in cursor.execute(f"PRAGMA table_info('{table_name}')")
    }


def _table_indexes(cursor, table_name: str) -> dict[str, IndexSignature]:
    index_rows = cursor.execute(f"PRAGMA index_list('{table_name}')").fetchall()
    indexes: dict[str, IndexSignature] = {}
    for row in index_rows:
        index_name = str(row[1])
        columns = tuple(
            str(index_row[2])
            for index_row in cursor.execute(f"PRAGMA index_info('{index_name}')").fetchall()
        )
        indexes[index_name] = (columns, bool(row[2]), bool(row[4]))
    return indexes


def _table_foreign_keys(cursor, table_name: str) -> set[ForeignKeySignature]:
    return {
        (
            str(row[3]),
            str(row[2]),
            str(row[4]),
            str(row[5]).upper(),
            str(row[6]).upper(),
            str(row[7]).upper(),
        )
        for row in cursor.execute(f"PRAGMA foreign_key_list('{table_name}')")
    }


def _require_no_foreign_key_violations(cursor, table_name: str) -> None:
    violations = cursor.execute(
        f"PRAGMA foreign_key_check('{table_name}')"
    ).fetchall()
    if violations:
        raise DatabaseMigrationError(
            f"{table_name} 存在外键数据违规: {[tuple(row) for row in violations[:5]]}"
        )


def _require_schema_items(
    cursor,
    *,
    table_name: str,
    columns: dict[str, ColumnSignature],
    indexes: dict[str, IndexSignature] | None = None,
    foreign_keys: set[ForeignKeySignature] | None = None,
) -> None:
    actual_columns = _table_columns(cursor, table_name)
    missing_columns = columns.keys() - actual_columns.keys()
    if missing_columns:
        raise DatabaseMigrationError(
            f"{table_name} 缺少字段: {', '.join(sorted(missing_columns))}"
        )
    mismatched_columns = {
        name: (expected, actual_columns[name])
        for name, expected in columns.items()
        if actual_columns[name] != expected
    }
    if mismatched_columns:
        raise DatabaseMigrationError(
            f"{table_name} 字段定义不匹配: {mismatched_columns}"
        )

    actual_indexes = _table_indexes(cursor, table_name)
    expected_indexes = indexes or {}
    missing_indexes = expected_indexes.keys() - actual_indexes.keys()
    if missing_indexes:
        raise DatabaseMigrationError(
            f"{table_name} 缺少索引: {', '.join(sorted(missing_indexes))}"
        )
    mismatched_indexes = {
        name: (expected, actual_indexes[name])
        for name, expected in expected_indexes.items()
        if actual_indexes[name] != expected
    }
    if mismatched_indexes:
        raise DatabaseMigrationError(
            f"{table_name} 索引定义不匹配: {mismatched_indexes}"
        )

    actual_foreign_keys = _table_foreign_keys(cursor, table_name)
    missing_foreign_keys = (foreign_keys or set()) - actual_foreign_keys
    if missing_foreign_keys:
        raise DatabaseMigrationError(
            f"{table_name} 缺少外键: {sorted(missing_foreign_keys)}"
        )


def _validate_v26_migration(cursor) -> None:
    _require_schema_items(
        cursor,
        table_name="longform_runs",
        columns={
            "id": ("TEXT", False, None, 1),
            "novel_id": ("TEXT", True, None, 0),
            "status": ("TEXT", True, "'pending'", 0),
            "phase": ("TEXT", True, "'created'", 0),
            "target_chapters": ("INTEGER", False, None, 0),
            "chapter_length": ("INTEGER", False, None, 0),
            "long_serial_mode": ("INTEGER", False, "1", 0),
            "policy_json": ("TEXT", False, "'{}'", 0),
            "latest_batch_id": ("TEXT", False, "''", 0),
            "latest_repair_required": ("INTEGER", False, "0", 0),
            "created_at": ("TEXT", False, "CURRENT_TIMESTAMP", 0),
            "updated_at": ("TEXT", False, "CURRENT_TIMESTAMP", 0),
            "completed_at": ("TEXT", False, "''", 0),
            "error_summary": ("TEXT", False, "''", 0),
        },
        indexes={
            "idx_longform_runs_novel": (("novel_id",), False, False),
            "idx_longform_runs_status": (("status",), False, False),
        },
        foreign_keys={
            ("novel_id", "novels", "id", "NO ACTION", "CASCADE", "NONE"),
        },
    )
    _require_schema_items(
        cursor,
        table_name="longform_run_events",
        columns={
            "id": ("TEXT", False, None, 1),
            "run_id": ("TEXT", True, None, 0),
            "novel_id": ("TEXT", True, None, 0),
            "phase": ("TEXT", True, None, 0),
            "event_type": ("TEXT", True, None, 0),
            "severity": ("TEXT", False, "'info'", 0),
            "message": ("TEXT", False, "''", 0),
            "payload_json": ("TEXT", False, "'{}'", 0),
            "created_at": ("TEXT", False, "CURRENT_TIMESTAMP", 0),
        },
        indexes={
            "idx_longform_run_events_run": (
                ("run_id", "created_at"),
                False,
                False,
            ),
        },
        foreign_keys={
            ("run_id", "longform_runs", "id", "NO ACTION", "CASCADE", "NONE"),
        },
    )
    _require_no_foreign_key_violations(cursor, "longform_runs")
    _require_no_foreign_key_violations(cursor, "longform_run_events")


def _validate_v27_migration(cursor) -> None:
    _require_schema_items(
        cursor,
        table_name="novels",
        columns={"reference_mode": ("TEXT", False, None, 0)},
    )


def _validate_v28_migration(cursor) -> None:
    _require_schema_items(
        cursor,
        table_name="novel_workflow_state",
        columns={
            "id": ("TEXT", False, None, 1),
            "novel_id": ("TEXT", True, None, 0),
            "step_key": ("TEXT", True, None, 0),
            "status": ("TEXT", True, None, 0),
            "completed_at": ("TEXT", False, None, 0),
            "skipped_at": ("TEXT", False, None, 0),
            "metadata_json": ("TEXT", False, "'{}'", 0),
            "updated_at": ("TEXT", False, "CURRENT_TIMESTAMP", 0),
        },
        indexes={
            "idx_novel_workflow_state_novel_step": (
                ("novel_id", "step_key"),
                True,
                False,
            ),
        },
        foreign_keys={
            ("novel_id", "novels", "id", "NO ACTION", "CASCADE", "NONE"),
        },
    )
    _require_no_foreign_key_violations(cursor, "novel_workflow_state")


def _validate_v29_migration(cursor) -> None:
    _require_schema_items(
        cursor,
        table_name="chapter_artifacts",
        columns={
            "id": ("TEXT", False, None, 1),
            "novel_id": ("TEXT", True, None, 0),
            "chapter_id": ("TEXT", False, None, 0),
            "chapter_number": ("INTEGER", True, None, 0),
            "artifact_type": ("TEXT", True, None, 0),
            "content": ("TEXT", True, None, 0),
            "content_sha256": ("TEXT", True, None, 0),
            "parent_artifact_id": ("TEXT", False, None, 0),
            "source_refs_json": ("TEXT", False, "'{}'", 0),
            "prompt_version": ("TEXT", False, "''", 0),
            "provider": ("TEXT", False, "''", 0),
            "model": ("TEXT", False, "''", 0),
            "created_by": ("TEXT", False, "'system'", 0),
            "status": ("TEXT", False, "'draft'", 0),
            "created_at": ("TEXT", False, "CURRENT_TIMESTAMP", 0),
        },
        indexes={
            "idx_chapter_artifacts_novel_chapter": (("novel_id", "chapter_number", "created_at"), False, False),
            "idx_chapter_artifacts_sha": (("content_sha256",), False, False),
        },
        foreign_keys={
            ("novel_id", "novels", "id", "NO ACTION", "CASCADE", "NONE"),
            ("chapter_id", "chapters", "id", "NO ACTION", "SET NULL", "NONE"),
            ("parent_artifact_id", "chapter_artifacts", "id", "NO ACTION", "SET NULL", "NONE"),
        },
    )
    _require_schema_items(
        cursor,
        table_name="artifact_relations",
        columns={
            "id": ("TEXT", False, None, 1),
            "source_artifact_id": ("TEXT", True, None, 0),
            "target_artifact_id": ("TEXT", True, None, 0),
            "relation_type": ("TEXT", True, None, 0),
            "created_at": ("TEXT", False, "CURRENT_TIMESTAMP", 0),
        },
        indexes={
            "idx_artifact_relations_link": (("source_artifact_id", "target_artifact_id", "relation_type"), True, False),
        },
        foreign_keys={
            ("source_artifact_id", "chapter_artifacts", "id", "NO ACTION", "CASCADE", "NONE"),
            ("target_artifact_id", "chapter_artifacts", "id", "NO ACTION", "CASCADE", "NONE"),
        },
    )
    _require_no_foreign_key_violations(cursor, "chapter_artifacts")
    _require_no_foreign_key_violations(cursor, "artifact_relations")


def _validate_v30_migration(cursor) -> None:
    _require_schema_items(
        cursor,
        table_name="chapter_revision_snapshots",
        columns={
            "batch_id": ("TEXT", False, "''", 0),
            "undo_group_id": ("TEXT", False, "''", 0),
            "expected_content_version": ("TEXT", False, "''", 0),
            "applied_content_version": ("TEXT", False, "''", 0),
        },
        indexes={
            "idx_chapter_revision_snapshots_batch_undo": (
                ("batch_id", "undo_group_id"),
                False,
                False,
            ),
        },
    )
    _require_schema_items(
        cursor,
        table_name="chapter_revision_batches",
        columns={
            "preview_only": ("INTEGER", False, "0", 0),
            "apply_policy": ("TEXT", False, "'manual'", 0),
            "start_chapter": ("INTEGER", False, None, 0),
            "end_chapter": ("INTEGER", False, None, 0),
            "chapter_numbers_json": ("TEXT", False, "'[]'", 0),
        },
    )
    _require_schema_items(
        cursor,
        table_name="chapter_revision_batch_items",
        columns={
            "before_content": ("TEXT", False, "''", 0),
            "after_content": ("TEXT", False, "''", 0),
            "diff_summary": ("TEXT", False, "'{}'", 0),
            "expected_content_version": ("TEXT", False, "''", 0),
            "undo_group_id": ("TEXT", False, "''", 0),
            "apply_error": ("TEXT", False, "''", 0),
        },
    )
    _require_no_foreign_key_violations(cursor, "chapter_revision_snapshots")
    _require_no_foreign_key_violations(cursor, "chapter_revision_batch_items")


def _validate_v31_migration(cursor) -> None:
    _require_schema_items(
        cursor,
        table_name="chapter_quality_reports",
        columns={
            "id": ("TEXT", False, None, 1),
            "novel_id": ("TEXT", True, None, 0),
            "chapter_id": ("TEXT", False, None, 0),
            "chapter_number": ("INTEGER", True, None, 0),
            "artifact_id": ("TEXT", False, None, 0),
            "overall_score": ("REAL", False, None, 0),
            "status": ("TEXT", False, "'unknown'", 0),
            "source": ("TEXT", False, "'chapter_quality'", 0),
            "issue_count": ("INTEGER", False, "0", 0),
            "report_json": ("TEXT", False, "'{}'", 0),
            "created_at": ("TEXT", False, "CURRENT_TIMESTAMP", 0),
            "updated_at": ("TEXT", False, "CURRENT_TIMESTAMP", 0),
        },
        indexes={
            "idx_chapter_quality_reports_novel_chapter": (("novel_id", "chapter_number", "created_at"), False, False),
            "idx_chapter_quality_reports_artifact": (("artifact_id", "created_at"), False, False),
        },
        foreign_keys={
            ("novel_id", "novels", "id", "NO ACTION", "CASCADE", "NONE"),
            ("chapter_id", "chapters", "id", "NO ACTION", "SET NULL", "NONE"),
            ("artifact_id", "chapter_artifacts", "id", "NO ACTION", "SET NULL", "NONE"),
        },
    )
    _require_schema_items(
        cursor,
        table_name="chapter_quality_dimensions",
        columns={
            "id": ("TEXT", False, None, 1),
            "report_id": ("TEXT", True, None, 0),
            "dimension_key": ("TEXT", True, None, 0),
            "score": ("REAL", False, None, 0),
            "status": ("TEXT", True, "'unknown'", 0),
            "issue_count": ("INTEGER", False, "0", 0),
            "summary": ("TEXT", False, "''", 0),
            "evidence_json": ("TEXT", False, "'{}'", 0),
            "suggestion": ("TEXT", False, "''", 0),
            "created_at": ("TEXT", False, "CURRENT_TIMESTAMP", 0),
        },
        indexes={
            "idx_chapter_quality_dimensions_report": (("report_id", "dimension_key"), False, False),
        },
        foreign_keys={
            ("report_id", "chapter_quality_reports", "id", "NO ACTION", "CASCADE", "NONE"),
        },
    )
    _require_no_foreign_key_violations(cursor, "chapter_quality_reports")
    _require_no_foreign_key_violations(cursor, "chapter_quality_dimensions")


_STRICT_MIGRATION_VALIDATORS = {
    26: _validate_v26_migration,
    27: _validate_v27_migration,
    28: _validate_v28_migration,
    29: _validate_v29_migration,
    30: _validate_v30_migration,
    31: _validate_v31_migration,
}



def _validate_strict_migration(cursor, version: int) -> None:
    validator = _STRICT_MIGRATION_VALIDATORS.get(version)
    if validator is None:
        raise DatabaseMigrationError(f"严格迁移 v{version} 缺少结构验证器")
    validator(cursor)


def _apply_strict_migration(cursor, version: int, name: str, sqls: list[str]) -> None:
    savepoint = f"migration_v{version}"
    cursor.execute(f"SAVEPOINT {savepoint}")
    try:
        for sql in sqls:
            try:
                cursor.execute(sql)
            except sqlite3.OperationalError as exc:
                # 恢复预演可能在迁移版本记录被截断后重放已存在字段；
                # 只容许这种已知重复列，随后仍由结构验证器确认完整定义。
                if not str(exc).startswith("duplicate column name:"):
                    raise
        _validate_strict_migration(cursor, version)
        cursor.execute(
            "INSERT INTO _migrations (version, name) VALUES (?, ?)",
            (version, name),
        )
        cursor.execute(f"RELEASE SAVEPOINT {savepoint}")
    except Exception as exc:
        cursor.execute(f"ROLLBACK TO SAVEPOINT {savepoint}")
        cursor.execute(f"RELEASE SAVEPOINT {savepoint}")
        raise DatabaseMigrationError(
            f"数据库迁移 v{version} ({name}) 失败"
        ) from exc


def _migrate_db(conn: sqlite3.Connection | None = None, *, strict: bool = False):
    """数据库迁移：为已有表添加新字段（带版本号管理）"""
    if conn is None:
        conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS _migrations (
                version INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        # 串行化启动迁移，避免多个进程基于同一份过期版本快照重复登记。
        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute("SELECT version FROM _migrations")
        applied = {row[0] for row in cursor.fetchall()}

        migrations = [
            (1, "references_full_text", [
                "ALTER TABLE 'references' ADD COLUMN full_text TEXT",
                "ALTER TABLE 'references' ADD COLUMN chapter_count INTEGER DEFAULT 0",
                "ALTER TABLE 'references' ADD COLUMN word_count INTEGER DEFAULT 0",
                "ALTER TABLE 'references' ADD COLUMN style_notes TEXT",
                "ALTER TABLE 'references' ADD COLUMN analysis_status TEXT DEFAULT 'pending'",
            ]),
            (2, "references_storage", [
                "ALTER TABLE 'references' ADD COLUMN storage_path TEXT",
                "ALTER TABLE 'references' ADD COLUMN storage_type TEXT DEFAULT 'db'",
                "ALTER TABLE 'references' ADD COLUMN content_hash TEXT DEFAULT ''",
                "ALTER TABLE 'references' ADD COLUMN original_file_path TEXT",
                "ALTER TABLE 'references' ADD COLUMN preview TEXT",
            ]),
            (3, "chapters_updated_at", [
                "ALTER TABLE chapters ADD COLUMN updated_at TIMESTAMP",
            ]),
            (4, "novels_extended", [
                "ALTER TABLE novels ADD COLUMN target_chapters INTEGER DEFAULT 50",
                "ALTER TABLE novels ADD COLUMN chapter_length INTEGER DEFAULT 3000",
                "ALTER TABLE novels ADD COLUMN writing_style TEXT DEFAULT ''",
                "ALTER TABLE novels ADD COLUMN world_setting TEXT DEFAULT ''",
                "ALTER TABLE novels ADD COLUMN plot_structure TEXT DEFAULT ''",
                "ALTER TABLE novels ADD COLUMN thrill_density TEXT DEFAULT ''",
                "ALTER TABLE novels ADD COLUMN quality_threshold TEXT DEFAULT ''",
                "ALTER TABLE novels ADD COLUMN custom_rules TEXT DEFAULT ''",
                "ALTER TABLE novels ADD COLUMN reference_ids TEXT DEFAULT ''",
            ]),
            (5, "characters_extended", [
                "ALTER TABLE characters ADD COLUMN surface_goal TEXT DEFAULT ''",
                "ALTER TABLE characters ADD COLUMN stage_goal TEXT DEFAULT ''",
                "ALTER TABLE characters ADD COLUMN deep_obsession TEXT DEFAULT ''",
                "ALTER TABLE characters ADD COLUMN arc_type TEXT DEFAULT ''",
                "ALTER TABLE characters ADD COLUMN speech_habits TEXT DEFAULT ''",
                "ALTER TABLE characters ADD COLUMN speech_examples TEXT DEFAULT ''",
                "ALTER TABLE characters ADD COLUMN power_level TEXT DEFAULT ''",
                "ALTER TABLE characters ADD COLUMN power_ceiling TEXT DEFAULT ''",
                "ALTER TABLE characters ADD COLUMN power_cost TEXT DEFAULT ''",
            ]),
            (6, "novel_memory_extended", [
                "ALTER TABLE novel_memory ADD COLUMN chapter_start INTEGER DEFAULT 0",
                "ALTER TABLE novel_memory ADD COLUMN chapter_end INTEGER DEFAULT 0",
                "ALTER TABLE novel_memory ADD COLUMN priority INTEGER DEFAULT 0",
                "ALTER TABLE novel_memory ADD COLUMN heat INTEGER DEFAULT 0",
            ]),
            (7, "publish_calibrations", [
                """CREATE TABLE IF NOT EXISTS publish_calibrations (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    readiness_score REAL DEFAULT 0,
                    readiness_passed INTEGER DEFAULT 0,
                    manual_verdict TEXT NOT NULL,
                    issue_tags TEXT DEFAULT '[]',
                    notes TEXT DEFAULT '',
                    reviewer TEXT DEFAULT '',
                    readiness_snapshot TEXT DEFAULT '{}',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
                )""",
            ]),
            (8, "generation_tasks", [
                """CREATE TABLE IF NOT EXISTS generation_tasks (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT,
                    status TEXT NOT NULL DEFAULT 'pending',
                    config_json TEXT DEFAULT '{}',
                    progress_json TEXT DEFAULT '{}',
                    current_chapter INTEGER DEFAULT 0,
                    total_chapters INTEGER DEFAULT 0,
                    completed_chapters TEXT DEFAULT '[]',
                    failed_chapters TEXT DEFAULT '[]',
                    progress_percent REAL DEFAULT 0,
                    error_message TEXT DEFAULT '',
                    started_at TEXT,
                    last_update_at TEXT,
                    completed_at TEXT,
                    lease_owner TEXT DEFAULT '',
                    lease_expires_at TEXT DEFAULT '',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE SET NULL
                )""",
            ]),
            (9, "generation_task_events", [
                """CREATE TABLE IF NOT EXISTS generation_task_events (
                    id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    novel_id TEXT,
                    event_type TEXT NOT NULL,
                    severity TEXT DEFAULT 'info',
                    chapter_number INTEGER,
                    message TEXT DEFAULT '',
                    payload_json TEXT DEFAULT '{}',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (task_id) REFERENCES generation_tasks(id) ON DELETE CASCADE,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE SET NULL
                )""",
            ]),
            (10, "chapter_revision_snapshots", [
                """CREATE TABLE IF NOT EXISTS chapter_revision_snapshots (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    chapter_id TEXT NOT NULL,
                    chapter_number INTEGER NOT NULL,
                    title TEXT DEFAULT '',
                    source TEXT DEFAULT 'low_score_revision_draft',
                    before_content TEXT NOT NULL,
                    after_content TEXT NOT NULL,
                    before_word_count INTEGER DEFAULT 0,
                    after_word_count INTEGER DEFAULT 0,
                    before_self_check TEXT DEFAULT '{}',
                    after_self_check TEXT DEFAULT '{}',
                    status TEXT DEFAULT 'applied',
                    applied_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    rolled_back_at TEXT,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
                    FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE CASCADE
                )""",
            ]),
            (11, "chapter_revision_batches", [
                """CREATE TABLE IF NOT EXISTS chapter_revision_batches (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    total_items INTEGER DEFAULT 0,
                    completed_count INTEGER DEFAULT 0,
                    failed_count INTEGER DEFAULT 0,
                    skipped_count INTEGER DEFAULT 0,
                    llm_calls_performed INTEGER DEFAULT 0,
                    max_llm_calls INTEGER DEFAULT 0,
                    auto_apply INTEGER DEFAULT 1,
                    rerun_self_check INTEGER DEFAULT 1,
                    content_included INTEGER DEFAULT 0,
                    lease_owner TEXT DEFAULT '',
                    lease_expires_at TEXT DEFAULT '',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
                )""",
                """CREATE TABLE IF NOT EXISTS chapter_revision_batch_items (
                    id TEXT PRIMARY KEY,
                    batch_id TEXT NOT NULL,
                    novel_id TEXT NOT NULL,
                    chapter_id TEXT DEFAULT '',
                    chapter_number INTEGER NOT NULL,
                    title TEXT DEFAULT '',
                    status_before TEXT DEFAULT '',
                    execution_status TEXT DEFAULT 'pending',
                    revision_id TEXT DEFAULT '',
                    overall_score_before REAL,
                    overall_score_after REAL,
                    overall_rating_after TEXT DEFAULT '',
                    error TEXT DEFAULT '',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (batch_id) REFERENCES chapter_revision_batches(id) ON DELETE CASCADE,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
                )""",
            ]),
            (12, "chapter_revision_batch_leases", [
                "ALTER TABLE chapter_revision_batches ADD COLUMN lease_owner TEXT DEFAULT ''",
                "ALTER TABLE chapter_revision_batches ADD COLUMN lease_expires_at TEXT DEFAULT ''",
            ]),
            (13, "generation_task_leases", [
                "ALTER TABLE generation_tasks ADD COLUMN lease_owner TEXT DEFAULT ''",
                "ALTER TABLE generation_tasks ADD COLUMN lease_expires_at TEXT DEFAULT ''",
            ]),
            (14, "chapter_revision_batch_events", [
                """CREATE TABLE IF NOT EXISTS chapter_revision_batch_events (
                    id TEXT PRIMARY KEY,
                    batch_id TEXT NOT NULL,
                    novel_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    severity TEXT DEFAULT 'info',
                    chapter_number INTEGER,
                    message TEXT DEFAULT '',
                    payload_json TEXT DEFAULT '{}',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (batch_id) REFERENCES chapter_revision_batches(id) ON DELETE CASCADE,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
                )""",
            ]),
            (15, "characters_status", [
                "ALTER TABLE characters ADD COLUMN status TEXT DEFAULT '存活'",
            ]),
            (16, "generation_batches", [
                """CREATE TABLE IF NOT EXISTS generation_batches (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'pending',
                    total_items INTEGER DEFAULT 0,
                    completed_items INTEGER DEFAULT 0,
                    failed_items INTEGER DEFAULT 0,
                    running_items INTEGER DEFAULT 0,
                    concurrency INTEGER DEFAULT 1,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    started_at TEXT,
                    completed_at TEXT,
                    metadata_json TEXT DEFAULT '{}',
                    error_summary TEXT DEFAULT ''
                )""",
                """CREATE TABLE IF NOT EXISTS generation_batch_items (
                    id TEXT PRIMARY KEY,
                    batch_id TEXT NOT NULL,
                    novel_id TEXT NOT NULL,
                    task_id TEXT DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'pending',
                    order_index INTEGER DEFAULT 0,
                    config_json TEXT DEFAULT '{}',
                    completed_chapters TEXT DEFAULT '[]',
                    failed_chapters TEXT DEFAULT '[]',
                    publish_readiness_score REAL,
                    export_status TEXT DEFAULT '',
                    error_summary TEXT DEFAULT '',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (batch_id) REFERENCES generation_batches(id) ON DELETE CASCADE,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
                )""",
                """CREATE TABLE IF NOT EXISTS generation_batch_events (
                    id TEXT PRIMARY KEY,
                    batch_id TEXT NOT NULL,
                    novel_id TEXT,
                    task_id TEXT,
                    event_type TEXT NOT NULL,
                    severity TEXT DEFAULT 'info',
                    message TEXT DEFAULT '',
                    payload_json TEXT DEFAULT '{}',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (batch_id) REFERENCES generation_batches(id) ON DELETE CASCADE
                )""",
            ]),
            (17, "narrative_phase_a", [
                """CREATE TABLE IF NOT EXISTS narrative_entities (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    entity_type TEXT NOT NULL,
                    canonical_name TEXT NOT NULL,
                    aliases TEXT DEFAULT '[]',
                    first_seen_chapter INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'active',
                    metadata TEXT DEFAULT '{}',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
                    UNIQUE(novel_id, entity_type, canonical_name)
                )""",
                """CREATE TABLE IF NOT EXISTS narrative_scenes (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    chapter_number INTEGER NOT NULL,
                    scene_index INTEGER NOT NULL,
                    title TEXT DEFAULT '',
                    location_entity_id TEXT DEFAULT '',
                    time_label TEXT DEFAULT '',
                    participant_entity_ids TEXT DEFAULT '[]',
                    summary TEXT DEFAULT '',
                    start_offset INTEGER DEFAULT 0,
                    end_offset INTEGER DEFAULT 0,
                    content_hash TEXT DEFAULT '',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
                    UNIQUE(novel_id, chapter_number, scene_index)
                )""",
                """CREATE TABLE IF NOT EXISTS narrative_evidence (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    chapter_number INTEGER NOT NULL,
                    scene_id TEXT NOT NULL,
                    start_offset INTEGER DEFAULT 0,
                    end_offset INTEGER DEFAULT 0,
                    evidence_text TEXT NOT NULL,
                    evidence_hash TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
                    FOREIGN KEY (scene_id) REFERENCES narrative_scenes(id) ON DELETE CASCADE,
                    UNIQUE(novel_id, chapter_number, scene_id, evidence_hash)
                )""",
            ]),
            (18, "narrative_phase_b_events", [
                """CREATE TABLE IF NOT EXISTS narrative_events (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    chapter_number INTEGER NOT NULL,
                    scene_id TEXT DEFAULT '',
                    event_type TEXT NOT NULL,
                    subject_entity_id TEXT DEFAULT '',
                    object_entity_id TEXT DEFAULT '',
                    target_entity_id TEXT DEFAULT '',
                    event_time_label TEXT DEFAULT '',
                    payload TEXT DEFAULT '{}',
                    evidence_id TEXT DEFAULT '',
                    confidence REAL DEFAULT 1.0,
                    source TEXT DEFAULT 'phase_b_heuristic',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
                    FOREIGN KEY (scene_id) REFERENCES narrative_scenes(id) ON DELETE SET NULL,
                    FOREIGN KEY (evidence_id) REFERENCES narrative_evidence(id) ON DELETE SET NULL,
                    UNIQUE(novel_id, chapter_number, scene_id, event_type, subject_entity_id, object_entity_id, target_entity_id, evidence_id)
                )""",
                """CREATE TABLE IF NOT EXISTS narrative_projections (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    projection_type TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    chapter_number INTEGER NOT NULL,
                    state_json TEXT NOT NULL DEFAULT '{}',
                    source_event_ids TEXT DEFAULT '[]',
                    built_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
                    UNIQUE(novel_id, projection_type, entity_id)
                )""",
            ]),
            (19, "narrative_context_shadow_audits", [
                """CREATE TABLE IF NOT EXISTS narrative_context_shadow_audits (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    target_chapter INTEGER NOT NULL,
                    legacy_estimated_tokens INTEGER DEFAULT 0,
                    legacy_section_count INTEGER DEFAULT 0,
                    narrative_estimated_preview_tokens INTEGER DEFAULT 0,
                    narrative_projection_count INTEGER DEFAULT 0,
                    narrative_retrieval_need_count INTEGER DEFAULT 0,
                    narrative_evidence_ref_count INTEGER DEFAULT 0,
                    narrative_evidence_coverage REAL DEFAULT 0,
                    warning_count INTEGER DEFAULT 0,
                    report_json TEXT DEFAULT '{}',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
                )""",
            ]),
            (20, "narrative_go_no_go_snapshots", [
                """CREATE TABLE IF NOT EXISTS narrative_go_no_go_snapshots (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    ready INTEGER DEFAULT 0,
                    checklist_json TEXT DEFAULT '[]',
                    summary_json TEXT DEFAULT '{}',
                    thresholds_json TEXT DEFAULT '{}',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
                )""",
                "CREATE INDEX IF NOT EXISTS idx_narrative_go_no_go_novel ON narrative_go_no_go_snapshots(novel_id, created_at)",
            ]),
            (21, "narrative_shadow_prompt_audits", [
                """CREATE TABLE IF NOT EXISTS narrative_shadow_prompt_audits (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    target_chapter INTEGER NOT NULL,
                    decision TEXT NOT NULL,
                    ready INTEGER DEFAULT 0,
                    legacy_estimated_tokens INTEGER DEFAULT 0,
                    prompt_estimated_total_tokens INTEGER DEFAULT 0,
                    token_ratio REAL DEFAULT 0,
                    section_count INTEGER DEFAULT 0,
                    evidence_ref_count INTEGER DEFAULT 0,
                    warning_count INTEGER DEFAULT 0,
                    blocker_count INTEGER DEFAULT 0,
                    checklist_json TEXT DEFAULT '[]',
                    summary_json TEXT DEFAULT '{}',
                    thresholds_json TEXT DEFAULT '{}',
                    report_json TEXT DEFAULT '{}',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
                )""",
                "CREATE INDEX IF NOT EXISTS idx_narrative_shadow_prompt_audits_novel ON narrative_shadow_prompt_audits(novel_id, created_at)",
            ]),
            # 迁移 22：volumes 表加卷级结构化设定字段（纪实七卷本支撑，网文卷字段为空不影响）
            (22, "volumes_structured", [
                "ALTER TABLE volumes ADD COLUMN core_positioning TEXT DEFAULT ''",
                "ALTER TABLE volumes ADD COLUMN story_types TEXT DEFAULT ''",
                "ALTER TABLE volumes ADD COLUMN volume_theme TEXT DEFAULT ''",
            ]),
            # 迁移 23：novels 表加 ending_style 字段（结尾文体，与 writing_style 对称；非空时作为纪实模式隐式开关）
            (23, "novels_ending_style", [
                "ALTER TABLE novels ADD COLUMN ending_style TEXT DEFAULT ''",
            ]),
            # 迁移 24：章节结果契约表。每章保存目标、冲突、信息增量、状态变化、代价和钩子。
            (24, "chapter_result_contracts", [
                """CREATE TABLE IF NOT EXISTS chapter_result_contracts (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    chapter_id TEXT,
                    chapter_number INTEGER NOT NULL,
                    goal TEXT DEFAULT '',
                    obstacle TEXT DEFAULT '',
                    new_information TEXT DEFAULT '',
                    state_change TEXT DEFAULT '',
                    cost TEXT DEFAULT '',
                    hook TEXT DEFAULT '',
                    source TEXT DEFAULT 'heuristic',
                    confidence REAL DEFAULT 0,
                    missing_fields TEXT DEFAULT '[]',
                    audit_json TEXT DEFAULT '{}',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
                    FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE SET NULL,
                    UNIQUE(novel_id, chapter_number)
                )""",
                "CREATE INDEX IF NOT EXISTS idx_chapter_result_contracts_novel ON chapter_result_contracts(novel_id, chapter_number)",
                "CREATE INDEX IF NOT EXISTS idx_chapter_result_contracts_chapter ON chapter_result_contracts(chapter_id)",
            ]),
            # 迁移 25：章节写前契约字段。生成前先锁定计划，生成后再写入结果契约。
            (25, "chapter_plan_contract_fields", [
                "ALTER TABLE chapter_result_contracts ADD COLUMN planned_goal TEXT DEFAULT ''",
                "ALTER TABLE chapter_result_contracts ADD COLUMN planned_obstacle TEXT DEFAULT ''",
                "ALTER TABLE chapter_result_contracts ADD COLUMN planned_new_information TEXT DEFAULT ''",
                "ALTER TABLE chapter_result_contracts ADD COLUMN planned_state_change TEXT DEFAULT ''",
                "ALTER TABLE chapter_result_contracts ADD COLUMN planned_cost TEXT DEFAULT ''",
                "ALTER TABLE chapter_result_contracts ADD COLUMN planned_hook TEXT DEFAULT ''",
                "ALTER TABLE chapter_result_contracts ADD COLUMN plan_source TEXT DEFAULT 'outline_heuristic'",
                "ALTER TABLE chapter_result_contracts ADD COLUMN plan_confidence REAL DEFAULT 0",
                "ALTER TABLE chapter_result_contracts ADD COLUMN plan_missing_fields TEXT DEFAULT '[]'",
                "ALTER TABLE chapter_result_contracts ADD COLUMN plan_audit_json TEXT DEFAULT '{}'",
                "ALTER TABLE chapter_result_contracts ADD COLUMN plan_locked_at TEXT",
            ]),
            # 迁移 26：将长篇长跑总控表纳入中央迁移，并从此版本开始严格验证。
            (26, "longform_run_control", [
                """CREATE TABLE IF NOT EXISTS longform_runs (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    phase TEXT NOT NULL DEFAULT 'created',
                    target_chapters INTEGER,
                    chapter_length INTEGER,
                    long_serial_mode INTEGER DEFAULT 1,
                    policy_json TEXT DEFAULT '{}',
                    latest_batch_id TEXT DEFAULT '',
                    latest_repair_required INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    completed_at TEXT DEFAULT '',
                    error_summary TEXT DEFAULT '',
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
                )""",
                """CREATE TABLE IF NOT EXISTS longform_run_events (
                    id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    novel_id TEXT NOT NULL,
                    phase TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    severity TEXT DEFAULT 'info',
                    message TEXT DEFAULT '',
                    payload_json TEXT DEFAULT '{}',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (run_id) REFERENCES longform_runs(id) ON DELETE CASCADE
                )""",
                "CREATE INDEX IF NOT EXISTS idx_longform_runs_novel ON longform_runs(novel_id)",
                "CREATE INDEX IF NOT EXISTS idx_longform_runs_status ON longform_runs(status)",
                "CREATE INDEX IF NOT EXISTS idx_longform_run_events_run ON longform_run_events(run_id, created_at)",
            ]),
            # 迁移 27：只扩展结构；旧值保持 NULL，由读取逻辑兼容推导参考模式。
            (27, "novel_reference_mode", [
                "ALTER TABLE novels ADD COLUMN reference_mode TEXT",
            ]),
            # 迁移 28：保存创作向导的人工状态覆盖，推导状态仍以现有业务数据为准。
            (28, "novel_workflow_state", [
                """CREATE TABLE IF NOT EXISTS novel_workflow_state (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    step_key TEXT NOT NULL,
                    status TEXT NOT NULL,
                    completed_at TEXT,
                    skipped_at TEXT,
                    metadata_json TEXT DEFAULT '{}',
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
                    UNIQUE(novel_id, step_key)
                )""",
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_novel_workflow_state_novel_step ON novel_workflow_state(novel_id, step_key)",
            ]),
            # 迁移 29：章节计划、候选稿、审核稿与正式正文的证据链。
            (29, "chapter_artifacts", [
                """CREATE TABLE IF NOT EXISTS chapter_artifacts (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    chapter_id TEXT,
                    chapter_number INTEGER NOT NULL,
                    artifact_type TEXT NOT NULL,
                    content TEXT NOT NULL,
                    content_sha256 TEXT NOT NULL,
                    parent_artifact_id TEXT,
                    source_refs_json TEXT DEFAULT '{}',
                    prompt_version TEXT DEFAULT '',
                    provider TEXT DEFAULT '',
                    model TEXT DEFAULT '',
                    created_by TEXT DEFAULT 'system',
                    status TEXT DEFAULT 'draft',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
                    FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE SET NULL,
                    FOREIGN KEY (parent_artifact_id) REFERENCES chapter_artifacts(id) ON DELETE SET NULL
                )""",
                """CREATE TABLE IF NOT EXISTS artifact_relations (
                    id TEXT PRIMARY KEY,
                    source_artifact_id TEXT NOT NULL,
                    target_artifact_id TEXT NOT NULL,
                    relation_type TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (source_artifact_id) REFERENCES chapter_artifacts(id) ON DELETE CASCADE,
                    FOREIGN KEY (target_artifact_id) REFERENCES chapter_artifacts(id) ON DELETE CASCADE
                )""",
                "CREATE INDEX IF NOT EXISTS idx_chapter_artifacts_novel_chapter ON chapter_artifacts(novel_id, chapter_number, created_at)",
                "CREATE INDEX IF NOT EXISTS idx_chapter_artifacts_sha ON chapter_artifacts(content_sha256)",
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_artifact_relations_link ON artifact_relations(source_artifact_id, target_artifact_id, relation_type)",
            ]),
            # 迁移 30：记录批量修订预览、应用策略、批次快照和撤销分组。
            (30, "revision_batch_apply_history", [
                """CREATE TABLE IF NOT EXISTS chapter_revision_snapshots (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    chapter_id TEXT NOT NULL,
                    chapter_number INTEGER NOT NULL,
                    title TEXT DEFAULT '',
                    source TEXT DEFAULT 'low_score_revision_draft',
                    before_content TEXT NOT NULL,
                    after_content TEXT NOT NULL,
                    before_word_count INTEGER DEFAULT 0,
                    after_word_count INTEGER DEFAULT 0,
                    before_self_check TEXT DEFAULT '{}',
                    after_self_check TEXT DEFAULT '{}',
                    status TEXT DEFAULT 'applied',
                    applied_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    rolled_back_at TEXT,
                    batch_id TEXT DEFAULT '',
                    undo_group_id TEXT DEFAULT '',
                    expected_content_version TEXT DEFAULT '',
                    applied_content_version TEXT DEFAULT '',
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
                    FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE CASCADE
                )""",
                """CREATE TABLE IF NOT EXISTS chapter_revision_batches (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    total_items INTEGER DEFAULT 0,
                    completed_count INTEGER DEFAULT 0,
                    failed_count INTEGER DEFAULT 0,
                    skipped_count INTEGER DEFAULT 0,
                    llm_calls_performed INTEGER DEFAULT 0,
                    max_llm_calls INTEGER DEFAULT 0,
                    auto_apply INTEGER DEFAULT 1,
                    rerun_self_check INTEGER DEFAULT 1,
                    content_included INTEGER DEFAULT 0,
                    lease_owner TEXT DEFAULT '',
                    lease_expires_at TEXT DEFAULT '',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    preview_only INTEGER DEFAULT 0,
                    apply_policy TEXT DEFAULT 'manual',
                    start_chapter INTEGER,
                    end_chapter INTEGER,
                    chapter_numbers_json TEXT DEFAULT '[]',
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
                )""",
                """CREATE TABLE IF NOT EXISTS chapter_revision_batch_items (
                    id TEXT PRIMARY KEY,
                    batch_id TEXT NOT NULL,
                    novel_id TEXT NOT NULL,
                    chapter_id TEXT DEFAULT '',
                    chapter_number INTEGER NOT NULL,
                    title TEXT DEFAULT '',
                    status_before TEXT DEFAULT '',
                    execution_status TEXT DEFAULT 'pending',
                    revision_id TEXT DEFAULT '',
                    overall_score_before REAL,
                    overall_score_after REAL,
                    overall_rating_after TEXT DEFAULT '',
                    error TEXT DEFAULT '',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    before_content TEXT DEFAULT '',
                    after_content TEXT DEFAULT '',
                    diff_summary TEXT DEFAULT '{}',
                    expected_content_version TEXT DEFAULT '',
                    undo_group_id TEXT DEFAULT '',
                    apply_error TEXT DEFAULT '',
                    FOREIGN KEY (batch_id) REFERENCES chapter_revision_batches(id) ON DELETE CASCADE,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
                )""",
                "ALTER TABLE chapter_revision_snapshots ADD COLUMN batch_id TEXT DEFAULT ''",
                "ALTER TABLE chapter_revision_snapshots ADD COLUMN undo_group_id TEXT DEFAULT ''",
                "ALTER TABLE chapter_revision_snapshots ADD COLUMN expected_content_version TEXT DEFAULT ''",
                "ALTER TABLE chapter_revision_snapshots ADD COLUMN applied_content_version TEXT DEFAULT ''",
                "CREATE INDEX IF NOT EXISTS idx_chapter_revision_snapshots_batch_undo ON chapter_revision_snapshots(batch_id, undo_group_id)",
                "ALTER TABLE chapter_revision_batches ADD COLUMN preview_only INTEGER DEFAULT 0",
                "ALTER TABLE chapter_revision_batches ADD COLUMN apply_policy TEXT DEFAULT 'manual'",
                "ALTER TABLE chapter_revision_batches ADD COLUMN start_chapter INTEGER",
                "ALTER TABLE chapter_revision_batches ADD COLUMN end_chapter INTEGER",
                "ALTER TABLE chapter_revision_batches ADD COLUMN chapter_numbers_json TEXT DEFAULT '[]'",
                "ALTER TABLE chapter_revision_batch_items ADD COLUMN before_content TEXT DEFAULT ''",
                "ALTER TABLE chapter_revision_batch_items ADD COLUMN after_content TEXT DEFAULT ''",
                "ALTER TABLE chapter_revision_batch_items ADD COLUMN diff_summary TEXT DEFAULT '{}'",
                "ALTER TABLE chapter_revision_batch_items ADD COLUMN expected_content_version TEXT DEFAULT ''",
                "ALTER TABLE chapter_revision_batch_items ADD COLUMN undo_group_id TEXT DEFAULT ''",
                "ALTER TABLE chapter_revision_batch_items ADD COLUMN apply_error TEXT DEFAULT ''",
            ]),
            # 迁移 31：将质量维度和问题绑定到具体 Artifact。
            (31, "chapter_quality_reports", [
                """CREATE TABLE IF NOT EXISTS chapter_quality_reports (
                    id TEXT PRIMARY KEY,
                    novel_id TEXT NOT NULL,
                    chapter_id TEXT,
                    chapter_number INTEGER NOT NULL,
                    artifact_id TEXT,
                    overall_score REAL,
                    status TEXT DEFAULT 'unknown',
                    source TEXT DEFAULT 'chapter_quality',
                    issue_count INTEGER DEFAULT 0,
                    report_json TEXT DEFAULT '{}',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
                    FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE SET NULL,
                    FOREIGN KEY (artifact_id) REFERENCES chapter_artifacts(id) ON DELETE SET NULL
                )""",
                """CREATE TABLE IF NOT EXISTS chapter_quality_dimensions (
                    id TEXT PRIMARY KEY,
                    report_id TEXT NOT NULL,
                    dimension_key TEXT NOT NULL,
                    score REAL,
                    status TEXT NOT NULL DEFAULT 'unknown',
                    issue_count INTEGER DEFAULT 0,
                    summary TEXT DEFAULT '',
                    evidence_json TEXT DEFAULT '{}',
                    suggestion TEXT DEFAULT '',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (report_id) REFERENCES chapter_quality_reports(id) ON DELETE CASCADE,
                    UNIQUE(report_id, dimension_key)
                )""",
                "CREATE INDEX IF NOT EXISTS idx_chapter_quality_reports_novel_chapter ON chapter_quality_reports(novel_id, chapter_number, created_at)",
                "CREATE INDEX IF NOT EXISTS idx_chapter_quality_reports_artifact ON chapter_quality_reports(artifact_id, created_at)",
                "CREATE INDEX IF NOT EXISTS idx_chapter_quality_dimensions_report ON chapter_quality_dimensions(report_id, dimension_key)",
            ]),
        ]
        for version, name, sqls in migrations:
            if version in applied:
                if version >= 26:
                    _validate_strict_migration(cursor, version)
                continue
            if version >= 26:
                _apply_strict_migration(cursor, version, name, sqls)
                logger.info(f"数据库迁移 v{version} ({name}) 已严格应用")
                continue
            for sql in sqls:
                try:
                    cursor.execute(sql)
                except Exception as e:
                    # 历史建表已包含部分增量字段；恢复预演只容许明确的重复字段，
                    # 其定义还会与当前空库逐项比对，其他 SQL 失败不能继续登记成功。
                    if strict and not (
                        isinstance(e, sqlite3.OperationalError)
                        and str(e).startswith("duplicate column name:")
                        and sql.lstrip().upper().startswith("ALTER TABLE ")
                    ):
                        raise
                    logger.warning(f"迁移SQL跳过 (可能已存在): {str(e)[:80]}")
            cursor.execute(
                "INSERT INTO _migrations (version, name) VALUES (?, ?)",
                (version, name)
            )
            logger.info(f"数据库迁移 v{version} ({name}) 已应用")

        conn.commit()
    except Exception:
        conn.rollback()
        logger.exception("数据库迁移失败")
        raise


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


class DatabaseTransaction:
    """数据库事务上下文管理器，确保多操作原子性"""

    def __init__(self):
        self.conn = None

    def __enter__(self):
        self.conn = get_connection()
        return self.conn

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.conn.rollback()
            logger.error(f"事务回滚: {exc_val}")
        else:
            self.conn.commit()
        return False


def transaction():
    """创建数据库事务上下文"""
    return DatabaseTransaction()


# ========== 数据库备份和恢复功能 ==========

_REQUIRED_DATABASE_TABLES = frozenset({"novels"})
_database_recovery_lock = threading.Lock()


def inspect_database_file(database_path: str | Path) -> dict:
    """
    只读检查待恢复或导入的数据库。

    外键违规作为历史数据风险上报，但不直接判定文件无效；这样旧备份仍可恢复，
    同时损坏文件或非本项目数据库会在覆盖当前数据前被拒绝。
    """
    path = Path(database_path)
    result = {
        "valid": False,
        "quick_check": "failed",
        "foreign_key_clean": False,
        "foreign_key_violation_count": 0,
        "foreign_key_violation_tables": [],
        "missing_required_tables": sorted(_REQUIRED_DATABASE_TABLES),
        "error": None,
    }

    if not path.is_file():
        result["error"] = "数据库文件不存在或不是普通文件"
        return result

    conn = None
    try:
        readonly_uri = f"{path.resolve().as_uri()}?mode=ro"
        conn = sqlite3.connect(readonly_uri, uri=True)
        conn.execute("PRAGMA query_only=ON")

        quick_check_rows = [str(row[0]) for row in conn.execute("PRAGMA quick_check")]
        quick_check_ok = quick_check_rows == ["ok"]
        result["quick_check"] = "ok" if quick_check_ok else "; ".join(quick_check_rows[:3])

        table_names = {
            str(row[0])
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
        missing_tables = sorted(_REQUIRED_DATABASE_TABLES - table_names)
        result["missing_required_tables"] = missing_tables

        violation_count = 0
        violation_tables = set()
        for row in conn.execute("PRAGMA foreign_key_check"):
            violation_count += 1
            violation_tables.add(str(row[0]))
        result["foreign_key_violation_count"] = violation_count
        result["foreign_key_violation_tables"] = sorted(violation_tables)
        result["foreign_key_clean"] = violation_count == 0
        result["valid"] = quick_check_ok and not missing_tables
    except (OSError, sqlite3.DatabaseError, ValueError) as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
        logger.warning("数据库文件预检失败 %s: %s", path, exc)
    finally:
        if conn is not None:
            conn.close()

    return result


def _close_thread_connection() -> None:
    connection = getattr(_local, "db_connection", None)
    if connection is None:
        return
    try:
        connection.close()
    except sqlite3.Error as exc:
        logger.warning("关闭数据库连接失败: %s", exc)
    finally:
        _local.db_connection = None


def _same_database_file(first: Path, second: Path) -> bool:
    """同时识别相对路径、符号链接和硬链接别名。"""
    return first.resolve() == second.resolve() or (
        first.exists() and second.exists() and first.samefile(second)
    )


def _unique_backup_name(prefix: str) -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    return f"{prefix}{timestamp}_{uuid4().hex}.db"


def _copy_database(source: sqlite3.Connection, destination: sqlite3.Connection) -> None:
    def check_progress(status: int, remaining: int, total: int) -> None:
        if status in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            raise sqlite3.OperationalError("数据库正在使用中，请暂停写入后重试备份或恢复")

    # 未完成时抛错会使 SQLite backup 事务回滚，不把半份数据作为恢复结果。
    source.backup(destination, pages=256, progress=check_progress)


def backup_database(backup_name: str | None = None) -> Path | None:
    if backup_name is None:
        backup_name = _unique_backup_name("novel_writer_backup_")
    if not backup_name or Path(backup_name).name != backup_name or any(
        separator in backup_name for separator in ("/", "\\")
    ):
        raise ValueError("备份名必须是备份目录内的文件名")

    backup_path = BACKUP_DIR / backup_name
    if _same_database_file(backup_path, DB_PATH):
        raise ValueError("备份目标不能是当前数据库或其别名")
    if not DB_PATH.exists():
        logger.warning("数据库文件不存在，无法备份")
        return None

    created = False
    try:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        # 独占创建；时间碰撞或指定了已有文件时拒绝，不覆盖历史恢复点。
        with backup_path.open("xb"):
            created = True
        with closing(sqlite3.connect(str(backup_path))) as destination:
            _copy_database(get_connection(), destination)
        logger.info("数据库备份成功: %s", backup_path)
        return backup_path
    except (OSError, sqlite3.Error, ValueError):
        if created:
            backup_path.unlink(missing_ok=True)
        logger.exception("数据库备份失败: %s", backup_path)
        raise


def _prepare_database_recovery(candidate: sqlite3.Connection) -> dict:
    """只迁移临时副本，再与同一套建表代码生成的当前结构逐项核对。"""
    with closing(sqlite3.connect(":memory:")) as expected:
        expected.execute("PRAGMA foreign_keys=ON")
        _initialize_database(expected, strict_migrations=True)
        expected_versions = {
            int(row[0]) for row in expected.execute("SELECT version FROM _migrations")
        }
        has_history = candidate.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            ("_migrations",),
        ).fetchone()
        applied_versions = {
            int(row[0]) for row in candidate.execute("SELECT version FROM _migrations")
        } if has_history else set()
        unknown_versions = applied_versions - expected_versions
        if unknown_versions:
            raise DatabaseMigrationError(
                f"备份包含当前程序不认识的迁移版本: {sorted(unknown_versions)}"
            )

        candidate.execute("PRAGMA foreign_keys=ON")
        _initialize_database(candidate, strict_migrations=True)
        expected_cursor, actual_cursor = expected.cursor(), candidate.cursor()
        table_names = [
            str(row[0])
            for row in expected.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
            if not str(row[0]).startswith("sqlite_")
        ]
        for table_name in table_names:
            expected_indexes = _table_indexes(expected_cursor, table_name)
            _require_schema_items(
                actual_cursor,
                table_name=table_name,
                columns=_table_columns(expected_cursor, table_name),
                indexes={
                    name: signature
                    for name, signature in expected_indexes.items()
                    if not name.startswith("sqlite_")
                },
            )
            required_unique_indexes = {
                signature for signature in expected_indexes.values() if signature[1]
            }
            actual_indexes = set(_table_indexes(actual_cursor, table_name).values())
            if not required_unique_indexes.issubset(actual_indexes):
                raise DatabaseMigrationError(f"{table_name} 缺少当前程序依赖的唯一约束")

    return {
        "compatible": True,
        "source_version": max(applied_versions, default=0),
        "current_version": max(expected_versions, default=0),
        "applied_migrations": sorted(expected_versions - applied_versions),
    }


def _recover_database(source_path: Path, operation: str) -> dict:
    protection_key = f"pre_{operation}_backup"
    created_target_identity = None
    result = {
        "success": False,
        "backup_name": source_path.name,
        protection_key: None,
        "source_integrity": inspect_database_file(source_path),
        "compatibility": {"compatible": False},
    }
    try:
        if _same_database_file(source_path, DB_PATH):
            raise ValueError("恢复或导入来源不能是当前数据库或其别名")
        if not result["source_integrity"]["valid"]:
            raise ValueError("来源未通过数据库文件预检")

        with TemporaryDirectory(prefix="novel_database_recovery_") as temporary_dir:
            candidate_path = Path(temporary_dir) / "candidate.db"
            with closing(sqlite3.connect(
                f"{source_path.resolve().as_uri()}?mode=ro", uri=True
            )) as source, closing(sqlite3.connect(str(candidate_path))) as candidate:
                source.execute("PRAGMA query_only=ON")
                _copy_database(source, candidate)
                # 预检和迁移针对同一份快照，来源在外部变化也不会跳过实际恢复内容的检查。
                result["source_integrity"] = inspect_database_file(candidate_path)
                if not result["source_integrity"]["valid"]:
                    raise ValueError("来源快照未通过数据库文件预检")
                result["compatibility"] = _prepare_database_recovery(candidate)

            prepared_integrity = inspect_database_file(candidate_path)
            if not prepared_integrity["valid"]:
                raise DatabaseMigrationError("迁移后的临时副本未通过完整性检查")
            if not result["source_integrity"]["foreign_key_clean"]:
                logger.warning(
                    "恢复来源含 %s 条历史外键违规；保留原记录，不自动修复或删除",
                    result["source_integrity"]["foreign_key_violation_count"],
                )

            if DB_PATH.exists():
                backup_name = _unique_backup_name(f"auto_backup_before_{operation}_")
                protection_path = BACKUP_DIR / backup_name
                if _same_database_file(source_path, protection_path) or _same_database_file(
                    DB_PATH, protection_path
                ):
                    raise ValueError("保护备份目标与来源或当前数据库冲突")
                protection = backup_database(backup_name)
                if protection is None:
                    raise OSError("未能建立恢复前保护备份")
                result[protection_key] = protection.name

            DB_PATH.parent.mkdir(parents=True, exist_ok=True)
            _close_thread_connection()
            if not DB_PATH.exists():
                with DB_PATH.open("xb") as new_target:
                    target_stat = os.fstat(new_target.fileno())
                    created_target_identity = (target_stat.st_dev, target_stat.st_ino)
            with closing(sqlite3.connect(
                f"{candidate_path.resolve().as_uri()}?mode=ro", uri=True
            )) as source, closing(sqlite3.connect(str(DB_PATH))) as destination:
                _copy_database(source, destination)
                # SQLite 已提交即算切换成功；后续清理失败不得谎报“当前库未改动”。
                result["success"] = True

        logger.info("数据库%s成功: %s -> %s", operation, source_path, DB_PATH)
    except (OSError, sqlite3.Error, DatabaseMigrationError, ValueError) as exc:
        if result["success"]:
            result["cleanup_warning"] = str(exc)
            logger.warning("数据库%s已完成，但临时资源清理失败", operation, exc_info=True)
        else:
            if created_target_identity is not None and DB_PATH.is_file():
                target_stat = DB_PATH.stat()
                if (
                    (target_stat.st_dev, target_stat.st_ino) == created_target_identity
                    and target_stat.st_size == 0
                ):
                    # 只清理本次独占创建且仍为空的文件，不动原有库或并发写入的数据。
                    DB_PATH.unlink()
            result["error"] = str(exc)
            logger.exception("数据库%s失败，未完成切换: %s", operation, source_path)
    return result


def restore_database(backup_path: str | Path, *, return_details: bool = False) -> bool | dict:
    with _database_recovery_lock:
        result = _recover_database(Path(backup_path), "restore")
    return result if return_details else result["success"]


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
        
        if target_path.resolve() == DB_PATH.resolve():
            raise ValueError("不能将数据库导出到当前数据库文件")

        # 在线备份同时包含 WAL 中已提交的设置和正文，避免只复制主文件而遗漏新数据。
        destination = sqlite3.connect(str(target_path))
        try:
            get_connection().backup(destination)
        finally:
            destination.close()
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
    with _database_recovery_lock:
        return _recover_database(Path(import_path), "import")["success"]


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


def get_backup_strategy() -> dict:
    """Return safe backup strategy metadata for Web display."""
    backups = list_backups()
    latest = backups[0] if backups else None
    total_size = sum(int(item.get("size") or 0) for item in backups)
    return {
        "backup_dir": str(BACKUP_DIR),
        "database_path": str(DB_PATH),
        "backup_count": len(backups),
        "total_backup_size": total_size,
        "latest_backup": latest,
        "restore_protection": {
            "enabled": True,
            "pre_restore_backup_name": "auto_backup_before_restore_<timestamp>_<unique>.db",
            "unique_per_operation": True,
            "description": "恢复前先验证并迁移临时副本，再为当前数据库建立独立保护备份。",
        },
        "manual_backup_enabled": True,
    }


# ========== 异步包装函数（避免同步sqlite3阻塞async事件循环） ==========

import asyncio

async def async_execute_query(query: str, params: tuple = ()):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, execute_query, query, params)


async def async_fetch_one(query: str, params: tuple = ()):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, fetch_one, query, params)


async def async_fetch_all(query: str, params: tuple = ()):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, fetch_all, query, params)
