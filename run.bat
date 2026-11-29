@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" "src\main.py" %*
) else (
    echo Virtual environment belum ada. Jalankan setup.bat dulu.
    pause
    exit /b 1
)
if errorlevel 1 pause
