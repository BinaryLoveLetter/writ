"""
GUI应用程序入口
暗黑奢华复古风桌面应用
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from PyQt6.QtWidgets import QApplication
from gui.app import MainWindow


def main():
    """启动GUI应用"""
    print("🚀 启动自动化网文写作系统 - 暗黑奢华版...")
    
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    # 设置应用信息
    app.setApplicationName("自动化网文写作系统")
    app.setApplicationVersion("1.0.0")
    
    # 创建并显示主窗口
    window = MainWindow()
    window.show()
    
    print("✨ 应用启动成功！")
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
