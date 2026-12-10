"""生成任务分段开跑策略。

本模块只做本地策略计算，不调用 LLM，不读取或输出密钥。
"""

from __future__ import annotations

from math import ceil
from typing import Any

from web.api.services.chapter_context_pack import resolve_story_scale_profile


PROFILE_RULES = {
    "short_form": {
        "smoke_chapters": 1,
        "trial_chapters": 3,
        "batch_chapters": 10,
        "checkpoint_interval_chapters": 2,
        "manual_review_every_chapters": 5,
        "max_failed_chapters_before_stop": 1,
        "max_consecutive_failures": 1,
        "operator_note": "短篇重点看闭环和开篇承诺，试跑少量章节即可判断方向。",
    },
    "medium_form": {
        "smoke_chapters": 2,
        "trial_chapters": 5,
        "batch_chapters": 15,
        "checkpoint_interval_chapters": 5,
        "manual_review_every_chapters": 10,
        "max_failed_chapters_before_stop": 2,
        "max_consecutive_failures": 1,
        "operator_note": "中篇重点看三幕推进，先确认开篇节奏，再按幕推进。",
    },
    "long_form": {
        "smoke_chapters": 2,
        "trial_chapters": 8,
        "batch_chapters": 25,
        "checkpoint_interval_chapters": 8,
        "manual_review_every_chapters": 25,
        "max_failed_chapters_before_stop": 2,
        "max_consecutive_failures": 1,
        "operator_note": "长篇重点看卷级目标、伏笔债务和人物状态，建议按卷分段推进。",
    },
    "mega_serial": {
        "smoke_chapters": 3,
        "trial_chapters": 10,
        "batch_chapters": 30,
        "checkpoint_interval_chapters": 5,
        "manual_review_every_chapters": 50,
        "max_failed_chapters_before_stop": 2,
        "max_consecutive_failures": 1,
        "operator_note": "千万字生产必须先小批量验证，再进入可回滚的分段流水线。",
    },
}


def build_generation_run_strategy(
    *,
    total_chapters: int,
    written_chapters: int = 0,
    chapter_length: int = 3000,
    long_serial_mode: bool = False,
) -> dict[str, Any]:
    """返回短篇/中篇/长篇/千万字的分段开跑建议。"""

    total = max(1, int(total_chapters or 1))
    written = max(0, min(int(written_chapters or 0), total))
    chapter_words = max(1, int(chapter_length or 3000))
    profile = resolve_story_scale_profile(total, long_serial_mode=long_serial_mode)
    mode = profile["mode"]
    rules = PROFILE_RULES[mode]
    remaining = max(total - written, 0)
    active_chapters = max(remaining, 1)
    batch_chapters = min(rules["batch_chapters"], active_chapters)
    first_run_chapters = min(rules["trial_chapters"], active_chapters)

    return {
        "enabled": True,
        "mode": mode,
        "label": profile.get("label", mode),
        "total_chapters": total,
        "written_chapters": written,
        "remaining_chapters": remaining,
        "chapter_length": chapter_words,
        "estimated_total_words": total * chapter_words,
        "estimated_remaining_words": remaining * chapter_words,
        "smoke_chapters": min(rules["smoke_chapters"], active_chapters),
        "first_run_chapters": first_run_chapters,
        "batch_chapters": batch_chapters,
        "checkpoint_interval_chapters": min(
            rules["checkpoint_interval_chapters"],
            max(batch_chapters, 1),
        ),
        "manual_review_every_chapters": rules["manual_review_every_chapters"],
        "max_failed_chapters_before_stop": rules["max_failed_chapters_before_stop"],
        "max_consecutive_failures": rules["max_consecutive_failures"],
        "estimated_batches": ceil(remaining / batch_chapters) if remaining else 0,
        "operator_note": rules["operator_note"],
        "steps": _strategy_steps(mode, rules, first_run_chapters),
        "executable_runs": _executable_runs(
            written_chapters=written,
            total_chapters=total,
            chapter_length=chapter_words,
            rules=rules,
            long_serial_mode=long_serial_mode,
        ),
        "safeguards": {
            "requires_provider_preflight": True,
            "requires_readiness_gate": True,
            "requires_checkpointing": True,
            "stop_on_consecutive_failure": rules["max_consecutive_failures"],
            "content_included": False,
            "llm_calls": False,
        },
    }


def _executable_runs(
    *,
    written_chapters: int,
    total_chapters: int,
    chapter_length: int,
    rules: dict[str, Any],
    long_serial_mode: bool,
) -> list[dict[str, Any]]:
    start_chapter = min(max(written_chapters + 1, 1), total_chapters)
    if written_chapters >= total_chapters:
        return []

    smoke_count = min(rules["smoke_chapters"], total_chapters - start_chapter + 1)
    trial_count = min(rules["trial_chapters"], total_chapters - start_chapter + 1)
    return [
        _run_config(
            run_type="smoke",
            label="按策略烟测",
            start_chapter=start_chapter,
            chapter_count=smoke_count,
            chapter_length=chapter_length,
            checkpoint_interval=1,
            long_serial_mode=long_serial_mode,
            description="先跑最小章节数，验证 Provider/API、上下文组装、保存与自检链路。",
        ),
        _run_config(
            run_type="trial",
            label="按策略首轮试跑",
            start_chapter=start_chapter,
            chapter_count=trial_count,
            chapter_length=chapter_length,
            checkpoint_interval=min(rules["checkpoint_interval_chapters"], max(trial_count, 1)),
            long_serial_mode=long_serial_mode,
            description="先跑首轮试验批次，确认题材口吻、章节节奏和预检链路后再扩大批次。",
        ),
    ]


def _run_config(
    *,
    run_type: str,
    label: str,
    start_chapter: int,
    chapter_count: int,
    chapter_length: int,
    checkpoint_interval: int,
    long_serial_mode: bool,
    description: str,
) -> dict[str, Any]:
    end_chapter = start_chapter + max(chapter_count, 1) - 1
    return {
        "type": run_type,
        "label": label,
        "description": description,
        "start_chapter": start_chapter,
        "end_chapter": end_chapter,
        "chapter_count": max(chapter_count, 1),
        "total_chapters": end_chapter,
        "chapter_length": chapter_length,
        "checkpoint_interval": max(1, int(checkpoint_interval or 1)),
        "sequential_generation": True,
        "long_serial_mode": bool(long_serial_mode),
        "volumes": [],
        "scale": "custom",
        "requires_readiness_gate": True,
        "content_included": False,
        "llm_calls": False,
    }


def _strategy_steps(mode: str, rules: dict[str, Any], first_run_chapters: int) -> list[dict[str, Any]]:
    steps = [
        {
            "name": "smoke",
            "label": "接口烟测",
            "chapters": rules["smoke_chapters"],
            "goal": "验证 Provider/API、上下文组装和保存链路能跑通。",
        },
        {
            "name": "trial",
            "label": "首轮试跑",
            "chapters": first_run_chapters,
            "goal": "验证题材口吻、开篇承诺、章节节奏和自检链路。",
        },
        {
            "name": "stable_batch",
            "label": "稳定批次",
            "chapters": rules["batch_chapters"],
            "goal": "按批次推进，批后检查自检覆盖、阶段体检和发布合规。",
        },
    ]
    if mode in {"long_form", "mega_serial"}:
        steps.append(
            {
                "name": "phase_gate",
                "label": "阶段闸门",
                "chapters": rules["manual_review_every_chapters"],
                "goal": "按卷或阶段复核人物状态、伏笔债务、主线漂移和失败恢复记录。",
            }
        )
    if mode == "mega_serial":
        steps.append(
            {
                "name": "mega_recovery_drill",
                "label": "千万字恢复演练",
                "chapters": rules["manual_review_every_chapters"],
                "goal": "每个大段落确认断点、回滚、续跑和合规摘要可恢复。",
            }
        )
    return steps
