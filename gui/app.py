"""
主应用窗口
暗黑奢华复古风GUI
"""
import sys
from pathlib import Path
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QStackedWidget,
    QVBoxLayout, QLabel, QPushButton, QTextEdit, QSplitter,
    QGroupBox, QProgressBar, QListWidget, QFileDialog, QMessageBox
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont

from gui.styles import get_global_stylesheet
from gui.widgets.sidebar import SidebarWidget
from gui.gui_bridge import get_gui_bridge
from gui.pages.api_config import APIConfigPage


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        
        # 添加项目根目录到路径
        project_root = Path(__file__).parent.parent
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))
        
        self.setWindowTitle("自动化网文写作系统 - 暗黑奢华版")
        self.setGeometry(100, 100, 1400, 900)
        
        # 应用全局样式
        self.setStyleSheet(get_global_stylesheet())
        
        # 初始化桥接层
        self.bridge = get_gui_bridge()
        
        # 初始化UI
        self.init_ui()
        
        # 连接信号
        self.connect_signals()
        
    def init_ui(self):
        """初始化UI布局"""
        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QHBoxLayout()
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # 左侧导航栏
        self.sidebar = SidebarWidget()
        self.sidebar.page_changed.connect(self.switch_page)
        main_layout.addWidget(self.sidebar)
        
        # 右侧内容区（堆叠窗口）
        self.stacked_widget = QStackedWidget()
        self.init_pages()
        main_layout.addWidget(self.stacked_widget)
        
        central_widget.setLayout(main_layout)
    
    def init_pages(self):
        """初始化各页面"""
        # 页面0: 仪表板
        dashboard = self.create_dashboard_page()
        self.stacked_widget.addWidget(dashboard)
        
        # 页面1: 项目管理
        project_mgr = self.create_project_manager_page()
        self.stacked_widget.addWidget(project_mgr)
        
        # 页面2: 章节生成
        generator = self.create_generator_page()
        self.stacked_widget.addWidget(generator)
        
        # 页面3: 编辑预览
        editor = self.create_editor_page()
        self.stacked_widget.addWidget(editor)
        
        # 页面4: API配置
        api_config = APIConfigPage()
        self.stacked_widget.addWidget(api_config)
        
        # 页面5: 数据分析
        analytics = self.create_analytics_page()
        self.stacked_widget.addWidget(analytics)
        
        # 页面6: 模板参考
        templates = self.create_template_page()
        self.stacked_widget.addWidget(templates)
    
    def create_dashboard_page(self):
        """创建仪表板页面"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # 标题
        title = QLabel("欢迎使用自动化网文写作系统")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        subtitle = QLabel("让创作成为一种仪式感的体验")
        subtitle.setObjectName("subtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)
        
        # 统计卡片区域
        stats_layout = QHBoxLayout()
        
        stats = [
            ("总字数", "0"),
            ("章节数", "0"),
            ("人物数", "0"),
            ("大纲进度", "0%"),
        ]
        
        for label_text, value in stats:
            group = QGroupBox(label_text)
            group_layout = QVBoxLayout()
            
            value_label = QLabel(value)
            value_label.setObjectName("title")
            value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            group_layout.addWidget(value_label)
            
            group.setLayout(group_layout)
            stats_layout.addWidget(group)
        
        layout.addLayout(stats_layout)
        
        # 提示信息
        info_label = QLabel("💡 提示：请先在'项目管理'中创建或加载小说项目")
        info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info_label.setWordWrap(True)
        layout.addWidget(info_label)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def create_project_manager_page(self):
        """创建项目管理页面"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # 标题
        title = QLabel("项目管理")
        title.setObjectName("title")
        layout.addWidget(title)
        
        # 按钮区域
        btn_layout = QHBoxLayout()
        
        new_btn = QPushButton("➕ 新建项目")
        new_btn.clicked.connect(self.show_new_project_dialog)
        btn_layout.addWidget(new_btn)
        
        load_btn = QPushButton("📂 加载项目")
        btn_layout.addWidget(load_btn)
        
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # 项目列表
        project_list = QListWidget()
        project_list.addItem("暂无项目，请创建新项目")
        layout.addWidget(project_list)
        
        widget.setLayout(layout)
        return widget
    
    def create_generator_page(self):
        """创建章节生成页面"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # 标题
        title = QLabel("章节生成")
        title.setObjectName("title")
        layout.addWidget(title)
        
        # 进度条
        progress_group = QGroupBox("生成进度")
        progress_layout = QVBoxLayout()
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        progress_layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("就绪")
        progress_layout.addWidget(self.status_label)
        
        progress_group.setLayout(progress_layout)
        layout.addWidget(progress_group)
        
        # 控制按钮
        btn_layout = QHBoxLayout()
        
        generate_btn = QPushButton("▶️  生成下一章")
        generate_btn.clicked.connect(self.start_generation)
        btn_layout.addWidget(generate_btn)
        
        stop_btn = QPushButton("⏹️  停止")
        btn_layout.addWidget(stop_btn)
        
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # 日志输出
        log_group = QGroupBox("生成日志")
        log_layout = QVBoxLayout()
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(300)
        log_layout.addWidget(self.log_text)
        
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)
        
        widget.setLayout(layout)
        return widget
    
    def create_editor_page(self):
        """创建编辑预览页面"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # 标题
        title = QLabel("编辑预览")
        title.setObjectName("title")
        layout.addWidget(title)
        
        # 三栏布局
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # 左侧：人物列表
        char_panel = QGroupBox("人物列表")
        char_layout = QVBoxLayout()
        char_list = QListWidget()
        char_list.addItem("主角")
        char_list.addItem("配角")
        char_layout.addWidget(char_list)
        char_panel.setLayout(char_layout)
        splitter.addWidget(char_panel)
        
        # 中间：编辑器
        editor_panel = QGroupBox("章节编辑器")
        editor_layout = QVBoxLayout()
        
        chapter_title_edit = QLineEdit_placeholder()
        chapter_title_edit.setPlaceholderText("章节标题")
        editor_layout.addWidget(chapter_title_edit)
        
        self.editor = QTextEdit()
        self.editor.setObjectName("parchment_editor")
        self.editor.setPlaceholderText("在此输入或编辑章节内容...")
        editor_layout.addWidget(self.editor)
        
        # 工具栏
        toolbar_layout = QHBoxLayout()
        save_btn = QPushButton("💾 保存")
        revise_btn = QPushButton("🔧 修订")
        export_btn = QPushButton("📤 导出")
        
        toolbar_layout.addWidget(save_btn)
        toolbar_layout.addWidget(revise_btn)
        toolbar_layout.addWidget(export_btn)
        toolbar_layout.addStretch()
        
        editor_layout.addLayout(toolbar_layout)
        editor_panel.setLayout(editor_layout)
        splitter.addWidget(editor_panel)
        
        # 右侧：大纲导航
        outline_panel = QGroupBox("大纲导航")
        outline_layout = QVBoxLayout()
        outline_list = QListWidget()
        outline_list.addItem("第1章")
        outline_list.addItem("第2章")
        outline_list.addItem("第3章")
        outline_layout.addWidget(outline_list)
        outline_panel.setLayout(outline_layout)
        splitter.addWidget(outline_panel)
        
        splitter.setStretchFactor(1, 2)  # 编辑器占更多空间
        layout.addWidget(splitter)
        
        widget.setLayout(layout)
        return widget
    
    def create_analytics_page(self):
        """创建数据分析页面"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        title = QLabel("数据分析")
        title.setObjectName("title")
        layout.addWidget(title)
        
        info = QLabel("📊 图表功能将在后续版本中完善\n\n当前可查看所有章节的字数统计和生成趋势")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setWordWrap(True)
        layout.addWidget(info)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def create_template_page(self):
        """创建模板参考页面"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        title = QLabel("Prompt模板参考")
        title.setObjectName("title")
        layout.addWidget(title)
        
        info = QLabel("📋 这里展示所有Prompt模板的内容\n\n您可以查看、复制和学习如何编写高质量的Prompt")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setWordWrap(True)
        layout.addWidget(info)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def switch_page(self, index):
        """切换页面"""
        self.stacked_widget.setCurrentIndex(index)
    
    def connect_signals(self):
        """连接信号槽"""
        # 连接桥接层信号
        self.bridge.signals.progress.connect(self.on_generation_progress)
        self.bridge.signals.finished.connect(self.on_generation_finished)
        self.bridge.signals.error.connect(self.on_error)
        self.bridge.signals.log.connect(self.on_log)
    
    def on_generation_progress(self, progress: int, status: str):
        """生成进度更新"""
        if hasattr(self, 'progress_bar'):
            self.progress_bar.setValue(progress)
        if hasattr(self, 'status_label'):
            self.status_label.setText(status)
    
    def on_generation_finished(self, chapter):
        """生成完成"""
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.information(
            self,
            "生成完成",
            f"第{chapter.chapter_number}章《{chapter.title}》生成成功！\n\n字数: {chapter.word_count}"
        )
        self.status_label.setText("就绪")
    
    def on_error(self, error_msg: str):
        """错误处理"""
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.critical(self, "错误", error_msg)
    
    def on_log(self, message: str):
        """日志输出"""
        if hasattr(self, 'log_text'):
            self.log_text.append(message)
    
    def show_new_project_dialog(self):
        """显示新建项目对话框"""
        QMessageBox.information(
            self,
            "新建项目",
            "请使用CLI命令创建项目：\n\n"
            "python main.py init --genre '玄幻' --theme '重生'\n\n"
            "然后在'加载项目'中打开"
        )
    
    def start_generation(self):
        """开始生成章节"""
        self.status_label.setText("正在生成...")
        self.progress_bar.setValue(0)
        
        # 模拟生成过程
        self.log_text.append("开始生成章节...")
        
        timer = QTimer(self)
        progress = [0]
        
        def update_progress():
            progress[0] += 10
            self.progress_bar.setValue(progress[0])
            self.log_text.append(f"进度: {progress[0]}%")
            
            if progress[0] >= 100:
                timer.stop()
                self.status_label.setText("生成完成！")
                self.log_text.append("✅ 章节生成完成")
                QMessageBox.information(self, "完成", "章节生成完成！")
        
        timer.timeout.connect(update_progress)
        timer.start(500)


# 辅助类：带placeholder的LineEdit
from PyQt6.QtWidgets import QLineEdit
class QLineEdit_placeholder(QLineEdit):
    pass


def main():
    """GUI入口"""
    from PyQt6.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
