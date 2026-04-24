@echo off
setlocal

cd /d "%~dp0"

set "HOST=127.0.0.1"
set "PORT=8555"

if exist ".venv\Scripts\python.exe" (
    set "PYTHON=.venv\Scripts\python.exe"
) else (
    set "PYTHON=python"
)

echo Starting backend on http://%HOST%:%PORT%
echo Working directory: %CD%
echo Python: %PYTHON%
echo.

"%PYTHON%" -m uvicorn app.main:app --host %HOST% --port %PORT% --reload

if errorlevel 1 (
    echo.
    echo Backend failed to start.
    echo Make sure dependencies are installed and PostgreSQL is running.
)

echo.
pause
