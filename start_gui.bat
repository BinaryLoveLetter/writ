@echo off
REM 启动暗黑奢华GUI应用

echo ========================================
echo 自动化网文写作系统 - GUI版本
echo ========================================
echo.

REM 检查PyQt6是否安装
python -c "import PyQt6" >nul 2>&1
if errorlevel 1 (
    echo [提示] 检测到未安装GUI依赖，正在安装...
    pip install -r requirements_gui.txt
    echo.
)

echo [启动] 正在启动GUI应用...
echo.

python main_gui.py

pause
