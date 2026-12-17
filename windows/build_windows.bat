@echo off
setlocal enabledelayedexpansion

cd /d "%~dp0\.."

echo [KYOKO] Installing Windows desktop dependencies...
python -m pip install --upgrade pip >nul
python -m pip install -r windows\requirements.txt
if errorlevel 1 exit /b 1

echo [KYOKO] Building dist\Kyoko\Kyoko.exe ...
python -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --onedir ^
  --noconsole ^
  --name Kyoko ^
  --add-data "kyoko;kyoko" ^
  --distpath "windows\dist" ^
  --workpath "windows\build" ^
  --specpath "windows\build" ^
  windows\kyoko_windows.py
if errorlevel 1 exit /b 1

if exist "windows\aria2c.exe" (
  copy /Y "windows\aria2c.exe" "windows\dist\Kyoko\aria2c.exe" >nul
)

echo [KYOKO] Done! Launch windows\dist\Kyoko\Kyoko.exe
endlocal
