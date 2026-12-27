@echo off
rem Build single-file Windows EXE.
rem First run needs internet: python -m pip install pyinstaller
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
    echo Error: Python not found in PATH.
    echo Please install Python 3 from https://www.python.org and check "Add to PATH".
    pause
    exit /b 1
)

python -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo PyInstaller not found, installing...
    python -m pip install pyinstaller
    if errorlevel 1 (
        echo.
        echo Install failed. Check your network, then run: python -m pip install pyinstaller
        pause
        exit /b 1
    )
)

python -m PyInstaller --noconfirm --onefile --windowed --name LRC2MC main.py
echo.
echo Done: dist\LRC2MC.exe
pause
