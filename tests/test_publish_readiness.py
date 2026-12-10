import asyncio
import json
import uuid

import pytest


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


def _insert_novel(db, *, target_chapters=2, chapter_length=100):
    novel_id = str(uuid.uuid4())
    db.execute_query(
        """INSERT INTO novels
           (id, title, author, genre, description, target_chapters, chapter_length, quality_threshold)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            novel_id,
            "发布门槛测试",
            "测试作者",
            "玄幻",
            "用于发布就绪检查的测试小说",
            target_chapters,
            chapter_length,
            "标准模式",
        ),
    )
    return novel_id


def _insert_character(db, novel_id):
    db.execute_query(
        """INSERT INTO characters
           (id, novel_id, name, role, personality, speech_habits)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, "林测试", "protagonist", "沉稳坚韧", "我会去"),
    )


def _clean_content_one():
    return (
        "林测试站在山门前，夜风把衣角吹得猎猎作响。\n"
        "钟声响起后，石门裂开一道缝，里面露出被火光照亮的台阶。\n"
        "林测试说：「我会去。」他没有退，手指按住剑柄，向前跨出一步。\n"
        "然而台阶尽头传来陌生人的笑声，门后还有谁？"
    )


def _clean_content_two():
    return (
        "药堂的铜灯亮了一夜，桌上摊着被雨水泡皱的名册。\n"
        "林测试按住缺页边缘，发现自己的名字被朱砂圈住，旁边却多了一枚陌生指印。\n"
        "顾管事压低声音：「有人替你报过到。」门外脚步停住，锁链从外侧扣上。"
    )


def _clean_content_three():
    return (
        "河桥下的水声盖住追兵，林测试把断裂的木牌塞进袖中。\n"
        "他没有回头，只借桥洞回声辨出三个人的位置，反手把油灯抛向湿绳。\n"
        "火线沿绳窜起时，黑衣人终于喊出那个被藏住的姓氏。"
    )


def _low_progress_content():
    return "\n".join(
        [
            "青灰帘布贴着窗沿，旧杯压住账页，屋角灯影斜斜落在地面。",
            "寒色木柜靠着墙根，薄尘浮在格口，纸页边缘卷成干硬的弧。",
            "窄巷风声掠过檐沟，石砖映着暗水，几盏残灯挂在门楣下。",
            "桌边座椅沉默排列，茶盏冷在托盘里，香灰堆成低低的线。",
            "屏风后方光色昏暗，竹影投在墙上，空气像潮湿布料压下来。",
            "铜铃垂在梁下，红绳纹路发旧，门缝里只有灰尘慢慢浮动。",
            "院中枯叶贴着井沿，水面映着低云，石阶泛着陈年的青色。",
            "长廊尽头帘布垂落，木牌挂在钉上，四周仍是压抑的静。",
            "窄桌旁摆着旧木盒，灰线压在盒盖，细小划痕绕着铜角。",
            "后院瓦面覆着冷霜，藤架影子横在石盆，井绳垂得笔直。",
            "窗台木纹横斜交错，细砂铺在砖缝，白蜡残痕贴着器皿边。",
            "偏房帘钩映着旧光，暗色布面压住箱角，满室静得发闷。",
        ]
    )


def _phrase_burst_content():
    return (
        ("红章不读" * 70)
        + "林测试发现名册缺页，决定把铜钥匙交给顾管事，拿到外门通行牌。"
    )


def _missing_contract_core_content():
    return "青灰帘布贴着窗沿，旧杯压住账页，屋角灯影斜斜落在地面。"


def _insert_chapter(db, novel_id, number, content, *, title=None, outline=None):
    chapter_title = title or f"第{number}章"
    db.execute_query(
        """INSERT INTO chapter_outlines
           (id, novel_id, chapter_number, title, outline)
           VALUES (?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, number, chapter_title, outline or "推进主线并留下钩子"),
    )
    db.execute_query(
        """INSERT INTO chapters
           (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, number, chapter_title, content, len(content)),
    )
    db.execute_query(
        """INSERT INTO chapter_self_checks
           (id, novel_id, chapter_number, check_result, overall_rating, checked_at)
           VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
        (
            str(uuid.uuid4()),
            novel_id,
            number,
            json.dumps({"overall_score": 85}, ensure_ascii=False),
            "good",
        ),
    )


def test_publish_readiness_passes_clean_complete_novel(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.publish_readiness import ReadinessOptions, evaluate_novel_publish_readiness

    novel_id = _insert_novel(db)
    _insert_character(db, novel_id)
    _insert_chapter(db, novel_id, 1, _clean_content_one())
    _insert_chapter(db, novel_id, 2, _clean_content_two())

    result = evaluate_novel_publish_readiness(
        novel_id,
        ReadinessOptions(require_self_checks=True),
    )

    assert result["passed"] is True
    assert result["summary"]["written_chapters"] == 2
    assert result["summary"]["blockers"] == 0

    _reset_db_connection(db)


def test_publish_readiness_blocks_duplicate_chapter_content(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.publish_readiness import ReadinessOptions, evaluate_novel_publish_readiness

    novel_id = _insert_novel(db)
    _insert_character(db, novel_id)
    content = _clean_content_one()
    _insert_chapter(db, novel_id, 1, content)
    _insert_chapter(db, novel_id, 2, content)

    result = evaluate_novel_publish_readiness(
        novel_id,
        ReadinessOptions(require_self_checks=True),
    )
    blocker_codes = {issue["code"] for issue in result["issues"] if issue["severity"] == "blocker"}

    assert result["passed"] is False
    assert "manuscript.duplicate_content" in blocker_codes
    assert result["summary"]["manuscript_integrity_blockers"] >= 1

    _reset_db_connection(db)


def test_publish_readiness_blocks_repeated_title_core(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.publish_readiness import ReadinessOptions, evaluate_novel_publish_readiness

    novel_id = _insert_novel(db, target_chapters=3)
    _insert_character(db, novel_id)
    _insert_chapter(db, novel_id, 1, _clean_content_one(), title="第1章 边角")
    _insert_chapter(db, novel_id, 2, _clean_content_two(), title="第2章 边角")
    _insert_chapter(db, novel_id, 3, _clean_content_three(), title="第3章 边角")

    result = evaluate_novel_publish_readiness(
        novel_id,
        ReadinessOptions(require_self_checks=True),
    )
    blocker_codes = {issue["code"] for issue in result["issues"] if issue["severity"] == "blocker"}

    assert result["passed"] is False
    assert "manuscript.repeated_title_core" in blocker_codes

    _reset_db_connection(db)


def test_publish_readiness_blocks_low_progress_signal(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.publish_readiness import ReadinessOptions, evaluate_novel_publish_readiness

    novel_id = _insert_novel(db, target_chapters=1)
    _insert_character(db, novel_id)
    _insert_chapter(db, novel_id, 1, _low_progress_content())

    result = evaluate_novel_publish_readiness(
        novel_id,
        ReadinessOptions(require_self_checks=True),
    )
    blocker_codes = {issue["code"] for issue in result["issues"] if issue["severity"] == "blocker"}

    assert result["passed"] is False
    assert "manuscript.low_progress_signal" in blocker_codes

    _reset_db_connection(db)


def test_publish_readiness_blocks_repeated_phrase_burst(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.publish_readiness import ReadinessOptions, evaluate_novel_publish_readiness

    novel_id = _insert_novel(db, target_chapters=1)
    _insert_character(db, novel_id)
    _insert_chapter(db, novel_id, 1, _phrase_burst_content())

    result = evaluate_novel_publish_readiness(
        novel_id,
        ReadinessOptions(require_self_checks=True),
    )
    blocker_codes = {issue["code"] for issue in result["issues"] if issue["severity"] == "blocker"}

    assert result["passed"] is False
    assert "manuscript.repeated_phrase_burst" in blocker_codes

    _reset_db_connection(db)


def test_publish_readiness_blocks_missing_result_contract_core_fields(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.publish_readiness import ReadinessOptions, evaluate_novel_publish_readiness

    novel_id = _insert_novel(db, target_chapters=1, chapter_length=10)
    _insert_character(db, novel_id)
    _insert_chapter(db, novel_id, 1, _missing_contract_core_content())

    result = evaluate_novel_publish_readiness(
        novel_id,
        ReadinessOptions(require_self_checks=True),
    )
    blocker_codes = {issue["code"] for issue in result["issues"] if issue["severity"] == "blocker"}

    assert result["passed"] is False
    assert "chapter_contract.missing_core_fields" in blocker_codes
    assert result["summary"]["chapter_result_contract_blockers"] >= 1

    _reset_db_connection(db)


def test_publish_readiness_blocks_outline_result_misalignment(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.publish_readiness import ReadinessOptions, evaluate_novel_publish_readiness

    novel_id = _insert_novel(db, target_chapters=1, chapter_length=10)
    _insert_character(db, novel_id)
    content = (
        "林测试决定追查河桥灯绳，为了拿到黑衣人的木牌，他在桥洞里躲开追兵。\n"
        "黑衣人突然阻止他离开，他发现桥下暗号，烧断湿绳后失去木牌。\n"
        "远处有人问：你还敢回来？"
    )
    _insert_chapter(
        db,
        novel_id,
        1,
        content,
        outline="林测试必须调查名册缺页，向顾管事交换铜钥匙，确认第二枚朱砂指印，章尾被锁链扣在药堂。",
    )

    result = evaluate_novel_publish_readiness(
        novel_id,
        ReadinessOptions(require_self_checks=True),
    )
    blocker_codes = {issue["code"] for issue in result["issues"] if issue["severity"] == "blocker"}

    assert result["passed"] is False
    assert "chapter_contract.outline_misaligned" in blocker_codes
    assert result["summary"]["chapter_result_contract_blockers"] >= 1

    _reset_db_connection(db)


def test_publish_readiness_blocks_locked_plan_missing_core_fields(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.chapter_result_contract import (
        save_chapter_plan_contract_sync,
        save_chapter_result_contract_sync,
    )
    from web.api.services.publish_readiness import ReadinessOptions, evaluate_novel_publish_readiness

    novel_id = _insert_novel(db, target_chapters=1, chapter_length=10)
    _insert_character(db, novel_id)
    _insert_chapter(db, novel_id, 1, _clean_content_one(), outline="推进主线并留下钩子")
    save_chapter_plan_contract_sync(
        novel_id=novel_id,
        chapter_number=1,
        title="第1章",
        outline_text="推进主线并留下钩子",
    )
    save_chapter_result_contract_sync(
        novel_id=novel_id,
        chapter_id="",
        chapter_number=1,
        title="第1章",
        content=_clean_content_one(),
    )

    result = evaluate_novel_publish_readiness(
        novel_id,
        ReadinessOptions(require_self_checks=True),
    )
    blocker_codes = {issue["code"] for issue in result["issues"] if issue["severity"] == "blocker"}

    assert result["passed"] is False
    assert "chapter_contract.plan_missing_core_fields" in blocker_codes
    assert result["summary"]["chapter_plan_contract_count"] == 1

    _reset_db_connection(db)


def test_manuscript_integrity_flags_low_adjacent_event_novelty():
    from web.api.services.manuscript_integrity_audit import (
        ManuscriptIntegrityThresholds,
        audit_manuscript_integrity,
    )

    repeated_event_frame = (
        "案卷红章封存记录外门铜钥名册缺页灯架冷墙审桌回声"
        "林测试发现线索决定停在原处"
    ) * 12
    result = audit_manuscript_integrity(
        [
            {"chapter_number": 1, "title": "第一章 案卷", "content": repeated_event_frame},
            {"chapter_number": 2, "title": "第二章 案卷", "content": repeated_event_frame},
        ],
        ManuscriptIntegrityThresholds(
            min_progress_check_chars=9999,
            repeated_phrase_min_chars=9999,
            adjacent_similarity_threshold=1.1,
            adjacent_event_overlap_threshold=0.5,
            adjacent_new_event_ratio_threshold=0.5,
            adjacent_min_event_tokens=2,
            min_progress_signal_count=5,
        ),
    )
    codes = {issue["code"] for issue in result["issues"]}

    assert "manuscript.low_adjacent_event_novelty" in codes


def test_publish_readiness_blocks_incomplete_and_leaky_novel(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.publish_readiness import evaluate_novel_publish_readiness

    novel_id = _insert_novel(db, target_chapters=2, chapter_length=100)
    bad_content = "以下是生成的内容：```json\n{\"chapter\": 1}\n```"
    _insert_chapter(db, novel_id, 1, bad_content)

    result = evaluate_novel_publish_readiness(novel_id)
    blocker_codes = {issue["code"] for issue in result["issues"] if issue["severity"] == "blocker"}

    assert result["passed"] is False
    assert "progress.incomplete" in blocker_codes
    assert "chapters.missing_numbers" in blocker_codes
    assert "characters.none" in blocker_codes
    assert "chapter.audit.meta_info_leak" in blocker_codes

    _reset_db_connection(db)


def test_publish_readiness_treats_single_power_surge_as_warning(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.publish_readiness import ReadinessOptions, evaluate_novel_publish_readiness

    novel_id = _insert_novel(db, target_chapters=1, chapter_length=100)
    db.execute_query(
        """INSERT INTO characters
           (id, novel_id, name, role, personality, speech_habits, power_level)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, "林枫", "protagonist", "沉稳坚韧", "我会去", "筑基期"),
    )
    content = (
        "林枫握紧剑柄，旧碑灵光涌入经脉，他的气息暴涨，却仍被阵法压回原地。\n"
        "顾青禾提醒他别急，赵砚在远处封住退路。林枫没有追求连续突破，只把灵光压入剑锋，"
        "用一次代价交换撕开阵眼，让众人看见试炼被篡改的证据。"
    )
    _insert_chapter(db, novel_id, 1, content)

    result = evaluate_novel_publish_readiness(
        novel_id,
        ReadinessOptions(require_self_checks=True),
    )
    issue_by_code = {issue["code"]: issue for issue in result["issues"]}

    assert "chapter.audit.ability_multi_jump" not in issue_by_code
    assert issue_by_code["chapter.audit.ability_sudden_jump"]["severity"] == "warning"
    assert "chapter.audit.ability_sudden_jump" not in {
        issue["code"] for issue in result["issues"] if issue["severity"] == "blocker"
    }

    _reset_db_connection(db)


def test_publish_readiness_threshold_description_reflects_options():
    from web.api.services.publish_readiness import ReadinessOptions, describe_readiness_thresholds

    description = describe_readiness_thresholds(
        ReadinessOptions(
            min_progress_pct=80,
            min_overall_health=75,
            min_chapter_word_ratio=0.8,
            max_avg_slop_score=6,
            max_chapter_slop_score=12,
            require_self_checks=True,
        )
    )
    thresholds = {item["name"]: item for item in description["thresholds"]}

    assert description["llm_calls"] is False
    assert thresholds["min_progress_pct"]["value"] == 80
    assert thresholds["min_overall_health"]["value"] == 75
    assert thresholds["min_chapter_word_ratio"]["value"] == 0.8
    assert thresholds["max_avg_slop_score"]["value"] == 6
    assert thresholds["max_chapter_slop_score"]["value"] == 12
    assert thresholds["require_self_checks"]["value"] is True
    assert thresholds["require_self_checks"]["severity"] == "blocker"
    assert description["scoring"]["pass_condition"] == "zero blockers"


def test_publish_readiness_cli_explains_thresholds_without_novel(capsys):
    from scripts.publish_readiness_check import main

    exit_code = main(["--explain-thresholds", "--min-progress", "90"])
    output = capsys.readouterr().out

    assert exit_code == 0
    assert "Publish readiness threshold guide" in output
    assert "min_progress_pct: 90.0" in output


def test_publish_readiness_api_returns_gate_result(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import novels

    novel_id = _insert_novel(db, target_chapters=2, chapter_length=100)
    _insert_character(db, novel_id)
    _insert_chapter(db, novel_id, 1, _clean_content_one())
    _insert_chapter(db, novel_id, 2, _clean_content_two())

    response = novels.get_publish_readiness(novel_id, require_self_checks=True)

    assert response["success"] is True
    assert response["data"]["passed"] is True
    assert response["data"]["summary"]["written_chapters"] == 2

    _reset_db_connection(db)


def test_generation_readiness_combines_local_gates_without_content(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.generation_readiness import build_generation_readiness

    novel_id = _insert_novel(db, target_chapters=4, chapter_length=100)
    _insert_character(db, novel_id)
    manuscript_text = "真实姓名站在山门前，国家领导人四个字只用于触发发布复核。"
    db.execute_query(
        """INSERT INTO chapter_outlines
           (id, novel_id, chapter_number, title, outline)
           VALUES (?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, 1, "第1章", "推进主线"),
    )
    db.execute_query(
        """INSERT INTO chapters
           (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, 1, "第1章", manuscript_text, len(manuscript_text)),
    )

    result = build_generation_readiness(novel_id)
    payload = json.dumps(result, ensure_ascii=False)

    assert result["llm_calls"] is False
    assert result["content_included"] is False
    assert result["secret_values_exposed"] is False
    assert result["provider_preflight"]["status"] == "not_run"
    assert result["summary"]["sections"]["long_chain_regression"] == "ready"
    assert result["summary"]["sections"]["longform_production"] == "not_applicable"
    assert result["long_chain_regression"]["status"] == "ready"
    assert result["long_chain_regression"]["llm_calls"] is False
    assert result["long_chain_regression"]["content_included"] is False
    assert result["longform_production"]["status"] == "not_applicable"
    assert result["self_check"]["status"] == "action_required"
    assert result["publish_compliance"]["status"] in {"blocked", "review"}
    assert result["publish_compliance"]["qidian_issue_count"] >= 1
    assert "run_provider_preflight" in {action["type"] for action in result["actions"]}
    assert manuscript_text not in payload

    _reset_db_connection(db)


def test_generation_readiness_api_returns_metadata_only_payload(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import novels

    novel_id = _insert_novel(db, target_chapters=1, chapter_length=100)
    _insert_character(db, novel_id)
    content = "林测试站在山门前，夜风把衣角吹得猎猎作响。"
    _insert_chapter(db, novel_id, 1, content)

    response = novels.get_generation_readiness(
        novel_id,
        target_chapters=1200,
        chapter_length=2000,
        long_serial_mode=True,
    )
    payload = json.dumps(response, ensure_ascii=False)

    assert response["success"] is True
    assert response["data"]["provider_preflight"]["status"] == "not_run"
    assert response["data"]["llm_calls"] is False
    assert response["data"]["content_included"] is False
    assert response["data"]["long_chain_regression"]["status"] == "ready"
    assert response["data"]["long_chain_regression"]["summary"]["failed_expectation_count"] == 0
    assert response["data"]["run_strategy"]["mode"] == "mega_serial"
    assert response["data"]["run_strategy"]["first_run_chapters"] == 10
    assert response["data"]["run_strategy"]["batch_chapters"] == 30
    assert response["data"]["longform_production"]["mode"] == "mega_serial"
    assert response["data"]["longform_production"]["target_word_goal"] == 10_000_000
    assert response["data"]["longform_production"]["estimated_total_words"] == 2_400_000
    assert response["data"]["longform_production"]["target_word_goal_met"] is False
    assert response["data"]["longform_production"]["status"] == "blocked"
    assert response["data"]["summary"]["sections"]["longform_production"] == "blocked"
    assert "longform.publish_compliance_blocked" in {
        issue["code"] for issue in response["data"]["longform_production"]["issues"]
    }
    assert "adjust_mega_serial_target" in {action["type"] for action in response["data"]["actions"]}
    assert "build_longform_repair_plan" in {action["type"] for action in response["data"]["actions"]}
    assert content not in payload

    _reset_db_connection(db)


def test_longform_repair_plan_maps_blockers_to_safe_repair_items(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.longform_repair_plan import build_longform_repair_plan

    novel_id = _insert_novel(db, target_chapters=5000, chapter_length=2000)
    _insert_character(db, novel_id)
    low_progress = _low_progress_content()
    _insert_chapter(db, novel_id, 1, low_progress)

    plan = build_longform_repair_plan(
        novel_id,
        target_chapters=5000,
        chapter_length=2000,
        long_serial_mode=True,
        limit=10,
    )
    payload = json.dumps(plan, ensure_ascii=False)
    all_items = [
        item
        for batch in plan["repair_batches"]
        for item in batch["items"]
    ]
    issue_codes = {
        code
        for item in all_items
        for code in item["issue_codes"]
    }
    low_progress_item = next(
        item
        for item in all_items
        if "manuscript.low_progress_signal" in item["issue_codes"]
    )

    assert plan["llm_calls"] is False
    assert plan["content_included"] is False
    assert plan["secret_values_exposed"] is False
    assert plan["summary"]["status"] == "blocked"
    assert "manuscript.low_progress_signal" in issue_codes
    assert low_progress_item["repair_type"] == "rewrite_chapter_content"
    assert low_progress_item["requires_llm"] is True
    assert low_progress_item["safe_to_auto_apply"] is False
    assert "complete_blocker_repair_items" in plan["retry_after_repair"]["requires"]
    assert "evidence" not in payload
    assert low_progress not in payload

    _reset_db_connection(db)


def test_longform_repair_plan_api_returns_metadata_only_payload(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import novels

    novel_id = _insert_novel(db, target_chapters=5000, chapter_length=2000)
    _insert_character(db, novel_id)
    content = _low_progress_content()
    _insert_chapter(db, novel_id, 1, content)

    response = novels.get_longform_repair_plan(
        novel_id,
        target_chapters=5000,
        chapter_length=2000,
        long_serial_mode=True,
        limit=10,
    )
    payload = json.dumps(response, ensure_ascii=False)

    assert response["success"] is True
    assert response["data"]["llm_calls"] is False
    assert response["data"]["content_included"] is False
    assert response["data"]["summary"]["blocker_items"] >= 1
    assert any(
        batch["name"] == "structure_blockers"
        for batch in response["data"]["repair_batches"]
    )
    assert any(
        action["type"] == "rerun_generation_readiness"
        for action in response["data"]["actions"]
    )
    assert "evidence" not in payload
    assert content not in payload

    _reset_db_connection(db)


def _mark_chapter_self_check_low_score(db, novel_id, chapter_number=1, score=10):
    db.execute_query(
        """UPDATE chapter_self_checks
           SET check_result = ?, overall_rating = ?
           WHERE novel_id = ? AND chapter_number = ?""",
        (
            json.dumps({"overall_score": score, "fail_count": 2}, ensure_ascii=False),
            "bad",
            novel_id,
            chapter_number,
        ),
    )


def test_longform_repair_execution_queue_is_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.longform_repair_executor import build_longform_repair_execution_queue

    novel_id = _insert_novel(db, target_chapters=5000, chapter_length=2000)
    _insert_character(db, novel_id)
    content = _low_progress_content()
    _insert_chapter(db, novel_id, 1, content)
    _mark_chapter_self_check_low_score(db, novel_id, chapter_number=1)

    queue = build_longform_repair_execution_queue(
        novel_id,
        target_chapters=5000,
        chapter_length=2000,
        long_serial_mode=True,
        limit=10,
        revision_limit=1,
    )
    payload = json.dumps(queue, ensure_ascii=False)
    step_types = {step["type"] for step in queue["steps"]}

    assert queue["dry_run"] is True
    assert queue["llm_calls"] is False
    assert queue["content_included"] is False
    assert "complete_manual_repairs" in step_types
    assert "prepare_low_score_revision_batch" in step_types
    assert "rerun_generation_readiness" in step_types
    assert "rerun_publish_readiness" in step_types
    assert "evidence" not in payload
    assert content not in payload

    _reset_db_connection(db)


def test_longform_repair_execution_rejects_llm_without_confirmation(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.longform_repair_executor import execute_longform_repair_queue

    novel_id = _insert_novel(db, target_chapters=5000, chapter_length=2000)
    _insert_character(db, novel_id)
    _insert_chapter(db, novel_id, 1, _low_progress_content())
    _mark_chapter_self_check_low_score(db, novel_id, chapter_number=1)

    with pytest.raises(ValueError) as exc_info:
        asyncio.run(
            execute_longform_repair_queue(
                novel_id,
                start_revision_batch=True,
                confirm_llm=False,
            )
        )

    assert "confirm_llm" in str(exc_info.value)

    _reset_db_connection(db)


def test_longform_repair_execution_schedules_revision_batch_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.longform_repair_executor import execute_longform_repair_queue

    novel_id = _insert_novel(db, target_chapters=5000, chapter_length=2000)
    _insert_character(db, novel_id)
    content = _low_progress_content()
    _insert_chapter(db, novel_id, 1, content)
    _mark_chapter_self_check_low_score(db, novel_id, chapter_number=1)
    scheduled = []

    result = asyncio.run(
        execute_longform_repair_queue(
            novel_id,
            run_local_gates=False,
            start_revision_batch=True,
            confirm_llm=True,
            revision_limit=1,
            max_llm_calls=2,
            schedule_revision_batch=lambda batch_id: scheduled.append(batch_id) or True,
        )
    )
    payload = json.dumps(result, ensure_ascii=False)
    revision_step = next(
        step
        for step in result["executed_steps"]
        if step["type"] == "prepare_low_score_revision_batch"
    )

    assert scheduled == [revision_step["result"]["batch_id"]]
    assert revision_step["status"] == "scheduled"
    assert revision_step["result"]["rollback_available_after_apply"] is True
    assert result["content_included"] is False
    assert content not in payload

    _reset_db_connection(db)


def test_longform_repair_execution_retry_batch_requires_gate_and_confirmation(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.longform_repair_executor import execute_longform_repair_queue

    novel_id = _insert_novel(db, target_chapters=2, chapter_length=100)
    _insert_character(db, novel_id)
    _insert_chapter(db, novel_id, 1, _clean_content_one())
    _insert_chapter(db, novel_id, 2, _clean_content_two())
    calls = []

    async def fake_retry_runner(batch_id):
        calls.append(batch_id)
        return {"batch_id": batch_id, "status": "pending"}

    with pytest.raises(ValueError) as exc_info:
        asyncio.run(
            execute_longform_repair_queue(
                novel_id,
                run_local_gates=False,
                retry_batch_id="batch-1",
                confirm_retry_batch=False,
                retry_failed_batch_runner=fake_retry_runner,
            )
        )
    assert "confirm_retry_batch" in str(exc_info.value)

    result = asyncio.run(
        execute_longform_repair_queue(
            novel_id,
            run_local_gates=False,
            retry_batch_id="batch-1",
            confirm_retry_batch=True,
            retry_failed_batch_runner=fake_retry_runner,
        )
    )

    assert calls == ["batch-1"]
    assert result["executed_steps"][0]["type"] == "retry_failed_generation_batch"
    assert result["executed_steps"][0]["status"] == "completed"
    assert result["content_included"] is False

    _reset_db_connection(db)


def test_longform_repair_execution_api_preview_and_confirmation_guard(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from fastapi import HTTPException
    from web.api.routes import novels

    novel_id = _insert_novel(db, target_chapters=5000, chapter_length=2000)
    _insert_character(db, novel_id)
    _insert_chapter(db, novel_id, 1, _low_progress_content())
    _mark_chapter_self_check_low_score(db, novel_id, chapter_number=1)

    preview = novels.get_longform_repair_execution_queue(
        novel_id,
        target_chapters=5000,
        chapter_length=2000,
        long_serial_mode=True,
        limit=10,
        revision_limit=1,
    )
    assert preview["success"] is True
    assert preview["data"]["dry_run"] is True
    assert preview["data"]["content_included"] is False

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(
            novels.execute_longform_repair_execution(
                novel_id,
                novels.LongformRepairExecutionRequest(
                    start_revision_batch=True,
                    confirm_llm=False,
                ),
            )
        )
    assert exc_info.value.status_code == 400
    assert "confirm_llm" in str(exc_info.value.detail)

    _reset_db_connection(db)


def test_longform_run_create_and_status_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.longform_run_orchestrator import (
        build_longform_run_status,
        create_longform_run,
        list_longform_runs,
    )

    novel_id = _insert_novel(db, target_chapters=5000, chapter_length=2000)
    _insert_character(db, novel_id)

    run = create_longform_run(
        novel_id,
        target_chapters=5000,
        chapter_length=2000,
        long_serial_mode=True,
        smoke_chapters=3,
        stable_batch_chapters=30,
    )
    status = build_longform_run_status(run["run_id"])
    runs = list_longform_runs(novel_id)
    payload = json.dumps(status, ensure_ascii=False)

    assert run["status"] == "pending"
    assert run["phase"] == "created"
    assert run["policy"]["requires_explicit_generation_confirmation"] is True
    assert runs[0]["run_id"] == run["run_id"]
    assert status["llm_calls"] is False
    assert status["content_included"] is False
    assert status["secret_values_exposed"] is False
    assert status["run"]["content_included"] is False
    assert status["readiness"]["content_included"] is False
    assert "林测试站在山门前" not in payload
    assert "evidence" not in payload
    assert "prompt" not in payload

    _reset_db_connection(db)


def test_longform_run_advance_blocks_without_repair_confirmation(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.longform_run_orchestrator import (
        advance_longform_run,
        create_longform_run,
        get_longform_run,
    )

    novel_id = _insert_novel(db, target_chapters=5000, chapter_length=2000)
    _insert_character(db, novel_id)
    content = _low_progress_content()
    _insert_chapter(db, novel_id, 1, content)
    _mark_chapter_self_check_low_score(db, novel_id, chapter_number=1)
    run = create_longform_run(
        novel_id,
        target_chapters=5000,
        chapter_length=2000,
        long_serial_mode=True,
    )

    result = asyncio.run(advance_longform_run(run["run_id"]))
    payload = json.dumps(result, ensure_ascii=False)
    updated = get_longform_run(run["run_id"])

    assert result["advance_result"]["status"] == "blocked"
    assert result["advance_result"]["llm_calls"] is False
    assert result["repair_queue"]["dry_run"] is True
    assert result["repair_queue"]["content_included"] is False
    assert updated["status"] == "blocked"
    assert updated["phase"] == "repair_required"
    assert content not in payload
    assert "evidence" not in payload

    _reset_db_connection(db)


def _longform_run_ready_payload(
    novel_id,
    *,
    target_chapters=10,
    written_chapters=0,
    remaining_chapters=None,
):
    if remaining_chapters is None:
        remaining_chapters = max(target_chapters - written_chapters, 0)
    start_chapter = min(written_chapters + 1, target_chapters)
    smoke_end = min(start_chapter + 2, target_chapters)
    trial_end = min(start_chapter + 6, target_chapters)
    return {
        "novel_id": novel_id,
        "llm_calls": False,
        "content_included": False,
        "secret_values_exposed": False,
        "summary": {
            "local_status": "ready",
            "sections": {
                "self_check": "ready",
                "story_scale_health": "ready",
                "publish_compliance": "ready",
                "long_chain_regression": "ready",
                "longform_production": "not_applicable",
            },
        },
        "longform_production": {
            "status": "not_applicable",
            "local_go": True,
            "blocker_count": 0,
            "warning_count": 0,
        },
        "run_strategy": {
            "total_chapters": target_chapters,
            "written_chapters": written_chapters,
            "remaining_chapters": remaining_chapters,
            "chapter_length": 100,
            "batch_chapters": 5,
            "checkpoint_interval_chapters": 1,
            "executable_runs": [
                {
                    "type": "smoke",
                    "label": "测试烟测",
                    "start_chapter": start_chapter,
                    "end_chapter": smoke_end,
                    "chapter_count": max(smoke_end - start_chapter + 1, 1),
                    "chapter_length": 100,
                    "checkpoint_interval": 1,
                    "long_serial_mode": False,
                    "content_included": False,
                    "llm_calls": False,
                },
                {
                    "type": "trial",
                    "label": "测试试跑",
                    "start_chapter": start_chapter,
                    "end_chapter": trial_end,
                    "chapter_count": max(trial_end - start_chapter + 1, 1),
                    "chapter_length": 100,
                    "checkpoint_interval": 1,
                    "long_serial_mode": False,
                    "content_included": False,
                    "llm_calls": False,
                },
            ],
        },
    }


def test_longform_run_advance_creates_pending_generation_batch_after_confirmation(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import longform_run_orchestrator
    from web.api.services.generation_batch_store import GenerationBatchStore

    novel_id = _insert_novel(db, target_chapters=10, chapter_length=100)
    _insert_character(db, novel_id)

    def fake_readiness(*args, **kwargs):
        return {
            "novel_id": novel_id,
            "llm_calls": False,
            "content_included": False,
            "secret_values_exposed": False,
            "summary": {
                "local_status": "ready",
                "sections": {
                    "self_check": "ready",
                    "story_scale_health": "ready",
                    "publish_compliance": "ready",
                    "long_chain_regression": "ready",
                    "longform_production": "not_applicable",
                },
            },
            "longform_production": {
                "status": "not_applicable",
                "local_go": True,
                "blocker_count": 0,
                "warning_count": 0,
            },
            "run_strategy": {
                "written_chapters": 0,
                "remaining_chapters": 10,
                "chapter_length": 100,
                "batch_chapters": 5,
                "checkpoint_interval_chapters": 1,
                "executable_runs": [
                    {
                        "type": "smoke",
                        "label": "测试烟测",
                        "start_chapter": 1,
                        "end_chapter": 3,
                        "chapter_count": 3,
                        "chapter_length": 100,
                        "checkpoint_interval": 1,
                        "long_serial_mode": False,
                        "content_included": False,
                        "llm_calls": False,
                    }
                ],
            },
        }

    monkeypatch.setattr(longform_run_orchestrator, "build_generation_readiness", fake_readiness)
    run = longform_run_orchestrator.create_longform_run(
        novel_id,
        target_chapters=10,
        chapter_length=100,
        long_serial_mode=False,
    )

    result = asyncio.run(
        longform_run_orchestrator.advance_longform_run(
            run["run_id"],
            confirm_start_generation=True,
            auto_start_batch=False,
        )
    )
    updated = longform_run_orchestrator.get_longform_run(run["run_id"])
    store = GenerationBatchStore()
    batch = store.get_batch(result["created_batch"]["batch_id"])
    items = store.list_items(result["created_batch"]["batch_id"])

    assert result["advance_result"]["status"] == "batch_created"
    assert result["advance_result"]["llm_calls"] is False
    assert updated["status"] == "waiting_batch_start"
    assert updated["phase"] == "smoke_batch_created"
    assert batch["status"] == "pending"
    assert batch["metadata"]["source"] == "longform_run_orchestrator"
    assert batch["metadata"]["run_phase"] == "smoke"
    assert items[0]["config"]["total_chapters"] == 3
    assert items[0]["config"]["chapter_length"] == 100
    assert items[0]["config"]["runtime_integrity_check_interval"] == 1
    assert items[0]["config"]["metadata_only"] is True

    _reset_db_connection(db)


def test_longform_run_blocks_after_failed_terminal_batch(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import longform_run_orchestrator
    from web.api.services.generation_batch_store import GenerationBatchStore

    novel_id = _insert_novel(db, target_chapters=10, chapter_length=100)
    _insert_character(db, novel_id)

    monkeypatch.setattr(
        longform_run_orchestrator,
        "build_generation_readiness",
        lambda *args, **kwargs: _longform_run_ready_payload(novel_id),
    )
    run = longform_run_orchestrator.create_longform_run(
        novel_id,
        target_chapters=10,
        chapter_length=100,
        long_serial_mode=False,
    )
    created = asyncio.run(
        longform_run_orchestrator.advance_longform_run(
            run["run_id"],
            confirm_start_generation=True,
        )
    )
    store = GenerationBatchStore()
    batch_id = created["created_batch"]["batch_id"]
    item = store.list_items(batch_id)[0]
    store.update_item_status(item["item_id"], "failed", error_summary="测试失败")
    store.update_batch_status(batch_id, "failed", error_summary="测试失败")

    result = asyncio.run(
        longform_run_orchestrator.advance_longform_run(
            run["run_id"],
            confirm_start_generation=True,
        )
    )
    updated = longform_run_orchestrator.get_longform_run(run["run_id"])

    assert result["advance_result"]["status"] == "blocked"
    assert result["advance_result"]["reason"] == "terminal_batch_requires_recovery"
    assert result["advance_result"]["batch_status"] == "failed"
    assert result["next_action"]["type"] == "batch_recovery_required"
    assert updated["status"] == "blocked"
    assert updated["phase"] == "batch_failed"
    assert "需先执行修复/重试恢复" in updated["error_summary"]

    _reset_db_connection(db)


def test_longform_run_marks_completed_when_target_done_after_batch(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import longform_run_orchestrator
    from web.api.services.generation_batch_store import GenerationBatchStore

    novel_id = _insert_novel(db, target_chapters=3, chapter_length=100)
    _insert_character(db, novel_id)
    readiness_state = {"written": 0}

    def fake_readiness(*args, **kwargs):
        return _longform_run_ready_payload(
            novel_id,
            target_chapters=3,
            written_chapters=readiness_state["written"],
            remaining_chapters=max(3 - readiness_state["written"], 0),
        )

    monkeypatch.setattr(longform_run_orchestrator, "build_generation_readiness", fake_readiness)
    run = longform_run_orchestrator.create_longform_run(
        novel_id,
        target_chapters=3,
        chapter_length=100,
        long_serial_mode=False,
    )
    created = asyncio.run(
        longform_run_orchestrator.advance_longform_run(
            run["run_id"],
            confirm_start_generation=True,
        )
    )
    store = GenerationBatchStore()
    batch_id = created["created_batch"]["batch_id"]
    store.update_batch_status(batch_id, "completed")
    readiness_state["written"] = 3

    result = asyncio.run(longform_run_orchestrator.advance_longform_run(run["run_id"]))
    updated = longform_run_orchestrator.get_longform_run(run["run_id"])

    assert result["advance_result"]["status"] == "completed"
    assert result["advance_result"]["reason"] == "target_completed"
    assert result["next_action"]["type"] == "run_completed"
    assert updated["status"] == "completed"
    assert updated["phase"] == "completed"
    assert updated["completed_at"]

    _reset_db_connection(db)


def test_longform_run_creates_next_batch_after_completed_terminal_batch(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import longform_run_orchestrator
    from web.api.services.generation_batch_store import GenerationBatchStore

    novel_id = _insert_novel(db, target_chapters=10, chapter_length=100)
    _insert_character(db, novel_id)
    readiness_state = {"written": 0}

    def fake_readiness(*args, **kwargs):
        return _longform_run_ready_payload(
            novel_id,
            target_chapters=10,
            written_chapters=readiness_state["written"],
            remaining_chapters=max(10 - readiness_state["written"], 0),
        )

    monkeypatch.setattr(longform_run_orchestrator, "build_generation_readiness", fake_readiness)
    run = longform_run_orchestrator.create_longform_run(
        novel_id,
        target_chapters=10,
        chapter_length=100,
        long_serial_mode=False,
    )
    first = asyncio.run(
        longform_run_orchestrator.advance_longform_run(
            run["run_id"],
            confirm_start_generation=True,
        )
    )
    store = GenerationBatchStore()
    first_batch_id = first["created_batch"]["batch_id"]
    store.update_batch_status(first_batch_id, "completed")
    readiness_state["written"] = 3

    second = asyncio.run(
        longform_run_orchestrator.advance_longform_run(
            run["run_id"],
            confirm_start_generation=True,
        )
    )
    updated = longform_run_orchestrator.get_longform_run(run["run_id"])

    assert second["advance_result"]["status"] == "batch_created"
    assert second["created_batch"]["batch_id"] != first_batch_id
    assert second["created_batch"]["run_phase"] == "trial"
    assert second["created_batch"]["config"]["start_chapter"] == 4
    assert second["created_batch"]["config"]["end_chapter"] == 10
    assert updated["status"] == "waiting_batch_start"
    assert updated["phase"] == "trial_batch_created"

    _reset_db_connection(db)


def test_longform_run_reconcile_waits_for_next_batch_without_creating_it(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import longform_run_orchestrator
    from web.api.services.generation_batch_store import GenerationBatchStore

    novel_id = _insert_novel(db, target_chapters=10, chapter_length=100)
    _insert_character(db, novel_id)
    readiness_state = {"written": 0}

    def fake_readiness(*args, **kwargs):
        return _longform_run_ready_payload(
            novel_id,
            target_chapters=10,
            written_chapters=readiness_state["written"],
            remaining_chapters=max(10 - readiness_state["written"], 0),
        )

    monkeypatch.setattr(longform_run_orchestrator, "build_generation_readiness", fake_readiness)
    run = longform_run_orchestrator.create_longform_run(
        novel_id,
        target_chapters=10,
        chapter_length=100,
        long_serial_mode=False,
    )
    first = asyncio.run(
        longform_run_orchestrator.advance_longform_run(
            run["run_id"],
            confirm_start_generation=True,
        )
    )
    store = GenerationBatchStore()
    first_batch_id = first["created_batch"]["batch_id"]
    store.update_batch_status(first_batch_id, "completed")
    readiness_state["written"] = 3

    result = longform_run_orchestrator.reconcile_longform_run(run["run_id"])
    batches = store.list_batches()

    assert result["status"] == "waiting_confirmation"
    assert result["reason"] == "ready_for_next_batch"
    assert result["changed"] is True
    assert result["run"]["status"] == "waiting_confirmation"
    assert result["run"]["phase"] == "ready_to_start_batch"
    assert result["latest_batch"]["batch_id"] == first_batch_id
    assert [batch["batch_id"] for batch in batches] == [first_batch_id]

    _reset_db_connection(db)


def test_longform_run_sweep_updates_terminal_runs_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import longform_run_orchestrator
    from web.api.services.generation_batch_store import GenerationBatchStore

    novel_a = _insert_novel(db, target_chapters=10, chapter_length=100)
    _insert_character(db, novel_a)
    novel_b = _insert_novel(db, target_chapters=10, chapter_length=100)
    _insert_character(db, novel_b)

    monkeypatch.setattr(
        longform_run_orchestrator,
        "build_generation_readiness",
        lambda novel_id, *args, **kwargs: _longform_run_ready_payload(novel_id),
    )
    run_a = longform_run_orchestrator.create_longform_run(
        novel_a,
        target_chapters=10,
        chapter_length=100,
        long_serial_mode=False,
    )
    run_b = longform_run_orchestrator.create_longform_run(
        novel_b,
        target_chapters=10,
        chapter_length=100,
        long_serial_mode=False,
    )
    first_a = asyncio.run(
        longform_run_orchestrator.advance_longform_run(
            run_a["run_id"],
            confirm_start_generation=True,
        )
    )
    first_b = asyncio.run(
        longform_run_orchestrator.advance_longform_run(
            run_b["run_id"],
            confirm_start_generation=True,
        )
    )
    store = GenerationBatchStore()
    batch_a = first_a["created_batch"]["batch_id"]
    batch_b = first_b["created_batch"]["batch_id"]
    store.update_batch_status(batch_a, "completed")
    store.update_batch_status(batch_b, "failed", error_summary="测试失败")

    result = longform_run_orchestrator.sweep_longform_runs(limit=10)
    payload = json.dumps(result, ensure_ascii=False)
    runs_by_id = {item["run_id"]: item["run"] for item in result["results"]}

    assert result["llm_calls"] is False
    assert result["content_included"] is False
    assert result["scanned_count"] == 2
    assert result["changed_count"] == 2
    assert runs_by_id[run_a["run_id"]]["status"] == "waiting_confirmation"
    assert runs_by_id[run_b["run_id"]]["status"] == "blocked"
    assert "content" in payload
    assert "林测试站在山门前" not in payload

    _reset_db_connection(db)


def test_longform_run_sweep_api_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import novels
    from web.api.services import longform_run_orchestrator

    novel_id = _insert_novel(db, target_chapters=10, chapter_length=100)
    _insert_character(db, novel_id)
    monkeypatch.setattr(
        longform_run_orchestrator,
        "build_generation_readiness",
        lambda *args, **kwargs: _longform_run_ready_payload(novel_id),
    )
    longform_run_orchestrator.create_longform_run(
        novel_id,
        target_chapters=10,
        chapter_length=100,
        long_serial_mode=False,
    )

    response = novels.sweep_all_longform_runs(limit=10)

    assert response["success"] is True
    assert response["data"]["llm_calls"] is False
    assert response["data"]["content_included"] is False
    assert response["data"]["changed_count"] == 1

    _reset_db_connection(db)


def test_longform_run_api_create_and_list(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import novels

    novel_id = _insert_novel(db, target_chapters=5000, chapter_length=2000)
    _insert_character(db, novel_id)

    created = asyncio.run(
        novels.create_novel_longform_run(
            novel_id,
            novels.LongformRunCreateRequest(
                target_chapters=5000,
                chapter_length=2000,
                long_serial_mode=True,
            ),
        )
    )
    listed = novels.list_novel_longform_runs(novel_id)

    assert created["success"] is True
    assert created["data"]["llm_calls"] is False
    assert created["data"]["content_included"] is False
    assert listed["success"] is True
    assert listed["data"]["content_included"] is False
    assert listed["data"]["runs"][0]["run_id"] == created["data"]["run_id"]

    _reset_db_connection(db)


def test_generation_readiness_reports_true_10m_longform_quality_loop(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.generation_readiness import build_generation_readiness

    novel_id = _insert_novel(db, target_chapters=5000, chapter_length=2000)
    _insert_character(db, novel_id)

    result = build_generation_readiness(
        novel_id,
        target_chapters=5000,
        chapter_length=2000,
        long_serial_mode=True,
    )
    payload = json.dumps(result, ensure_ascii=False)
    longform = result["longform_production"]

    assert result["llm_calls"] is False
    assert result["content_included"] is False
    assert longform["mode"] == "mega_serial"
    assert longform["estimated_total_words"] == 10_000_000
    assert longform["target_word_goal_met"] is True
    assert longform["status"] == "action_required"
    assert longform["local_go"] is False
    assert "longform.stage_health_due" in {issue["code"] for issue in longform["issues"]}
    assert longform["gates"][0]["name"] == "target_scale"
    assert {step["name"] for step in longform["quality_loop"]} >= {
        "provider_preflight",
        "smoke",
        "trial",
        "stable_batch",
        "stage_gate",
        "recovery_drill",
    }
    assert "林测试站在山门前" not in payload

    _reset_db_connection(db)


def test_generation_readiness_blocks_when_long_chain_regression_fails(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import generation_readiness

    novel_id = _insert_novel(db, target_chapters=3, chapter_length=100)

    monkeypatch.setattr(
        generation_readiness,
        "run_long_chain_regression_suite",
        lambda: {
            "passed": False,
            "llm_calls": False,
            "content_included": False,
            "summary": {
                "case_count": 1,
                "failed_expectation_count": 1,
                "blocker_count": 1,
                "warning_count": 0,
            },
            "cases": [
                {
                    "case_id": "title_loop_after_40_100",
                    "expectation_met": False,
                    "observed_codes": [],
                    "missing_expected_codes": ["manuscript.repeated_title_core"],
                }
            ],
        },
    )

    result = generation_readiness.build_generation_readiness(novel_id)
    payload = json.dumps(result, ensure_ascii=False)

    assert result["summary"]["local_status"] == "blocked"
    assert result["summary"]["sections"]["long_chain_regression"] == "blocked"
    assert result["summary"]["sections"]["longform_production"] == "not_applicable"
    assert result["long_chain_regression"]["status"] == "blocked"
    assert result["long_chain_regression"]["failed_expectation_count"] == 1
    assert "run_long_chain_regression" in {action["type"] for action in result["actions"]}
    assert "林测试走进山门" not in payload

    _reset_db_connection(db)


def test_generation_readiness_longform_blocks_when_long_chain_regression_fails(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import generation_readiness

    novel_id = _insert_novel(db, target_chapters=5000, chapter_length=2000)
    _insert_character(db, novel_id)

    monkeypatch.setattr(
        generation_readiness,
        "run_long_chain_regression_suite",
        lambda: {
            "passed": False,
            "llm_calls": False,
            "content_included": False,
            "summary": {
                "case_count": 1,
                "failed_expectation_count": 1,
                "blocker_count": 1,
                "warning_count": 0,
            },
            "cases": [
                {
                    "case_id": "body_loop_after_40_100",
                    "expectation_met": False,
                    "observed_codes": [],
                    "missing_expected_codes": ["manuscript.duplicate_content"],
                }
            ],
        },
    )

    result = generation_readiness.build_generation_readiness(
        novel_id,
        target_chapters=5000,
        chapter_length=2000,
        long_serial_mode=True,
    )

    assert result["summary"]["local_status"] == "blocked"
    assert result["summary"]["sections"]["longform_production"] == "blocked"
    assert result["longform_production"]["status"] == "blocked"
    assert result["longform_production"]["blocker_count"] == 1
    assert "review_longform_production_gate" in {action["type"] for action in result["actions"]}
    assert "build_longform_repair_plan" in {action["type"] for action in result["actions"]}

    _reset_db_connection(db)


def test_publish_calibration_record_and_report_omit_manuscript_content(tmp_path, monkeypatch, capsys):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from scripts.publish_calibration_report import main as calibration_report_main
    from web.api.routes import novels

    novel_id = _insert_novel(db, target_chapters=2, chapter_length=100)
    _insert_character(db, novel_id)
    _insert_chapter(db, novel_id, 1, _clean_content_one())
    _insert_chapter(db, novel_id, 2, _clean_content_two())

    response = novels.create_publish_calibration(
        novel_id,
        novels.PublishCalibrationCreate(
            manual_verdict="needs_edit",
            issue_tags=["节奏慢", "结尾钩子不足"],
            notes="需要补强第二章冲突，不粘贴正文。",
            reviewer="manual-check",
        ),
    )

    assert response["success"] is True
    assert response["data"]["manual_verdict"] == "needs_edit"
    assert response["data"]["readiness_score"] > 0
    assert all("evidence" not in issue for issue in response["data"]["readiness_snapshot"]["issues"])

    list_response = novels.get_publish_calibrations(novel_id)
    assert len(list_response["data"]) == 1
    assert list_response["data"][0]["issue_tags"] == ["节奏慢", "结尾钩子不足"]

    report_response = novels.get_publish_calibration_report(novel_id)
    assert report_response["data"]["content_included"] is False
    assert report_response["data"]["agreement"]["auto_pass_manual_needs_edit"] == 1
    assert report_response["data"]["threshold_advice"]

    exit_code = calibration_report_main(["--novel-id", novel_id, "--json"])
    output = capsys.readouterr().out
    report = json.loads(output)

    assert exit_code == 0
    assert report["content_included"] is False
    assert report["total_records"] == 1
    assert report["agreement"]["auto_pass_manual_needs_edit"] == 1
    assert report["threshold_advice"]
    assert "林测试站在山门前" not in output
    assert "节奏慢" in output

    _reset_db_connection(db)


def test_publish_manual_review_plan_recommends_samples_and_tags(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import novels

    novel_id = _insert_novel(db, target_chapters=3, chapter_length=120)
    _insert_character(db, novel_id)
    _insert_chapter(db, novel_id, 1, _clean_content_one())
    _insert_chapter(db, novel_id, 2, _clean_content_two())
    _insert_chapter(db, novel_id, 3, "短章。")

    response = novels.get_publish_manual_review_plan(novel_id)
    data = response["data"]
    report_text = json.dumps(data, ensure_ascii=False)

    assert response["success"] is True
    assert data["llm_calls"] is False
    assert data["content_included"] is False
    assert data["summary"]["sample_count"] >= 3
    assert any(item["chapter_number"] == 3 for item in data["sample_chapters"])
    assert "章节偏短" in data["recommended_tags"]
    assert "林测试站在山门前" not in report_text

    _reset_db_connection(db)


def test_publish_ready_export_returns_content_after_gate_passes(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import novels

    novel_id = _insert_novel(db, target_chapters=2, chapter_length=100)
    _insert_character(db, novel_id)
    _insert_chapter(db, novel_id, 1, _clean_content_one())
    _insert_chapter(db, novel_id, 2, _clean_content_two())

    response = novels.get_publish_ready_export(novel_id, format="txt", require_self_checks=True)

    assert response["success"] is True
    assert response["data"]["ready"] is True
    assert response["data"]["readiness"]["passed"] is True
    assert response["data"]["export"]["format"] == "txt"
    assert response["data"]["export"]["filename"].endswith(".txt")
    assert "发布门槛测试" in response["data"]["export"]["content"]
    assert response["data"]["export"]["metadata"]["total_chapters"] == 2

    _reset_db_connection(db)


def test_publish_ready_export_blocks_content_when_gate_fails(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import novels

    novel_id = _insert_novel(db, target_chapters=2, chapter_length=100)
    _insert_chapter(db, novel_id, 1, "以下是生成的内容：```json\n{\"chapter\": 1}\n```")

    response = novels.get_publish_ready_export(novel_id, format="txt")

    assert response["success"] is True
    assert response["data"]["ready"] is False
    assert response["data"]["export"] is None
    assert response["data"]["readiness"]["passed"] is False
    assert any(issue["severity"] == "blocker" for issue in response["data"]["readiness"]["issues"])

    _reset_db_connection(db)


def test_publish_readiness_threshold_api_uses_query_options():
    from web.api.routes import novels

    response = novels.get_publish_readiness_thresholds(min_progress_pct=80, require_self_checks=True)
    thresholds = {item["name"]: item for item in response["data"]["thresholds"]}

    assert response["success"] is True
    assert response["data"]["llm_calls"] is False
    assert thresholds["min_progress_pct"]["value"] == 80
    assert thresholds["require_self_checks"]["severity"] == "blocker"
