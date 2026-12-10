from web.api.services.generation_run_strategy import build_generation_run_strategy


def test_generation_run_strategy_scales_short_medium_long_and_mega():
    short = build_generation_run_strategy(total_chapters=60, written_chapters=0, chapter_length=3000)
    medium = build_generation_run_strategy(total_chapters=120, written_chapters=10, chapter_length=3000)
    long = build_generation_run_strategy(total_chapters=500, written_chapters=100, chapter_length=3000)
    mega = build_generation_run_strategy(
        total_chapters=5000,
        written_chapters=0,
        chapter_length=2000,
        long_serial_mode=True,
    )

    assert short["mode"] == "short_form"
    assert short["first_run_chapters"] == 3
    assert medium["mode"] == "medium_form"
    assert medium["batch_chapters"] == 15
    assert long["mode"] == "long_form"
    assert long["manual_review_every_chapters"] == 25
    assert mega["mode"] == "mega_serial"
    assert mega["estimated_total_words"] == 10_000_000
    assert mega["first_run_chapters"] == 10
    assert mega["batch_chapters"] == 30
    assert mega["checkpoint_interval_chapters"] == 5
    assert mega["max_consecutive_failures"] == 1
    assert any(step["name"] == "mega_recovery_drill" for step in mega["steps"])
    assert mega["executable_runs"][0]["type"] == "smoke"
    assert mega["executable_runs"][0]["start_chapter"] == 1
    assert mega["executable_runs"][0]["end_chapter"] == 3
    assert mega["executable_runs"][1]["type"] == "trial"
    assert mega["executable_runs"][1]["end_chapter"] == 10
    assert mega["executable_runs"][1]["total_chapters"] == 10


def test_generation_run_strategy_never_exposes_content_or_calls_llm():
    strategy = build_generation_run_strategy(total_chapters=5, written_chapters=4, chapter_length=1000)

    assert strategy["remaining_chapters"] == 1
    assert strategy["first_run_chapters"] == 1
    assert strategy["batch_chapters"] == 1
    assert strategy["safeguards"]["content_included"] is False
    assert strategy["safeguards"]["llm_calls"] is False
    assert strategy["executable_runs"][0]["start_chapter"] == 5
    assert strategy["executable_runs"][0]["end_chapter"] == 5
