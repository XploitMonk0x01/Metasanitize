@echo off
REM MetaSanitize GUI Launcher for Windows
REM Double-click this file to launch the GUI

cd /d "%~dp0"

if exist "venv\Scripts\python.exe" (
    echo Starting MetaSanitize GUI...
    venv\Scripts\python.exe -m metasanitize gui
) else (
    echo Virtual environment not found!
    echo Please run: python -m venv venv
    echo Then: venv\Scripts\pip install -r requirements.txt
    pause
)
