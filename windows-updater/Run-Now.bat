@echo off
title Click613 Grocery Prices - Manual Refresh (All 22 Self Point Stores)
set PATH=C:\Program Files\nodejs;%PATH%
set APPDIR=%LOCALAPPDATA%\Click613Grocery\app
if exist "%~dp0sync.mjs" set APPDIR=%~dp0
cd /d "%APPDIR%"
echo Running all 22 Self Point stores and triggering live rebuild...
node "%APPDIR%\sync.mjs" --force --dispatch-rebuild
echo.
echo Done! Full log saved at %LOCALAPPDATA%\Click613Grocery\sync.log
pause
