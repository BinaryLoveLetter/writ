"""
长篇小说记忆管理系统
功能：追踪情节、角色状态、伏笔线索，确保长篇连贯性
"""
from typing import Dict, List, Optional
from datetime import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from web.database import execute_query, fetch_all, fetch_one


class NovelMemory:
    """小说记忆管理器"""
    
    def __init__(self, novel_id: str):
        self.novel_id = novel_id
        self.memory_db = self._init_memory_db()
    
    def _init_memory_db(self) -> Dict:
        """初始化记忆数据库结构"""
        return {
            "character_states": {},      # 角色当前状态
            "plot_timeline": [],         # 情节时间线
            "foreshadowing": [],         # 伏笔列表
            "relationships": {},         # 角色关系变化
            "world_rules": {},          # 世界观规则
            "style_guide": {},          # 文风指南
            "chapter_summaries": {},    # 章节摘要索引
        }
    
    # ========== 角色状态管理 ==========
    
    def update_character_state(self, character_name: str, state_update: Dict, chapter_num: int):
        """更新角色状态"""
        if character_name not in self.memory_db["character_states"]:
            self.memory_db["character_states"][character_name] = {
                "history": [],
                "current": {}
            }
        
        state_record = {
            "chapter": chapter_num,
            "timestamp": datetime.now().isoformat(),
            "changes": state_update
        }
        
        self.memory_db["character_states"][character_name]["history"].append(state_record)
        self.memory_db["character_states"][character_name]["current"].update(state_update)
        
        # 持久化到数据库
        self._save_to_db("character_states", character_name, state_record)
    
    def get_character_state(self, character_name: str, chapter_num: int = None) -> Dict:
        """获取角色在指定章节的状态"""
        if character_name not in self.memory_db["character_states"]:
            return {}
        
        if chapter_num is None:
            return self.memory_db["character_states"][character_name]["current"]
        
        # 查找指定章节前的最新状态
        history = self.memory_db["character_states"][character_name]["history"]
        relevant_states = [s for s in history if s["chapter"] <= chapter_num]
        
        if not relevant_states:
            return {}
        
        # 合并所有状态变化
        merged_state = {}
        for state in relevant_states:
            merged_state.update(state["changes"])
        
        return merged_state
    
    def get_character_arc(self, character_name: str) -> List[Dict]:
        """获取角色成长弧线"""
        if character_name not in self.memory_db["character_states"]:
            return []
        
        return self.memory_db["character_states"][character_name]["history"]
    
    # ========== 情节时间线管理 ==========
    
    def add_plot_event(self, event: Dict, chapter_num: int):
        """添加情节点到时间线"""
        event_record = {
            "chapter": chapter_num,
            "timestamp": datetime.now().isoformat(),
            "event": event
        }
        
        self.memory_db["plot_timeline"].append(event_record)
        
        # 按章节排序
        self.memory_db["plot_timeline"].sort(key=lambda x: x["chapter"])
        
        # 持久化
        self._save_to_db("plot_events", f"ch{chapter_num}_{len(self.memory_db['plot_timeline'])}", event_record)
    
    def get_recent_events(self, chapter_num: int, count: int = 5) -> List[Dict]:
        """获取最近的情节点（用于上下文）"""
        recent = [e for e in self.memory_db["plot_timeline"] 
                  if e["chapter"] <= chapter_num]
        
        return recent[-count:] if recent else []
    
    def check_timeline_consistency(self, new_event: Dict, chapter_num: int) -> List[str]:
        """检查时间线一致性"""
        issues = []
        
        # 检查是否有矛盾的事件
        for event in self.memory_db["plot_timeline"]:
            if event["chapter"] > chapter_num:
                continue
            
            # 这里可以添加具体的逻辑检查
            # 例如：角色不能同时出现在两个地方
        
        return issues
    
    # ========== 伏笔管理 ==========
    
    def plant_foreshadowing(self, foreshadow: Dict, chapter_num: int):
        """埋下伏笔"""
        foreshadow_record = {
            "id": f"f_{len(self.memory_db['foreshadowing']) + 1}",
            "chapter_planted": chapter_num,
            "chapter_resolved": None,
            "description": foreshadow.get("description", ""),
            "type": foreshadow.get("type", "clue"),  # clue/hint/mystery
            "importance": foreshadow.get("importance", "medium"),  # low/medium/high
            "status": "planted",  # planted/resolved/dropped
            "related_characters": foreshadow.get("characters", []),
            "resolution_hint": foreshadow.get("resolution_hint", "")
        }
        
        self.memory_db["foreshadowing"].append(foreshadow_record)
        self._save_to_db("foreshadowing", foreshadow_record["id"], foreshadow_record)
    
    def resolve_foreshadowing(self, foreshadow_id: str, chapter_num: int):
        """回收伏笔"""
        for foreshadow in self.memory_db["foreshadowing"]:
            if foreshadow["id"] == foreshadow_id:
                foreshadow["chapter_resolved"] = chapter_num
                foreshadow["status"] = "resolved"
                self._update_db("foreshadowing", foreshadow_id, foreshadow)
                break
    
    def get_active_foreshadowing(self, chapter_num: int) -> List[Dict]:
        """获取尚未回收的伏笔"""
        return [f for f in self.memory_db["foreshadowing"] 
                if f["chapter_planted"] <= chapter_num and f["status"] == "planted"]
    
    def get_foreshadowing_reminder(self, chapter_num: int) -> str:
        """生成伏笔提醒（用于Prompt）"""
        active = self.get_active_foreshadowing(chapter_num)
        
        if not active:
            return "当前没有需要处理的伏笔。"
        
        reminder = "【重要伏笔提醒】\n以下伏笔需要在后续章节中回收或呼应：\n\n"
        
        for f in active[:5]:  # 最多显示5个
            chapters_passed = chapter_num - f["chapter_planted"]
            urgency = "紧急" if chapters_passed > 10 else "注意" if chapters_passed > 5 else "可延后"
            
            reminder += f"- [{urgency}] {f['description']} (第{f['chapter_planted']}章埋下)\n"
            if f.get("resolution_hint"):
                reminder += f"  提示：{f['resolution_hint']}\n"
        
        return reminder
    
    # ========== 角色关系管理 ==========
    
    def update_relationship(self, char1: str, char2: str, relationship_change: Dict, chapter_num: int):
        """更新角色关系"""
        key = f"{char1}_{char2}"
        
        if key not in self.memory_db["relationships"]:
            self.memory_db["relationships"][key] = {
                "history": [],
                "current_status": "unknown"
            }
        
        change_record = {
            "chapter": chapter_num,
            "change": relationship_change
        }
        
        self.memory_db["relationships"][key]["history"].append(change_record)
        self.memory_db["relationships"][key]["current_status"] = relationship_change.get("new_status", "unknown")
    
    def get_relationship_status(self, char1: str, char2: str, chapter_num: int = None) -> Dict:
        """获取角色关系状态"""
        key = f"{char1}_{char2}"
        
        if key not in self.memory_db["relationships"]:
            return {"status": "unknown", "history": []}
        
        if chapter_num is None:
            return self.memory_db["relationships"][key]
        
        # 获取指定章节前的关系历史
        history = [h for h in self.memory_db["relationships"][key]["history"] 
                   if h["chapter"] <= chapter_num]
        
        return {
            "history": history,
            "current_status": history[-1]["change"]["new_status"] if history else "unknown"
        }
    
    # ========== 章节摘要索引 ==========
    
    def add_chapter_summary(self, chapter_num: int, summary: Dict):
        """添加章节摘要"""
        self.memory_db["chapter_summaries"][chapter_num] = {
            "summary": summary.get("summary", ""),
            "key_events": summary.get("key_events", []),
            "character_developments": summary.get("character_developments", []),
            "new_elements": summary.get("new_elements", []),  # 新引入的元素
            "word_count": summary.get("word_count", 0),
            "generated_at": datetime.now().isoformat()
        }
        
        self._save_to_db("chapter_summaries", f"ch{chapter_num}", 
                        self.memory_db["chapter_summaries"][chapter_num])
    
    def get_context_for_chapter(self, current_chapter: int, window: int = 3) -> str:
        """获取当前章节的上下文信息"""
        context_parts = []
        
        # 前情提要
        start_chapter = max(1, current_chapter - window)
        for ch_num in range(start_chapter, current_chapter):
            if ch_num in self.memory_db["chapter_summaries"]:
                summary = self.memory_db["chapter_summaries"][ch_num]
                context_parts.append(f"第{ch_num}章：{summary['summary'][:100]}...")
        
        # 关键角色当前状态
        active_characters = set()
        for ch_num in range(start_chapter, current_chapter):
            if ch_num in self.memory_db["chapter_summaries"]:
                for dev in self.memory_db["chapter_summaries"][ch_num].get("character_developments", []):
                    active_characters.add(dev.get("character", ""))
        
        character_context = []
        for char_name in list(active_characters)[:5]:  # 最多5个角色
            state = self.get_character_state(char_name, current_chapter - 1)
            if state:
                character_context.append(f"{char_name}当前状态：{json.dumps(state, ensure_ascii=False)}")
        
        # 伏笔提醒
        foreshadowing_reminder = self.get_foreshadowing_reminder(current_chapter)
        
        # 组装完整上下文
        full_context = "【创作上下文】\n\n"
        
        if context_parts:
            full_context += "## 前情提要\n" + "\n".join(context_parts) + "\n\n"
        
        if character_context:
            full_context += "## 主要角色当前状态\n" + "\n".join(character_context) + "\n\n"
        
        full_context += foreshadowing_reminder + "\n"
        
        return full_context
    
    # ========== 文风指南 ==========
    
    def set_style_guide(self, style_rules: Dict):
        """设置文风指南"""
        self.memory_db["style_guide"] = style_rules
        self._save_to_db("style_guide", "global", style_rules)
    
    def get_style_guide(self) -> Dict:
        """获取文风指南"""
        return self.memory_db["style_guide"]
    
    # ========== 数据库持久化 ==========
    
    def _save_to_db(self, table: str, key: str, data: Dict):
        """保存数据到数据库"""
        try:
            execute_query("""
                INSERT OR REPLACE INTO novel_memory (novel_id, memory_type, memory_key, memory_data, updated_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                self.novel_id,
                table,
                key,
                json.dumps(data, ensure_ascii=False),
                datetime.now().isoformat()
            ))
        except Exception as e:
            print(f"保存记忆失败: {e}")
    
    def _update_db(self, table: str, key: str, data: Dict):
        """更新数据库记录"""
        self._save_to_db(table, key, data)
    
    def load_from_db(self):
        """从数据库加载记忆"""
        try:
            results = fetch_all("""
                SELECT memory_type, memory_key, memory_data 
                FROM novel_memory 
                WHERE novel_id = ?
            """, (self.novel_id,))
            
            for row in results:
                memory_type, memory_key, memory_data = row
                data = json.loads(memory_data)
                
                if memory_type in self.memory_db:
                    if isinstance(self.memory_db[memory_type], dict):
                        self.memory_db[memory_type][memory_key] = data
                    elif isinstance(self.memory_db[memory_type], list):
                        self.memory_db[memory_type].append(data)
        except Exception as e:
            print(f"加载记忆失败: {e}")
    
    # ========== 导出和导入 ==========
    
    def export_memory(self) -> Dict:
        """导出完整记忆"""
        return {
            "novel_id": self.novel_id,
            "exported_at": datetime.now().isoformat(),
            "memory": self.memory_db
        }
    
    def import_memory(self, memory_data: Dict):
        """导入记忆数据"""
        if "memory" in memory_data:
            self.memory_db.update(memory_data["memory"])


# ========== 辅助函数 ==========

def create_novel_memory(novel_id: str) -> NovelMemory:
    """创建小说记忆管理器"""
    memory = NovelMemory(novel_id)
    memory.load_from_db()
    return memory


def get_memory_context(novel_id: str, chapter_num: int) -> str:
    """快速获取某章节的创作上下文"""
    memory = create_novel_memory(novel_id)
    return memory.get_context_for_chapter(chapter_num)
