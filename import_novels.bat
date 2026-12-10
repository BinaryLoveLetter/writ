@echo off
chcp 65001 >nul
echo ============================================
echo   Writ Reference Novel Importer
echo ============================================
echo.

if /i "%~1"=="--help" goto :HELP
if /i "%~1"=="-h" goto :HELP
if /i "%~1"=="/?" goto :HELP

goto :MAIN

:HELP
echo Usage:
echo   import_novels.bat
echo   import_novels.bat "D:\novel_folder"
echo   import_novels.bat --help
echo   import_novels.bat -h
echo   import_novels.bat /?
echo.
echo If DIR_PATH is not provided, the importer will prompt for input.
echo.
exit /b 0

:MAIN

if "%~1"=="" (
  set /p "DIR_PATH=Please input novel folder path (example: D:\novel_folder): "
) else (
  set "DIR_PATH=%~1"
)

if "%DIR_PATH%"=="" (
    echo [ERROR] Directory path cannot be empty
    pause
    exit /b 1
)

if not exist "%DIR_PATH%" (
    echo [ERROR] Directory not found: %DIR_PATH%
    pause
    exit /b 1
)

echo.
echo [INFO] Starting import service...
echo [INFO] Source directory: %DIR_PATH%
echo.

cd /d "%~dp0"

python -c "import sys; sys.path.insert(0, '.'); from web.api.services.text_extractor import SUPPORTED_EXTENSIONS; print(f'Supported extensions: {chr(44).join(sorted(SUPPORTED_EXTENSIONS))}')"

echo.
echo [INFO] Calling import API endpoint...
echo.

curl -X POST http://localhost:8000/api/references/import-directory -H "Content-Type: application/json" -d "{\"directory\": \"%DIR_PATH:\\=/%\", \"recursive\": true, \"auto_analyze\": true, \"max_files\": 10000}"

echo.
echo.
echo [INFO] Import request sent. Open browser and visit http://localhost:8000 for status.
echo.
pause
