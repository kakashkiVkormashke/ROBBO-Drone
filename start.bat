@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run install.bat first.
    pause
    exit /b 1
)
:menu
echo 1 - Check connection (no flight)
echo 2 - Test flight (requires compatible Flow deck)
set "mode="
set /p "mode=Select 1 or 2 and press Enter: "
if "%mode%"=="1" goto check
if "%mode%"=="2" goto flight
goto menu
:check
".venv\Scripts\python.exe" -X utf8 connect.py
goto done
:flight
".venv\Scripts\python.exe" -X utf8 main.py
:done
pause
