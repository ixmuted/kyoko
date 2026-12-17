@echo off
setlocal enabledelayedexpansion

cd /d "%~dp0\.."

echo [KYOKO] Installing Windows desktop dependencies...
python -m pip install --upgrade pip >nul
python -m pip install -r windows\requirements.txt pillow
if errorlevel 1 exit /b 1

if not exist "windows\aria2c.exe" (
  echo [KYOKO] Downloading official Windows x64 aria2c.exe...
  powershell -NoProfile -Command "$url='https://github.com/aria2/aria2/releases/download/release-1.37.0/aria2-1.37.0-win-64bit-build1.zip'; $zip=Join-Path $env:TEMP 'aria2.zip'; $out=Join-Path $env:TEMP 'aria2-out'; Invoke-WebRequest -Uri $url -OutFile $zip; Expand-Archive -Path $zip -DestinationPath $out -Force; $bin=Get-ChildItem -Path $out -Recurse -Filter 'aria2c.exe' | Select-Object -First 1; if (-not $bin) { exit 1 }; Copy-Item $bin.FullName -Destination 'windows\aria2c.exe' -Force"
  if errorlevel 1 (
    echo [KYOKO] Warning: could not download aria2c.exe automatically. Continuing without bundling.
  )
)

set "ICON_ARGS="
if exist "extension\icons\icon128.png" (
  echo [KYOKO] Generating Windows app icon...
  if not exist "windows\build" mkdir "windows\build"
  python -c "from PIL import Image; img=Image.open(r'extension\icons\icon128.png').convert('RGBA'); img.save(r'windows\build\kyoko.ico', sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128)])"
  if exist "windows\build\kyoko.ico" (
    set "ICON_ARGS=--icon "%CD%\windows\build\kyoko.ico""
  )
)

echo [KYOKO] Building windows\dist\Kyoko\Kyoko.exe ...
python -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --onedir ^
  --noconsole ^
  --name Kyoko ^
  %ICON_ARGS% ^
  --add-data "%CD%\kyoko;kyoko" ^
  --distpath "%CD%\windows\dist" ^
  --workpath "%CD%\windows\build" ^
  --specpath "%CD%\windows\build" ^
  windows\kyoko_windows.py
if errorlevel 1 exit /b 1

if exist "windows\aria2c.exe" (
  copy /Y "windows\aria2c.exe" "windows\dist\Kyoko\aria2c.exe" >nul
)

echo [KYOKO] Done! Launch windows\dist\Kyoko\Kyoko.exe
endlocal
