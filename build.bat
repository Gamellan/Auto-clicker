@echo off
REM Build script for AutoClicker using the virtualenv python
setlocal
set PY=%~dp0.venv\Scripts\python.exe
if not exist "%PY%" (
  echo Python executable not found at %PY%
  echo Create and activate the virtualenv first.
  exit /b 1
)

"%PY%" -m PyInstaller --onefile --noconsole --name AutoClicker launcher.py
if errorlevel 1 (
  echo Build failed
  exit /b 1
) else (
  echo Build succeeded. See dist\AutoClicker.exe
)
