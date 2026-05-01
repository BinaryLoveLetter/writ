@echo off
chcp 65001 >nul
echo ============================================
echo   天章云锦 - 参考小说一键导入工具
echo ============================================
echo.

set /p "DIR_PATH=请输入小说文件夹路径（如 D:\小说下载）: "

if "%DIR_PATH%"=="" (
    echo 错误：路径不能为空
    pause
    exit /b 1
)

if not exist "%DIR_PATH%" (
    echo 错误：目录不存在 %DIR_PATH%
    pause
    exit /b 1
)

echo.
echo 正在启动导入服务...
echo 目标目录: %DIR_PATH%
echo.

cd /d "%~dp0"

python -c "import sys; sys.path.insert(0, '.'); from web.api.services.text_extractor import SUPPORTED_EXTENSIONS; print(f'支持格式: {chr(44).join(sorted(SUPPORTED_EXTENSIONS))}')"

echo.
echo 正在调用导入API...
echo.

curl -X POST http://localhost:8000/api/references/import-directory -H "Content-Type: application/json" -d "{\"directory\": \"%DIR_PATH:\\=/%\", \"recursive\": true, \"auto_analyze\": true, \"max_files\": 10000}"

echo.
echo.
echo 导入完成！请在浏览器中查看 http://localhost:8000
echo.
pause
