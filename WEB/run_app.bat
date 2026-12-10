@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    set "PY_EXE=%~dp0.venv\Scripts\python.exe"
) else if exist ".venv312\Scripts\python.exe" (
    set "PY_EXE=%~dp0.venv312\Scripts\python.exe"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Khong tim thay Python trong .venv, .venv312 hoac PATH.
        pause
        exit /b 1
    )
    set "PY_EXE=python"
)
"%PY_EXE%" -c "import streamlit" >nul 2>nul
if errorlevel 1 (
    echo Moi truong "%PY_EXE%" chua cai dat streamlit. Hay chay: "%PY_EXE%" -m pip install -r requirements.txt
    pause
    exit /b 1
)
"%PY_EXE%" -m streamlit run "%~dp0app.py"
pause
