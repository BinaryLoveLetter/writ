from web.api.services.observation_case_outline import (
    OBSERVATION_CASE_TITLES,
    build_observation_case_outline_preset,
    observation_case_outline_markdown,
)


def test_observation_case_outline_preset_has_210_cases():
    outlines = build_observation_case_outline_preset()

    assert len(outlines) == 210
    assert all(len(titles) == 30 for titles in OBSERVATION_CASE_TITLES.values())
    assert outlines[0]["chapter_number"] == 1
    assert outlines[0]["title"] == "抢走橡皮的那一刻没人觉得自己错了"
    assert outlines[0]["volume_number"] == 1
    assert outlines[29]["chapter_number"] == 30
    assert outlines[29]["title"] == "童年没有平等竞争"
    assert outlines[30]["chapter_number"] == 31
    assert outlines[30]["volume_title"] == "青碎"
    assert outlines[149]["chapter_number"] == 150
    assert outlines[149]["title"] == "平衡被打破"
    assert outlines[150]["chapter_number"] == 151
    assert outlines[150]["volume_title"] == "钝锋"
    assert outlines[209]["chapter_number"] == 210
    assert outlines[209]["title"] == "万物归寂"


def test_observation_case_outline_text_is_import_ready():
    first = build_observation_case_outline_preset()[0]

    assert "卷名：稚隅" in first["outline"]
    assert "本篇标题：抢走橡皮的那一刻没人觉得自己错了" in first["outline"]
    assert "不把合成案例宣称为可核验真事" in first["outline"]
    assert first["word_count_target"] == 3000


def test_observation_case_outline_markdown_contains_all_volumes():
    markdown = observation_case_outline_markdown()

    assert "# 《持刃观生》观察录 210 篇案例目录" in markdown
    assert "## 卷1｜稚隅" in markdown
    assert "## 卷7｜归寂" in markdown
    assert "210. 万物归寂" in markdown
