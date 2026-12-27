@echo off
cd /d "%~dp0"
start "Bem Salgado API" cmd /k python backend.py
start "Bem Salgado React" cmd /k npm.cmd run dev
start "" http://127.0.0.1:5173
