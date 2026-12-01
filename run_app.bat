@echo off
title MoMeet - Human-Grade Meeting Intelligence
echo =====================================================================
echo  MoMeet - Human-Grade Meeting Intelligence System
echo =====================================================================
echo.

:: Check if Python is available
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python was not found on your system!
    echo Please install Python (3.10, 3.11, or 3.12) from https://www.python.org
    echo IMPORTANT: Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)

echo [1/2] Verifying dependencies...
python -m pip install -r requirements.txt --quiet --disable-pip-version-check

echo.
echo [2/2] Launching MoMeet Studio...
echo App URL: http://localhost:8501
echo.

python -m streamlit run app.py --server.headless false

pause

