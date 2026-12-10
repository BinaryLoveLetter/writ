import json
import uuid


def _reset_db_connection(db_module):
    conn = getattr(db_module._local, "db_connection", None)
    if conn is not None:
        conn.close()
        db_module._local.db_connection = None


def _setup_tmp_db(tmp_path, monkeypatch):
    import web.database as db

    db_dir = tmp_path / "data"
    monkeypatch.setattr(db, "DB_DIR", db_dir)
    monkeypatch.setattr(db, "DB_PATH", db_dir / "novel_writer.db")
    monkeypatch.setattr(db, "BACKUP_DIR", db_dir / "backups")
    monkeypatch.setattr(db, "REF_TEXT_DIR", db_dir / "reference_texts")
    _reset_db_connection(db)
    db.init_db()
    return db


def test_generation_batch_review_recommends_expand_for_clean_batch(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import generation_batch_review
    from web.api.services.generation_task_store import GenerationTaskStore

    novel_id = str(uuid.uuid4())
    db.execute_query(
        """INSERT INTO novels
           (id, title, author, genre, description, target_chapters, chapter_length, quality_threshold)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (novel_id, "批次复盘测试", "测试作者", "玄幻", "用于复盘", 10, 1200, "标准模式"),
    )
    db.execute_query(
        """INSERT INTO characters (id, novel_id, name, role)
           VALUES (?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, "林测试", "protagonist"),
    )
    for number in range(1, 4):
        content = "林测试站在山门前，夜风把衣角吹得猎猎作响。" * 80
        db.execute_query(
            """INSERT INTO chapter_outlines
               (id, novel_id, chapter_number, title, outline)
               VALUES (?, ?, ?, ?, ?)""",
            (str(uuid.uuid4()), novel_id, number, f"第{number}章", "推进主线"),
        )
        db.execute_query(
            """INSERT INTO chapters
               (id, novel_id, chapter_number, title, content, word_count)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (str(uuid.uuid4()), novel_id, number, f"第{number}章", content, len(content)),
        )
        db.execute_query(
            """INSERT INTO chapter_self_checks
               (id, novel_id, chapter_number, check_result, overall_rating, checked_at)
               VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
            (
                str(uuid.uuid4()),
                novel_id,
                number,
                json.dumps({"overall_score": 90}, ensure_ascii=False),
                "good",
            ),
    )

    store = GenerationTaskStore()
    store.ensure_schema()
    db.execute_query(
        """INSERT INTO generation_tasks
           (id, novel_id, status, total_chapters, completed_chapters, failed_chapters, progress_percent)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        ("batch-review-task", novel_id, "completed", 3, "[1, 2, 3]", "[]", 100),
    )
    store.record_event(
        "batch-review-task",
        "task_started",
        novel_id=novel_id,
        payload={"start_chapter": 1, "total_chapters": 3, "chapter_length": 1200},
    )
    for number in range(1, 4):
        store.record_event(
            "batch-review-task",
            "chapter_completed",
            novel_id=novel_id,
            chapter_number=number,
            payload={
                "story_scale_quality": {"warning_count": 0, "warnings": []},
                "publish_compliance": {"critical_count": 0, "warning_count": 0},
            },
        )

    def fake_publish_readiness(_novel_id, _options):
        return {"score": 100, "issues": []}

    monkeypatch.setattr(
        generation_batch_review,
        "evaluate_novel_publish_readiness",
        fake_publish_readiness,
    )

    review = generation_batch_review.build_generation_batch_review(
        "batch-review-task",
        task_status={
            "task_id": "batch-review-task",
            "novel_id": novel_id,
            "status": "completed",
            "total_chapters": 3,
            "completed_chapter_numbers": [1, 2, 3],
            "failed_chapter_numbers": [],
            "progress_percent": 100,
        },
        task_store=store,
    )
    rendered = json.dumps(review, ensure_ascii=False)

    assert review["content_included"] is False
    assert review["secret_values_exposed"] is False
    assert review["task"]["completed_count"] == 3
    assert review["self_check"]["status"] == "ready"
    assert review["story_scale_quality"]["status"] == "ready"
    assert review["publish_compliance"]["status"] == "ready"
    assert review["recommendation"]["action"] == "expand_next_batch"
    assert review["recommendation"]["expand_allowed"] is True
    assert review["pipeline"]["stage"] == "trial"
    assert review["pipeline"]["next_action"]["action"] == "continue_expand"
    assert review["phase_review_checklist"]["status"] == "not_required"
    assert review["next_run"]["available"] is True
    assert review["next_run"]["start_chapter"] == 4
    assert review["next_run"]["end_chapter"] == 10
    assert review["next_run"]["total_chapters"] == 10
    assert review["next_run"]["requires_readiness_gate"] is True
    assert review["next_run"]["content_included"] is False
    assert "林测试站在山门前" not in rendered

    _reset_db_connection(db)


def test_generation_batch_review_blocks_failed_batch(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import generation_batch_review
    from web.api.services.generation_task_store import GenerationTaskStore

    novel_id = str(uuid.uuid4())
    db.execute_query(
        "INSERT INTO novels (id, title, target_chapters, chapter_length) VALUES (?, ?, ?, ?)",
        (novel_id, "失败批次", 3, 1200),
    )
    store = GenerationTaskStore()
    store.ensure_schema()
    db.execute_query(
        """INSERT INTO generation_tasks
           (id, novel_id, status, total_chapters, completed_chapters, failed_chapters, progress_percent)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        ("failed-review-task", novel_id, "completed_with_issues", 3, "[1, 3]", "[2]", 100),
    )
    store.record_event(
        "failed-review-task",
        "task_started",
        novel_id=novel_id,
        payload={"start_chapter": 1, "total_chapters": 3},
    )
    store.record_event(
        "failed-review-task",
        "chapter_failed",
        novel_id=novel_id,
        chapter_number=2,
        severity="warning",
    )

    review = generation_batch_review.build_generation_batch_review(
        "failed-review-task",
        task_status={
            "task_id": "failed-review-task",
            "novel_id": novel_id,
            "status": "completed_with_issues",
            "total_chapters": 3,
            "completed_chapter_numbers": [1, 3],
            "failed_chapter_numbers": [2],
            "progress_percent": 100,
        },
        task_store=store,
    )

    assert review["recommendation"]["action"] == "fix_failed_chapters"
    assert review["recommendation"]["expand_allowed"] is False
    assert review["pipeline"]["next_action"]["action"] == "pause_for_repair"
    assert review["next_run"]["available"] is False
    assert review["next_run"]["blocked_reason"] == "recommendation_blocked"

    _reset_db_connection(db)


def test_generation_batch_review_stops_at_phase_gate(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import generation_batch_review
    from web.api.services.generation_task_store import GenerationTaskStore

    novel_id = str(uuid.uuid4())
    db.execute_query(
        "INSERT INTO novels (id, title, target_chapters, chapter_length) VALUES (?, ?, ?, ?)",
        (novel_id, "阶段闸门批次", 100, 1200),
    )
    store = GenerationTaskStore()
    store.ensure_schema()
    completed = list(range(1, 51))
    db.execute_query(
        """INSERT INTO generation_tasks
           (id, novel_id, status, total_chapters, completed_chapters, failed_chapters, progress_percent)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        ("phase-gate-task", novel_id, "completed", 50, json.dumps(completed), "[]", 100),
    )
    store.record_event(
        "phase-gate-task",
        "task_started",
        novel_id=novel_id,
        payload={
            "start_chapter": 1,
            "total_chapters": 50,
            "chapter_length": 1200,
            "long_serial_mode": True,
        },
    )
    for number in completed:
        store.record_event(
            "phase-gate-task",
            "chapter_completed",
            novel_id=novel_id,
            chapter_number=number,
            payload={
                "story_scale_quality": {"warning_count": 0, "warnings": []},
                "publish_compliance": {"critical_count": 0, "warning_count": 0},
            },
        )

    monkeypatch.setattr(
        generation_batch_review,
        "build_self_check_plan",
        lambda _novel_id: {
            "chapters": [
                {"chapter_number": number, "status": "ok"}
                for number in completed
            ],
        },
    )
    monkeypatch.setattr(
        generation_batch_review,
        "evaluate_novel_publish_readiness",
        lambda _novel_id, _options: {"score": 100, "issues": []},
    )

    review = generation_batch_review.build_generation_batch_review(
        "phase-gate-task",
        task_status={
            "task_id": "phase-gate-task",
            "novel_id": novel_id,
            "status": "completed",
            "total_chapters": 50,
            "completed_chapter_numbers": completed,
            "failed_chapter_numbers": [],
            "progress_percent": 100,
        },
        task_store=store,
    )

    assert review["pipeline"]["stage"] == "phase_gate"
    assert review["pipeline"]["next_action"]["action"] == "phase_review"
    assert review["pipeline"]["phase_gate"]["requires_manual_review"] is True
    assert review["phase_review_checklist"]["available"] is True
    assert review["phase_review_checklist"]["required"] is True
    assert review["phase_review_checklist"]["status"] == "action_required"
    assert [item["id"] for item in review["phase_review_checklist"]["items"]] == [
        "character_state",
        "foreshadowing_debt",
        "mainline_drift",
        "failure_recovery",
        "publish_compliance",
    ]
    assert review["phase_review_checklist"]["next_run_after_completion"]["available"] is True
    assert review["phase_review_checklist"]["next_run_after_completion"]["start_chapter"] == 51
    assert review["recommendation"]["action"] == "phase_gate_review"
    assert review["recommendation"]["expand_allowed"] is False
    assert review["next_run"]["available"] is False

    store.record_event(
        "phase-gate-task",
        "phase_review_completed",
        novel_id=novel_id,
        severity="info",
        payload={
            "start_chapter": 1,
            "end_chapter": 50,
            "completed_item_ids": [
                "character_state",
                "foreshadowing_debt",
                "mainline_drift",
                "failure_recovery",
                "publish_compliance",
            ],
            "content_included": False,
            "llm_calls": False,
            "secret_values_exposed": False,
        },
    )
    refreshed = generation_batch_review.build_generation_batch_review(
        "phase-gate-task",
        task_status={
            "task_id": "phase-gate-task",
            "novel_id": novel_id,
            "status": "completed",
            "total_chapters": 50,
            "completed_chapter_numbers": completed,
            "failed_chapter_numbers": [],
            "progress_percent": 100,
        },
        task_store=store,
    )

    assert refreshed["pipeline"]["stage"] == "phase_gate"
    assert refreshed["pipeline"]["phase_gate"]["completed"] is True
    assert refreshed["pipeline"]["next_action"]["action"] == "continue_expand"
    assert refreshed["phase_review_checklist"]["status"] == "completed"
    assert refreshed["recommendation"]["action"] == "expand_next_batch"
    assert refreshed["recommendation"]["expand_allowed"] is True
    assert refreshed["next_run"]["available"] is True
    assert refreshed["next_run"]["start_chapter"] == 51

    _reset_db_connection(db)
