@echo off
rem Run directly with local Python (requires Python 3.8+).
cd /d "%~dp0"
python main.py
if errorlevel 1 (
    echo.
    echo Python not found. Install Python 3, or use build.bat to create an EXE.
    pause
)
