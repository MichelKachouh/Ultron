@echo off
rem Launch the ULTRON desktop UI (Electron front end + Python controller).
cd /d "%~dp0desktop"
if not exist node_modules\electron\dist\electron.exe (
  echo Electron is not installed. Run:  cd desktop ^&^& npm install
  exit /b 1
)
start "" node_modules\electron\dist\electron.exe .
