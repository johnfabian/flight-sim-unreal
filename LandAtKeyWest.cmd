@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Scripts\KeyWestHarbour.ps1" -Action Play -OldTown -Airport Approach
if errorlevel 1 pause
