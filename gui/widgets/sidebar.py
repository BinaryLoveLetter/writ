"""
侧边栏导航组件
"""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QLabel
from PyQt6.QtCore import pyqtSignal
from gui.styles import get_sidebar_stylesheet


class SidebarWidget(QWidget):
    """侧边栏导航"""
    
    # 页面切换信号
    page_changed = pyqtSignal(int)
    
    def __init__(self):
        super().__init__()
        self.setObjectName("sidebar")
        self.setFixedWidth(220)
        self.setStyleSheet(get_sidebar_stylesheet())
        
        self.init_ui()
        
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 标题
        title_label = QLabel("📚 网文写作")
        title_label.setObjectName("sidebar_title")
        layout.addWidget(title_label)
        
        # 导航按钮
        self.nav_buttons = []
        
        nav_items = [
            ("📊 仪表板", 0),
            ("📚 项目管理", 1),
            ("✍️ 章节生成", 2),
            ("📝 编辑预览", 3),
            ("⚙️ API配置", 4),
            ("📈 数据分析", 5),
            ("📋 模板参考", 6),
        ]
        
        for text, index in nav_items:
            btn = QPushButton(text)
            btn.setObjectName("nav_button")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, idx=index: self.on_nav_clicked(idx))
            layout.addWidget(btn)
            self.nav_buttons.append(btn)
        
        # 默认选中第一个
        if self.nav_buttons:
            self.nav_buttons[0].setChecked(True)
        
        layout.addStretch()
        self.setLayout(layout)
    
    def on_nav_clicked(self, index):
        """导航按钮点击"""
        # 取消其他按钮的选中状态
        for i, btn in enumerate(self.nav_buttons):
            if i != index:
                btn.setChecked(False)
        
        # 发送页面切换信号
        self.page_changed.emit(index)
