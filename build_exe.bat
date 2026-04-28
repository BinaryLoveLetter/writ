@echo off
chcp 65001 >nul
echo ========================================
echo 自动化网文写作系统 - 打包程序
echo ========================================
echo.

echo [1/4] 清理旧文件...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist "网文写作系统.spec" del "网文写作系统.spec"
echo ✅ 清理完成
echo.

echo [2/4] 开始打包（这可能需要几分钟）...
pyinstaller --onefile ^
    --windowed ^
    --name "网文写作系统" ^
    --icon=NONE ^
    --add-data ".env.example;." ^
    --add-data "prompts;prompts" ^
    --add-data "data;data" ^
    --hidden-import=config ^
    --hidden-import=models ^
    --hidden-import=storage ^
    --hidden-import=business ^
    --hidden-import=llm_client ^
    --hidden-import=prompt_engine ^
    --hidden-import=gui.gui_bridge ^
    --hidden-import=gui.generation_thread ^
    --collect-all PyQt6 ^
    --collect-all litellm ^
    main_gui.py

if errorlevel 1 (
    echo.
    echo ❌ 打包失败！请检查错误信息
    pause
    exit /b 1
)

echo ✅ 打包完成
echo.

echo [3/4] 复制必要文件...
if not exist "dist\网文写作系统\_internal\data" mkdir "dist\网文写作系统\_internal\data"
if not exist "dist\网文写作系统\_internal\data\chapters" mkdir "dist\网文写作系统\_internal\data\chapters"
if not exist "dist\网文写作系统\_internal\data\characters" mkdir "dist\网文写作系统\_internal\data\characters"
if not exist "dist\网文写作系统\_internal\data\outlines" mkdir "dist\网文写作系统\_internal\data\outlines"
if not exist "dist\网文写作系统\_internal\prompts" xcopy prompts "dist\网文写作系统\_internal\prompts" /E /I /Y
copy .env.example "dist\网文写作系统\_internal\.env.example" >nul
echo ✅ 文件复制完成
echo.

echo [4/4] 创建桌面快捷方式...
set DESKTOP=%USERPROFILE%\Desktop
if exist "%DESKTOP%" (
    copy "dist\网文写作系统.exe" "%DESKTOP%\网文写作系统.exe" >nul
    echo ✅ 已复制到桌面：%DESKTOP%\网文写作系统.exe
) else (
    echo ⚠️ 未找到桌面，文件在 dist 目录
)
echo.

echo ========================================
echo 🎉 打包完成！
echo ========================================
echo.
echo 📍 可执行文件位置：
echo    - dist\网文写作系统.exe
if exist "%DESKTOP%\网文写作系统.exe" (
    echo    - %DESKTOP%\网文写作系统.exe （桌面快捷方式）
)
echo.
echo 💡 使用说明：
echo    1. 双击运行 网文写作系统.exe
echo    2. 首次运行需要配置API密钥
echo    3. 配置文件在程序同目录下的 .env.local
echo.
echo ⚠️  注意：
echo    - 首次运行较慢（需要解压）
echo    - 确保有网络连接（调用AI API）
echo    - 建议先配置好 .env.local 再运行
echo.
pause
