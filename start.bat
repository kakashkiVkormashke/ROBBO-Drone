@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run install.bat first.
    pause
    exit /b 1
)
echo 1 - Check connection (no flight)
echo 2 - Test flight (requires compatible Flow deck)
choice /c 12 /n /m "Select: "
if errorlevel 2 (
    ".venv\Scripts\python.exe" -X utf8 main.py
) else (
    ".venv\Scripts\python.exe" -X utf8 connect.py
)
pause
