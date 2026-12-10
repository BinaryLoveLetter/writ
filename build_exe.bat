@echo off
setlocal
chcp 65001 >nul

set "APP_NAME=WritDesktop"
set "SPEC_FILE=%APP_NAME%.spec"
set "DIST_EXE=dist\%APP_NAME%.exe"
set "DIST_DATA_DIR=dist\%APP_NAME%\_internal"
set "DESKTOP=%USERPROFILE%\Desktop"

if /i "%~1"=="--help" goto :HELP
if /i "%~1"=="-h" goto :HELP
if /i "%~1"=="/?" goto :HELP
goto :MAIN

:HELP
echo Usage:
echo   build_exe.bat
echo   build_exe.bat --help
echo   build_exe.bat -h
echo   build_exe.bat /?
echo.
echo Build a desktop executable package from current source.
exit /b 0

:MAIN
echo ========================================
echo Writ Desktop Packager
echo ========================================
echo.

echo [1/4] Clean old artifacts...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist "%SPEC_FILE%" del "%SPEC_FILE%"
echo [OK] Cleaned old build artifacts.
echo.

echo [2/4] Start packaging...
pyinstaller --onefile ^
    --windowed ^
    --name "%APP_NAME%" ^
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
    echo [ERROR] Build failed. Please check the command output above.
    pause
    exit /b 1
)

echo [OK] Build finished.
echo.

echo [3/4] Copy required runtime files...
if not exist "%DIST_DATA_DIR%\data" mkdir "%DIST_DATA_DIR%\data"
if not exist "%DIST_DATA_DIR%\data\chapters" mkdir "%DIST_DATA_DIR%\data\chapters"
if not exist "%DIST_DATA_DIR%\data\characters" mkdir "%DIST_DATA_DIR%\data\characters"
if not exist "%DIST_DATA_DIR%\data\outlines" mkdir "%DIST_DATA_DIR%\data\outlines"
if not exist "%DIST_DATA_DIR%\prompts" xcopy prompts "%DIST_DATA_DIR%\prompts" /E /I /Y
copy .env.example "%DIST_DATA_DIR%\.env.example" >nul
echo [OK] Resources copied.
echo.

echo [4/4] Create desktop shortcut copy...
if exist "%DESKTOP%" (
    copy "%DIST_EXE%" "%DESKTOP%\%APP_NAME%.exe" >nul
    echo [OK] Copied shortcut to: %DESKTOP%\%APP_NAME%.exe
) else (
    echo [WARN] Desktop not found, executable is under dist.
)
echo.
echo ========================================
echo Build result
echo ========================================
echo.
echo Output:
echo    - %DIST_EXE%
if exist "%DESKTOP%\%APP_NAME%.exe" (
    echo    - %DESKTOP%\%APP_NAME%.exe (desktop shortcut)
)
echo.
echo Usage:
echo    1. Run %DIST_EXE%
echo    2. First launch may be slower because it needs extraction.
echo    3. Put .env.local beside the executable.
echo.
echo Notes:
echo    - First launch may be slower.
echo    - Ensure network access for AI API calls.
echo    - Recommended to configure .env.local before first run.
echo.
pause
