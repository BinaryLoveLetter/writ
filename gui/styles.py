"""
暗黑奢华复古风QSS样式定义
"""

# 暗黑哥特风格颜色方案（骷髅、血色、阴森）
COLORS = {
    # 主背景 - 深邃黑暗
    "bg_primary": "#050505",
    "bg_secondary": "#0d0d0d",
    "bg_tertiary": "#151515",
    "bg_dark": "#020202",
    
    # 血红色系 - 主要强调色
    "blood_primary": "#8b0000",
    "blood_light": "#a52a2a",
    "blood_dark": "#660000",
    "blood_glow": "#ff0000",
    "blood_crimson": "#dc143c",
    
    # 骨骼白色 - 文字和装饰
    "bone_white": "#e0e0e0",
    "bone_gray": "#b0b0b0",
    "bone_dark": "#707070",
    "skull_white": "#f5f5f5",
    
    # 幽灵金色 - 次要强调
    "ghost_gold": "#4a4a4a",
    "ghost_silver": "#696969",
    
    # 阴影紫色 - 神秘感
    "shadow_purple": "#2d1b4e",
    "shadow_violet": "#4a2c6e",
    
    # 腐化绿色 - 警告/错误
    "decay_green": "#1a3a1a",
    "toxic_green": "#2d5016",
    
    # 边框和分隔
    "border_blood": "#4a0000",
    "border_bone": "#3a3a3a",
    "border_shadow": "#2a2a2a",
}


def get_global_stylesheet() -> str:
    """获取暗黑哥特风格全局QSS样式表"""
    
    return f"""
    /* ===== 暗黑哥特全局样式 ===== */
    /* 主题：骷髅、血色、阴森、神秘 */
    
    QMainWindow, QWidget {{
        background-color: {COLORS['bg_primary']};
        color: {COLORS['bone_white']};
        font-family: "Microsoft YaHei", "SimSun", serif;
        font-size: 14px;
    }}
    
    /* ===== 按钮样式 - 血色边框 ===== */
    
    QPushButton {{
        background: qlineargradient(
            x1:0, y1:0, x2:0, y2:1,
            stop:0 {COLORS['bg_tertiary']},
            stop:1 {COLORS['bg_secondary']}
        );
        border: 2px solid {COLORS['blood_primary']};
        border-radius: 5px;
        color: {COLORS['bone_white']};
        padding: 10px 20px;
        font-size: 14px;
        min-width: 80px;
    }}
    
    QPushButton:hover {{
        border-color: {COLORS['blood_glow']};
        background: qlineargradient(
            x1:0, y1:0, x2:0, y2:1,
            stop:0 #2a1515,
            stop:1 {COLORS['bg_tertiary']}
        );
        color: {COLORS['blood_crimson']};
    }}
    
    QPushButton:pressed {{
        background: qlineargradient(
            x1:0, y1:0, x2:0, y2:1,
            stop:0 {COLORS['blood_dark']},
            stop:1 {COLORS['bg_secondary']}
        );
        border-color: {COLORS['blood_crimson']};
    }}
    
    QPushButton:disabled {{
        color: {COLORS['bone_dark']};
        border-color: {COLORS['border_shadow']};
        background: {COLORS['bg_secondary']};
    }}
    
    /* ===== 标签样式 ===== */
    
    QLabel {{
        color: {COLORS['bone_white']};
        background: transparent;
    }}
    
    QLabel#title {{
        font-size: 26px;
        font-weight: bold;
        color: {COLORS['blood_crimson']};
        text-shadow: 2px 2px 4px rgba(139, 0, 0, 0.5);
    }}
    
    QLabel#subtitle {{
        font-size: 16px;
        color: {COLORS['bone_gray']};
    }}
    
    QLabel#small {{
        font-size: 12px;
        color: {COLORS['bone_dark']};
    }}
    
    /* ===== 输入框样式 - 血边效果 ===== */
    
    QLineEdit, QTextEdit {{
        background-color: {COLORS['bg_secondary']};
        border: 2px solid {COLORS['border_blood']};
        border-radius: 4px;
        color: {COLORS['bone_white']};
        padding: 8px;
        selection-background-color: {COLORS['blood_dark']};
    }}
    
    QLineEdit:focus, QTextEdit:focus {{
        border-color: {COLORS['blood_glow']};
        background-color: {COLORS['bg_tertiary']};
    }}
    
    /* ===== 滚动条样式 - 血色轨道 ===== */
    
    QScrollBar:vertical {{
        background: {COLORS['bg_secondary']};
        width: 10px;
        border-radius: 5px;
    }}
    
    QScrollBar::handle:vertical {{
        background: qlineargradient(
            x1:0, y1:0, x2:1, y2:0,
            stop:0 {COLORS['blood_dark']},
            stop:1 {COLORS['blood_primary']}
        );
        border-radius: 5px;
        min-height: 30px;
    }}
    
    QScrollBar::handle:vertical:hover {{
        background: {COLORS['blood_crimson']};
    }}
    
    QScrollBar::add-line:vertical,
    QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    
    QScrollBar:horizontal {{
        background: {COLORS['bg_secondary']};
        height: 10px;
        border-radius: 5px;
    }}
    
    QScrollBar::handle:horizontal {{
        background: qlineargradient(
            x1:0, y1:0, x2:0, y2:1,
            stop:0 {COLORS['blood_dark']},
            stop:1 {COLORS['blood_primary']}
        );
        border-radius: 5px;
        min-width: 30px;
    }}
    
    /* ===== 列表和表格样式 ===== */
    
    QListWidget, QTreeWidget, QTableWidget {{
        background-color: {COLORS['bg_secondary']};
        border: 2px solid {COLORS['border_blood']};
        border-radius: 4px;
        color: {COLORS['bone_white']};
        gridline-color: {COLORS['border_blood']};
    }}
    
    QListWidget::item, QTreeWidget::item {{
        padding: 8px;
        border-bottom: 1px solid {COLORS['border_shadow']};
    }}
    
    QListWidget::item:selected, QTreeWidget::item:selected {{
        background: qlineargradient(
            x1:0, y1:0, x2:1, y2:0,
            stop:0 {COLORS['blood_dark']},
            stop:1 {COLORS['blood_primary']}
        );
        color: {COLORS['skull_white']};
    }}
    
    QListWidget::item:hover, QTreeWidget::item:hover {{
        background: {COLORS['bg_tertiary']};
        color: {COLORS['blood_crimson']};
    }}
    
    QHeaderView::section {{
        background: qlineargradient(
            x1:0, y1:0, x2:0, y2:1,
            stop:0 {COLORS['bg_tertiary']},
            stop:1 {COLORS['bg_secondary']}
        );
        border: 1px solid {COLORS['border_blood']};
        color: {COLORS['blood_crimson']};
        padding: 8px;
        font-weight: bold;
    }}
    
    /* ===== 进度条样式 - 血色填充 ===== */
    
    QProgressBar {{
        border: 2px solid {COLORS['blood_primary']};
        border-radius: 8px;
        text-align: center;
        background: {COLORS['bg_secondary']};
        color: {COLORS['bone_white']};
        font-weight: bold;
    }}
    
    QProgressBar::chunk {{
        background: qlineargradient(
            x1:0, y1:0, x2:1, y2:0,
            stop:0 {COLORS['blood_dark']},
            stop:0.5 {COLORS['blood_primary']},
            stop:1 {COLORS['blood_crimson']}
        );
        border-radius: 6px;
    }}
    
    /* ===== 分组框样式 ===== */
    
    QGroupBox {{
        border: 2px solid {COLORS['border_blood']};
        border-radius: 6px;
        margin-top: 12px;
        padding-top: 10px;
        font-weight: bold;
        color: {COLORS['blood_crimson']};
    }}
    
    QGroupBox::title {{
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 5px;
        color: {COLORS['blood_crimson']};
    }}
    
    /* ===== 选项卡样式 ===== */
    
    QTabWidget::pane {{
        border: 2px solid {COLORS['border_blood']};
        border-radius: 4px;
        background: {COLORS['bg_secondary']};
    }}
    
    QTabBar::tab {{
        background: qlineargradient(
            x1:0, y1:0, x2:0, y2:1,
            stop:0 {COLORS['bg_tertiary']},
            stop:1 {COLORS['bg_secondary']}
        );
        border: 2px solid {COLORS['border_blood']};
        border-bottom: none;
        border-top-left-radius: 6px;
        border-top-right-radius: 6px;
        padding: 8px 16px;
        margin-right: 2px;
        color: {COLORS['bone_gray']};
    }}
    
    QTabBar::tab:selected {{
        background: qlineargradient(
            x1:0, y1:0, x2:0, y2:1,
            stop:0 {COLORS['blood_dark']},
            stop:1 {COLORS['blood_primary']}
        );
        color: {COLORS['skull_white']};
    }}
    
    QTabBar::tab:hover {{
        border-color: {COLORS['blood_crimson']};
        color: {COLORS['blood_crimson']};
    }}
    
    /* ===== 下拉框样式 ===== */
    
    QComboBox {{
        background: {COLORS['bg_secondary']};
        border: 2px solid {COLORS['border_blood']};
        border-radius: 4px;
        padding: 6px;
        color: {COLORS['bone_white']};
    }}
    
    QComboBox:hover {{
        border-color: {COLORS['blood_crimson']};
    }}
    
    QComboBox::drop-down {{
        border: none;
        width: 20px;
    }}
    
    QComboBox::down-arrow {{
        image: none;
        border-left: 5px solid transparent;
        border-right: 5px solid transparent;
        border-top: 8px solid {COLORS['blood_primary']};
    }}
    
    QComboBox QAbstractItemView {{
        background: {COLORS['bg_secondary']};
        border: 2px solid {COLORS['border_blood']};
        selection-background-color: {COLORS['blood_primary']};
        color: {COLORS['bone_white']};
    }}
    
    /* ===== 分割器样式 ===== */
    
    QSplitter::handle {{
        background: {COLORS['border_blood']};
    }}
    
    QSplitter::handle:horizontal {{
        width: 2px;
    }}
    
    QSplitter::handle:vertical {{
        height: 2px;
    }}
    
    QSplitter::handle:hover {{
        background: {COLORS['blood_crimson']};
    }}
    
    /* ===== 工具提示样式 ===== */
    
    QToolTip {{
        background: {COLORS['bg_tertiary']};
        border: 1px solid {COLORS['blood_primary']};
        border-radius: 4px;
        color: {COLORS['bone_white']};
        padding: 6px;
    }}
    
    /* ===== 菜单栏样式 ===== */
    
    QMenuBar {{
        background: {COLORS['bg_secondary']};
        border-bottom: 2px solid {COLORS['border_blood']};
        color: {COLORS['bone_white']};
    }}
    
    QMenuBar::item {{
        padding: 8px 12px;
        background: transparent;
    }}
    
    QMenuBar::item:selected {{
        background: {COLORS['blood_primary']};
        color: {COLORS['skull_white']};
    }}
    
    QMenu {{
        background: {COLORS['bg_secondary']};
        border: 2px solid {COLORS['border_blood']};
        color: {COLORS['bone_white']};
    }}
    
    QMenu::item {{
        padding: 8px 30px 8px 20px;
    }}
    
    QMenu::item:selected {{
        background: {COLORS['blood_primary']};
        color: {COLORS['skull_white']};
    }}
    
    QMenu::separator {{
        height: 2px;
        background: {COLORS['border_blood']};
        margin: 4px 10px;
    }}
    """


def get_sidebar_stylesheet() -> str:
    """获取暗黑哥特侧边栏专用样式"""
    
    return f"""
    /* 侧边栏容器 - 深邃黑暗 */
    QWidget#sidebar {{
        background: qlineargradient(
            x1:0, y1:0, x2:1, y2:0,
            stop:0 {COLORS['bg_secondary']},
            stop:1 {COLORS['bg_dark']}
        );
        border-right: 3px solid {COLORS['border_blood']};
    }}
    
    /* 侧边栏按钮 - 骷髅风格 */
    QPushButton#nav_button {{
        background: transparent;
        border: none;
        border-left: 4px solid transparent;
        color: {COLORS['bone_gray']};
        padding: 15px 20px;
        text-align: left;
        font-size: 15px;
    }}
    
    QPushButton#nav_button:hover {{
        background: rgba(139, 0, 0, 0.15);
        border-left-color: {COLORS['blood_primary']};
        color: {COLORS['blood_crimson']};
    }}
    
    QPushButton#nav_button:checked {{
        background: qlineargradient(
            x1:0, y1:0, x2:1, y2:0,
            stop:0 rgba(139, 0, 0, 0.25),
            stop:1 transparent
        );
        border-left-color: {COLORS['blood_glow']};
        color: {COLORS['blood_glow']};
        font-weight: bold;
    }}
    
    /* 侧边栏标题 - 血色文字 */
    QLabel#sidebar_title {{
        font-size: 22px;
        font-weight: bold;
        color: {COLORS['blood_crimson']};
        padding: 20px;
        border-bottom: 2px solid {COLORS['border_blood']};
        text-shadow: 1px 1px 3px rgba(139, 0, 0, 0.6);
    }}
    """


def get_editor_stylesheet() -> str:
    """获取暗黑哥特编辑器专用样式"""
    
    return f"""
    /* 暗黑文本编辑器 */
    QTextEdit#parchment_editor {{
        background-color: {COLORS['bg_secondary']};
        color: {COLORS['bone_white']};
        border: 2px solid {COLORS['border_blood']};
        border-radius: 4px;
        font-family: "KaiTi", "STKaiti", "SimSun", serif;
        font-size: 18px;
        line-height: 1.8;
        padding: 20px;
        selection-background-color: {COLORS['blood_dark']};
    }}
    
    QTextEdit#parchment_editor:focus {{
        border-color: {COLORS['blood_crimson']};
    }}
    """
