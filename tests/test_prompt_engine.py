def test_prompt_engine_renders_real_templates():
    from prompt_engine import PromptEngine

    engine = PromptEngine()

    system = engine.render_system_prompt()
    world = engine.render_world_building_prompt("fantasy", "revenge", "custom-rule")
    character = engine.render_character_prompt("world-setting", "hero", "mentor")
    outline = engine.render_outline_prompt(
        "world-setting",
        "Lin, Mira",
        12,
        "volume-structure",
        "fantasy",
        "revenge",
    )
    chapter = engine.render_chapter_prompt(
        2,
        "Trial",
        ["open gate"],
        ["Lin"],
        1200,
        "Previous summary",
        [{"name": "Lin", "appearance": "scar", "personality": ["calm"]}],
    )
    consistency = engine.render_consistency_prompt(
        "world-setting",
        [{"name": "Lin", "role": "hero", "appearance": "scar"}],
        "Recent summary",
        3,
        "Trial",
        "chapter content",
    )
    revise = engine.render_revise_prompt(
        4,
        "Fix",
        "Original text",
        "Please revise",
        "world-setting",
        [{"name": "Lin", "appearance": "scar"}],
    )
    title = engine.render_title_prompt(5, "Chapter content", "Outline notes")

    assert "3000" in system
    assert "5000" in system
    assert "fantasy" in world
    assert "revenge" in world
    assert "custom-rule" in world
    assert "world-setting" in character
    assert "hero" in character
    assert "Lin" in outline
    assert "volume-structure" in outline
    assert "Trial" in chapter
    assert "open gate" in chapter
    assert "scar" in chapter
    assert "Recent summary" in consistency
    assert "chapter content" in consistency
    assert "Please revise" in revise
    assert "Original text" in revise
    assert "Outline notes" in title
    assert engine._template_cache
    assert "system/base_system.md" in engine._template_cache
    assert "outline/world_building.md" in engine._template_cache
    assert "chapter/chapter_write.md" in engine._template_cache
    assert "consistency/consistency_check.md" in engine._template_cache
    assert "chapter/chapter_revise.md" in engine._template_cache
    assert "chapter/title_generation.md" in engine._template_cache


def test_prompt_engine_singleton_and_cache_reset():
    from prompt_engine import get_prompt_engine

    first = get_prompt_engine()
    second = get_prompt_engine()

    assert first is second
    first.clear_cache()
    assert first._template_cache == {}


def test_prompt_assembler_injects_style_and_thrill_presets():
    from web.api.services.prompts import PromptAssembler

    result = PromptAssembler.assemble_chapter_prompt(
        chapter_num=1,
        chapter_title="旧碑裂响",
        genre="玄幻",
        world_setting="青岚山界",
        outline="主角在旧碑前听见裂响。",
        characters_info="林澈：主角。",
        writing_style="热血爽文",
        thrill_density="标准节奏",
        word_count=1000,
        total_chapters=2,
    )

    assert "写作风格指令" in result["dynamic_zone"]
    assert "热血爽文风格" in result["dynamic_zone"]
    assert "爽点节奏指令" in result["dynamic_zone"]
    assert "标准网文节奏" in result["dynamic_zone"]
    assert result["full_prompt"]
    assert result["system_prompt"]


def test_prompt_assembler_uses_observation_profile_for_documentary_mode():
    from web.api.services.prompts import PromptAssembler

    result = PromptAssembler.assemble_chapter_prompt(
        chapter_num=1,
        chapter_title="抢走橡皮的那一刻没人觉得自己错了",
        genre="纪实",
        world_setting="现实人间",
        outline="课间，一个孩子把别人的橡皮拿走，所有人都觉得只是小事。",
        characters_info="几个孩子、老师、家长。",
        writing_style="纪实白描",
        thrill_density="纪实舒缓",
        word_count=3000,
        total_chapters=210,
    )

    assert "创作观察录章节" in result["static_prefix"]
    assert result["sections"]["mode"] == "observation_record"
    assert "章节自检（观察录模式）" in result["dynamic_zone"]
    assert "观察录节奏指令" in result["dynamic_zone"]
    assert "观察点轮换" in result["dynamic_zone"]
    assert "观察录概念卡与来源边界" in result["dynamic_zone"]
    assert "不得在正文中明说学术依据" in result["dynamic_zone"]
    assert "主角目标是否明确" not in result["dynamic_zone"]
    assert "章尾必须设置" not in result["dynamic_zone"]
    assert "黄金三章规则" not in result["dynamic_zone"]
    assert "长篇连载规则" not in result["dynamic_zone"]


def test_prompt_assembler_self_check_switches_to_observation_prompt():
    from web.api.services.prompts import PromptAssembler

    result = PromptAssembler.assemble_self_check_prompt(
        content="课间铃响了，他把橡皮攥在手心，谁也没说话。",
        chapter_num=1,
        genre="纪实",
        writing_style="纪实白描",
        total_chapters=210,
    )

    assert result["sections"]["mode"] == "observation_record"
    assert "观察录/纪实散文质量审核员" in result["system_prompt"]
    assert "观察点清晰度" in result["full_prompt"]
    assert "目标明确性" not in result["full_prompt"]
    assert "爽点/情绪点" not in result["full_prompt"]


def test_prompt_assembler_injects_source_backed_concept_cards():
    from web.api.services.prompts import PromptAssembler

    result = PromptAssembler.assemble_chapter_prompt(
        chapter_num=31,
        chapter_title="她以为那是爱情",
        genre="纪实",
        outline="一个女生把忽冷忽热误认为承诺。",
        characters_info="女生、男生、朋友。",
        writing_style="纪实白描",
        word_count=3000,
        total_chapters=210,
        concept_cards=[
            {
                "concept_name": "依恋模式",
                "plain_explanation": "人在关系中对回应和稳定性的期待。",
                "applies_to_volumes": [2],
                "misuse_warnings": "不能诊断人物，只能辅助理解行为。",
                "source_refs": ["Bowlby, J. (1969). Attachment and Loss."],
                "allow_explicit_mention": True,
            }
        ],
        volume_number=2,
    )

    assert "依恋模式" in result["dynamic_zone"]
    assert "Bowlby" in result["dynamic_zone"]
    assert "可在正文中明说" in result["dynamic_zone"]
    assert result["sections"]["has_concept_cards"] is True
