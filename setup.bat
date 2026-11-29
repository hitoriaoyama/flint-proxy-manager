@echo off
cd /d "%~dp0"
py -3 -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo Dependency installation failed. Check Python and internet access.
  pause
  exit /b 1
)
echo.
echo Setup complete. Start the app with run.bat.
pause
