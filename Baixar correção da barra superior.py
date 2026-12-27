"""Remove barra superior padrao e harmoniza controles Electron com Bem Salgado."""
from pathlib import Path
from datetime import datetime
import shutil,sys
root=Path(__file__).resolve().parent
main=root/'electron'/'main.cjs'
css=root/'src'/'style.css'
if not main.is_file() or not css.is_file():
 print('ERRO: coloque este arquivo na pasta do projeto que contem electron/main.cjs e src/style.css')
 sys.exit(1)
s=main.read_text(encoding='utf-8');style=css.read_text(encoding='utf-8')
if "titleBarStyle: 'hidden'" in s and 'Menu.setApplicationMenu(null)' in s:
 print('A personalizacao da barra superior ja esta aplicada.');sys.exit(0)
old="const { app, BrowserWindow, dialog, session } = require('electron');"
if s.count(old)!=1 or s.count("backgroundColor: '#fff9f0',")!=1 or s.count('mainWindow = new BrowserWindow({')!=1:
 print('ERRO: versao de main.cjs diferente da esperada. Nenhum arquivo alterado.');sys.exit(1)
s=s.replace(old,"const { app, BrowserWindow, dialog, session, Menu } = require('electron');")
s=s.replace("  mainWindow = new BrowserWindow({", "  Menu.setApplicationMenu(null);\n  mainWindow = new BrowserWindow({")
s=s.replace("    backgroundColor: '#fff9f0',", "    backgroundColor: '#fff9f0',\n    titleBarStyle: 'hidden',\n    titleBarOverlay: { color: '#fffdf8', symbolColor: '#432317', height: 48 },")
s=s.replace("  mainWindow.webContents.setWindowOpenHandler", "  mainWindow.setMenuBarVisibility(false);\n  mainWindow.webContents.setWindowOpenHandler")
style+='''\n/* Barra superior personalizada do aplicativo desktop Bem Salgado */
.main header { -webkit-app-region: drag; padding-right: 155px; min-height: 52px; }
.main header button, .main header input, .main header a, .main header select { -webkit-app-region: no-drag; }
@media(max-width:780px) { .main header { padding-right: 150px; } }
'''
stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
for f in (main,css):shutil.copy2(f,f.with_name(f.name+'.backup_'+stamp))
main.write_text(s,encoding='utf-8');css.write_text(style,encoding='utf-8')
print('Barra superior personalizada aplicada!')
print('Para testar: npm.cmd run build; npm.cmd run desktop:dev')
print('Para atualizar o aplicativo instalado: execute GERAR_INSTALADOR_WINDOWS.bat e reinstale.')
