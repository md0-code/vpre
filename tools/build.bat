@echo off
setlocal

cd /d "%~dp0.."

set "VENV_PYTHON=.venv\Scripts\python.exe"

if not exist "%VENV_PYTHON%" (
    echo Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 goto :error
)

echo Installing dependencies in the virtual environment...
"%VENV_PYTHON%" -m pip install --upgrade pip
if errorlevel 1 goto :error
"%VENV_PYTHON%" -m pip install -r requirements-dev.txt
if errorlevel 1 goto :error

"%VENV_PYTHON%" tools\build.py
if errorlevel 1 goto :error

echo Build complete: "%CD%\dist\VPre.exe"
exit /b 0

:error
echo Build failed. See output above for details.
exit /b 1
