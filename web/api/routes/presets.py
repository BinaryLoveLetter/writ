from fastapi import APIRouter, HTTPException
from typing import Optional

from web.api.services.quality_prompts import (
    get_all_presets, GENRE_RULES, WORLD_SETTING_TEMPLATES,
    WRITING_STYLE_PRESETS, CHARACTER_TEMPLATES,
    PLOT_STRUCTURE_TEMPLATES, VOLUME_STRUCTURE_PRESETS,
    THRILL_DENSITY_PRESETS, QUALITY_THRESHOLD_PRESETS,
    EXPORT_FORMATS, detect_genre, get_genre_rules_block,
    DEFAULT_OBSERVATION_CONCEPT_CARDS, build_observation_case_outline_preset
)
from web.api.services.observation_case_outline import apply_observation_case_outlines_to_novel

router = APIRouter(tags=["预设/模板"])


@router.get("/all")
async def get_all_preset_options():
    """获取所有预设选项 - 前端初始化时调用一次"""
    return {"success": True, "data": get_all_presets()}


@router.get("/genres")
async def get_genre_presets():
    """获取题材预设列表"""
    genres = {}
    for k, v in GENRE_RULES.items():
        genres[k] = {
            "label": v.get("label", k),
            "rules_count": len(v.get("核心规则", [])),
            "thrills": v.get("爽点轮换", []),
            "traps_count": len(v.get("常见毒点", []))
        }
    return {"success": True, "data": genres}


@router.get("/world-settings/{genre}")
async def get_world_setting_for_genre(genre: str):
    """获取指定题材的世界观模板"""
    detected = detect_genre(genre)
    template = WORLD_SETTING_TEMPLATES.get(detected)
    if not template:
        raise HTTPException(status_code=404, detail=f"未找到'{genre}'的世界观模板")
    return {"success": True, "data": {"genre": detected, **template}}


@router.get("/writing-styles")
async def get_writing_styles():
    """获取写作风格预设列表"""
    styles = {k: {"label": v["label"], "description": v["description"], "features": v["features"]}
              for k, v in WRITING_STYLE_PRESETS.items()}
    return {"success": True, "data": styles}


@router.get("/character-templates")
async def get_character_templates(role: Optional[str] = None):
    """获取角色模板列表，可按角色类型筛选"""
    templates = []
    for k, v in CHARACTER_TEMPLATES.items():
        if role and v["role"] != role:
            continue
        templates.append({
            "key": k,
            "label": v["label"],
            "role": v["role"],
            "template": v["template"]
        })
    return {"success": True, "data": templates}


@router.get("/plot-structures")
async def get_plot_structures():
    """获取剧情结构模板列表"""
    structures = {k: {"label": v["label"], "description": v["description"], "structure": v["structure"]}
                  for k, v in PLOT_STRUCTURE_TEMPLATES.items()}
    return {"success": True, "data": structures}


@router.get("/volume-presets")
async def get_volume_presets():
    """获取卷结构预设列表"""
    return {"success": True, "data": VOLUME_STRUCTURE_PRESETS}


@router.get("/observation-case-outlines")
async def get_observation_case_outlines():
    """获取《持刃观生》观察录 210 篇案例结构。"""
    return {"success": True, "data": build_observation_case_outline_preset()}


@router.post("/observation-case-outlines/apply/{novel_id}")
async def apply_observation_case_outlines(novel_id: str, replace_existing: bool = False):
    """将《持刃观生》观察录 210 篇案例结构写入指定小说的大纲表。"""
    try:
        result = await apply_observation_case_outlines_to_novel(
            novel_id,
            replace_existing=replace_existing,
        )
        return {"success": True, "data": result}
    except LookupError:
        raise HTTPException(status_code=404, detail="小说不存在")


@router.get("/observation-concept-cards")
async def get_observation_concept_cards():
    """获取观察录默认概念卡。"""
    return {"success": True, "data": DEFAULT_OBSERVATION_CONCEPT_CARDS}


@router.get("/thrill-density")
async def get_thrill_density_presets():
    """获取爽点节奏预设列表"""
    presets = {k: {"label": v["label"], "description": v["description"],
                   "thrill_interval": v["thrill_interval"],
                   "conflict_density": v["conflict_density"],
                   "upgrade_speed": v["upgrade_speed"]}
              for k, v in THRILL_DENSITY_PRESETS.items()}
    return {"success": True, "data": presets}


@router.get("/quality-thresholds")
async def get_quality_threshold_presets():
    """获取质量阈值预设列表"""
    presets = {k: {"label": v["label"], "description": v["description"],
                   "min_overall_score": v["min_overall_score"],
                   "min_coherence": v["min_coherence"],
                   "min_consistency": v["min_consistency"]}
              for k, v in QUALITY_THRESHOLD_PRESETS.items()}
    return {"success": True, "data": presets}


@router.get("/export-formats")
async def get_export_formats():
    """获取导出格式列表"""
    return {"success": True, "data": EXPORT_FORMATS}


@router.get("/quick-setup/{genre}")
async def get_quick_setup(genre: str):
    """
    快速配置向导 - 根据题材推荐一整套配置
    
    返回：题材规则 + 世界观模板 + 推荐写作风格 + 推荐剧情结构 + 推荐爽点节奏
    """
    detected = detect_genre(genre)
    
    recommended_style = "热血爽文"
    recommended_structure = "三幕式"
    recommended_thrill = "标准节奏"
    recommended_quality = "标准模式"
    
    style_genre_map = {
        "玄幻": "热血爽文", "仙侠": "唯美文艺", "都市": "沉稳厚黑",
        "悬疑": "硬核写实", "言情": "唯美文艺", "末世": "暗黑压抑",
        "科幻": "硬核写实", "无限流": "热血爽文", "纪实": "纪实白描"
    }
    recommended_style = style_genre_map.get(detected, "热血爽文")

    structure_genre_map = {"纪实": "七卷编年"}
    recommended_structure = structure_genre_map.get(detected, "三幕式")

    thrill_genre_map = {"纪实": "纪实舒缓"}
    recommended_thrill = thrill_genre_map.get(detected, "标准节奏")

    quality_genre_map = {"纪实": "纪实严格"}
    recommended_quality = quality_genre_map.get(detected, "标准模式")

    volume_genre_map = {"纪实": "持刃观生观察录(210篇)"}
    recommended_volume = volume_genre_map.get(detected, "中篇(50章)")

    ws = WORLD_SETTING_TEMPLATES.get(detected, {})

    return {
        "success": True,
        "data": {
            "genre": detected,
            "genre_rules": get_genre_rules_block(genre),
            "world_setting": ws.get("template", ""),
            "power_system": ws.get("power_system", ""),
            "key_elements": ws.get("key_elements", []),
            "recommended_writing_style": recommended_style,
            "recommended_plot_structure": recommended_structure,
            "recommended_thrill_density": recommended_thrill,
            "recommended_quality_threshold": recommended_quality,
            "recommended_volume_preset": recommended_volume
        }
    }
