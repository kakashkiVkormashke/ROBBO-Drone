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
echo 3 - Keyboard control and tricks
set "mode="
set /p "mode=Select 1, 2 or 3 and press Enter: "
if "%mode%"=="1" goto check
if "%mode%"=="2" goto flight
if "%mode%"=="3" goto pilot
goto menu
:check
".venv\Scripts\python.exe" -X utf8 connect.py
goto done
:flight
".venv\Scripts\python.exe" -X utf8 main.py
goto done
:pilot
".venv\Scripts\python.exe" -X utf8 pilot.py
:done
pause
