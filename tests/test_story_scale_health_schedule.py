from web.api.services.story_scale_health_schedule import build_story_scale_health_schedule


def test_short_form_final_stage_is_due_every_chapter():
    result = build_story_scale_health_schedule(
        current_chapter=10,
        total_chapters=12,
    )

    assert result["mode"] == "short_form"
    assert result["due_now"] is True
    assert result["check_type"] == "终局/收束体检"
    assert "闭环" in " ".join(result["checklist"])


def test_medium_form_uses_ten_chapter_cadence():
    result = build_story_scale_health_schedule(
        current_chapter=40,
        total_chapters=120,
    )

    assert result["mode"] == "medium_form"
    assert result["due_now"] is True
    assert result["next_check_chapter"] > 40
    assert "每 10 章" in result["cadence_label"]


def test_long_form_volume_boundary_is_due():
    result = build_story_scale_health_schedule(
        current_chapter=80,
        total_chapters=500,
        volumes=[{"start_chapter": 51, "end_chapter": 80}],
    )

    assert result["mode"] == "long_form"
    assert result["due_now"] is True
    assert result["check_type"] == "卷尾体检"


def test_mega_serial_has_high_risk_due_check():
    result = build_story_scale_health_schedule(
        current_chapter=100,
        total_chapters=3334,
        long_serial_mode=True,
    )

    assert result["mode"] == "mega_serial"
    assert result["due_now"] is True
    assert result["risk_level"] == "high"
    assert "伏笔台账" in " ".join(result["checklist"])
