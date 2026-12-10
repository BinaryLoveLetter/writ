@echo off
if /i "%~1"=="--help" goto :HELP
if /i "%~1"=="-h" goto :HELP
if /i "%~1"=="/?" goto :HELP
goto :MAIN

:HELP
echo Usage:
echo   tmp_mini3.bat
echo   tmp_mini3.bat --help
echo   tmp_mini3.bat -h
echo   tmp_mini3.bat /?
echo.
echo Internal temporary helper entry.
exit /b 0

:MAIN
echo [INFO] Temporary helper entry executed with no-op operation.
echo [INFO] Exit status: 0.
exit /b 0
