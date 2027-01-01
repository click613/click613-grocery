@echo off
title Click613 Grocery Prices - Manual Refresh (All 22 Self Point Stores)
set PATH=C:\Program Files\nodejs;%PATH%
set DATADIR=%LOCALAPPDATA%\Click613Grocery
if exist "%DATADIR%\windows-roots.pem" set NODE_EXTRA_CA_CERTS=%DATADIR%\windows-roots.pem
set APPDIR=%DATADIR%\app
if exist "%~dp0sync.mjs" set APPDIR=%~dp0
cd /d "%APPDIR%"
echo Running all 22 Self Point stores and triggering live rebuild...
node "%APPDIR%\sync.mjs" --force --dispatch-rebuild
echo.
echo Done! Full log saved at %DATADIR%\sync.log
pause
