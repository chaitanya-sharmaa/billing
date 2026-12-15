@echo off
rem Builds the app (PyInstaller) and then the Windows installer (Inno Setup 6).
cd /d "%~dp0"
if not exist ".venv\Scripts\pip.exe" python -m venv .venv
".venv\Scripts\pip.exe" install -r requirements.txt pyinstaller pillow || goto :fail
".venv\Scripts\python.exe" tools\make_logo.py || goto :fail
".venv\Scripts\pyinstaller.exe" --noconfirm --clean --windowed --onedir ^
  --name SaiYatraCargoBilling --icon assets\app.ico ^
  --add-data "assets;assets" ^
  --exclude-module PIL --exclude-module tkinter --exclude-module unittest --exclude-module pydoc ^
  --exclude-module PySide6.QtQuick --exclude-module PySide6.QtQml --exclude-module PySide6.QtPdf ^
  --exclude-module PySide6.QtNetwork --exclude-module PySide6.QtOpenGL --exclude-module PySide6.QtSvg ^
  --exclude-module PySide6.QtWebEngineCore main.py || goto :fail
rem Drop software OpenGL (~20 MB) and Qt translations - not needed for this app
del /q "dist\SaiYatraCargoBilling\_internal\PySide6\opengl32sw.dll" 2>nul
rmdir /s /q "dist\SaiYatraCargoBilling\_internal\PySide6\translations" 2>nul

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
