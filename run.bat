@echo off
cd /d "%~dp0"
python -m src.main
if errorlevel 1 (
    echo.
    echo ERROR: Python script failed!
    echo Press any key to exit...
    pause >nul
)