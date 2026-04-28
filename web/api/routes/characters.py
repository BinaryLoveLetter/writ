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
    """创建角色请求"""
    novel_id: str
    name: str
    role: str = "protagonist"  # protagonist, antagonist, supporting
    gender: str = ""
    age: str = ""
    personality: str = ""
    appearance: str = ""
    background: str = ""
    relationships: str = ""


class CharacterUpdate(BaseModel):
    """更新角色请求"""
    name: Optional[str] = None
    role: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[str] = None
    personality: Optional[str] = None
    appearance: Optional[str] = None
    background: Optional[str] = None
    relationships: Optional[str] = None


@router.get("/")
async def list_characters(novel_id: str):
    """获取小说角色列表"""
    characters = fetch_all(
        "SELECT * FROM characters WHERE novel_id = ? ORDER BY created_at",
        (novel_id,)
    )
    return {"success": True, "data": characters}


@router.get("/{character_id}")
async def get_character(character_id: str):
    """获取角色详情"""
    character = fetch_one("SELECT * FROM characters WHERE id = ?", (character_id,))
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")
    return {"success": True, "data": character}


@router.post("/")
async def create_character(character: CharacterCreate):
    """创建新角色"""
    char_id = str(uuid4())
    execute_query(
        """INSERT INTO characters 
           (id, novel_id, name, role, gender, age, personality, appearance, background, relationships)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (char_id, character.novel_id, character.name, character.role,
         character.gender, character.age, character.personality,
         character.appearance, character.background, character.relationships)
    )
    return {"success": True, "message": "角色创建成功", "character_id": char_id}


@router.put("/{character_id}")
async def update_character(character_id: str, character: CharacterUpdate):
    """更新角色信息"""
    updates = []
    params = []
    
    for field in ['name', 'role', 'gender', 'age', 'personality', 'appearance', 'background', 'relationships']:
        value = getattr(character, field)
        if value is not None:
            updates.append(f"{field} = ?")
            params.append(value)
    
    if not updates:
        raise HTTPException(status_code=400, detail="没有要更新的字段")
    
    params.append(character_id)
    query = f"UPDATE characters SET {', '.join(updates)} WHERE id = ?"
    execute_query(query, tuple(params))
    
    return {"success": True, "message": "角色更新成功"}


@router.delete("/{character_id}")
async def delete_character(character_id: str):
    """删除角色"""
    execute_query("DELETE FROM characters WHERE id = ?", (character_id,))
    return {"success": True, "message": "角色已删除"}


@router.get("/relationships/{novel_id}")
async def get_relationships(novel_id: str):
    """获取角色关系图数据"""
    characters = fetch_all(
        "SELECT id, name, role, relationships FROM characters WHERE novel_id = ?",
        (novel_id,)
    )
    
    # 构建关系图数据
    nodes = []
    links = []
    
    for char in characters:
        nodes.append({
            "id": char['id'],
            "name": char['name'],
            "role": char['role']
        })
        
        # 解析关系
        if char['relationships']:
            relationships = char['relationships'].split(';')
            for rel in relationships:
                if ':' in rel:
                    target_name, rel_type = rel.split(':', 1)
                    # 查找目标角色ID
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
