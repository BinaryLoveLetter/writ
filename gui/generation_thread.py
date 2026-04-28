"""
异步生成线程
在后台生成章节，不阻塞UI
"""
from PyQt6.QtCore import QThread


class GenerationThread(QThread):
    """章节生成线程"""
    
    def __init__(self, business, novel_state, signals):
        super().__init__()
        self.business = business
        self.novel_state = novel_state
        self.signals = signals
        
    def run(self):
        """执行生成任务"""
        try:
            next_chapter_num = self.novel_state.current_chapter + 1
            
            self.signals.progress.emit(0, f"准备生成第{next_chapter_num}章...")
            self.signals.log.emit(f"📝 开始生成第{next_chapter_num}章")
            
            # 步骤1: 一致性检查
            self.signals.progress.emit(20, "进行一致性检查...")
            self.signals.log.emit("🔍 检查人物设定和世界观一致性")
            
            # 步骤2: 生成章节内容
            self.signals.progress.emit(40, "正在写作章节内容...")
            self.signals.log.emit("✍️  AI正在创作中...")
            
            chapter = self.business.generate_next_chapter(self.novel_state)
            
            # 步骤3: 验证和保存
            self.signals.progress.emit(80, "验证并保存...")
            self.signals.log.emit(f"✅ 生成完成: {chapter.word_count}字")
            
            self.signals.progress.emit(100, "生成完成！")
            self.signals.finished.emit(chapter)
            
        except Exception as e:
            self.signals.error.emit(f"生成失败: {str(e)}")
            self.signals.log.emit(f"❌ 错误: {str(e)}")
