@echo off
cd /d "%~dp0"
if not exist dist\index.html (call npm.cmd run build || (pause & exit /b 1))
call npm.cmd run desktop:dev
pause
