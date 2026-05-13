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
