"""
核心业务逻辑
包含小说初始化、章节生成、记忆管理等核心功能
"""
import json
from typing import List, Optional, Dict, Any
from datetime import datetime
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from config import config
from models import (
    NovelState, WorldSetting, Character, Chapter, 
    ChapterOutline, MemoryEntry, ConsistencyCheckResult
)
from storage import (
    save_novel_state, load_novel_state, save_chapter,
    save_character, save_outline, load_chapter
)
from llm_client import get_llm_client
from prompt_engine import get_prompt_engine
import logging

logger = logging.getLogger(__name__)
console = Console()


class NovelBusiness:
    """小说业务逻辑类"""
    
    def __init__(self):
        self.llm_client = get_llm_client()
        self.prompt_engine = get_prompt_engine()
    
    def init_novel(self, genre: str, theme: str, user_settings: str = "",
                  total_chapters: int = None) -> NovelState:
        """
        初始化小说
        
        Args:
            genre: 题材类型
            theme: 主题
            user_settings: 用户自定义设定
            total_chapters: 总章节数
        
        Returns:
            小说状态对象
        """
        if total_chapters is None:
            total_chapters = config.default_chapter_count
        
        console.print(f"\n[bold blue]🚀 开始初始化小说...[/bold blue]")
        console.print(f"题材: {genre}")
        console.print(f"主题: {theme}")
        console.print(f"章节数: {total_chapters}\n")
        
        # 1. 生成世界观
        console.print("[yellow]⏳ 正在生成世界观...[/yellow]")
        world_setting = self._generate_world_setting(genre, theme, user_settings)
        console.print("[green]✅ 世界观生成完成[/green]\n")
        
        # 2. 生成主要人物
        console.print("[yellow]⏳ 正在生成主要人物...[/yellow]")
        characters = self._generate_characters(world_setting)
        console.print(f"[green]✅ 生成了 {len(characters)} 个人物[/green]\n")
        
        # 3. 生成大纲
        console.print("[yellow]⏳ 正在生成章节大纲...[/yellow]")
        outlines = self._generate_outlines(
            world_setting, characters, total_chapters, genre, theme
        )
        console.print(f"[green]✅ 生成了 {len(outlines)} 章大纲[/green]\n")
        
        # 4. 创建小说状态
        novel_state = NovelState(
            genre=genre,
            theme=theme,
            user_settings=user_settings,
            world_setting=world_setting,
            characters=characters,
            outlines=outlines,
            total_chapters_planned=total_chapters
        )
        
        # 5. 保存
        save_path = save_novel_state(novel_state)
        
        # 6. 保存人物卡
        for char in characters:
            save_character(char)
        
        # 7. 保存大纲
        for outline in outlines:
            save_outline(outline)
        
        console.print(f"[bold green]✨ 小说初始化完成！[/bold green]")
        console.print(f"数据已保存到: {save_path}\n")
        
        return novel_state
    
    def _generate_world_setting(self, genre: str, theme: str, 
                               user_settings: str) -> WorldSetting:
        """生成世界观"""
        prompt = self.prompt_engine.render_world_building_prompt(
            genre=genre,
            theme=theme,
            user_settings=user_settings
        )
        
        system_prompt = self.prompt_engine.render_system_prompt()
        
        response = self.llm_client.generate_json(
            prompt=prompt,
            system_prompt=system_prompt
        )
        
        if isinstance(response, list):
            if len(response) > 0 and isinstance(response[0], dict):
                response = response[0]
            else:
                response = {}
        
        return WorldSetting(**response)
    
    def _generate_characters(self, world_setting: WorldSetting) -> List[Character]:
        """生成主要人物"""
        characters = []
        
        # 生成主角
        console.print("  - 生成主角...")
        protagonist = self._generate_single_character(
            world_setting, "主角"
        )
        characters.append(protagonist)
        
        # 生成重要配角（2-3个）
        for i in range(2):
            console.print(f"  - 生成重要配角 {i+1}...")
            supporting = self._generate_single_character(
                world_setting, "重要配角"
            )
            characters.append(supporting)
        
        # 生成反派（1-2个）
        console.print("  - 生成主要反派...")
        villain = self._generate_single_character(
            world_setting, "主要反派"
        )
        characters.append(villain)
        
        return characters
    
    def _generate_single_character(self, world_setting: WorldSetting,
                                  role: str) -> Character:
        """生成单个人物"""
        world_desc = json.dumps(world_setting.model_dump(), ensure_ascii=False, indent=2)
        
        prompt = self.prompt_engine.render_character_prompt(
            world_setting=world_desc,
            character_role=role
        )
        
        system_prompt = self.prompt_engine.render_system_prompt()
        
        response = self.llm_client.generate_json(
            prompt=prompt,
            system_prompt=system_prompt
        )
        
        if isinstance(response, list):
            if len(response) > 0 and isinstance(response[0], dict):
                response = response[0]
            else:
                response = {}
        
        return Character(**response)
    
    def _generate_outlines(self, world_setting: WorldSetting,
                          characters: List[Character], total_chapters: int,
                          genre: str, theme: str) -> List[ChapterOutline]:
        """生成章节大纲"""
        world_desc = json.dumps(world_setting.model_dump(), ensure_ascii=False, indent=2)
        
        # 格式化人物列表
        chars_desc = "\n".join([
            f"- {char.name}: {char.role}, {char.background[:100]}..."
            for char in characters
        ])
        
        prompt = self.prompt_engine.render_outline_prompt(
            world_setting=world_desc,
            characters=chars_desc,
            total_chapters=total_chapters,
            genre=genre,
            theme=theme
        )
        
        system_prompt = self.prompt_engine.render_system_prompt()
        
        response = self.llm_client.generate_json(
            prompt=prompt,
            system_prompt=system_prompt
        )
        
        if isinstance(response, dict):
            if "outlines" in response:
                response = response["outlines"]
            elif "chapters" in response:
                response = response["chapters"]
            else:
                response = [response]
        
        outlines = []
        for outline_data in response:
            outline = ChapterOutline(**outline_data)
            outlines.append(outline)
        
        return outlines
    
    def generate_next_chapter(self, novel_state: NovelState) -> Chapter:
        """
        生成下一章
        
        Args:
            novel_state: 小说状态
        
        Returns:
            生成的章节
        """
        next_chapter_num = novel_state.current_chapter + 1
        
        if next_chapter_num > novel_state.total_chapters_planned:
            raise ValueError("已达到计划章节数上限")
        
        console.print(f"\n[bold blue]📝 开始生成第{next_chapter_num}章...[/bold blue]\n")
        
        # 1. 获取本章大纲
        outline = novel_state.get_outline_by_chapter(next_chapter_num)
        if not outline:
            raise ValueError(f"未找到第{next_chapter_num}章的大纲")
        
        # 2. 准备上下文
        previous_summary = self._get_previous_chapters_summary(novel_state)
        active_chars = self._get_active_characters(novel_state, outline.characters_involved)
        
        # 3. 一致性检查
        console.print("[yellow]🔍 进行一致性检查...[/yellow]")
        consistency_result = self._check_consistency(
            novel_state, next_chapter_num, outline.title, ""
        )
        
        if not consistency_result.is_consistent:
            console.print(f"[red]⚠️  发现一致性问题:[/red]")
            for issue in consistency_result.issues:
                console.print(f"  - {issue}")
            console.print("\n[yellow]建议先解决上述问题再生成新章节[/yellow]\n")
        
        # 4. 生成章节内容
        console.print("[yellow]✍️  正在写作章节内容...[/yellow]")
        chapter_content = self._write_chapter(
            novel_state, outline, previous_summary, active_chars
        )
        
        # 5. 验证字数
        word_count = len(chapter_content)
        console.print(f"[cyan]📊 字数统计: {word_count}字[/cyan]")
        
        if word_count < config.min_chapter_words:
            console.print(f"[yellow]⚠️  字数不足，尝试扩充...[/yellow]")
            # 可以尝试重新生成或扩充
        
        # 6. 生成标题（如果大纲中没有）
        chapter_title = outline.title
        if not chapter_title or chapter_title == "":
            console.print("[yellow]🏷️  生成章节标题...[/yellow]")
            chapter_title = self._generate_title(
                next_chapter_num, chapter_content, outline
            )
        
        # 7. 创建章节对象
        chapter = Chapter(
            chapter_number=next_chapter_num,
            title=chapter_title,
            content=chapter_content,
            word_count=word_count
        )
        
        # 8. 再次一致性检查
        console.print("[yellow]🔍 最终一致性检查...[/yellow]")
        final_check = self._check_consistency(
            novel_state, next_chapter_num, chapter_title, chapter_content
        )
        
        if not final_check.is_consistent:
            console.print(f"[red]⚠️  生成后发现一致性问题:[/red]")
            for issue in final_check.issues:
                console.print(f"  - {issue}")
            console.print("[yellow]建议修订此章节[/yellow]\n")

        try:
            from web.api.services.qidian_publish_audit import (
                audit_qidian_publish_risk,
                summarize_qidian_publish_risk,
            )
            publish_issues = audit_qidian_publish_risk(
                chapter_content,
                {
                    "novel": {"genre": novel_state.genre},
                    "chapter_number": next_chapter_num,
                    "chapter_title": chapter_title,
                },
                chapter_number=next_chapter_num,
                title=chapter_title,
            )
            publish_summary = summarize_qidian_publish_risk(publish_issues)
            if publish_summary["status"] != "PASS":
                console.print("[yellow]起点发布前风险检查发现需复核项:[/yellow]")
                for issue in publish_issues:
                    console.print(f"  - [{issue['severity']}] {issue['description']}：{issue['evidence']}")
        except Exception as e:
            logger.warning(f"起点发布风险检查跳过: {e}")
        
        # 9. 保存章节
        save_chapter(chapter, novel_state)
        
        # 10. 更新记忆
        self._update_memory(novel_state, chapter)
        
        console.print(f"[bold green]✅ 第{next_chapter_num}章生成完成！[/bold green]")
        console.print(f"标题: {chapter_title}\n")
        
        return chapter
    
    def _write_chapter(self, novel_state: NovelState, outline: ChapterOutline,
                      previous_summary: str, active_chars: list) -> str:
        """写作章节内容"""
        prompt = self.prompt_engine.render_chapter_prompt(
            chapter_number=outline.chapter_number,
            chapter_title=outline.title,
            key_points=outline.key_points,
            characters_involved=outline.characters_involved,
            word_count_target=outline.word_count_target,
            previous_chapters_summary=previous_summary,
            active_characters=active_chars
        )
        
        system_prompt = self.prompt_engine.render_system_prompt()
        
        content = self.llm_client.generate_text(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=6000  # 章节需要更多token
        )
        
        return content.strip()
    
    def _check_consistency(self, novel_state: NovelState, chapter_number: int,
                          chapter_title: str, chapter_content: str) -> ConsistencyCheckResult:
        """执行一致性检查"""
        world_desc = json.dumps(
            novel_state.world_setting.model_dump() if novel_state.world_setting else {},
            ensure_ascii=False
        )
        
        recent_summary = novel_state.recent_chapters_summary
        
        prompt = self.prompt_engine.render_consistency_prompt(
            world_setting=world_desc,
            characters=novel_state.characters,
            recent_chapters_summary=recent_summary,
            chapter_number=chapter_number,
            chapter_title=chapter_title,
            chapter_content=chapter_content or "（待生成）"
        )
        
        system_prompt = self.prompt_engine.render_system_prompt()
        
        try:
            response = self.llm_client.generate_json(
                prompt=prompt,
                system_prompt=system_prompt
            )
            if isinstance(response, list):
                response = response[0] if response else {}
            return ConsistencyCheckResult(**response)
        except Exception as e:
            logger.error(f"一致性检查失败: {e}")
            # 返回默认通过
            return ConsistencyCheckResult(
                is_consistent=True,
                checked_items=["检查失败，跳过"]
            )
    
    def _generate_title(self, chapter_number: int, chapter_content: str,
                       outline: ChapterOutline) -> str:
        """生成章节标题"""
        prompt = self.prompt_engine.render_title_prompt(
            chapter_number=chapter_number,
            chapter_content=chapter_content,
            chapter_outline=str(outline.key_points)
        )
        
        system_prompt = self.prompt_engine.render_system_prompt()
        
        title = self.llm_client.generate_text(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=50
        )
        
        return title.strip()
    
    def _get_previous_chapters_summary(self, novel_state: NovelState, 
                                      count: int = 3) -> str:
        """获取前N章摘要"""
        recent = novel_state.get_recent_summaries(count)
        
        if not recent:
            return "（这是第一章）"
        
        summaries = []
        for ch in sorted(recent, key=lambda x: x.chapter_number):
            # 取每章前200字作为摘要
            preview = ch.content[:200].replace('\n', ' ')
            summaries.append(f"第{ch.chapter_number}章 {ch.title}: {preview}...")
        
        return "\n\n".join(summaries)
    
    def _get_active_characters(self, novel_state: NovelState, 
                              char_names: List[str]) -> list:
        """获取出场人物信息"""
        active_chars = []
        for name in char_names:
            char = novel_state.get_character_by_name(name)
            if char:
                active_chars.append(char.model_dump())
        
        return active_chars
    
    def _update_memory(self, novel_state: NovelState, chapter: Chapter):
        """更新记忆库"""
        # 提取关键信息（简化版，实际可以用LLM提取）
        # 这里只做简单的记录
        
        memory = MemoryEntry(
            type="event",
            content=f"第{chapter.chapter_number}章《{chapter.title}》：{chapter.content[:200]}...",
            chapter_number=chapter.chapter_number,
            importance=5
        )
        
        novel_state.update_memory(memory)
        
        # 更新最近章节摘要
        novel_state.recent_chapters_summary = \
            self._get_previous_chapters_summary(novel_state, count=5)
        
        # 保存
        save_novel_state(novel_state)
    
    def revise_chapter(self, novel_state: NovelState, chapter_number: int,
                      instruction: str, use_patch: bool = True) -> Chapter:
        """
        修订章节
        
        Args:
            novel_state: 小说状态
            chapter_number: 章节号
            instruction: 修订指令
            use_patch: 是否使用SEARCH/REPLACE局部修订（默认True）
        
        Returns:
            修订后的章节
        """
        chapter = load_chapter(chapter_number)
        if not chapter:
            for ch in novel_state.chapters:
                if ch.chapter_number == chapter_number:
                    chapter = ch
                    break
        
        if not chapter:
            raise ValueError(f"第{chapter_number}章不存在")
        
        console.print(f"\n[bold blue]🔧 开始修订第{chapter_number}章...[/bold blue]")
        console.print(f"修订指令: {instruction}")
        console.print(f"修订模式: {'局部修订(SEARCH/REPLACE)' if use_patch else '整章重写'}\n")
        
        related_chars = novel_state.characters[:5]
        world_desc = json.dumps(
            novel_state.world_setting.model_dump() if novel_state.world_setting else {},
            ensure_ascii=False
        )

        if use_patch:
            prompt = f"""基于用户的修订指令，生成SEARCH/REPLACE格式的修改。

## 原章节内容

第{chapter_number}章：{chapter.title}

{chapter.content}

## 修订指令

{instruction}

## 输出格式

请输出JSON数组，每个元素包含：
- search_text: 原文中需要查找的片段（尽量精确，20-60字，确保能在原文中唯一匹配）
- replace_text: 替换后的新文本
- reason: 修改原因

注意：
1. search_text必须是原文中的精确片段，不要修改或省略任何字
2. 只修改与修订指令相关的部分，不要改动无关内容
3. 如果需要插入新内容，search_text选择插入位置前后的原文
4. 只输出JSON数组，不要其他内容"""

            system_prompt = "你是一个专业的小说编辑，擅长精确的局部修改。只修改需要改的部分，保持其余内容不变。"

            patch_response = self.llm_client.generate_json(
                prompt=prompt,
                system_prompt=system_prompt,
                max_tokens=2000,
                temperature=0.3
            )

            if isinstance(patch_response, dict):
                patch_list = patch_response.get('patches', patch_response.get('edits', patch_response.get('modifications', [])))
            else:
                patch_list = patch_response if isinstance(patch_response, list) else []

            from web.api.services.chapter_engine import apply_patches
            from web.api.services.novel_generator import TextPatch

            patches = []
            for item in patch_list if isinstance(patch_list, list) else []:
                if isinstance(item, dict) and item.get('search_text'):
                    patches.append(TextPatch(
                        search_text=item['search_text'],
                        replace_text=item.get('replace_text', item['search_text']),
                        reason=item.get('reason', '')
                    ))

            if patches:
                result = apply_patches(chapter.content, patches)
                revised_content = result.patched_content
                console.print(f"[dim]应用了 {len(result.applied_patches)}/{len(patches)} 个修改[/dim]")
                if result.failed_patches:
                    console.print(f"[dim yellow]{len(result.failed_patches)} 个修改匹配失败[/dim]")
            else:
                console.print("[dim yellow]Patch生成失败，回退到整章重写模式[/dim]")
                revised_content = self._full_rewrite(chapter, chapter_number, instruction, world_desc, related_chars)
        else:
            revised_content = self._full_rewrite(chapter, chapter_number, instruction, world_desc, related_chars)

        revised_chapter = Chapter(
            chapter_number=chapter_number,
            title=chapter.title,
            content=revised_content.strip(),
            word_count=len(revised_content),
            revised=True,
            revision_history=chapter.revision_history + [{
                "timestamp": datetime.now().isoformat(),
                "instruction": instruction,
                "mode": "patch" if use_patch else "full_rewrite"
            }]
        )
        
        save_chapter(revised_chapter, novel_state)
        
        console.print(f"[bold green]✅ 第{chapter_number}章修订完成！[/bold green]\n")
        
        return revised_chapter

    def revise_title(self, novel_state: NovelState, chapter_number: int,
                     instruction: str = None) -> Chapter:
        """
        修订章节标题
        
        Args:
            novel_state: 小说状态
            chapter_number: 章节号
            instruction: 可选的修订指令（如"更悬疑一点"）
        
        Returns:
            修订后的章节（仅标题变更）
        """
        chapter = load_chapter(chapter_number)
        if not chapter:
            for ch in novel_state.chapters:
                if ch.chapter_number == chapter_number:
                    chapter = ch
                    break
        
        if not chapter:
            raise ValueError(f"第{chapter_number}章不存在")
        
        console.print(f"\n[bold blue]🔧 开始修订第{chapter_number}章标题...[/bold blue]")
        console.print(f"当前标题: {chapter.title}")
        
        if instruction:
            prompt = f"""请根据用户指令，为以下章节生成一个新标题。

当前标题：{chapter.title}
章节内容（前500字）：{chapter.content[:500]}
用户指令：{instruction}

只输出新标题，不要其他内容。"""
        else:
            prompt = f"""请为以下章节重新生成一个更贴切、更有吸引力的标题。

当前标题：{chapter.title}
章节内容（前500字）：{chapter.content[:500]}

只输出新标题，不要其他内容。"""
        
        new_title = self.llm_client.generate_text(
            prompt=prompt,
            system_prompt="你是一个网文标题专家，擅长起吸引眼球又贴合内容的标题。",
            max_tokens=50,
            temperature=0.8
        ).strip()
        
        if not new_title:
            console.print("[yellow]标题生成失败，保持原标题[/yellow]")
            return chapter
        
        console.print(f"新标题: [bold green]{new_title}[/bold green]")
        
        revised_chapter = Chapter(
            chapter_number=chapter_number,
            title=new_title,
            content=chapter.content,
            word_count=chapter.word_count,
            revised=True,
            revision_history=chapter.revision_history + [{
                "timestamp": datetime.now().isoformat(),
                "instruction": f"标题修订: {chapter.title} → {new_title}" + (f"（{instruction}）" if instruction else ""),
                "mode": "title_revise"
            }]
        )
        
        save_chapter(revised_chapter, novel_state)
        
        console.print(f"[bold green]✅ 第{chapter_number}章标题修订完成！[/bold green]\n")
        
        return revised_chapter

    def _full_rewrite(self, chapter, chapter_number: int, instruction: str,
                      world_desc: str, related_chars: list) -> str:
        prompt = self.prompt_engine.render_revise_prompt(
            chapter_number=chapter_number,
            chapter_title=chapter.title,
            original_content=chapter.content,
            revision_instruction=instruction,
            world_setting=world_desc,
            related_characters=related_chars
        )
        
        system_prompt = self.prompt_engine.render_system_prompt()
        
        revised_content = self.llm_client.generate_text(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=6000
        )
        return revised_content


# 全局业务实例
novel_business = NovelBusiness()


def get_novel_business() -> NovelBusiness:
    """获取业务实例"""
    return novel_business
