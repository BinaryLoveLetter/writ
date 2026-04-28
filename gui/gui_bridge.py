"""
GUI桥接层
连接GUI和后端业务逻辑
"""
import sys
from pathlib import Path
from PyQt6.QtCore import QObject, pyqtSignal

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from config import init_config
from models import NovelState
from storage import load_novel_state, save_novel_state, save_chapter, load_chapter
from business import get_novel_business

# 初始化配置
init_config()


class GeneratorSignals(QObject):
    """生成器信号"""
    progress = pyqtSignal(int, str)  # 进度百分比, 状态文本
    finished = pyqtSignal(object)    # 生成的章节
    error = pyqtSignal(str)          # 错误信息
    log = pyqtSignal(str)            # 日志输出


class GUIBridge:
    """GUI与后端的桥接"""
    
    def __init__(self):
        self.business = get_novel_business()
        self.signals = GeneratorSignals()
        self.current_novel: NovelState = None
        
    def load_project(self) -> bool:
        """加载当前项目"""
        try:
            self.current_novel = load_novel_state()
            if self.current_novel:
                self.signals.log.emit(f"✅ 项目加载成功: {self.current_novel.genre} - {self.current_novel.theme}")
                return True
            else:
                self.signals.log.emit("⚠️ 未找到项目，请先创建")
                return False
        except Exception as e:
            self.signals.error.emit(f"加载失败: {str(e)}")
            return False
    
    def create_project(self, genre: str, theme: str, settings: str = "", chapters: int = 50) -> bool:
        """创建新项目"""
        try:
            self.signals.log.emit("🚀 开始创建项目...")
            self.signals.progress.emit(10, "生成世界观...")
            
            novel_state = self.business.init_novel(
                genre=genre,
                theme=theme,
                user_settings=settings,
                total_chapters=chapters
            )
            
            self.current_novel = novel_state
            self.signals.progress.emit(100, "项目创建完成")
            self.signals.log.emit(f"✅ 项目创建成功: {novel_state.genre}")
            self.signals.log.emit(f"   人物数: {len(novel_state.characters)}")
            self.signals.log.emit(f"   大纲章节: {len(novel_state.outlines)}")
            
            return True
        except Exception as e:
            self.signals.error.emit(f"创建失败: {str(e)}")
            return False
    
    def generate_next_chapter_async(self):
        """异步生成下一章"""
        from gui.generation_thread import GenerationThread
        
        if not self.current_novel:
            self.signals.error.emit("请先加载或创建项目")
            return
        
        thread = GenerationThread(self.business, self.current_novel, self.signals)
        thread.start()
        return thread
    
    def save_current_chapter(self, chapter_number: int, content: str, title: str = ""):
        """保存当前编辑的章节"""
        try:
            if not self.current_novel:
                self.signals.error.emit("未加载项目")
                return False
            
            # 加载或创建章节对象
            chapter = load_chapter(chapter_number)
            if not chapter:
                from models import Chapter
                chapter = Chapter(
                    chapter_number=chapter_number,
                    title=title or f"第{chapter_number}章",
                    content=content,
                    word_count=len(content)
                )
            else:
                chapter.content = content
                chapter.word_count = len(content)
                if title:
                    chapter.title = title
            
            # 保存
            save_chapter(chapter, self.current_novel)
            self.signals.log.emit(f"💾 第{chapter_number}章已保存")
            
            return True
        except Exception as e:
            self.signals.error.emit(f"保存失败: {str(e)}")
            return False
    
    def get_project_info(self) -> dict:
        """获取项目信息"""
        if not self.current_novel:
            return {}
        
        return {
            "genre": self.current_novel.genre,
            "theme": self.current_novel.theme,
            "total_chapters": self.current_novel.total_chapters_planned,
            "current_chapter": self.current_novel.current_chapter,
            "total_words": self.current_novel.total_words,
            "characters_count": len(self.current_novel.characters),
            "outlines_count": len(self.current_novel.outlines),
        }
    
    def get_chapter_list(self) -> list:
        """获取章节列表"""
        if not self.current_novel:
            return []
        
        return [
            {
                "number": ch.chapter_number,
                "title": ch.title,
                "word_count": ch.word_count,
            }
            for ch in sorted(self.current_novel.chapters, key=lambda x: x.chapter_number)
        ]
    
    def get_character_list(self) -> list:
        """获取人物列表"""
        if not self.current_novel:
            return []
        
        return [
            {
                "name": char.name,
                "role": char.role,
                "gender": char.gender,
                "level": char.level,
            }
            for char in self.current_novel.characters
        ]
    
    def load_chapter_content(self, chapter_number: int) -> dict:
        """加载章节内容"""
        try:
            chapter = load_chapter(chapter_number)
            if chapter:
                return {
                    "title": chapter.title,
                    "content": chapter.content,
                    "word_count": chapter.word_count,
                }
            else:
                return {}
        except Exception as e:
            self.signals.error.emit(f"加载章节失败: {str(e)}")
            return {}


# 全局桥接实例
gui_bridge = GUIBridge()


def get_gui_bridge() -> GUIBridge:
    """获取桥接实例"""
    return gui_bridge
