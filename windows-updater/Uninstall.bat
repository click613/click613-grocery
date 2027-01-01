@echo off
title Click613 Grocery Prices - Uninstall
echo Removing scheduled task Click613GroceryUpdater...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Unregister-ScheduledTask -TaskName 'Click613GroceryUpdater' -Confirm:$false -ErrorAction SilentlyContinue"
echo Removing local Click613Grocery folder and saved token...
rmdir /s /q "%LOCALAPPDATA%\Click613Grocery" 2>nul
echo Uninstalled cleanly!
pause
