@echo off
chcp 65001 >nul
echo ========================================
echo   Writ AI Novelist
echo ========================================
echo.

if /i "%~1"=="--help" goto :HELP
if /i "%~1"=="-h" goto :HELP
if /i "%~1"=="/?" goto :HELP
if /i "%~1"=="--smoke-check" (
  shift
  echo [1/2] Run local self-use smoke check...
  call .\scripts\self_use_smoke_check.bat %*
  exit /b %errorlevel%
)
goto :MAIN

:HELP
echo Usage:
echo   start_web.bat                Start web service
echo   start_web.bat --smoke-check [args]
echo   start_web.bat --smoke-check --help
echo   start_web.bat --help
echo   start_web.bat -h
echo   start_web.bat /?
echo.
echo Examples:
echo   start_web.bat --smoke-check
echo   start_web.bat --smoke-check --host 127.0.0.1 --port 8000
echo.
exit /b 0

:MAIN
echo [1/2] Check dependencies...
pip show fastapi >nul 2>&1
if errorlevel 1 (
    echo FastAPI is missing. Install dependencies...
    pip install fastapi uvicorn pydantic python-dotenv
) else (
    echo Dependencies are ready
)

echo.
echo [2/2] Start web service...
echo.
echo Service URL: http://localhost:8000
echo API docs: http://localhost:8000/docs
echo Press Ctrl+C to stop
echo.

python -m web.main
