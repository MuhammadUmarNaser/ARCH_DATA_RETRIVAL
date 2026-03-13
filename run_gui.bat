@echo off
setlocal

cd /d "%~dp0"

if /I "%~1"=="--smoke-test" (
    py -3 -c "import recovery_gui; print('GUI import OK')" 1>nul 2>nul
    if %error level%==0 (
        echo GUI import OK
        exit /b 0
    )
    python -c "import recovery_gui; print('GUI import OK')"
    exit /b %error level%
)

where pyw >nul 2>nul
if %error level%==0 (
    start "" pyw -3 recovery_gui.py
    exit /b 0
)

where py >nul 2>nul
if %errorlevel%==0 (
    start "" py -3 recovery_gui.py
    exit /b 0
)

echo Python launcher not found. Install Python 3 and ensure 'py' is in PATH.
pause
exit /b 1

