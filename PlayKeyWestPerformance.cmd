@echo off
if exist "%~dp0Builds\KeyWestOldTown\Windows\Aeronaut.exe" (
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Scripts\KeyWestHarbour.ps1" -OldTown -Action Play -Preset Performance
) else (
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Scripts\KeyWestDetail.ps1" -Action Play -Preset Performance
)
if errorlevel 1 pause
