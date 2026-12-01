@echo off
setlocal
title EduTrack - Student Academic Management System

cd /d "%~dp0"
echo ============================================================
echo   EduTrack - Student Academic Management System
echo   Directory: %CD%
echo ============================================================
echo.

REM 1. Check Python launcher availability (py.exe preferred on Windows)
where py >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Windows Python Launcher 'py' was not found on PATH.
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    echo and ensure the Python Launcher is enabled.
    echo.
    pause
    exit /b 1
)

for /f "delims=" %%V in ('py --version 2^>^&1') do set "PY_VER=%%V"
echo [OK] Detected %PY_VER%

REM 2. Verify app.py exists
if not exist "%~dp0app.py" (
    echo [ERROR] app.py not found in %CD%.
    echo.
    pause
    exit /b 1
)

REM 3. Verify Streamlit is installed for the active py interpreter
py -m streamlit --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Streamlit is not installed for %PY_VER%.
    echo Run the following command to install all dependencies:
    echo     py -m pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

for /f "delims=" %%S in ('py -m streamlit --version 2^>^&1') do set "ST_VER=%%S"
echo [OK] Detected %ST_VER%
echo.
echo Starting EduTrack at http://localhost:8501 ...
echo Press Ctrl+C in this window to stop the server.
echo.

py -m streamlit run app.py --server.port 8501

set "EXIT_CODE=%ERRORLEVEL%"
echo.
if not "%EXIT_CODE%"=="0" (
    echo [ERROR] EduTrack exited with code %EXIT_CODE%.
) else (
    echo EduTrack server stopped cleanly.
)
pause
exit /b %EXIT_CODE%
