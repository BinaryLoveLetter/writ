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
        logger.warning(f"创建索引失败（可忽略）: {e}")


def _migrate_db():
    """数据库迁移：为已有表添加新字段（带版本号管理）"""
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
        ]

        for version, name, sqls in migrations:
            if version in applied:
                continue
            for sql in sqls:
                try:
                    cursor.execute(sql)
                except Exception as e:
                    logger.warning(f"迁移SQL跳过 (可能已存在): {str(e)[:80]}")
            cursor.execute(
                "INSERT INTO _migrations (version, name) VALUES (?, ?)",
                (version, name)
            )
            logger.info(f"数据库迁移 v{version} ({name}) 已应用")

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


def restore_database(backup_path: str | Path, *, return_details: bool = False) -> bool | dict:
    backup_path = Path(backup_path)
    
    if not backup_path.exists():
        logger.error(f"备份文件不存在: {backup_path}")
        return {"success": False, "pre_restore_backup": None} if return_details else False
    
    try:
        pre_restore_backup = None
        if DB_PATH.exists():
            auto_backup = backup_database("auto_backup_before_restore.db")
            pre_restore_backup = auto_backup.name if auto_backup else None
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
        if return_details:
            return {
                "success": True,
                "backup_name": backup_path.name,
                "pre_restore_backup": pre_restore_backup,
            }
        return True
        
    except Exception as e:
        logger.error(f"数据库恢复失败: {e}")
        return {"success": False, "pre_restore_backup": None} if return_details else False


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
            "pre_restore_backup_name": "auto_backup_before_restore.db",
            "description": "恢复前会自动备份当前数据库。",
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
