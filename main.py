"""
主入口CLI程序
使用Typer框架构建命令行界面
"""
import typer
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown
from rich.progress import Progress, SpinnerColumn, TextColumn

from config import init_config, config
from models import NovelState
from storage import (
    load_novel_state, export_to_txt, export_to_markdown, clear_novel_data
)
from business import get_novel_business
from logger_config import setup_logging
import logging

# 初始化配置
init_config()

# 设置日志
setup_logging()

# 创建Typer应用
app = typer.Typer(
    name="auto_novel_writer",
    help="自动化网文写作系统",
    add_completion=False
)

console = Console()
business = get_novel_business()
logger = logging.getLogger(__name__)


@app.command()
def init(
    genre: str = typer.Option(..., "--genre", "-g", help="题材类型（玄幻/仙侠/都市/游戏/科幻等）"),
    theme: str = typer.Option(..., "--theme", "-t", help="故事主题"),
    settings: str = typer.Option("", "--settings", "-s", help="自定义设定"),
    chapters: int = typer.Option(None, "--chapters", "-c", help="总章节数（默认50）")
):
    """
    初始化新小说
    
    示例:
    python main.py init --genre "玄幻" --theme "重生复仇" --settings "主角前世被背叛"
    """
    try:
        novel_state = business.init_novel(
            genre=genre,
            theme=theme,
            user_settings=settings,
            total_chapters=chapters
        )
        
        # 显示摘要信息
        console.print(Panel(
            f"[bold]小说初始化成功！[/bold]\n\n"
            f"题材: {novel_state.genre}\n"
            f"主题: {novel_state.theme}\n"
            f"人物数: {len(novel_state.characters)}\n"
            f"大纲章节: {len(novel_state.outlines)}\n"
            f"计划总章: {novel_state.total_chapters_planned}",
            title="📚 初始化完成",
            border_style="green"
        ))
    
    except Exception as e:
        console.print(f"[bold red]❌ 初始化失败: {e}[/bold red]")
        logger.error(f"初始化失败: {e}", exc_info=True)
        raise typer.Exit(code=1)


@app.command()
def generate(
    mode: str = typer.Argument("next", help="生成模式: next/batch/chapter"),
    count: int = typer.Option(1, "--count", "-n", help="批量生成的章节数"),
    number: int = typer.Option(None, "--number", "-num", help="指定章节号")
):
    """
    生成章节
    
    模式:
    - next: 生成下一章
    - batch: 批量生成多章
    - chapter: 生成指定章节
    
    示例:
    python main.py generate next
    python main.py generate batch --count 10
    python main.py generate chapter --number 5
    """
    # 加载小说状态
    novel_state = load_novel_state()
    if not novel_state:
        console.print("[bold red]❌ 未找到小说，请先运行 init 命令初始化[/bold red]")
        raise typer.Exit(code=1)
    
    try:
        if mode == "next":
            # 生成下一章
            chapter = business.generate_next_chapter(novel_state)
            
            # 显示预览
            preview = chapter.content[:300].replace('\n', ' ') + "..."
            console.print(Panel(
                f"[bold]{chapter.title}[/bold]\n\n{preview}",
                title=f"第{chapter.chapter_number}章",
                border_style="blue"
            ))
        
        elif mode == "batch":
            # 批量生成
            console.print(f"[bold blue]开始批量生成 {count} 章...[/bold blue]\n")
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console
            ) as progress:
                task = progress.add_task("生成中...", total=count)
                
                for i in range(count):
                    try:
                        chapter = business.generate_next_chapter(novel_state)
                        progress.update(task, advance=1, 
                                      description=f"已完成 {i+1}/{count} 章")
                        
                        # 重新加载以获取最新状态
                        novel_state = load_novel_state()
                    
                    except Exception as e:
                        console.print(f"[red]第{i+1}章生成失败: {e}[/red]")
                        break
            
            console.print(f"\n[bold green]✅ 批量生成完成！[/bold green]")
        
        elif mode == "chapter":
            # 生成指定章节
            if number is None:
                console.print("[red]请指定章节号: --number[/red]")
                raise typer.Exit(code=1)
            
            # 检查是否已存在
            existing = None
            for ch in novel_state.chapters:
                if ch.chapter_number == number:
                    existing = ch
                    break
            
            if existing:
                console.print(f"[yellow]⚠️  第{number}章已存在，将覆盖[/yellow]")
            
            # 临时修改current_chapter以便生成指定章节
            novel_state.current_chapter = number - 1
            chapter = business.generate_next_chapter(novel_state)
            
            console.print(f"[green]✅ 第{number}章生成完成[/green]")
        
        else:
            console.print(f"[red]未知的生成模式: {mode}[/red]")
            raise typer.Exit(code=1)
    
    except Exception as e:
        console.print(f"[bold red]❌ 生成失败: {e}[/bold red]")
        logger.error(f"生成失败: {e}", exc_info=True)
        raise typer.Exit(code=1)


@app.command()
def revise(
    target: str = typer.Argument("chapter", help="修订目标: chapter/title"),
    number: int = typer.Option(..., "--number", "-n", help="章节号"),
    instruction: str = typer.Option(None, "--instruction", "-i", help="修订指令")
):
    """
    修订章节
    
    示例:
    python main.py revise chapter --number 3 --instruction "增加战斗描写"
    python main.py revise title --number 5
    """
    # 加载小说状态
    novel_state = load_novel_state()
    if not novel_state:
        console.print("[bold red]❌ 未找到小说[/bold red]")
        raise typer.Exit(code=1)
    
    try:
        if target == "chapter":
            if not instruction:
                console.print("[red]请提供修订指令: --instruction[/red]")
                raise typer.Exit(code=1)
            
            revised_chapter = business.revise_chapter(
                novel_state, number, instruction
            )
            
            console.print(f"[green]✅ 第{number}章修订完成[/green]")
        
        elif target == "title":
            revised_chapter = business.revise_title(
                novel_state, number, instruction
            )
            console.print(f"[green]✅ 第{number}章标题修订完成[/green]")
        
        else:
            console.print(f"[red]未知的修订目标: {target}[/red]")
            raise typer.Exit(code=1)
    
    except Exception as e:
        console.print(f"[bold red]❌ 修订失败: {e}[/bold red]")
        logger.error(f"修订失败: {e}", exc_info=True)
        raise typer.Exit(code=1)


@app.command()
def show(
    target: str = typer.Argument("status", help="显示目标: status/characters/character/outline"),
    name: str = typer.Option(None, "--name", "-n", help="人物姓名（show character时使用）"),
    chapter: int = typer.Option(None, "--chapter", "-c", help="章节号（show outline时使用）")
):
    """
    显示信息
    
    示例:
    python main.py show status
    python main.py show characters
    python main.py show character --name "林动"
    python main.py show outline
    python main.py show outline --chapter 10
    """
    # 加载小说状态
    novel_state = load_novel_state()
    if not novel_state:
        console.print("[bold red]❌ 未找到小说[/bold red]")
        raise typer.Exit(code=1)
    
    try:
        if target == "status":
            # 显示小说状态
            table = Table(title="📊 小说状态")
            table.add_column("项目", style="cyan")
            table.add_column("值", style="green")
            
            table.add_row("题材", novel_state.genre)
            table.add_row("主题", novel_state.theme)
            table.add_row("计划章节", str(novel_state.total_chapters_planned))
            table.add_row("已写章节", str(novel_state.current_chapter))
            table.add_row("总字数", str(novel_state.total_words))
            table.add_row("人物数量", str(len(novel_state.characters)))
            
            console.print(table)
        
        elif target == "characters":
            # 显示人物列表
            table = Table(title="👥 人物列表")
            table.add_column("姓名", style="cyan")
            table.add_column("角色", style="green")
            table.add_column("性别", style="yellow")
            table.add_column("等级", style="magenta")
            
            for char in novel_state.characters:
                table.add_row(
                    char.name,
                    char.role,
                    char.gender or "-",
                    char.level or "-"
                )
            
            console.print(table)
        
        elif target == "character":
            # 显示某个人物详情
            if not name:
                console.print("[red]请指定人物姓名: --name[/red]")
                raise typer.Exit(code=1)
            
            char = novel_state.get_character_by_name(name)
            if not char:
                console.print(f"[red]未找到人物: {name}[/red]")
                raise typer.Exit(code=1)
            
            info = f"""
[bold]姓名:[/bold] {char.name}
[bold]角色:[/bold] {char.role}
[bold]性别:[/bold] {char.gender or '未设定'}
[bold]年龄:[/bold] {char.age or '未设定'}
[bold]等级:[/bold] {char.level or '未设定'}

[bold]外貌:[/bold] {char.appearance}

[bold]性格:[/bold] {', '.join(char.personality)}

[bold]能力:[/bold] {', '.join(char.abilities)}

[bold]背景:[/bold] {char.background}

[bold]目标:[/bold] {', '.join(char.goals)}
"""
            console.print(Panel(info, title=f"👤 {char.name}", border_style="blue"))
        
        elif target == "outline":
            # 显示大纲
            if chapter:
                # 显示单章大纲
                outline = novel_state.get_outline_by_chapter(chapter)
                if not outline:
                    console.print(f"[red]未找到第{chapter}章的大纲[/red]")
                    raise typer.Exit(code=1)
                
                info = f"""
[bold]章节号:[/bold] {outline.chapter_number}
[bold]标题:[/bold] {outline.title}
[bold]卷名:[/bold] {outline.volume or '未分卷'}
[bold]目标字数:[/bold] {outline.word_count_target}

[bold]关键情节点:[/bold]
{chr(10).join(f'  - {point}' for point in outline.key_points)}

[bold]出场人物:[/bold] {', '.join(outline.characters_involved)}

[bold]摘要:[/bold] {outline.summary or '无'}
"""
                console.print(Panel(info, title=f"📋 第{chapter}章大纲", border_style="cyan"))
            
            else:
                # 显示所有大纲
                table = Table(title="📋 章节大纲")
                table.add_column("章节", style="cyan")
                table.add_column("标题", style="green")
                table.add_column("卷名", style="yellow")
                
                for outline in sorted(novel_state.outlines, key=lambda x: x.chapter_number):
                    table.add_row(
                        str(outline.chapter_number),
                        outline.title,
                        outline.volume or "-"
                    )
                
                console.print(table)
        
        else:
            console.print(f"[red]未知的显示目标: {target}[/red]")
            raise typer.Exit(code=1)
    
    except Exception as e:
        console.print(f"[bold red]❌ 显示失败: {e}[/bold red]")
        logger.error(f"显示失败: {e}", exc_info=True)
        raise typer.Exit(code=1)


@app.command()
def read(
    chapter: int = typer.Option(..., "--chapter", "-c", help="章节号"),
    lines: int = typer.Option(None, "--lines", "-l", help="显示行数（可选）")
):
    """
    阅读章节
    
    示例:
    python main.py read chapter --number 5
    python main.py read chapter --number 5 --lines 50
    """
    from storage import load_chapter
    
    chap = load_chapter(chapter)
    if not chap:
        console.print(f"[red]未找到第{chapter}章[/red]")
        raise typer.Exit(code=1)
    
    content = chap.content
    if lines:
        content_lines = content.split('\n')[:lines]
        content = '\n'.join(content_lines)
    
    console.print(Panel(
        Markdown(content),
        title=f"第{chapter}章 {chap.title}",
        border_style="blue"
    ))


@app.command()
def export(
    format: str = typer.Argument("txt", help="导出格式: txt/markdown"),
    output: str = typer.Option(None, "--output", "-o", help="输出文件名"),
    start: int = typer.Option(1, "--start", "-s", help="起始章节"),
    end: int = typer.Option(None, "--end", "-e", help="结束章节")
):
    """
    导出小说
    
    示例:
    python main.py export txt
    python main.py export markdown --output "小说.md"
    python main.py export txt --start 1 --end 20
    """
    # 加载小说状态
    novel_state = load_novel_state()
    if not novel_state:
        console.print("[bold red]❌ 未找到小说[/bold red]")
        raise typer.Exit(code=1)
    
    try:
        from pathlib import Path
        
        if format == "txt":
            output_path = Path(output) if output else None
            result_path = export_to_txt(novel_state, output_path, start, end)
            console.print(f"[green]✅ 已导出为TXT: {result_path}[/green]")
        
        elif format == "markdown":
            output_path = Path(output) if output else None
            result_path = export_to_markdown(novel_state, output_path, start, end)
            console.print(f"[green]✅ 已导出为Markdown: {result_path}[/green]")
        
        else:
            console.print(f"[red]不支持的格式: {format}[/red]")
            raise typer.Exit(code=1)
    
    except Exception as e:
        console.print(f"[bold red]❌ 导出失败: {e}[/bold red]")
        logger.error(f"导出失败: {e}", exc_info=True)
        raise typer.Exit(code=1)


@app.command()
def check(
    target: str = typer.Argument("consistency", help="检查目标: consistency")
):
    """
    执行检查
    
    示例:
    python main.py check consistency
    """
    # 加载小说状态
    novel_state = load_novel_state()
    if not novel_state:
        console.print("[bold red]❌ 未找到小说[/bold red]")
        raise typer.Exit(code=1)
    
    if target == "consistency":
        console.print("[yellow]全文一致性检查功能待完善[/yellow]")
        console.print("[cyan]提示: 目前系统在每章生成时自动进行一致性检查[/cyan]")
    
    else:
        console.print(f"[red]未知的检查目标: {target}[/red]")
        raise typer.Exit(code=1)


@app.command()
def clear(
    confirm: bool = typer.Option(False, "--confirm", help="确认清空（必须）")
):
    """
    清空当前小说
    
    ⚠️  警告: 此操作不可恢复！
    
    示例:
    python main.py clear --confirm
    """
    if not confirm:
        console.print("[bold red]⚠️  必须使用 --confirm 参数才能清空数据[/bold red]")
        raise typer.Exit(code=1)
    
    try:
        clear_novel_data(confirm=True)
        console.print("[bold green]✅ 已清空所有数据[/bold green]")
    
    except Exception as e:
        console.print(f"[bold red]❌ 清空失败: {e}[/bold red]")
        logger.error(f"清空失败: {e}", exc_info=True)
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
