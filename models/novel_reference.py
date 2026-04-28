"""
小说参考数据库模型
支持大规模数据存储和快速检索
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime
from enum import Enum


class PlotType(str, Enum):
    """剧情类型枚举"""
    ROMANCE = "romance"  # 言情
    CEO = "ceo"  # 霸道总裁
    FANTASY = "fantasy"  # 玄幻
    URBAN = "urban"  # 都市
    HISTORICAL = "historical"  # 历史
    SCI_FI = "sci_fi"  # 科幻
    HORROR = "horror"  # 恐怖
    WUXIA = "wuxia"  # 武侠
    XIANXIA = "xianxia"  # 仙侠
    OTHER = "other"  # 其他


class NovelReference(BaseModel):
    """小说参考条目"""
    
    id: str = Field(..., description="唯一ID")
    title: str = Field(..., description="小说标题")
    author: str = Field(default="", description="作者")
    
    # 分类信息
    plot_types: List[PlotType] = Field(default_factory=list, description="剧情类型标签")
    tags: List[str] = Field(default_factory=list, description="自定义标签")
    
    # 内容摘要
    summary: str = Field(default="", description="故事简介/摘要")
    key_plots: List[str] = Field(default_factory=list, description="关键剧情点")
    character_archetypes: List[str] = Field(default_factory=list, description="角色原型")
    
    # 详细内容（可以存储全文或章节）
    full_text: Optional[str] = Field(None, description="完整文本（可选）")
    chapters: Dict[str, str] = Field(default_factory=dict, description="章节内容 {chapter_name: content}")
    
    # 元数据
    word_count: int = Field(default=0, description="字数")
    created_at: datetime = Field(default_factory=datetime.now, description="添加时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")
    
    # 使用统计
    view_count: int = Field(default=0, description="查看次数")
    reference_count: int = Field(default=0, description="被参考次数")
    
    # 用户评价
    rating: float = Field(default=0.0, ge=0.0, le=5.0, description="评分 0-5")
    notes: str = Field(default="", description="个人笔记")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class SearchQuery(BaseModel):
    """搜索查询"""
    
    keywords: List[str] = Field(default_factory=list, description="关键词列表")
    plot_types: List[PlotType] = Field(default_factory=list, description="剧情类型过滤")
    tags: List[str] = Field(default_factory=list, description="标签过滤")
    min_rating: float = Field(default=0.0, ge=0.0, le=5.0, description="最低评分")
    limit: int = Field(default=20, ge=1, le=100, description="返回结果数量限制")
    

class SearchResult(BaseModel):
    """搜索结果"""
    
    novel: NovelReference
    relevance_score: float = Field(..., ge=0.0, le=1.0, description="相关度分数 0-1")
    matched_keywords: List[str] = Field(default_factory=list, description="匹配的关键词")
    matched_tags: List[str] = Field(default_factory=list, description="匹配的标签")


class ReferenceSummary(BaseModel):
    """参考总结"""
    
    novel_id: str
    novel_title: str
    
    # AI生成的总结
    plot_summary: str = Field(..., description="剧情总结")
    key_elements: List[str] = Field(default_factory=list, description="关键元素")
    writing_techniques: List[str] = Field(default_factory=list, description="写作技巧")
    applicable_scenarios: List[str] = Field(default_factory=list, description="适用场景")
    
    # 用户反馈
    user_satisfied: bool = Field(default=False, description="用户是否满意")
    user_feedback: str = Field(default="", description="用户反馈")
    
    generated_at: datetime = Field(default_factory=datetime.now)
