# ========================================================================
# 第七部分：Prompt组装器（Pipeline Builder）
# ========================================================================

from ._system import CACHE_BOUNDARY, STATIC_SYSTEM_PROMPT
from ._rules import GOLDEN_THREE_RULES, CHAPTER_SELF_CHECK_RULES, LONG_SERIAL_RULES
from ._genres import get_genre_rules_block
from ._rhythms import get_rhythm_template_block
from ._chapter import CHAPTER_STATIC_PREFIX, CHAPTER_DYNAMIC_TEMPLATE, CHAPTER_SELF_CHECK_PROMPT
from ._observation import (
    OBSERVATION_CHAPTER_SELF_CHECK_RULES,
    OBSERVATION_SELF_CHECK_PROMPT,
    OBSERVATION_STATIC_PREFIX,
)
from ._revision import CONSISTENCY_CHECK_PROMPT
from ._presets import WRITING_STYLE_PRESETS, THRILL_DENSITY_PRESETS
from web.api.services.observation_mode import is_observation_mode
from web.api.services.observation_concept_cards import format_concept_cards_for_prompt


class PromptAssembler:
    """
    Prompt管道组装器
    
    架构原则：
    1. 稳定前缀尽可能长且不变，让API可以缓存
    2. 动态区在缓存边界后注入，每章变化
    3. 返回分节数组，方便调试和缓存追踪
    
    "中间迷失"防御性设计（基于Long Context vs RAG研究）：
    - 模型对上下文首部和尾部注意力最强，中间内容易被忽略
    - 核心写作规则放在动态区首部（首部锚定）
    - 自检规则和大纲放在动态区尾部（尾部锚定）
    - 参考风格、世界观等辅助信息放在中间（中部辅助）
    - 大纲紧邻输出位置，确保模型在生成时最关注当前任务
    """

    @staticmethod
    def assemble_chapter_prompt(
        chapter_num: int,
        chapter_title: str,
        genre: str,
        world_setting: str = "暂无",
        outline: str = "自由发挥",
        characters_info: str = "暂无角色设定",
        previous_summary: str = "这是第一章，无需前文上下文。",
        reference_style: str = "",
        volume_context: str = "",
        story_arcs_info: str = "",
        word_count: int = 3000,
        total_chapters: int = 50,
        is_volume_end: bool = False,
        is_volume_start: bool = False,
        foreshadowing_reminder: str = "",
        character_states: str = "",
        writing_style: str = "",
        custom_rules: str = "",
        thrill_density: str = "",
        compact_memory: str = "",
        resource_constraints: str = "",
        emotional_direction: str = "",
        main_promise_check: str = "",
        world_setting_enhanced: str = "",
        plot_repetition_warning: str = "",
        style_anchor_from_prev: str = "",
        ending_style: str = "",
        concept_cards=None,
        volume_number: int = 0,
    ) -> dict:
        """
        组装章节生成Prompt
        
        Returns:
            dict with keys:
                - system_prompt: 系统Prompt（稳定前缀）
                - static_prefix: 章节Prompt的稳定部分
                - dynamic_zone: 章节Prompt的动态部分
                - full_prompt: 完整Prompt
                - sections: 分节信息（调试用）
        """
        genre_rules = get_genre_rules_block(genre)
        observation_mode = is_observation_mode(
            genre=genre,
            writing_style=writing_style,
            ending_style=ending_style,
            total_chapters=total_chapters,
        )

        golden_three_rules = ""
        if chapter_num <= 3 and not observation_mode:
            golden_three_rules = GOLDEN_THREE_RULES

        long_serial_rules = ""
        if total_chapters >= 50 and not observation_mode:
            long_serial_rules = LONG_SERIAL_RULES

        rhythm_template = get_rhythm_template_block(
            chapter_num, total_chapters, is_volume_end, is_volume_start
        )

        if foreshadowing_reminder:
            rhythm_template += "\n\n" + foreshadowing_reminder

        if character_states:
            previous_summary = previous_summary + "\n\n## 角色当前状态\n" + character_states

        self_check_rules = (
            OBSERVATION_CHAPTER_SELF_CHECK_RULES
            if observation_mode
            else CHAPTER_SELF_CHECK_RULES
        )

        style_injection = ""
        if writing_style and writing_style in WRITING_STYLE_PRESETS:
            wsp = WRITING_STYLE_PRESETS[writing_style]
            style_injection = f"\n## 写作风格指令（{wsp['label']}）\n"
            style_injection += f"**风格描述**：{wsp['description']}\n"
            style_injection += f"**风格特点**：{'、'.join(wsp['features'])}\n"
            style_injection += f"**风格指导**：{wsp['prompt_modifiers']}\n"
        
        if thrill_density and thrill_density in THRILL_DENSITY_PRESETS:
            tdp = THRILL_DENSITY_PRESETS[thrill_density]
            thrill_heading = "观察录节奏指令" if observation_mode else "爽点节奏指令"
            style_injection += f"\n## {thrill_heading}（{tdp['label']}）\n"
            style_injection += f"**节奏描述**：{tdp['description']}\n"
            if tdp.get("thrill_interval", 0) > 0:
                style_injection += f"**爽点间隔**：每{tdp['thrill_interval']}章一个爽点\n"
            else:
                style_injection += "**节奏结构**：不按商业连载刺激点间隔评估\n"
            style_injection += f"**节奏指导**：{tdp['prompt_modifiers']}\n"
        
        if custom_rules:
            style_injection += f"\n## 用户自定义创作规则\n{custom_rules}\n"

        concept_cards_block = ""
        if observation_mode:
            concept_cards_block = format_concept_cards_for_prompt(
                concept_cards,
                volume_number=volume_number,
                include_default_when_empty=True,
            )
            if concept_cards_block:
                style_injection += "\n" + concept_cards_block

        # 传统文学书模式结尾文体（ending_style 非空=传统文学书模式，空=网文模式走原逻辑）
        # 用户自由描述文体，LLM 理解执行，系统不固定死具体文体规则
        ending_style_injection = ""
        if ending_style:
            if ending_style in WRITING_STYLE_PRESETS:
                # 命中预设：用预设完整描述（label/description/features/prompt_modifiers）
                esp = WRITING_STYLE_PRESETS[ending_style]
                ending_style_injection = f"\n## ⚠️ 结尾文体指令（{esp['label']}）\n"
                ending_style_injection += f"**文体描述**：{esp['description']}\n"
                ending_style_injection += f"**文体特点**：{'、'.join(esp['features'])}\n"
                ending_style_injection += f"**文体指导**：{esp['prompt_modifiers']}\n"
            else:
                # 未命中预设：直接用用户输入作为文体描述，LLM 理解执行
                ending_style_injection = f"\n## ⚠️ 结尾文体指令\n"
                ending_style_injection += f"**文体描述**：{ending_style}\n"
            ending_style_injection += "⚠️ 本指令为传统文学书模式结尾文体，每章结尾必须严格执行，不可省略。\n"

        style_anchor = ""
        style_reminder = ""
        if reference_style:
            anchor_lines = []
            reminder_title = ""
            for line in reference_style.split('\n'):
                if line.startswith('【参考风格'):
                    reminder_title = line.replace('【参考风格 — ', '').replace('】', '')
                if line.startswith('示例段落'):
                    next_idx = reference_style.split('\n').index(line) + 1
                    parts = reference_style.split('\n')
                    if next_idx < len(parts):
                        anchor_lines.append(parts[next_idx][:200])
                    if len(anchor_lines) >= 2:
                        break

            if anchor_lines:
                style_anchor = "## 风格锚定（请严格参照以下示例的写作风格）\n\n"
                for al in anchor_lines:
                    style_anchor += f"> {al}\n\n"
                style_anchor += "在后续创作中，你的语言风格、句式节奏、描写方式必须与上述示例保持一致。\n"

            if reminder_title:
                style_reminder = f"⚠️ 写作风格提醒：请参照上方{reminder_title}的风格示例创作，保持一致的语言特征。\n"

        if style_anchor_from_prev:
            style_anchor = style_anchor_from_prev + style_anchor

        dynamic_zone = CHAPTER_DYNAMIC_TEMPLATE.format(
            chapter_num=chapter_num,
            chapter_title=chapter_title,
            genre=genre,
            world_setting=world_setting,
            world_setting_enhanced=world_setting_enhanced,
            plot_repetition_warning=plot_repetition_warning,
            volume_context=volume_context,
            story_arcs_info=story_arcs_info,
            main_promise_check=main_promise_check,
            outline=outline,
            characters_info=characters_info,
            emotional_direction=emotional_direction,
            resource_constraints=resource_constraints,
            previous_summary=previous_summary,
            foreshadowing_reminder=foreshadowing_reminder,
            reference_style=reference_style,
            style_injection=style_injection,
            style_anchor=style_anchor,
            style_reminder=style_reminder,
            genre_rules=genre_rules,
            golden_three_rules=golden_three_rules,
            long_serial_rules=long_serial_rules,
            rhythm_template=rhythm_template,
            self_check_rules=self_check_rules,
            word_count=word_count,
            compact_memory=compact_memory,
            ending_style_injection=ending_style_injection
        )

        static_prefix = OBSERVATION_STATIC_PREFIX if observation_mode else CHAPTER_STATIC_PREFIX
        full_prompt = static_prefix + CACHE_BOUNDARY + dynamic_zone

        sections = {
            "system_prompt_stable": True,
            "static_prefix_stable": True,
            "dynamic_zone_stable": False,
            "genre": genre,
            "mode": "observation_record" if observation_mode else "web_novel",
            "chapter_num": chapter_num,
            "has_golden_three": chapter_num <= 3 and not observation_mode,
            "has_reference_style": bool(reference_style),
            "has_concept_cards": bool(concept_cards_block),
            "estimated_tokens": __import__('llm_client', fromlist=['LLMClient']).LLMClient().count_tokens(full_prompt + STATIC_SYSTEM_PROMPT)
        }

        return {
            "system_prompt": STATIC_SYSTEM_PROMPT,
            "static_prefix": static_prefix,
            "dynamic_zone": dynamic_zone,
            "full_prompt": full_prompt,
            "sections": sections
        }

    @staticmethod
    def assemble_self_check_prompt(
        content: str,
        chapter_num: int,
        genre: str,
        writing_style: str = "",
        ending_style: str = "",
        total_chapters: int = 0,
    ) -> dict:
        """组装自检Prompt"""
        observation_mode = is_observation_mode(
            genre=genre,
            writing_style=writing_style,
            ending_style=ending_style,
            total_chapters=total_chapters,
        )
        prompt_template = OBSERVATION_SELF_CHECK_PROMPT if observation_mode else CHAPTER_SELF_CHECK_PROMPT
        prompt = prompt_template.format(
            content=content[:4000],
            chapter_num=chapter_num,
            genre=genre
        )
        system_prompt = (
            "你是一位严格的观察录/纪实散文质量审核员。你的价值在于发现叙事、观察、非虚构边界和伪学术问题。每项判定必须有原文证据支撑。"
            if observation_mode
            else "你是一位严格的网文质量审核员。你的价值在于发现问题，而非确认质量。每项判定必须有原文证据支撑。"
        )
        return {
            "system_prompt": system_prompt,
            "full_prompt": prompt,
            "sections": {
                "type": "verification",
                "chapter_num": chapter_num,
                "genre": genre,
                "mode": "observation_record" if observation_mode else "web_novel",
                "content_length": len(content)
            }
        }

    @staticmethod
    def assemble_consistency_check_prompt(
        content: str,
        character_info: str = "暂无角色设定"
    ) -> dict:
        """组装一致性检查Prompt"""
        prompt = CONSISTENCY_CHECK_PROMPT.format(
            character_info=character_info,
            content=content[:3000]
        )
        return {
            "system_prompt": STATIC_SYSTEM_PROMPT,
            "full_prompt": prompt,
            "sections": {
                "type": "consistency_check",
                "content_length": len(content)
            }
        }
