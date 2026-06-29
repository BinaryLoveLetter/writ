@echo off
setlocal

if /i "%~1"=="--help" goto :HELP
if /i "%~1"=="-h" goto :HELP
if /i "%~1"=="/?" goto :HELP
goto :MAIN

:HELP
echo Usage:
echo   install.bat
echo   install.bat --help
echo   install.bat -h
echo   install.bat /?
echo.
echo Install and prepare the Writ local environment.
exit /b 0

:MAIN
echo ========================================
echo Writ - Windows Installation
echo ========================================
echo.

REM Check Python installation
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.10+ first.
    pause
    exit /b 1
)

echo [1/4] Check Python version...
python --version

echo.
echo [2/4] Create virtual environment...
python -m venv venv

echo.
echo [3/4] Activate virtual environment and install dependencies...
call venv\Scripts\activate.bat
pip install -r requirements.txt

echo.
echo [4/4] Create config file...
if not exist .env.local (
    copy .env.example .env.local
    echo Created .env.local, please edit it and fill API keys.
) else (
    echo .env.local already exists, skipped.
)

echo.
echo ========================================
echo Installation complete.
echo ========================================
echo.
echo Next:
echo 1. Edit .env.local and fill API keys.
echo 2. Run python main.py --help for usage.
echo.
pause
