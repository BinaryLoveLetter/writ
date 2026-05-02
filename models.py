"""
数据模型定义
使用Pydantic定义所有数据结构
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class WorldSetting(BaseModel):
    """世界观设定"""
    genre: str = Field(default="", description="题材类型")
    theme: str = Field(default="", description="主题")
    background: str = Field(default="", description="世界背景描述")
    power_system: Optional[str] = Field(None, description="力量体系")
    rules: List[str] = Field(default_factory=list, description="世界规则")
    factions: List[str] = Field(default_factory=list, description="势力组织")
    geography: Optional[str] = Field(None, description="地理环境")
    history: Optional[str] = Field(None, description="历史背景")
    additional_info: Dict[str, Any] = Field(default_factory=dict, description="其他信息")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class CharacterRelationship(BaseModel):
    """人物关系"""
    character_name: str = Field(default="", description="相关人物姓名")
    relationship_type: str = Field(default="", description="关系类型（朋友/敌人/师徒等）")
    description: str = Field(default="", description="关系描述")
    closeness: int = Field(default=5, ge=-10, le=10, description="亲密度 -10到10，负数为敌对")


class Character(BaseModel):
    """人物卡"""
    name: str = Field(default="", description="姓名")
    role: str = Field(default="", description="角色定位（主角/配角/反派/路人）")
    gender: Optional[str] = Field(None, description="性别")
    age: Optional[int] = Field(None, description="年龄")
    appearance: str = Field(default="", description="外貌特征")
    personality: List[str] = Field(default_factory=list, description="性格特点")
    abilities: List[str] = Field(default_factory=list, description="能力/技能")
    background: str = Field(default="", description="背景故事")
    goals: List[str] = Field(default_factory=list, description="目标/动机")
    relationships: List[CharacterRelationship] = Field(default_factory=list, description="人物关系")
    status: str = Field(default="活跃", description="当前状态")
    level: Optional[str] = Field(None, description="等级/境界")
    items: List[str] = Field(default_factory=list, description="持有物品")
    notes: Dict[str, Any] = Field(default_factory=dict, description="备注信息")
    
    def add_relationship(self, char_name: str, rel_type: str, desc: str, closeness: int = 5):
        """添加人物关系"""
        self.relationships.append(
            CharacterRelationship(
                character_name=char_name,
                relationship_type=rel_type,
                description=desc,
                closeness=closeness
            )
        )


class ChapterOutline(BaseModel):
    """章节大纲"""
    chapter_number: int = Field(default=1, ge=1, description="章节号")
    title: str = Field(default="", description="章节标题")
    key_points: List[str] = Field(default_factory=list, description="关键情节点")
    characters_involved: List[str] = Field(default_factory=list, description="出场人物")
    word_count_target: int = Field(default=4000, ge=3000, le=5000, description="目标字数")
    volume: Optional[str] = Field(None, description="所属卷名")
    summary: Optional[str] = Field(None, description="章节摘要")
    hooks: List[str] = Field(default_factory=list, description="悬念钩子")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class Chapter(BaseModel):
    """章节内容"""
    chapter_number: int = Field(default=1, ge=1, description="章节号")
    title: str = Field(default="", description="章节标题")
    content: str = Field(default="", description="章节正文")
    word_count: int = Field(default=0, ge=0, description="实际字数")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    revised: bool = Field(default=False, description="是否经过修订")
    revision_history: List[Dict[str, Any]] = Field(default_factory=list, description="修订历史")
    tags: List[str] = Field(default_factory=list, description="标签")
    
    def get_preview(self, lines: int = 10) -> str:
        """获取章节预览"""
        text_lines = self.content.split('\n')
        preview_lines = text_lines[:lines]
        return '\n'.join(preview_lines)


class ConsistencyCheckResult(BaseModel):
    """一致性检查结果"""
    is_consistent: bool = Field(default=True, description="是否一致")
    issues: List[str] = Field(default_factory=list, description="发现的问题")
    suggestions: List[str] = Field(default_factory=list, description="修正建议")
    checked_items: List[str] = Field(default_factory=list, description="检查项目")
    timestamp: datetime = Field(default_factory=datetime.now, description="检查时间")


class MemoryEntry(BaseModel):
    """记忆条目"""
    type: str = Field(default="event", description="记忆类型（event/character/setting/item）")
    content: str = Field(default="", description="记忆内容")
    chapter_number: int = Field(default=0, description="来源章节")
    importance: int = Field(default=5, ge=1, le=10, description="重要程度 1-10")
    timestamp: datetime = Field(default_factory=datetime.now, description="记录时间")


class NovelState(BaseModel):
    """小说完整状态"""
    # 基本信息
    title: Optional[str] = Field(None, description="小说标题")
    genre: str = Field(default="", description="题材")
    theme: str = Field(default="", description="主题")
    user_settings: Optional[str] = Field(None, description="用户自定义设定")
    
    # 核心数据
    world_setting: Optional[WorldSetting] = Field(None, description="世界观设定")
    characters: List[Character] = Field(default_factory=list, description="人物列表")
    outlines: List[ChapterOutline] = Field(default_factory=list, description="章节大纲")
    chapters: List[Chapter] = Field(default_factory=list, description="已写章节")
    
    # 记忆系统
    memories: List[MemoryEntry] = Field(default_factory=list, description="记忆库")
    recent_chapters_summary: str = Field(default="", description="最近章节摘要")
    
    # 统计信息
    total_chapters_planned: int = Field(default=50, description="计划总章节数")
    current_chapter: int = Field(default=0, description="当前章节进度")
    total_words: int = Field(default=0, description="总字数")
    
    # 元数据
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")
    last_generated_chapter: Optional[int] = Field(None, description="最后生成的章节号")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    def add_chapter(self, chapter: Chapter):
        """添加章节并更新状态"""
        # 检查是否已存在该章节
        existing_idx = None
        for idx, ch in enumerate(self.chapters):
            if ch.chapter_number == chapter.chapter_number:
                existing_idx = idx
                break
        
        if existing_idx is not None:
            self.chapters[existing_idx] = chapter
        else:
            self.chapters.append(chapter)
        
        # 排序
        self.chapters.sort(key=lambda x: x.chapter_number)
        
        # 更新统计
        self.current_chapter = max(self.current_chapter, chapter.chapter_number)
        self.total_words = sum(ch.word_count for ch in self.chapters)
        self.last_generated_chapter = chapter.chapter_number
        self.updated_at = datetime.now()
    
    def get_character_by_name(self, name: str) -> Optional[Character]:
        """根据姓名查找人物"""
        for char in self.characters:
            if char.name == name:
                return char
        return None
    
    def get_outline_by_chapter(self, chapter_number: int) -> Optional[ChapterOutline]:
        """根据章节号获取大纲"""
        for outline in self.outlines:
            if outline.chapter_number == chapter_number:
                return outline
        return None
    
    def get_recent_summaries(self, count: int = 5) -> List[Chapter]:
        """获取最近N章的详细信息"""
        sorted_chapters = sorted(self.chapters, key=lambda x: x.chapter_number, reverse=True)
        return sorted_chapters[:count]
    
    def get_all_chapters_summary(self) -> str:
        """获取所有章节的简要索引"""
        summaries = []
        for ch in sorted(self.chapters, key=lambda x: x.chapter_number):
            # 取每章前100字作为摘要
            preview = ch.content[:100].replace('\n', ' ') + "..."
            summaries.append(f"第{ch.chapter_number}章 {ch.title}: {preview}")
        return '\n'.join(summaries)
    
    def update_memory(self, entry: MemoryEntry):
        """更新记忆"""
        self.memories.append(entry)
        self.updated_at = datetime.now()
    
    def get_important_memories(self, min_importance: int = 7) -> List[MemoryEntry]:
        """获取重要记忆"""
        return [m for m in self.memories if m.importance >= min_importance]
    
    def to_dict(self) -> dict:
        """转换为字典（用于JSON序列化）"""
        return self.dict()
    
    @classmethod
    def from_dict(cls, data: dict) -> 'NovelState':
        """从字典创建实例"""
        return cls(**data)
