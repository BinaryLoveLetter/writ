"""
Prompt渲染引擎
使用Jinja2模板系统渲染Prompt
"""
from pathlib import Path
from typing import Dict, Any, Optional
from jinja2 import Environment, FileSystemLoader, Template
from config import config
import logging

logger = logging.getLogger(__name__)


class PromptEngine:
    """Prompt模板渲染引擎"""
    
    def __init__(self):
        self.prompts_dir = config.prompts_dir
        
        if not self.prompts_dir.exists():
            logger.warning(f"Prompt模板目录不存在: {self.prompts_dir}")
            self.prompts_dir.mkdir(parents=True, exist_ok=True)
        
        self.env = Environment(
            loader=FileSystemLoader(str(self.prompts_dir)),
            trim_blocks=True,
            lstrip_blocks=True
        )
        
        self._template_cache: Dict[str, Template] = {}
    
    def render_template(self, template_path: str, **kwargs) -> str:
        """
        渲染指定模板
        
        Args:
            template_path: 模板相对路径（相对于prompts目录）
            **kwargs: 模板变量
        
        Returns:
            渲染后的文本
        """
        try:
            # 检查缓存
            if template_path not in self._template_cache:
                # 加载模板
                template = self.env.get_template(template_path)
                self._template_cache[template_path] = template
            else:
                template = self._template_cache[template_path]
            
            # 渲染
            rendered = template.render(**kwargs)
            
            logger.debug(f"模板渲染成功: {template_path}")
            return rendered
        
        except Exception as e:
            logger.error(f"模板渲染失败 [{template_path}]: {e}")
            raise
    
    def render_system_prompt(self, template_name: str = "system/base_system.md", 
                            **kwargs) -> str:
        """
        渲染系统级Prompt
        
        Args:
            template_name: 模板名称
            **kwargs: 模板变量
        
        Returns:
            渲染后的系统Prompt
        """
        # 添加默认变量
        default_kwargs = {
            "min_words": config.min_chapter_words,
            "max_words": config.max_chapter_words,
        }
        default_kwargs.update(kwargs)
        
        return self.render_template(template_name, **default_kwargs)
    
    def render_world_building_prompt(self, genre: str, theme: str, 
                                    user_settings: str = "") -> str:
        """
        渲染世界观生成Prompt
        
        Args:
            genre: 题材类型
            theme: 主题
            user_settings: 用户自定义设定
        
        Returns:
            渲染后的Prompt
        """
        return self.render_template(
            "outline/world_building.md",
            genre=genre,
            theme=theme,
            user_settings=user_settings or "无特殊设定"
        )
    
    def render_character_prompt(self, world_setting: str, character_role: str,
                               relationships: str = "") -> str:
        """
        渲染人物生成Prompt
        
        Args:
            world_setting: 世界观设定
            character_role: 角色定位
            relationships: 关系网描述
        
        Returns:
            渲染后的Prompt
        """
        return self.render_template(
            "character/character_creation.md",
            world_setting=world_setting,
            character_role=character_role,
            relationships=relationships
        )
    
    def render_outline_prompt(self, world_setting: str, characters: str,
                             total_chapters: int, volume_structure: str = "",
                             genre: str = "", theme: str = "") -> str:
        """
        渲染大纲生成Prompt
        
        Args:
            world_setting: 世界观设定
            characters: 人物列表描述
            total_chapters: 总章节数
            volume_structure: 分卷结构
            genre: 题材
            theme: 主题
        
        Returns:
            渲染后的Prompt
        """
        return self.render_template(
            "outline/chapter_outline.md",
            world_setting=world_setting,
            characters=characters,
            total_chapters=total_chapters,
            volume_structure=volume_structure,
            genre=genre,
            theme=theme
        )
    
    def render_chapter_prompt(self, chapter_number: int, chapter_title: str,
                             key_points: list, characters_involved: list,
                             word_count_target: int, previous_chapters_summary: str,
                             active_characters: list) -> str:
        """
        渲染章节写作Prompt
        
        Args:
            chapter_number: 章节号
            chapter_title: 章节标题
            key_points: 关键情节点
            characters_involved: 出场人物
            word_count_target: 目标字数
            previous_chapters_summary: 前文摘要
            active_characters: 出场人物详细信息
        
        Returns:
            渲染后的Prompt
        """
        return self.render_template(
            "chapter/chapter_write.md",
            chapter_number=chapter_number,
            chapter_title=chapter_title,
            key_points=key_points,
            characters_involved="、".join(characters_involved),
            word_count_target=word_count_target,
            min_words=config.min_chapter_words,
            max_words=config.max_chapter_words,
            previous_chapters_summary=previous_chapters_summary,
            active_characters=active_characters
        )
    
    def render_consistency_prompt(self, world_setting: str, characters: list,
                                 recent_chapters_summary: str, chapter_number: int,
                                 chapter_title: str, chapter_content: str) -> str:
        """
        渲染一致性检查Prompt
        
        Args:
            world_setting: 世界观设定
            characters: 人物列表
            recent_chapters_summary: 最近章节摘要
            chapter_number: 章节号
            chapter_title: 章节标题
            chapter_content: 章节内容
        
        Returns:
            渲染后的Prompt
        """
        return self.render_template(
            "consistency/consistency_check.md",
            world_setting=world_setting,
            characters=characters,
            recent_chapters_summary=recent_chapters_summary,
            chapter_number=chapter_number,
            chapter_title=chapter_title,
            chapter_content=chapter_content
        )
    
    def render_revise_prompt(self, chapter_number: int, chapter_title: str,
                            original_content: str, revision_instruction: str,
                            world_setting: str, related_characters: list) -> str:
        """
        渲染修订Prompt
        
        Args:
            chapter_number: 章节号
            chapter_title: 章节标题
            original_content: 原文内容
            revision_instruction: 修订指令
            world_setting: 世界观设定
            related_characters: 相关人物
        
        Returns:
            渲染后的Prompt
        """
        return self.render_template(
            "chapter/chapter_revise.md",
            chapter_number=chapter_number,
            chapter_title=chapter_title,
            original_content=original_content,
            revision_instruction=revision_instruction,
            world_setting=world_setting,
            related_characters=related_characters,
            min_words=config.min_chapter_words,
            max_words=config.max_chapter_words
        )
    
    def render_title_prompt(self, chapter_number: int, chapter_content: str,
                           chapter_outline: str = "") -> str:
        """
        渲染标题生成Prompt
        
        Args:
            chapter_number: 章节号
            chapter_content: 章节内容
            chapter_outline: 章节大纲
        
        Returns:
            渲染后的Prompt
        """
        return self.render_template(
            "chapter/title_generation.md",
            chapter_number=chapter_number,
            chapter_content=chapter_content,
            chapter_outline=chapter_outline
        )
    
    def clear_cache(self):
        """清空模板缓存"""
        self._template_cache.clear()
        logger.info("模板缓存已清空")


# 全局Prompt引擎实例
prompt_engine = PromptEngine()


def get_prompt_engine() -> PromptEngine:
    """获取Prompt引擎实例"""
    return prompt_engine
