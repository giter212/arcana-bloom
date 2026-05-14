@echo off
setlocal
cd /d "%~dp0"
set "DIST_DIR=%~dp0dist-en"
set "SRC_DIR=%CD%"

py -3.11 tools\generate_app_icon.py

py -3.11 -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --windowed ^
  --onefile ^
  --name ArcanaBloomEnglish ^
  --icon "%SRC_DIR%\branding\arcana_bloom.ico" ^
  --add-data "%SRC_DIR%\cards;cards" ^
  --add-data "%SRC_DIR%\branding;branding" ^
  --distpath "%DIST_DIR%" ^
  --workpath "build\pyinstaller-en" ^
  --specpath "build\spec-en" ^
  main_en.pyw

echo.
echo Build finished: %DIST_DIR%\ArcanaBloomEnglish.exe
pause
