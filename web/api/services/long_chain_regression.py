"""长链路固定样本回归套件。

本模块不调用 LLM，不读取外部资源，不把样本文本放进返回值。
用途是用确定性 30/100 章干跑样本验证稿件完整性闸门是否还能抓住
中后段标题循环、正文复读和低推进章节。
"""

from __future__ import annotations

from typing import Any

from web.api.services.manuscript_integrity_audit import audit_manuscript_integrity


DEFAULT_TRIGGER_AFTER = 40
DEFAULT_SUITE_CASES: tuple[tuple[str, int], ...] = (
    ("healthy_control", 30),
    ("title_loop_after_40", 100),
    ("body_loop_after_40", 100),
    ("low_progress_after_40", 100),
)

EXPECTED_BLOCKER_CODES: dict[str, frozenset[str]] = {
    "healthy_control": frozenset(),
    "title_loop_after_40": frozenset({"manuscript.repeated_title_core"}),
    "body_loop_after_40": frozenset(
        {
            "manuscript.duplicate_content",
            "manuscript.repeated_paragraph",
            "manuscript.near_duplicate_chapter",
        }
    ),
    "low_progress_after_40": frozenset({"manuscript.low_progress_signal"}),
}

_SCENARIO_DESCRIPTIONS = {
    "healthy_control": "30章健康对照样本，验证长链路套件不会误报。",
    "title_loop_after_40": "第41章后标题核心词重复，模拟中后段标题循环。",
    "body_loop_after_40": "第41章后正文重复，模拟章节批量复读。",
    "low_progress_after_40": "第41章后长段空转，模拟有字数但无事件结果。",
}

_SCENES = (
    ("山门", "铜钥匙", "外门通行牌", "顾管事", "灰布账页"),
    ("药堂", "朱砂印", "药库封条", "值夜医师", "旧木匣"),
    ("河桥", "湿灯绳", "渡口木牌", "船税吏", "青苔石缝"),
    ("矿栈", "黑铁令", "炉底密匣", "巡矿使", "碎银账册"),
    ("书院", "残卷页", "藏书楼签", "执卷先生", "竹简夹层"),
    ("盐仓", "盐引票", "后门铁栓", "仓曹", "白灰脚印"),
)


def build_long_chain_regression_sample(
    scenario: str,
    *,
    chapter_count: int,
    trigger_after: int = DEFAULT_TRIGGER_AFTER,
) -> list[dict[str, Any]]:
    """构建确定性章节样本。返回值仅供本地测试和内部审计使用。"""

    _validate_scenario(scenario)
    count = max(1, int(chapter_count or 0))
    trigger = max(1, int(trigger_after or DEFAULT_TRIGGER_AFTER))
    chapters: list[dict[str, Any]] = []
    for chapter_number in range(1, count + 1):
        if scenario == "title_loop_after_40" and chapter_number > trigger:
            title = f"第{chapter_number}章 旧案回声"
            content = _healthy_chapter_content(chapter_number, salt="标题循环")
        elif scenario == "body_loop_after_40" and chapter_number > trigger:
            title = f"第{chapter_number}章 复写警报{chapter_number}"
            content = _body_loop_content()
        elif scenario == "low_progress_after_40" and chapter_number > trigger:
            title = f"第{chapter_number}章 静室灰尘{chapter_number}"
            content = _low_progress_content(chapter_number)
        else:
            title = f"第{chapter_number}章 {_unique_title_core(chapter_number)}"
            content = _healthy_chapter_content(chapter_number)
        chapters.append(
            {
                "chapter_number": chapter_number,
                "title": title,
                "content": content,
            }
        )
    return chapters


def run_long_chain_regression_case(
    scenario: str,
    *,
    chapter_count: int,
    trigger_after: int = DEFAULT_TRIGGER_AFTER,
) -> dict[str, Any]:
    """运行单个长链路样本，返回 metadata-only 报告。"""

    _validate_scenario(scenario)
    chapters = build_long_chain_regression_sample(
        scenario,
        chapter_count=chapter_count,
        trigger_after=trigger_after,
    )
    audit = audit_manuscript_integrity(chapters)
    observed_codes = sorted({str(issue.get("code") or "") for issue in audit.get("issues", []) if issue.get("code")})
    expected_codes = sorted(EXPECTED_BLOCKER_CODES[scenario])
    expected_pass = not expected_codes or int(chapter_count or 0) <= trigger_after
    matched_expected_codes = [code for code in expected_codes if code in observed_codes]
    missing_expected_codes = [code for code in expected_codes if code not in observed_codes]
    audit_passed = bool(audit.get("passed"))
    expectation_met = (
        audit_passed
        if expected_pass
        else bool(matched_expected_codes) and not audit_passed
    )

    issues = _public_issues(audit.get("issues") or [])
    return {
        "case_id": f"{scenario}_{chapter_count}",
        "scenario": scenario,
        "description": _SCENARIO_DESCRIPTIONS[scenario],
        "expected_pass": expected_pass,
        "audit_passed": audit_passed,
        "expectation_met": expectation_met,
        "llm_calls": False,
        "content_included": False,
        "sample": {
            "chapter_count": int(chapter_count or 0),
            "trigger_after_chapter": trigger_after,
            "deterministic": True,
        },
        "summary": dict(audit.get("summary") or {}),
        "expected_codes": expected_codes,
        "observed_codes": observed_codes,
        "matched_expected_codes": matched_expected_codes,
        "missing_expected_codes": missing_expected_codes,
        "issue_chapters": _issue_chapters(issues),
        "issues": issues[:10],
    }


def run_long_chain_regression_suite(
    cases: tuple[tuple[str, int], ...] | None = None,
    *,
    trigger_after: int = DEFAULT_TRIGGER_AFTER,
) -> dict[str, Any]:
    """运行默认 30/100 章长链路回归套件。"""

    selected_cases = cases or DEFAULT_SUITE_CASES
    case_reports = [
        run_long_chain_regression_case(
            scenario,
            chapter_count=chapter_count,
            trigger_after=trigger_after,
        )
        for scenario, chapter_count in selected_cases
    ]
    failed_expectations = [case for case in case_reports if not case["expectation_met"]]
    blocker_count = sum(int((case.get("summary") or {}).get("blocker_count") or 0) for case in case_reports)
    warning_count = sum(int((case.get("summary") or {}).get("warning_count") or 0) for case in case_reports)
    return {
        "passed": not failed_expectations,
        "llm_calls": False,
        "content_included": False,
        "summary": {
            "case_count": len(case_reports),
            "failed_expectation_count": len(failed_expectations),
            "blocker_count": blocker_count,
            "warning_count": warning_count,
            "trigger_after_chapter": trigger_after,
        },
        "cases": case_reports,
    }


def _validate_scenario(scenario: str) -> None:
    if scenario not in EXPECTED_BLOCKER_CODES:
        allowed = "、".join(sorted(EXPECTED_BLOCKER_CODES))
        raise ValueError(f"unknown long-chain regression scenario: {scenario}; allowed={allowed}")


def _unique_title_core(chapter_number: int) -> str:
    scene, item, target, _, _ = _SCENES[(chapter_number - 1) % len(_SCENES)]
    return f"{scene}{item}{target}{chapter_number}"


def _healthy_chapter_content(chapter_number: int, *, salt: str = "健康样本") -> str:
    scene, item, target, opponent, clue = _SCENES[(chapter_number - 1) % len(_SCENES)]
    variant = chapter_number % 4
    if variant == 0:
        return (
            f"林测试走进{scene}{chapter_number}层，决定追查{item}的去向，为了拿到{target}，他先向{opponent}交出{clue}。\n"
            f"{opponent}突然封住侧门，他拒绝退回旧路，打开墙缝后确认第{chapter_number}枚暗记来自{salt}{chapter_number}。\n"
            f"他因此暴露身份，却也拿到第{chapter_number}份新证据，章尾有人隔着门问：你还敢继续查第{chapter_number}页吗？"
        )
    if variant == 1:
        return (
            f"{scene}外第{chapter_number}场雨停在三更，林测试选择跟踪{opponent}，借{item}换来{target}的半枚印记。\n"
            f"半路伏兵逼近，他击败第{chapter_number}名守巷人后发现{clue}藏着反向编号，旧盟约随之改变。\n"
            f"他付出第{chapter_number}条断线代价才逃出窄巷，临走听见窗后传来一句：第{chapter_number}页不能翻。"
        )
    if variant == 2:
        return (
            f"林测试在{scene}翻检第{chapter_number}册夜账，发现{clue}缺了火漆，为了证明{opponent}撒谎，他夺回{item}。\n"
            f"对方当场关闭暗柜，他撕开第{chapter_number}层封皮拿到{target}，也失去进入内院的资格。\n"
            f"新线索指向{salt}{chapter_number}号密室，门缝里有人问：你认识写账的人吗？"
        )
    return (
        f"{opponent}把{scene}第{chapter_number}盏灯熄灭，林测试决定救下送信童子，同时抓住偷走{item}的人。\n"
        f"他破开第{chapter_number}道旧锁后得知{target}已经换主，童子却受伤倒在{clue}旁。\n"
        f"这场交换让他失去第{chapter_number}条退路，也改变了同伴对他的态度；黑暗里传来新的敲门声。"
    )


def _body_loop_content() -> str:
    return (
        "重复正文样本里，林测试决定追查名册缺页，为了拿到外门通行牌，他把铜钥匙交给顾管事。\n"
        "顾管事突然锁上药堂，追兵脚步停在门外，他因此暴露朱砂指印。\n"
        "他发现第二枚指印来自失踪师兄，撕开账页后拿到新证据，却也被锁链扣在屋内。\n"
        "门后有人低声问：你终于知道那个姓氏了吗？"
    )


def _low_progress_content(chapter_number: int) -> str:
    scene, item, target, opponent, clue = _SCENES[(chapter_number - 1) % len(_SCENES)]
    return (
        f"{scene}{chapter_number}号廊下铺着潮湿青砖，{item}压在木案边缘，{target}旁边垂着旧帘。"
        f"{opponent}的影子映在墙面，灯芯细小，纸灰贴着{clue}，空气里全是冷掉的药味。"
        f"窗纸一格一格泛白，茶盏旁的水痕像未干的云，脚边尘线绕过门槛，又沿着柜脚弯成暗色。"
        f"远处钟面蒙着雾，石阶之间挤着草屑，屋梁上的蛛丝轻轻晃动，整间屋子安静得只剩风声。"
        f"第{chapter_number}枚铜钉嵌在桌角，旁边还有一圈浅浅磨痕，墙皮剥落成细碎纹路。"
        f"木柜第{chapter_number}层边角泛着潮色，粗布垫子压住一排细砂，瓶口斜靠着无字纸签。"
        f"门外青石反着冷光，帘脚贴在地面，灰白纹路绕过桌腿，屋内气味沉闷而缓慢。"
        f"屏风背面挂着第{chapter_number}串干草，草叶碎屑贴着麻绳，阴影厚得像隔夜墨块。"
    )


def _public_issues(issues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    public: list[dict[str, Any]] = []
    for issue in issues:
        public.append(
            {
                "code": issue.get("code") or "",
                "severity": issue.get("severity") or "",
                "chapter_number": issue.get("chapter_number"),
                "related_chapters": list(issue.get("related_chapters") or [])[:12],
                "evidence": issue.get("evidence") or "",
            }
        )
    return public


def _issue_chapters(issues: list[dict[str, Any]]) -> list[int]:
    numbers: set[int] = set()
    for issue in issues:
        chapter_number = issue.get("chapter_number")
        if isinstance(chapter_number, int) and chapter_number > 0:
            numbers.add(chapter_number)
        for related in issue.get("related_chapters") or []:
            if isinstance(related, int) and related > 0:
                numbers.add(related)
    return sorted(numbers)
