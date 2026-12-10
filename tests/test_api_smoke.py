import json

from fastapi.testclient import TestClient


def _reset_db_connection(db_module):
    conn = getattr(db_module._local, "db_connection", None)
    if conn is not None:
        conn.close()
        db_module._local.db_connection = None


def test_spa_history_fallback_serves_index_for_frontend_routes(tmp_path):
    from web.main import SPAStaticFiles

    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text('<div id="app"></div>', encoding="utf-8")
    (dist / "asset.js").write_text('console.log("ok")', encoding="utf-8")

    from fastapi import FastAPI

    app = FastAPI()
    app.mount("/", SPAStaticFiles(directory=str(dist), html=True), name="frontend")

    with TestClient(app) as client:
        route_resp = client.get("/batches")
        assert route_resp.status_code == 200
        assert 'id="app"' in route_resp.text

        asset_resp = client.get("/asset.js")
        assert asset_resp.status_code == 200
        assert "console.log" in asset_resp.text

        missing_asset_resp = client.get("/missing.js")
        assert missing_asset_resp.status_code == 404

        missing_api_resp = client.get("/api/missing")
        assert missing_api_resp.status_code == 404


def test_non_llm_api_crud_smoke(tmp_path, monkeypatch):
    """Exercise the core non-LLM API path against an isolated SQLite DB."""
    import web.database as db
    from web.api.services import auto_backup
    from web.main import app

    db_dir = tmp_path / "data"
    monkeypatch.setattr(db, "DB_DIR", db_dir)
    monkeypatch.setattr(db, "DB_PATH", db_dir / "novel_writer.db")
    monkeypatch.setattr(db, "BACKUP_DIR", db_dir / "backups")
    monkeypatch.setattr(db, "REF_TEXT_DIR", db_dir / "reference_texts")
    monkeypatch.setattr(auto_backup.scheduler, "start", lambda: None)
    monkeypatch.setattr(auto_backup.scheduler, "stop", lambda: None)
    _reset_db_connection(db)

    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["data"]["status"] == "healthy"

        novel_resp = client.post(
            "/api/novels/",
            json={
                "title": "烟雾测试小说",
                "author": "测试作者",
                "genre": "玄幻",
                "description": "非 LLM API 回归测试",
                "target_chapters": 3,
                "chapter_length": 1200,
            },
        )
        assert novel_resp.status_code == 200
        novel_id = novel_resp.json()["data"]["novel_id"]

        list_resp = client.get("/api/novels/")
        assert list_resp.status_code == 200
        assert any(item["id"] == novel_id for item in list_resp.json()["data"])

        char_resp = client.post(
            "/api/characters/",
            json={
                "novel_id": novel_id,
                "name": "林测试",
                "role": "protagonist",
                "personality": "沉稳",
            },
        )
        assert char_resp.status_code == 200
        character_id = char_resp.json()["data"]["character_id"]

        chapter_resp = client.post(
            "/api/chapters/",
            json={
                "novel_id": novel_id,
                "chapter_number": 1,
                "title": "第一章 烟雾测试",
                "outline": "创建一章测试大纲",
                "content": (
                    "林测试走进山门，决定追查钟楼失火真相，为了拿到试炼名牌，他交出随身玉扣。\n"
                    "可守门人突然封住山阶，钟声引来戒律堂弟子，他因此暴露了藏在袖中的灰烬符。\n"
                    "他发现灰烬符指向后殿暗井，撬开井盖后拿到新证据，却也失去返回外门的资格。\n"
                    "井底有人低声问：你终于看见那口旧钟了吗？"
                ),
            },
        )
        assert chapter_resp.status_code == 200
        chapter_id = chapter_resp.json()["data"]["chapter_id"]

        chapter_detail = client.get(f"/api/chapters/detail/{chapter_id}")
        assert chapter_detail.status_code == 200
        assert chapter_detail.json()["data"]["title"] == "第一章 烟雾测试"

        update_resp = client.put(
            f"/api/chapters/detail/{chapter_id}",
            json={"title": "第一章 更新后"},
        )
        assert update_resp.status_code == 200

        outline_resp = client.get(f"/api/chapters/outlines/{novel_id}")
        assert outline_resp.status_code == 200
        assert outline_resp.json()["data"][0]["title"] == "第一章 烟雾测试"

        health_resp = client.get(f"/api/novels/health/{novel_id}")
        assert health_resp.status_code == 200
        health_data = health_resp.json()["data"]
        assert health_data["progress"]["written_chapters"] == 1
        assert health_data["characters"]["total"] == 1

        readiness_thresholds = client.get("/api/novels/publish-readiness/thresholds?min_progress_pct=90")
        assert readiness_thresholds.status_code == 200
        assert readiness_thresholds.json()["data"]["thresholds"][0]["value"] == 90

        long_chain_resp = client.get("/api/novels/diagnostics/long-chain-regression")
        assert long_chain_resp.status_code == 200
        long_chain = long_chain_resp.json()["data"]
        long_chain_payload = json.dumps(long_chain, ensure_ascii=False)
        assert long_chain["passed"] is True
        assert long_chain["llm_calls"] is False
        assert long_chain["content_included"] is False
        assert long_chain["summary"]["failed_expectation_count"] == 0
        assert "林测试走进山门" not in long_chain_payload

        readiness_resp = client.get(f"/api/novels/{novel_id}/publish-readiness")
        assert readiness_resp.status_code == 200
        readiness_data = readiness_resp.json()["data"]
        assert readiness_data["passed"] is False
        assert any(issue["code"] == "progress.incomplete" for issue in readiness_data["issues"])

        intervention_resp = client.get(f"/api/chapters/interventions/{novel_id}")
        assert intervention_resp.status_code == 200
        intervention_data = intervention_resp.json()["data"]
        assert intervention_data["summary"]["llm_calls"] is False
        assert intervention_data["summary"]["total"] == 1
        assert intervention_data["chapters"][0]["chapter_id"] == chapter_id
        assert intervention_data["chapters"][0]["priority"] in {"blocker", "warning", "ready"}
        assert {action["type"] for action in intervention_data["chapters"][0]["actions"]} >= {
            "edit",
            "checklist",
            "anti_slop",
            "rule_audit",
            "continue",
        }

        llm_report_resp = client.get(f"/api/novels/{novel_id}/llm-control-report")
        assert llm_report_resp.status_code == 200
        llm_report = llm_report_resp.json()["data"]
        assert llm_report["llm_calls"] is False
        assert llm_report["secret_values_exposed"] is False
        report_text = json.dumps(llm_report)
        assert "LLM_API_KEY" not in report_text
        assert "sk-" not in report_text
        assert llm_report["budget"]["target_chapters"] == 3
        assert llm_report["budget"]["written_chapters"] == 1
        assert llm_report["budget"]["remaining_chapters"] == 2
        assert llm_report["budget"]["estimated_total_calls"] == 6
        assert llm_report["drill"]["recommended_profile"] == "small"
        assert llm_report["drill"]["guards"]["report_content_included"] is False

        narrative_diag_resp = client.get(f"/api/novels/{novel_id}/narrative-diagnostics?recent_limit=2")
        assert narrative_diag_resp.status_code == 200
        narrative_diag = narrative_diag_resp.json()["data"]
        assert narrative_diag["content_included"] is False
        assert narrative_diag["summary"]["scenes"] >= 1
        assert "event_counts" in narrative_diag
        assert all("evidence_text" not in item for item in narrative_diag["recent_evidence"])

        context_preview_resp = client.get(
            f"/api/novels/{novel_id}/narrative-context-preview?chapter_number=2&evidence_limit=2"
        )
        assert context_preview_resp.status_code == 200
        context_preview = context_preview_resp.json()["data"]
        assert context_preview["content_included"] is False
        assert context_preview["guards"]["llm_calls"] is False
        assert context_preview["guards"]["default_generation_prompt_changed"] is False
        assert "query_plan" in context_preview
        assert "evidence_text" not in json.dumps(context_preview, ensure_ascii=False)

        context_shadow_resp = client.get(
            f"/api/novels/{novel_id}/narrative-context-shadow?chapter_number=2&evidence_limit=2"
        )
        assert context_shadow_resp.status_code == 200
        context_shadow = context_shadow_resp.json()["data"]
        assert context_shadow["audit_id"]
        assert context_shadow["content_included"] is False
        assert context_shadow["llm_calls"] is False
        assert context_shadow["default_generation_prompt_changed"] is False
        assert "legacy_estimated_tokens" in context_shadow["comparison"]
        shadow_text = json.dumps(context_shadow, ensure_ascii=False)
        assert "evidence_text" not in shadow_text
        assert "林测试走进山门" not in shadow_text

        shadow_audits_resp = client.get(f"/api/novels/{novel_id}/narrative-context-shadow/audits?limit=5")
        assert shadow_audits_resp.status_code == 200
        shadow_audits = shadow_audits_resp.json()["data"]
        assert shadow_audits["content_included"] is False
        assert len(shadow_audits["audits"]) == 1
        assert shadow_audits["audits"][0]["id"] == context_shadow["audit_id"]
        audits_text = json.dumps(shadow_audits, ensure_ascii=False)
        assert "evidence_text" not in audits_text
        assert "林测试走进山门" not in audits_text

        shadow_drill_resp = client.get(
            f"/api/novels/{novel_id}/narrative-context-shadow/drill?start_chapter=1&end_chapter=2&evidence_limit=2"
        )
        assert shadow_drill_resp.status_code == 200
        shadow_drill = shadow_drill_resp.json()["data"]
        assert shadow_drill["content_included"] is False
        assert shadow_drill["llm_calls"] is False
        assert shadow_drill["default_generation_prompt_changed"] is False
        assert shadow_drill["chapter_count"] >= 1
        assert "avg_evidence_coverage" in shadow_drill["summary"]
        drill_text = json.dumps(shadow_drill, ensure_ascii=False)
        assert "evidence_text" not in drill_text
        assert "林测试走进山门" not in drill_text

        shadow_trend_resp = client.get(f"/api/novels/{novel_id}/narrative-context-shadow/trend?limit=10")
        assert shadow_trend_resp.status_code == 200
        shadow_trend = shadow_trend_resp.json()["data"]
        assert shadow_trend["content_included"] is False
        assert shadow_trend["audit_count"] >= 1
        assert "avg_evidence_coverage" in shadow_trend["summary"]
        assert shadow_trend["summary"]["coverage_trend"] in {"up", "down", "flat"}
        trend_text = json.dumps(shadow_trend, ensure_ascii=False)
        assert "evidence_text" not in trend_text
        assert "林测试走进山门" not in trend_text

        context_pack_readiness_resp = client.get(
            f"/api/novels/{novel_id}/narrative-context-pack-readiness"
            "?min_audits=1&min_chapters=1&min_avg_coverage=0&min_min_coverage=0&max_total_warnings=10"
        )
        assert context_pack_readiness_resp.status_code == 200
        context_pack_readiness = context_pack_readiness_resp.json()["data"]
        assert context_pack_readiness["content_included"] is False
        assert context_pack_readiness["ready"] is True
        assert context_pack_readiness["decision"] == "ready_for_shadow_prompt_experiment"
        assert "narrative_to_legacy_token_ratio" in context_pack_readiness["summary"]
        readiness_text = json.dumps(context_pack_readiness, ensure_ascii=False)
        assert "evidence_text" not in readiness_text
        assert "林测试走进山门" not in readiness_text

        prompt_preview_resp = client.get(
            f"/api/novels/{novel_id}/narrative-prompt-assembly-preview"
            "?chapter_number=2&evidence_limit=2&min_audits=1&min_chapters=1"
            "&min_avg_coverage=0&min_min_coverage=0&max_total_warnings=10"
        )
        assert prompt_preview_resp.status_code == 200
        prompt_preview = prompt_preview_resp.json()["data"]
        assert prompt_preview["content_included"] is False
        assert prompt_preview["llm_calls"] is False
        assert prompt_preview["default_generation_prompt_changed"] is False
        assert prompt_preview["enabled_for_generation"] is False
        assert prompt_preview["summary"]["status"] == "preview_only"
        assert prompt_preview["summary"]["estimated_total_tokens"] > 0
        prompt_preview_text = json.dumps(prompt_preview, ensure_ascii=False)
        assert "evidence_text" not in prompt_preview_text
        assert "林测试走进山门" not in prompt_preview_text

        shadow_prompt_missing = client.get(f"/api/novels/{novel_id}/narrative-shadow-prompt-audit")
        assert shadow_prompt_missing.status_code == 404

        shadow_prompt_audit_resp = client.post(
            f"/api/novels/{novel_id}/narrative-shadow-prompt-audit"
            "?chapter_number=2&evidence_limit=2&min_audits=1&min_chapters=1"
            "&min_avg_coverage=0&min_min_coverage=0&max_total_warnings=10"
        )
        assert shadow_prompt_audit_resp.status_code == 200
        shadow_prompt_audit = shadow_prompt_audit_resp.json()["data"]
        assert shadow_prompt_audit["content_included"] is False
        assert shadow_prompt_audit["llm_calls"] is False
        assert shadow_prompt_audit["default_generation_prompt_changed"] is False
        assert shadow_prompt_audit["enabled_for_generation"] is False
        assert shadow_prompt_audit["summary"]["prompt_estimated_total_tokens"] > 0
        assert shadow_prompt_audit["summary"]["section_count"] >= 1
        shadow_prompt_text = json.dumps(shadow_prompt_audit, ensure_ascii=False)
        assert "evidence_text" not in shadow_prompt_text
        assert "林测试走进山门" not in shadow_prompt_text

        shadow_prompt_latest = client.get(f"/api/novels/{novel_id}/narrative-shadow-prompt-audit")
        assert shadow_prompt_latest.status_code == 200
        assert shadow_prompt_latest.json()["data"]["id"] == shadow_prompt_audit["id"]

        shadow_prompt_trend_resp = client.get(f"/api/novels/{novel_id}/narrative-shadow-prompt-audit/trend?limit=5")
        assert shadow_prompt_trend_resp.status_code == 200
        shadow_prompt_trend = shadow_prompt_trend_resp.json()["data"]
        assert shadow_prompt_trend["content_included"] is False
        assert shadow_prompt_trend["audit_count"] >= 1

        shadow_prompt_export_resp = client.get(
            f"/api/novels/{novel_id}/narrative-shadow-prompt-audit/export?format=md"
        )
        assert shadow_prompt_export_resp.status_code == 200
        shadow_prompt_export = shadow_prompt_export_resp.json()["data"]
        assert shadow_prompt_export["content_included"] is False
        assert shadow_prompt_export["content_type"].startswith("text/markdown")
        assert "Narrative OS Shadow Prompt Audit" in shadow_prompt_export["content"]
        assert "evidence_text" not in shadow_prompt_export["content"]
        assert "林测试走进山门" not in shadow_prompt_export["content"]

        next_actions_resp = client.get(f"/api/novels/{novel_id}/next-actions")
        assert next_actions_resp.status_code == 200
        next_actions_data = next_actions_resp.json()["data"]
        assert next_actions_data["llm_calls"] is False
        assert next_actions_data["summary"]["written_chapters"] == 1
        action_types = {action["type"] for action in next_actions_data["actions"]}
        assert "publish_blockers" in action_types
        assert "continue_generation" in action_types
        assert "chapter_intervention" in action_types

        export_resp = client.get(f"/api/chapters/export/{novel_id}?format=json")
        assert export_resp.status_code == 200
        export_data = export_resp.json()["data"]["export"]
        assert export_data["total_chapters"] == 1
        assert export_data["total_words"] > 0

        gated_export_resp = client.get(f"/api/novels/{novel_id}/publish-export?format=txt")
        assert gated_export_resp.status_code == 200
        gated_export_data = gated_export_resp.json()["data"]
        assert gated_export_data["ready"] is False
        assert gated_export_data["export"] is None

        calibration_resp = client.post(
            f"/api/novels/{novel_id}/publish-calibrations",
            json={
                "manual_verdict": "needs_edit",
                "issue_tags": ["smoke"],
                "notes": "metadata only",
                "reviewer": "api-smoke",
            },
        )
        assert calibration_resp.status_code == 200
        calibration_data = calibration_resp.json()["data"]
        assert calibration_data["manual_verdict"] == "needs_edit"
        assert calibration_data["issue_tags"] == ["smoke"]

        calibration_list_resp = client.get(f"/api/novels/{novel_id}/publish-calibrations")
        assert calibration_list_resp.status_code == 200
        assert len(calibration_list_resp.json()["data"]) == 1

        calibration_report_resp = client.get(f"/api/novels/{novel_id}/publish-calibration-report")
        assert calibration_report_resp.status_code == 200
        calibration_report = calibration_report_resp.json()["data"]
        assert calibration_report["content_included"] is False
        assert calibration_report["total_records"] == 1
        assert "threshold_advice" in calibration_report

        review_plan_resp = client.get(f"/api/novels/{novel_id}/publish-manual-review-plan")
        assert review_plan_resp.status_code == 200
        review_plan = review_plan_resp.json()["data"]
        assert review_plan["content_included"] is False
        assert review_plan["summary"]["sample_count"] >= 1
        assert review_plan["recommended_verdict"] in {"pass", "needs_edit"}
        assert "checklist" in review_plan

        self_check_plan_resp = client.get(f"/api/chapters/self-check-plan/{novel_id}")
        assert self_check_plan_resp.status_code == 200
        self_check_plan = self_check_plan_resp.json()["data"]
        assert self_check_plan["content_included"] is False
        assert self_check_plan["summary"]["needs_action"] is True
        assert "actions" in self_check_plan

        self_check_queue_resp = client.get(f"/api/chapters/self-check-queue/{novel_id}?action_type=all")
        assert self_check_queue_resp.status_code == 200
        self_check_queue = self_check_queue_resp.json()["data"]
        assert self_check_queue["content_included"] is False
        assert self_check_queue["dry_run"] is True
        assert self_check_queue["summary"]["total_items"] >= 1

        self_check_execute_rejected = client.post(
            f"/api/chapters/self-check-queue/{novel_id}/execute",
            json={
                "action_type": "all",
                "limit": 1,
                "confirm_llm": False,
                "max_llm_calls": 1,
            },
        )
        assert self_check_execute_rejected.status_code == 400
        assert "confirm_llm" in self_check_execute_rejected.json()["detail"]

        revision_draft_rejected = client.post(
            f"/api/chapters/self-check-queue/{novel_id}/revision-draft",
            json={
                "chapter_number": 1,
                "confirm_llm": False,
            },
        )
        assert revision_draft_rejected.status_code == 400
        assert "confirm_llm" in revision_draft_rejected.json()["detail"]

        revision_apply_rejected = client.post(
            f"/api/chapters/self-check-queue/{novel_id}/revision-apply",
            json={
                "chapter_number": 1,
                "draft_content": "未经确认不应应用的草稿。",
                "confirm_apply": False,
                "rerun_self_check": False,
                "confirm_llm": False,
            },
        )
        assert revision_apply_rejected.status_code == 400
        assert "confirm_apply" in revision_apply_rejected.json()["detail"]

        rollback_rejected = client.post(
            "/api/chapters/revisions/rev-smoke/rollback",
            json={"confirm_rollback": False},
        )
        assert rollback_rejected.status_code == 400
        assert "confirm_rollback" in rollback_rejected.json()["detail"]

        revision_batch_rejected = client.post(
            f"/api/chapters/self-check-queue/{novel_id}/revision-batch",
            json={
                "limit": 1,
                "confirm_llm": False,
                "max_llm_calls": 2,
                "auto_apply": True,
                "rerun_self_check": True,
            },
        )
        assert revision_batch_rejected.status_code == 400
        assert "confirm_llm" in revision_batch_rejected.json()["detail"]

        revision_batch_start_rejected = client.post(
            f"/api/chapters/self-check-queue/{novel_id}/revision-batch/start",
            json={
                "limit": 1,
                "confirm_llm": False,
                "max_llm_calls": 2,
                "auto_apply": True,
                "rerun_self_check": True,
            },
        )
        assert revision_batch_start_rejected.status_code == 400
        assert "confirm_llm" in revision_batch_start_rejected.json()["detail"]

        db.execute_query(
            """INSERT INTO chapter_self_checks
               (id, novel_id, chapter_number, check_result, overall_rating, checked_at)
               VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
            (
                "smoke-low-score-check",
                novel_id,
                1,
                json.dumps({"overall_score": 50}, ensure_ascii=False),
                "bad",
            ),
        )

        from web.api.services import chapter_self_check_plan, revision_batch_worker

        scheduled_revision_batches = []

        def fake_revision_batch_schedule(batch_id):
            scheduled_revision_batches.append(batch_id)
            return True

        monkeypatch.setattr(
            revision_batch_worker.revision_batch_worker,
            "schedule",
            fake_revision_batch_schedule,
        )

        revision_batch_started = client.post(
            f"/api/chapters/self-check-queue/{novel_id}/revision-batch/start",
            json={
                "limit": 1,
                "confirm_llm": True,
                "max_llm_calls": 2,
                "auto_apply": True,
                "rerun_self_check": True,
            },
        )
        assert revision_batch_started.status_code == 200, revision_batch_started.json()
        revision_batch_data = revision_batch_started.json()["data"]
        revision_batch_id = revision_batch_data["batch_id"]
        assert revision_batch_data["status"] == "pending"
        assert revision_batch_data["content_included"] is False
        assert revision_batch_data["draft_content_included"] is False
        assert revision_batch_data["summary"]["total_items"] == 1
        assert scheduled_revision_batches == [revision_batch_id]
        assert "林测试走进山门" not in json.dumps(revision_batch_data, ensure_ascii=False)

        revision_batch_status = client.get(f"/api/chapters/revision-batches/{revision_batch_id}")
        assert revision_batch_status.status_code == 200
        assert revision_batch_status.json()["data"]["batch_id"] == revision_batch_id

        revision_batch_cancelled = client.post(
            f"/api/chapters/revision-batches/{revision_batch_id}/cancel",
            json={"confirm_cancel": True},
        )
        assert revision_batch_cancelled.status_code == 200
        revision_batch_cancelled_data = revision_batch_cancelled.json()["data"]
        assert revision_batch_cancelled_data["status"] == "cancelled"
        assert revision_batch_cancelled_data["summary"]["skipped_count"] == 1
        assert revision_batch_cancelled_data["summary"]["pending_count"] == 0
        assert revision_batch_cancelled_data["content_included"] is False
        assert "林测试走进山门" not in json.dumps(revision_batch_cancelled_data, ensure_ascii=False)

        db.execute_query(
            """INSERT INTO generation_tasks
               (id, novel_id, status, progress_json, current_chapter,
                total_chapters, completed_chapters, failed_chapters, progress_percent,
                error_message, started_at, last_update_at, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                "smoke-generation-task",
                novel_id,
                "running",
                json.dumps({"estimated_time_remaining": 120}, ensure_ascii=False),
                1,
                3,
                json.dumps([1]),
                json.dumps([]),
                33.3,
                " ".join(["Bearer", "smoke-token"]),
                "2026-05-11T00:00:00Z",
                "2026-05-11T00:01:00Z",
                "2026-05-11T00:00:00Z",
                "2026-05-11T00:01:00Z",
            ),
        )
        task_snapshots_resp = client.get(f"/api/generator/task-snapshots?novel_id={novel_id}")
        assert task_snapshots_resp.status_code == 200
        task_snapshots_data = task_snapshots_resp.json()["data"]
        task_snapshots_payload = json.dumps(task_snapshots_data, ensure_ascii=False)
        task_snapshot_types = {item["task_type"] for item in task_snapshots_data["items"]}
        assert task_snapshots_data["content_included"] is False
        assert task_snapshots_data["summary"]["generation_count"] >= 1
        assert task_snapshots_data["summary"]["revision_batch_count"] >= 1
        assert {"generation", "low_score_revision_batch"} <= task_snapshot_types
        smoke_generation = next(
            item for item in task_snapshots_data["items"]
            if item["task_id"] == "smoke-generation-task"
        )
        assert smoke_generation["error_message"] == "[redacted-secret]"
        assert "Bearer" not in task_snapshots_payload
        assert "smoke-token" not in task_snapshots_payload

        task_monitor_resp = client.get(f"/api/generator/task-monitor?novel_id={novel_id}")
        assert task_monitor_resp.status_code == 200
        task_monitor_data = task_monitor_resp.json()["data"]
        task_monitor_payload = json.dumps(task_monitor_data, ensure_ascii=False)
        assert task_monitor_data["content_included"] is False
        assert task_monitor_data["summary"]["total_tasks"] >= 1
        assert task_monitor_data["summary"]["failed_tasks"] >= 1
        assert task_monitor_data["health"]["level"] in {"error", "warning", "active", "ok"}
        assert task_monitor_data["safeguards"]["event_payload_returned"] is False
        assert "Bearer" not in task_monitor_payload
        assert "smoke-token" not in task_monitor_payload

        retry_batch = chapter_self_check_plan.prepare_low_score_revision_batch(
            novel_id,
            limit=1,
            confirm_llm=True,
            max_llm_calls=2,
            auto_apply=True,
            rerun_self_check=True,
        )
        retry_batch_id = retry_batch["batch_id"]
        retry_item = db.fetch_one(
            "SELECT id FROM chapter_revision_batch_items WHERE batch_id = ?",
            (retry_batch_id,),
        )
        db.execute_query(
            """UPDATE chapter_revision_batches
               SET status = 'completed_with_issues', failed_count = 1, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?""",
            (retry_batch_id,),
        )
        db.execute_query(
            """UPDATE chapter_revision_batch_items
               SET execution_status = 'failed', error = 'RuntimeError: details redacted', updated_at = CURRENT_TIMESTAMP
               WHERE id = ?""",
            (retry_item["id"],),
        )

        revision_batch_retried = client.post(f"/api/chapters/revision-batches/{retry_batch_id}/retry-failed")
        assert revision_batch_retried.status_code == 200
        revision_batch_retried_data = revision_batch_retried.json()["data"]
        assert revision_batch_retried_data["status"] == "pending"
        assert revision_batch_retried_data["summary"]["failed_count"] == 0
        assert revision_batch_retried_data["summary"]["pending_count"] == 1
        assert revision_batch_retried_data["results"][0]["execution_status"] == "pending"
        assert revision_batch_retried_data["content_included"] is False
        assert scheduled_revision_batches[-1] == retry_batch_id
        assert "林测试走进山门" not in json.dumps(revision_batch_retried_data, ensure_ascii=False)

        resume_batch = chapter_self_check_plan.prepare_low_score_revision_batch(
            novel_id,
            limit=1,
            confirm_llm=True,
            max_llm_calls=2,
            auto_apply=True,
            rerun_self_check=True,
        )
        resume_batch_id = resume_batch["batch_id"]
        resume_item = db.fetch_one(
            "SELECT id FROM chapter_revision_batch_items WHERE batch_id = ?",
            (resume_batch_id,),
        )
        stale_at = "2000-01-01T00:00:00Z"
        db.execute_query(
            """UPDATE chapter_revision_batches
               SET status = 'running', updated_at = ?
               WHERE id = ?""",
            (stale_at, resume_batch_id),
        )
        db.execute_query(
            """UPDATE chapter_revision_batch_items
               SET execution_status = 'running', updated_at = ?
               WHERE id = ?""",
            (stale_at, resume_item["id"]),
        )

        revision_batch_resumed = client.post(
            f"/api/chapters/revision-batches/{resume_batch_id}/resume",
            json={"confirm_resume": True},
        )
        assert revision_batch_resumed.status_code == 200
        revision_batch_resumed_data = revision_batch_resumed.json()["data"]
        assert revision_batch_resumed_data["status"] == "pending"
        assert revision_batch_resumed_data["recoverable"] is False
        assert revision_batch_resumed_data["summary"]["pending_count"] == 1
        assert revision_batch_resumed_data["results"][0]["execution_status"] == "pending"
        assert revision_batch_resumed_data["content_included"] is False
        assert scheduled_revision_batches[-1] == resume_batch_id
        assert "林测试走进山门" not in json.dumps(revision_batch_resumed_data, ensure_ascii=False)

        missing_revision_batch = client.get("/api/chapters/revision-batches/missing-batch")
        assert missing_revision_batch.status_code == 404

        revision_batch_cancel_rejected = client.post(
            "/api/chapters/revision-batches/missing-batch/cancel",
            json={"confirm_cancel": False},
        )
        assert revision_batch_cancel_rejected.status_code == 400
        assert "confirm_cancel" in revision_batch_cancel_rejected.json()["detail"]

        revision_batch_retry_missing = client.post(
            "/api/chapters/revision-batches/missing-batch/retry-failed",
        )
        assert revision_batch_retry_missing.status_code == 404

        revision_batch_resume_missing = client.post(
            "/api/chapters/revision-batches/missing-batch/resume",
            json={"confirm_resume": False},
        )
        assert revision_batch_resume_missing.status_code == 400
        assert "confirm_resume" in revision_batch_resume_missing.json()["detail"]

        revision_batch_resume_confirmed_missing = client.post(
            "/api/chapters/revision-batches/missing-batch/resume",
            json={"confirm_resume": True},
        )
        assert revision_batch_resume_confirmed_missing.status_code == 404

        delete_char_resp = client.delete(f"/api/characters/{character_id}")
        assert delete_char_resp.status_code == 200

        delete_novel_resp = client.delete(f"/api/novels/{novel_id}")
        assert delete_novel_resp.status_code == 200

        missing_resp = client.get(f"/api/novels/{novel_id}")
        assert missing_resp.status_code == 404

        db.execute_query(
            "INSERT INTO novels (id, title, genre) VALUES (?, ?, ?)",
            ("delete-no-optional-table", "Delete Missing Optional Table", "玄幻"),
        )
        db.execute_query(
            """CREATE TABLE IF NOT EXISTS temporal_kg (
                id TEXT PRIMARY KEY,
                novel_id TEXT NOT NULL,
                from_node TEXT NOT NULL,
                to_node TEXT NOT NULL,
                edge_type TEXT NOT NULL,
                chapter_number INTEGER DEFAULT 0,
                metadata TEXT DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (novel_id) REFERENCES novels(id)
            )"""
        )
        db.execute_query(
            """INSERT INTO temporal_kg
               (id, novel_id, from_node, to_node, edge_type)
               VALUES (?, ?, ?, ?, ?)""",
            ("tkg-delete-no-optional", "delete-no-optional-table", "旧碑", "林澈", "FORESHADOWS"),
        )
        db.execute_query("DROP TABLE IF EXISTS foreshadows")
        delete_no_optional_resp = client.delete("/api/novels/delete-no-optional-table")
        assert delete_no_optional_resp.status_code == 200

    _reset_db_connection(db)
