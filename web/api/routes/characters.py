"""
角色管理API路由
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from uuid import uuid4

from web.database import execute_query, fetch_one, fetch_all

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
    characters: List[dict]


@router.get("/")
async def list_characters(novel_id: str):
    characters = fetch_all(
        "SELECT * FROM characters WHERE novel_id = ? ORDER BY created_at",
        (novel_id,)
    )
    return {"success": True, "data": characters}


@router.get("/templates/list")
async def list_character_templates():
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


@router.get("/relationships/{novel_id}")
async def get_relationships(novel_id: str):
    characters = fetch_all(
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


@router.post("/")
async def create_character(character: CharacterCreate):
    char_id = str(uuid4())
    execute_query(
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
    return {"success": True, "message": "角色创建成功", "data": {"character_id": char_id}}


@router.post("/from-template")
async def create_from_template(request: TemplateCreateRequest):
    from web.api.services.quality_prompts import CHARACTER_TEMPLATES
    
    template = CHARACTER_TEMPLATES.get(request.template_key)
    if not template:
        raise HTTPException(
            status_code=400,
            detail=f"无效的模板: {request.template_key}，可选: {list(CHARACTER_TEMPLATES.keys())}"
        )
    
    char_data = dict(template["template"])
    char_data["name"] = request.name
    char_data["role"] = template["role"]
    
    if request.custom_overrides:
        for key, value in request.custom_overrides.items():
            if key in char_data:
                char_data[key] = value
    
    char_id = str(uuid4())
    execute_query(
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
        "message": f"从模板'{template['label']}'创建角色成功",
        "data": {
            "character_id": char_id,
            "name": char_data["name"],
            "role": char_data["role"],
            "template_key": request.template_key,
            "applied_fields": list(char_data.keys())
        }
    }


@router.post("/batch")
async def batch_create_characters(request: BatchCreateRequest):
    results = []
    for char_info in request.characters:
        char_id = str(uuid4())
        try:
            execute_query(
                """INSERT INTO characters 
                   (id, novel_id, name, role, gender, age, personality, appearance,
                    background, relationships, surface_goal, stage_goal, deep_obsession,
                    arc_type, speech_habits, speech_examples, power_level, power_ceiling, power_cost)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (char_id, request.novel_id,
                 char_info.get("name", "未命名"), char_info.get("role", "supporting"),
                 char_info.get("gender", ""), char_info.get("age", ""),
                 char_info.get("personality", ""), char_info.get("appearance", ""),
                 char_info.get("background", ""), char_info.get("relationships", ""),
                 char_info.get("surface_goal", ""), char_info.get("stage_goal", ""),
                 char_info.get("deep_obsession", ""), char_info.get("arc_type", ""),
                 char_info.get("speech_habits", ""), char_info.get("speech_examples", ""),
                 char_info.get("power_level", ""), char_info.get("power_ceiling", ""),
                 char_info.get("power_cost", ""))
            )
            results.append({"name": char_info.get("name"), "id": char_id, "status": "created"})
        except Exception as e:
            results.append({"name": char_info.get("name"), "status": "failed", "error": str(e)})
    
    return {
        "success": True,
        "message": f"批量创建完成: {sum(1 for r in results if r['status']=='created')}/{len(results)}",
        "data": results
    }


@router.get("/{character_id}")
async def get_character(character_id: str):
    character = fetch_one("SELECT * FROM characters WHERE id = ?", (character_id,))
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")
    return {"success": True, "data": character}


@router.put("/{character_id}")
async def update_character(character_id: str, character: CharacterUpdate):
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
    execute_query(query, tuple(params))
    
    return {"success": True, "data": {"message": "角色更新成功"}}


@router.delete("/{character_id}")
async def delete_character(character_id: str):
    execute_query("DELETE FROM characters WHERE id = ?", (character_id,))
    return {"success": True, "data": {"message": "角色已删除"}}
