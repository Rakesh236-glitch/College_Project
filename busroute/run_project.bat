@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    where py >nul 2>nul
    if errorlevel 1 (
        echo Python 3 is required. Install Python and try again.
        pause
        exit /b 1
    )
    py -3 run_web.py
) else (
    python run_web.py
)

if errorlevel 1 (
    echo.
    echo Bus Route Finder could not start. Check the message above.
    pause
)
