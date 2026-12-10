"""篇幅感知章节上下文包。

本模块只做本地上下文整理，不调用 LLM，不读取密钥，不写入正文报告。
目标是按短篇/中篇/长篇/千万字长篇的不同生产逻辑，把已有上下文压成
稳定、结构化、可控的章节生成约束包，减少篇幅错配、人物失忆、伏笔丢失、
主线漂移和重复桥段。
"""

from __future__ import annotations

from typing import Any

from web.api.services.observation_mode import is_observation_mode


STANDARD_MAX_CHAPTERS = 1000
LONG_SERIAL_MAX_CHAPTERS = 5000

SHORT_FORM_MAX_CHAPTERS = 80
MEDIUM_FORM_MAX_CHAPTERS = 200

STORY_SCALE_PROFILES = {
    "short_form": {
        "label": "短篇/短故事",
        "pack_title": "短篇闭环生产上下文包",
        "strategy": "小体量优先完整闭环：少人物、少支线、强情绪转折，结尾留余味但不强行开新坑。",
        "must_do": [
            "本章必须直接服务核心冲突，避免大篇幅铺设未来才兑现的设定。",
            "人物欲望、阻碍、代价要在短篇周期内看得见。",
            "结尾优先情绪余味或反转回响，不制造必须续写才能理解的大坑。",
        ],
        "avoid": [
            "不要扩写过多势力、境界、地图和支线人物。",
            "不要把关键答案无限后置。",
        ],
        "audit_focus": "闭环完整度、核心意象回收、结尾余味、字数密度。",
    },
    "medium_form": {
        "label": "中篇",
        "pack_title": "中篇三幕生产上下文包",
        "strategy": "中体量强调阶段推进：主线清楚、支线有限、每 20-50 章形成阶段兑现。",
        "must_do": [
            "本章必须推进当前幕的阶段目标，不能只做日常过场。",
            "伏笔数量要可控，每个新伏笔必须能在中篇周期内规划回收。",
            "人物成长要有阶段性变化，避免战力或关系突然跳变。",
        ],
        "avoid": [
            "不要引入超出当前篇幅承载能力的新阵营和新地图。",
            "不要连续多章只铺垫不兑现。",
        ],
        "audit_focus": "三幕节奏、阶段兑现、有限伏笔、人物阶段成长。",
    },
    "long_form": {
        "label": "长篇",
        "pack_title": "长篇卷级生产上下文包",
        "strategy": "百万字级长篇强调卷级主线：每卷有目标、高潮和尾钩，跨卷依靠摘要与长期记忆。",
        "must_do": [
            "本章必须服务当前卷目标、活跃故事线或人物长期成长线。",
            "必须延续已有世界规则、人物位置、关系和资源状态。",
            "卷内爽点、冲突升级和伏笔回收要按节奏轮换，避免同类桥段复读。",
        ],
        "avoid": [
            "不要无铺垫改写世界规则、境界体系或人物立场。",
            "不要让卷目标漂移成无关支线。",
        ],
        "audit_focus": "卷级目标、长期一致性、伏笔债务、桥段复读、人物状态。",
    },
    "mega_serial": {
        "label": "千万字长篇",
        "pack_title": "千万字长篇生产上下文包",
        "strategy": "千万字级生产强调硬连续性和可恢复：事实不乱、失败可重试、伏笔可追踪、阶段目标可审计。",
        "must_do": [
            "本章必须推进至少一个主线目标、一个人物状态变化或一个冲突升级点。",
            "章节结尾必须留下可追踪钩子，不能只做日常铺陈或信息复述。",
            "所有新伏笔、资源、人物关系变化都必须能进入后续记忆更新链路。",
        ],
        "avoid": [
            "不得让角色知道其不可能知道的信息。",
            "不得让不在场角色无解释参与当前事件。",
            "不得无铺垫提升境界、战力或获得关键资源。",
        ],
        "audit_focus": "硬连续性、伏笔台账、人物状态、失败恢复、发布闸门。",
    },
    "observation_record": {
        "label": "观察录/纪实案例集",
        "pack_title": "观察录生产上下文包",
        "strategy": "七卷观察录强调案例独立成篇、卷级人生阶段一致、白描细节和克制留白，不按商业连载刺激密度评价。",
        "must_do": [
            "本篇必须服务当前卷的人生阶段观察点，而不是强行推进连续主线。",
            "用具体场景、物件、动作、对话或沉默承载观察，避免只写观点。",
            "如果借用心理学或社会学概念，只作为后台约束，不写成无来源断言。",
        ],
        "avoid": [
            "不要为了追读制造夸张反转、连续危机或刺激密度。",
            "不要把现实原型合成案例宣称为可核验真事。",
            "不要用鸡汤总结、道德审判或短视频式金句替代结尾余味。",
        ],
        "audit_focus": "观察点、生活细节、卷级年龄贴合、叙事克制、非虚构边界、伪学术风险。",
    },
}


def max_total_chapters(*, long_serial_mode: bool) -> int:
    """返回当前生成模式允许的最大章节数。"""
    return LONG_SERIAL_MAX_CHAPTERS if long_serial_mode else STANDARD_MAX_CHAPTERS


def resolve_story_scale_profile(
    total_chapters: int,
    *,
    long_serial_mode: bool = False,
) -> dict[str, Any]:
    """按章节规模解析生产流程画像。"""
    if long_serial_mode or total_chapters > STANDARD_MAX_CHAPTERS:
        mode = "mega_serial"
    elif total_chapters <= SHORT_FORM_MAX_CHAPTERS:
        mode = "short_form"
    elif total_chapters <= MEDIUM_FORM_MAX_CHAPTERS:
        mode = "medium_form"
    else:
        mode = "long_form"
    profile = dict(STORY_SCALE_PROFILES[mode])
    profile["mode"] = mode
    return profile


def _clean_text(value: Any, limit: int) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    text = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "..."


def _chapter_position(chapter_number: int, total_chapters: int) -> str:
    if total_chapters <= 0:
        return "未知阶段"
    ratio = chapter_number / total_chapters
    if ratio <= 0.08:
        return "开篇立钩与核心承诺阶段"
    if ratio <= 0.35:
        return "前期升级与主线扩展阶段"
    if ratio <= 0.70:
        return "中期势力碰撞与伏笔推进阶段"
    if ratio <= 0.92:
        return "后期收束与终局铺垫阶段"
    return "终局回收与完结兑现阶段"


def _format_story_arcs(story_arcs: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for arc in story_arcs[:6]:
        name = _clean_text(arc.get("arc_name") or arc.get("name"), 80)
        desc = _clean_text(arc.get("description"), 180)
        arc_type = _clean_text(arc.get("arc_type") or "故事线", 40)
        status = _clean_text(arc.get("status") or "active", 40)
        if name or desc:
            lines.append(f"- {name or arc_type}（{arc_type}/{status}）：{desc}")
    return "\n".join(lines)


def _format_bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def build_story_scale_context_pack(
    context: dict[str, Any],
    *,
    chapter_number: int,
    chapter_length: int,
    strict_publish_gate: bool = False,
    long_serial_mode: bool = False,
) -> dict[str, Any]:
    """构建按篇幅分型的生产上下文包。"""
    novel = dict(context.get("novel") or {})
    outline = dict(context.get("outline") or {})
    volume = dict(context.get("volume_info") or {})
    total_chapters = int(novel.get("target_chapters") or 0) or chapter_number
    stage = _chapter_position(chapter_number, total_chapters)
    profile = resolve_story_scale_profile(
        total_chapters,
        long_serial_mode=long_serial_mode,
    )
    if is_observation_mode(context=context):
        profile = dict(STORY_SCALE_PROFILES["observation_record"])
        profile["mode"] = "observation_record"
        stage = "观察录案例推进阶段"

    title = _clean_text(novel.get("title"), 80)
    genre = _clean_text(novel.get("genre") or "未标注", 40)
    chapter_title = _clean_text(outline.get("title") or f"第{chapter_number}章", 80)
    outline_text = _clean_text(
        outline.get("outline") or outline.get("content") or "无章节细纲",
        900,
    )
    volume_title = _clean_text(volume.get("title"), 80)
    volume_outline = _clean_text(volume.get("outline"), 500)
    volume_range = ""
    if volume.get("start_chapter") and volume.get("end_chapter"):
        volume_range = f"第{volume.get('start_chapter')}-{volume.get('end_chapter')}章"

    story_arcs = _format_story_arcs(list(context.get("story_arcs") or []))
    character_states = _clean_text(context.get("character_states_text"), 1100)
    foreshadowing = _clean_text(context.get("foreshadowing_reminder"), 900)
    main_promise = _clean_text(context.get("main_promise_check"), 500)
    world_rules = _clean_text(context.get("world_setting_enhanced"), 700)
    resources = _clean_text(context.get("resource_constraints"), 500)
    emotion = _clean_text(context.get("emotional_direction"), 400)
    compact_memory = _clean_text(context.get("compact_memory"), 600)
    plot_repetition = _clean_text(context.get("plot_repetition_warning"), 500)

    sections = [
        f"## {profile['pack_title']}",
        "### 当前生产坐标",
        f"- 作品：{title or '未命名作品'}",
        f"- 类型：{genre}",
        f"- 生产分型：{profile['label']}（{profile['mode']}）",
        f"- 章节：第{chapter_number}章/{total_chapters}章",
        f"- 阶段：{stage}",
        f"- 目标字数：约{chapter_length}字",
        f"- 起点发布严格闸门：{'开启' if strict_publish_gate else '关闭'}",
        "",
        "### 篇幅策略",
        f"- 核心策略：{profile['strategy']}",
        f"- 自检重点：{profile['audit_focus']}",
        "",
        "### 本章硬目标",
        f"- 章节标题：{chapter_title}",
        f"- 章节细纲：{outline_text}",
        _format_bullets(profile["must_do"]),
        "",
        "### 当前卷控制",
        f"- 卷名：{volume_title or '未配置'}",
        f"- 卷范围：{volume_range or '未配置'}",
        f"- 卷目标：{volume_outline or '未配置'}",
        "",
        "### 必须延续的主线与承诺",
        main_promise or "- 暂无显式主线承诺记录，本章需避免偏离开篇卖点。",
        story_arcs or "- 暂无活跃故事线记录，本章需从章节细纲中明确主冲突。",
        "",
        "### 人物与关系状态约束",
        character_states or "- 暂无人物状态记录，禁止凭空改写人物关系、位置和战力。",
        "",
        "### 伏笔、资源与世界规则",
        foreshadowing or "- 暂无待推进伏笔记录，本章可埋新伏笔但必须可追踪。",
        world_rules or "- 暂无增强世界规则记录，必须遵守小说基础设定。",
        resources or "- 暂无资源约束记录，禁止凭空新增关键道具或能力。",
        "",
        "### 风险与重复控制",
        plot_repetition or "- 暂无重复桥段警告，仍需避免复刻上一章冲突结构。",
        _format_bullets(profile["avoid"]),
        "- 不得写起点高危发布内容；发现 BLOCKED 风险时按发布闸门处理。",
        "",
        "### 可参考的长期记忆",
        compact_memory or "- 暂无压缩长期记忆。",
        emotion or "",
    ]
    pack_text = "\n".join(line for line in sections if line is not None).strip()
    return {
        "enabled": True,
        "mode": profile["mode"],
        "label": profile["label"],
        "chapter_number": chapter_number,
        "total_chapters": total_chapters,
        "stage": stage,
        "pack_text": pack_text,
        "char_count": len(pack_text),
    }


def build_long_serial_context_pack(
    context: dict[str, Any],
    *,
    chapter_number: int,
    chapter_length: int,
    strict_publish_gate: bool = False,
) -> dict[str, Any]:
    """兼容旧调用：构建千万字长篇生产上下文包。"""
    return build_story_scale_context_pack(
        context,
        chapter_number=chapter_number,
        chapter_length=chapter_length,
        strict_publish_gate=strict_publish_gate,
        long_serial_mode=True,
    )
