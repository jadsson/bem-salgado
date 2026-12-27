@echo off
setlocal
cd /d "%~dp0"
echo =========================================
echo BEM SALGADO - GERADOR DO INSTALADOR
 echo =========================================
if not exist "backend.py" (echo ERRO: backend.py nao encontrado nesta pasta.& pause & exit /b 1)
if not exist "package.json" (echo ERRO: package.json nao encontrado.& pause & exit /b 1)
python instalar_electron.py || (pause & exit /b 1)
echo.
echo [1/4] Instalando dependencias Node...
call npm.cmd install || (pause & exit /b 1)
echo [2/4] Compilando interface React...
call npm.cmd run build || (pause & exit /b 1)
echo [3/4] Empacotando Python...
python -m pip install --upgrade pyinstaller || (pause & exit /b 1)
python -m PyInstaller --noconfirm --clean --onefile --name bem-salgado-api --distpath dist-backend desktop_server.py || (pause & exit /b 1)
echo [4/4] Gerando instalador Electron para Windows...
call npm.cmd run desktop:build || (pause & exit /b 1)
echo.
echo CONCLUIDO. Procure o instalador na pasta release.
pause
