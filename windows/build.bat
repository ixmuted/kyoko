@echo off
setlocal enabledelayedexpansion

cd /d "%~dp0\.."

echo [KYOKO v1.2] Installing Windows desktop dependencies...
python -m pip install --upgrade pip >nul
python -m pip install -r windows\requirements.txt
if errorlevel 1 exit /b 1

set "ARIA2_ARGS="
if not exist "windows\aria2c.exe" (
  echo [KYOKO v1.2] Downloading Windows x64 aria2c.exe fallback...
  powershell -NoProfile -Command "$url='https://github.com/aria2/aria2/releases/download/release-1.37.0/aria2-1.37.0-win-64bit-build1.zip'; $zip=Join-Path $env:TEMP 'aria2.zip'; $out=Join-Path $env:TEMP 'aria2-out'; Invoke-WebRequest -Uri $url -OutFile $zip; Expand-Archive -Path $zip -DestinationPath $out -Force; $bin=Get-ChildItem -Path $out -Recurse -Filter 'aria2c.exe' | Select-Object -First 1; if (-not $bin) { exit 1 }; Copy-Item $bin.FullName -Destination 'windows\aria2c.exe' -Force"
  if errorlevel 1 (
    echo [KYOKO v1.2] Warning: could not download aria2c.exe automatically. Continuing without bundling.
  )
)
if exist "windows\aria2c.exe" (
  set "ARIA2_ARGS=--add-binary "%CD%\windows\aria2c.exe;.""
)

set "ICON_ARGS="
if exist "extension\icons\icon128.png" (
  if not exist "windows\build" mkdir "windows\build"
  python -c "from PIL import Image; img=Image.open(r'extension\icons\icon128.png').convert('RGBA'); img.save(r'windows\build\app.ico', sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128)])"
  if exist "windows\build\app.ico" (
    set "ICON_ARGS=--icon "%CD%\windows\build\app.ico""
  )
)

for /f "delims=" %%i in ('git rev-parse HEAD 2^>nul') do echo %%i>app\.kyoko_commit
echo [KYOKO v1.2] Building single portable windows\dist\kyoko.exe ...
python -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --onefile ^
  --noconsole ^
  --name kyoko ^
  %ICON_ARGS% ^
  %ARIA2_ARGS% ^
  --add-data "%CD%\app;app" ^
  --distpath "%CD%\windows\dist" ^
  --workpath "%CD%\windows\build" ^
  --specpath "%CD%\windows\build" ^
  windows\launcher.py
if errorlevel 1 exit /b 1

echo [KYOKO v1.2] Done! Launch windows\dist\kyoko.exe
endlocal
