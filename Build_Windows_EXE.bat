@echo off
cd /d "%~dp0"
echo === Building standalone Windows Desktop App (.exe) ===
if not exist ".venv\Scripts\pip.exe" (
    echo Creating virtual environment...
    python -m venv .venv
)
".venv\Scripts\pip.exe" install -r requirements.txt pyinstaller
if errorlevel 1 (
    echo Failed to install dependencies.
    pause
    exit /b 1
)
".venv\Scripts\pyinstaller.exe" --noconfirm --clean --windowed --onedir --name "CargoBillingApp" main.py
if errorlevel 1 (
    echo Build failed.
    pause
    exit /b 1
)
echo.
echo Build complete! Your Windows app is ready at:
echo   %cd%\dist\CargoBillingApp\CargoBillingApp.exe
pause
