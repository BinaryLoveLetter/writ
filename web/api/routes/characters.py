"""
角色管理API路由
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from uuid import uuid4
import logging

from web.database import execute_query, fetch_one, fetch_all, async_execute_query, async_fetch_one, async_fetch_all

logger = logging.getLogger(__name__)
router = APIRouter()


class CharacterCreate(BaseModel):
    novel_id: str
    name: str
    role: str = "protagonist"
    gender: str = ""
    age: str = ""
    personality: str = ""
    appearance: str = ""
    background: str = ""
    relationships: str = ""
    surface_goal: str = ""
    stage_goal: str = ""
    deep_obsession: str = ""
    arc_type: str = ""
    speech_habits: str = ""
    speech_examples: str = ""
    power_level: str = ""
    power_ceiling: str = ""
    power_cost: str = ""


class CharacterUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[str] = None
    personality: Optional[str] = None
    appearance: Optional[str] = None
    background: Optional[str] = None
    relationships: Optional[str] = None
    surface_goal: Optional[str] = None
    stage_goal: Optional[str] = None
    deep_obsession: Optional[str] = None
    arc_type: Optional[str] = None
    speech_habits: Optional[str] = None
    speech_examples: Optional[str] = None
    power_level: Optional[str] = None
    power_ceiling: Optional[str] = None
    power_cost: Optional[str] = None


class TemplateCreateRequest(BaseModel):
    novel_id: str
    template_key: str
    name: str
    custom_overrides: Optional[dict] = None


class BatchCreateRequest(BaseModel):
    novel_id: str
    characters: List[CharacterCreate]


@router.get("/")
async def list_characters(novel_id: str):
    try:
        characters = await async_fetch_all(
            "SELECT * FROM characters WHERE novel_id = ? ORDER BY created_at",
            (novel_id,)
        )
        return {"success": True, "data": characters}
    except Exception as e:
        logger.error(f"获取角色列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取角色列表失败")


@router.get("/templates/list")
async def list_character_templates():
    try:
        from web.api.services.quality_prompts import CHARACTER_TEMPLATES
        templates = []
        for key, val in CHARACTER_TEMPLATES.items():
            templates.append({
                "key": key,
                "label": val["label"],
                "role": val["role"],
                "fields": list(val["template"].keys())
            })
        return {"success": True, "data": templates}
    except Exception as e:
        logger.error(f"获取角色模板失败: {e}")
        raise HTTPException(status_code=500, detail="获取角色模板失败")


@router.get("/relationships/{novel_id}")
async def get_relationships(novel_id: str):
    try:
        characters = await async_fetch_all(
            "SELECT id, name, role, relationships FROM characters WHERE novel_id = ?",
            (novel_id,)
        )
        nodes = []
        links = []
        for char in characters:
            nodes.append({
                "id": char['id'],
                "name": char['name'],
                "role": char['role']
            })
            if char['relationships']:
                relationships = char['relationships'].split(';')
                for rel in relationships:
                    if ':' in rel:
                        target_name, rel_type = rel.split(':', 1)
                        for target in characters:
                            if target['name'] == target_name.strip():
                                links.append({
                                    "source": char['id'],
                                    "target": target['id'],
                                    "type": rel_type.strip()
                                })
        return {
            "success": True,
            "data": {
                "nodes": nodes,
                "links": links
            }
        }
    except Exception as e:
        logger.error(f"获取角色关系失败: {e}")
        raise HTTPException(status_code=500, detail="获取角色关系失败")


@router.post("/")
async def create_character(character: CharacterCreate):
    if not character.name or not character.name.strip():
        raise HTTPException(status_code=400, detail="角色姓名不能为空")
    try:
        char_id = str(uuid4())
        await async_execute_query(
            """INSERT INTO characters
               (id, novel_id, name, role, gender, age, personality, appearance, background, relationships,
                surface_goal, stage_goal, deep_obsession, arc_type, speech_habits, speech_examples,
                power_level, power_ceiling, power_cost)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (char_id, character.novel_id, character.name, character.role,
             character.gender, character.age, character.personality,
             character.appearance, character.background, character.relationships,
             character.surface_goal, character.stage_goal, character.deep_obsession,
             character.arc_type, character.speech_habits, character.speech_examples,
             character.power_level, character.power_ceiling, character.power_cost)
        )
        return {"success": True, "data": {"character_id": char_id, "message": "角色创建成功"}}
    except Exception as e:
        logger.error(f"创建角色失败: {e}")
        raise HTTPException(status_code=500, detail="创建角色失败")


@router.post("/from-template")
async def create_from_template(request: TemplateCreateRequest):
    try:
        from web.api.services.quality_prompts import CHARACTER_TEMPLATES

        template = CHARACTER_TEMPLATES.get(request.template_key)
        if not template:
            raise HTTPException(
                status_code=400,
                detail=f"无效的模板: {request.template_key}"
            )

        char_data = dict(template["template"])
        char_data["name"] = request.name
        char_data["role"] = template["role"]

        if request.custom_overrides:
            for key, value in request.custom_overrides.items():
                if key in char_data:
                    char_data[key] = value

        char_id = str(uuid4())
        await async_execute_query(
            """INSERT INTO characters
               (id, novel_id, name, role, personality, background,
                surface_goal, stage_goal, deep_obsession, arc_type,
                speech_habits, speech_examples)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (char_id, request.novel_id, char_data["name"], char_data["role"],
             char_data.get("personality", ""), char_data.get("background", ""),
             char_data.get("surface_goal", ""), char_data.get("stage_goal", ""),
             char_data.get("deep_obsession", ""), char_data.get("arc_type", ""),
             char_data.get("speech_habits", ""), char_data.get("speech_examples", ""))
        )

        return {
            "success": True,
            "data": {
                "character_id": char_id,
                "name": char_data["name"],
                "role": char_data["role"],
                "template_key": request.template_key,
                "message": f"从模板'{template['label']}'创建角色成功"
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"从模板创建角色失败: {e}")
        raise HTTPException(status_code=500, detail="从模板创建角色失败")


@router.post("/batch")
def batch_create_characters(request: BatchCreateRequest):
    if len(request.characters) > 50:
        raise HTTPException(status_code=400, detail="单次批量创建不能超过50个角色")
    results = []
    for char_info in request.characters:
        char_data = char_info.model_dump()
        char_id = str(uuid4())
        try:
            execute_query(
                """INSERT INTO characters
                   (id, novel_id, name, role, gender, age, personality, appearance,
                    background, relationships, surface_goal, stage_goal, deep_obsession,
                    arc_type, speech_habits, speech_examples, power_level, power_ceiling, power_cost)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (char_id, request.novel_id,
                 char_data.get("name", "未命名"), char_data.get("role", "supporting"),
                 char_data.get("gender", ""), char_data.get("age", ""),
                 char_data.get("personality", ""), char_data.get("appearance", ""),
                 char_data.get("background", ""), char_data.get("relationships", ""),
                 char_data.get("surface_goal", ""), char_data.get("stage_goal", ""),
                 char_data.get("deep_obsession", ""), char_data.get("arc_type", ""),
                 char_data.get("speech_habits", ""), char_data.get("speech_examples", ""),
                 char_data.get("power_level", ""), char_data.get("power_ceiling", ""),
                 char_data.get("power_cost", ""))
            )
            results.append({"name": char_data.get("name"), "id": char_id, "status": "created"})
        except Exception as e:
            logger.error(f"批量创建角色失败: {e}")
            results.append({"name": char_data.get("name"), "status": "failed"})

    return {
        "success": True,
        "data": {
            "results": results,
            "message": f"批量创建完成: {sum(1 for r in results if r['status']=='created')}/{len(results)}"
        }
    }


@router.get("/{character_id}")
async def get_character(character_id: str):
    try:
        character = await async_fetch_one("SELECT * FROM characters WHERE id = ?", (character_id,))
        if not character:
            raise HTTPException(status_code=404, detail="角色不存在")
        return {"success": True, "data": character}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取角色详情失败: {e}")
        raise HTTPException(status_code=500, detail="获取角色详情失败")


@router.put("/{character_id}")
async def update_character(character_id: str, character: CharacterUpdate):
    try:
        existing = await async_fetch_one("SELECT id FROM characters WHERE id = ?", (character_id,))
        if not existing:
            raise HTTPException(status_code=404, detail="角色不存在")

        updates = []
        params = []

        for field in ['name', 'role', 'gender', 'age', 'personality', 'appearance', 'background', 'relationships',
                      'surface_goal', 'stage_goal', 'deep_obsession', 'arc_type', 'speech_habits', 'speech_examples',
                      'power_level', 'power_ceiling', 'power_cost']:
            value = getattr(character, field)
            if value is not None:
                updates.append(f"{field} = ?")
                params.append(value)

        if not updates:
            raise HTTPException(status_code=400, detail="没有要更新的字段")

        params.append(character_id)
        query = f"UPDATE characters SET {', '.join(updates)} WHERE id = ?"
        await async_execute_query(query, tuple(params))

        return {"success": True, "data": {"message": "角色更新成功"}}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新角色失败: {e}")
        raise HTTPException(status_code=500, detail="更新角色失败")


@router.delete("/{character_id}")
async def delete_character(character_id: str):
    try:
        existing = await async_fetch_one("SELECT id FROM characters WHERE id = ?", (character_id,))
        if not existing:
            raise HTTPException(status_code=404, detail="角色不存在")
        await async_execute_query("DELETE FROM characters WHERE id = ?", (character_id,))
        return {"success": True, "data": {"message": "角色已删除"}}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除角色失败: {e}")
        raise HTTPException(status_code=500, detail="删除角色失败")
