@echo off
rem Builds the app (PyInstaller) and then the Windows installer (Inno Setup 6).
cd /d "%~dp0"
if not exist ".venv\Scripts\pip.exe" python -m venv .venv
".venv\Scripts\pip.exe" install -r requirements.txt pyinstaller pillow || goto :fail
".venv\Scripts\python.exe" tools\make_logo.py || goto :fail
".venv\Scripts\pyinstaller.exe" --noconfirm --clean --windowed --onedir ^
  --name SaiYatraCargoBilling --icon assets\app.ico ^
  --add-data "assets;assets" main.py || goto :fail

set ISCC=
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if "%ISCC%"=="" (
  echo Inno Setup 6 not found. Install it from https://jrsoftware.org/isdl.php and re-run.
  goto :fail
)
"%ISCC%" installer\setup.iss || goto :fail
echo.
echo Done. Installer: %cd%\installer_output\SaiYatraCargoBilling_Setup_1.0.0.exe
pause
exit /b 0
:fail
echo Build failed.
pause
exit /b 1
