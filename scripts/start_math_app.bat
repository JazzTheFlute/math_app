@echo off
powershell.exe -NoLogo -ExecutionPolicy Bypass -File "%~dp0start_math_app.ps1"
if errorlevel 1 pause
