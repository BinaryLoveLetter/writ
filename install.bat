@echo off
REM 自动化网文写作系统 - Windows安装脚本

echo ========================================
echo 自动化网文写作系统安装程序
echo ========================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.10+
    pause
    exit /b 1
)

echo [1/4] 检查Python版本...
python --version

echo.
echo [2/4] 创建虚拟环境...
python -m venv venv

echo.
echo [3/4] 激活虚拟环境并安装依赖...
call venv\Scripts\activate.bat
pip install -r requirements.txt

echo.
echo [4/4] 创建配置文件...
if not exist .env.local (
    copy .env.example .env.local
    echo 已创建 .env.local，请编辑此文件填入API密钥
) else (
    echo .env.local 已存在，跳过创建
)

echo.
echo ========================================
echo 安装完成！
echo ========================================
echo.
echo 下一步：
echo 1. 编辑 .env.local 文件，填入您的API密钥
echo 2. 运行 python main.py --help 查看使用说明
echo.
pause
