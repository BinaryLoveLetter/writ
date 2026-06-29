@echo off
setlocal

if /i "%~1"=="--help" goto :HELP
if /i "%~1"=="-h" goto :HELP
if /i "%~1"=="/?" goto :HELP
goto :MAIN

:HELP
echo Usage:
echo   scripts\self_use_verification.bat
echo   scripts\self_use_verification.bat --help
echo   scripts\self_use_verification.bat -h
echo   scripts\self_use_verification.bat /?
echo.
echo Run self-use verification workflow.
echo.
echo All args are passed to scripts\self_use_verification.py.
exit /b 0

:MAIN
set "SCRIPT_DIR=%~dp0"
set "ROOT_DIR=%SCRIPT_DIR%.."
if "%ROOT_DIR:~-1%"=="\" set "ROOT_DIR=%ROOT_DIR:~0,-1%"

set "PYTHON_CMD=%ROOT_DIR%\.venv\Scripts\python.exe"
set "PYTHON_ARGS="

if exist "%PYTHON_CMD%" goto run

where py >nul 2>nul
if not errorlevel 1 (
  set "PYTHON_CMD=py"
  set "PYTHON_ARGS=-3"
  goto run
)

where python >nul 2>nul
if not errorlevel 1 (
  set "PYTHON_CMD=python"
  goto run
)

echo Error: Python executable not found. Please activate your environment first. >&2
exit /b 1

:run
call "%PYTHON_CMD%" %PYTHON_ARGS% "%ROOT_DIR%\scripts\self_use_verification.py" %*
