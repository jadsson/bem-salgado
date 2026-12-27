"""Instala a camada desktop no projeto existente, com backup de package.json."""
import json, shutil, sys
from pathlib import Path
from datetime import datetime

root = Path(__file__).resolve().parent
package_file = root / 'package.json'
if not package_file.exists() or not (root / 'backend.py').exists() or not (root / 'src' / 'App.jsx').exists():
    print('ERRO: extraia os arquivos do kit NA PASTA do Bem Salgado, ao lado de backend.py, package.json e src.')
    sys.exit(1)
try:
    pkg = json.loads(package_file.read_text(encoding='utf-8'))
except (ValueError, OSError) as exc:
    print('ERRO ao ler package.json:', exc)
    sys.exit(1)
backup = package_file.with_name('package.json.backup_' + datetime.now().strftime('%Y%m%d_%H%M%S'))
shutil.copy2(package_file, backup)
pkg['name'] = 'bem-salgado-desktop'
pkg['productName'] = 'Bem Salgado'
pkg['version'] = pkg.get('version', '1.0.0')
pkg['main'] = 'electron/main.cjs'
pkg.setdefault('scripts', {})['desktop:dev'] = 'electron .'
pkg['scripts']['desktop:build'] = 'electron-builder --win nsis --x64'
pkg.setdefault('devDependencies', {})['electron'] = '^39.0.0'
pkg['devDependencies']['electron-builder'] = '^26.0.0'
pkg['build'] = {
  'appId': 'br.com.bemsalgado.gestao',
  'productName': 'Bem Salgado',
  'directories': {'output': 'release'},
  'files': ['electron/**/*', 'package.json'],
  'extraResources': [
    {'from': 'dist', 'to': 'web', 'filter': ['**/*']},
    {'from': 'dist-backend/bem-salgado-api.exe', 'to': 'api/bem-salgado-api.exe'},
    {'from': 'build/logo.png', 'to': 'logo.png'}
  ],
  'win': {'target': 'nsis', 'icon': 'build/icon.ico'},
  'nsis': {'oneClick': False, 'perMachine': False, 'allowToChangeInstallationDirectory': True,
           'createDesktopShortcut': True, 'createStartMenuShortcut': True, 'shortcutName': 'Bem Salgado'}
}
package_file.write_text(json.dumps(pkg, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('Electron configurado. Backup:', backup.name)
print('Execute GERAR_INSTALADOR_WINDOWS.bat para compilar o instalador.')
