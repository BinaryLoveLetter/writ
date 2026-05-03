"""
示例数据API - 提供一键导入示例小说功能
"""
from fastapi import APIRouter, HTTPException
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from web.api.services.example_data import generate_example_novels
from web.database import get_connection
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/examples/import")
def import_example_novels():
    """
    导入示例小说数据
    
    Returns:
        导入结果，包含成功导入的小说数量
    """
    try:
        examples = generate_example_novels()
        
        imported_count = 0
        
        with get_connection() as conn:
            cursor = conn.cursor()
            
            for novel in examples:
                try:
                    cursor.execute("""
                        INSERT INTO novels (id, title, author, genre, description, created_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        novel["id"],
                        novel["title"],
                        novel["author"],
                        novel["genre"],
                        novel["description"],
                        novel["created_at"]
                    ))
                    
                    for char in novel.get("characters", []):
                        cursor.execute("""
                            INSERT INTO characters (id, novel_id, name, role, description, personality, abilities)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                        """, (
                            Path(novel["id"]).stem + "_" + char["name"],
                            novel["id"],
                            char["name"],
                            char["role"],
                            char["description"],
                            char["personality"],
                            char["abilities"]
                        ))
                    
                    for chapter in novel.get("chapters", []):
                        cursor.execute("""
                            INSERT INTO chapter_outlines (id, novel_id, chapter_number, title, outline, word_count_target)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (
                            f"{novel['id']}_ch{chapter['chapter_number']}",
                            novel["id"],
                            chapter["chapter_number"],
                            chapter["title"],
                            chapter["outline"],
                            chapter["word_count_target"]
                        ))
                    
                    imported_count += 1
                    
                except Exception as e:
                    logger.error(f"导入小说 {novel['title']} 失败: {e}")
                    continue
        
        logger.info(f"✅ 成功导入 {imported_count} 部示例小说")
        
        return {
            "success": True,
            "data": {
                "message": f"成功导入 {imported_count} 部示例小说",
                "count": imported_count,
                "novels": [
                    {
                        "id": n["id"],
                        "title": n["title"],
                        "genre": n["genre"]
                    }
                    for n in examples[:imported_count]
                ]
            }
        }
        
    except Exception as e:
        logger.error(f"❌ 导入示例数据失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="导入失败")


@router.get("/examples/preview")
def preview_examples():
    """
    预览示例小说（不导入）
    
    Returns:
        示例小说列表（不含详细内容）
    """
    try:
        examples = generate_example_novels()
        
        # 只返回基本信息
        preview_data = [
            {
                "title": novel["title"],
                "genre": novel["genre"],
                "description": novel["description"],
                "character_count": len(novel.get("characters", [])),
                "chapter_count": len(novel.get("chapters", []))
            }
            for novel in examples
        ]
        
        return {
            "success": True,
            "data": preview_data
        }
        
    except Exception as e:
        logger.error(f"❌ 获取示例预览失败: {e}")
        raise HTTPException(status_code=500, detail="获取失败")
