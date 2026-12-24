@echo off
setlocal
cd /d "%~dp0"
if not exist "Tools\.venv\Scripts\python.exe" (
  echo [ERROR] Project Python environment not found: Tools\.venv
  echo Please follow README to create Tools\.venv first.
  pause
  exit /b 1
)
"Tools\.venv\Scripts\python.exe" "Tools\portal_launcher.py" %*
if errorlevel 1 pause
endlocal
