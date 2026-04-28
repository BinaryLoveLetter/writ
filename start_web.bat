@echo off
chcp 65001 >nul
echo ========================================
echo   暗黑哥特网文写作系统 - Web版
echo ========================================
echo.

echo [1/2] 检查依赖...
pip show fastapi >nul 2>&1
if errorlevel 1 (
    echo ❌ FastAPI未安装，正在安装依赖...
    pip install fastapi uvicorn pydantic python-dotenv
) else (
    echo ✅ 依赖已安装
)

echo.
echo [2/2] 启动Web服务...
echo.
echo 🩸 服务地址: http://localhost:8000
echo 💀 API文档: http://localhost:8000/docs
echo ⚰️  按 Ctrl+C 停止服务
echo.

python -m web.main
