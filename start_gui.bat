@echo off
chcp 65001 >nul

echo ========================================
echo Writ AI Novelist - GUI
echo ========================================
echo.

if /i "%~1"=="--help" (
  goto :HELP
)
if /i "%~1"=="-h" (
  goto :HELP
)
if /i "%~1"=="/?" (
  goto :HELP
)
goto :MAIN

:HELP
echo Usage:
echo   start_gui.bat
echo   start_gui.bat --help
echo   start_gui.bat -h
echo   start_gui.bat /?
echo.
echo Start the GUI client without requiring command-line arguments.
exit /b 0

:MAIN

python -c "import PyQt6" >nul 2>&1
if errorlevel 1 (
    echo [INFO] GUI dependency not detected, installing dependencies...
    pip install -r requirements_gui.txt
    echo.
)

echo [INFO] Starting GUI app...
echo.

python main_gui.py
pause
