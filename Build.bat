@echo off
setlocal
chcp 65001 >nul
title PLF02WH 799 LineageOS Builder
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Build-Interactive.ps1"
set "BUILD_EXIT_CODE=%ERRORLEVEL%"
pause
exit /b %BUILD_EXIT_CODE%
