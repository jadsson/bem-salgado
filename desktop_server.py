"""Servidor local da versao desktop. Usa o backend.py existente sem alterar suas regras."""
import os
from pathlib import Path
from http.server import ThreadingHTTPServer
from urllib.parse import unquote, urlsplit
import mimetypes
import backend

PORT = int(os.environ.get('BEM_SALGADO_PORT', '8765'))
DIST = Path(os.environ.get('BEM_SALGADO_DIST', str(Path(__file__).resolve().parent / 'dist'))).resolve()
DB_FILE = os.environ.get('BEM_SALGADO_DB')
if DB_FILE:
    backend.DB = Path(DB_FILE).resolve()

class DesktopHandler(backend.Handler):
    def do_GET(self):
        path = unquote(urlsplit(self.path).path)
        if path.startswith('/api/'):
            return super().do_GET()
        if path.startswith('/.') or '\\' in path or '\x00' in path:
            return self.send_error(404)
        relative = path.lstrip('/') or 'index.html'
        file = (DIST / relative).resolve()
        if not file.is_relative_to(DIST) or not file.is_file():
            if '.' in Path(relative).name:
                return self.send_error(404)
            file = DIST / 'index.html'
        if not file.is_file():
            return self.send_error(503, 'Interface nao compilada: execute npm.cmd run build')
        body = file.read_bytes()
        mime = mimetypes.guess_type(str(file))[0] or 'application/octet-stream'
        self.send_response(200)
        self.send_header('Content-Type', mime + ('; charset=utf-8' if mime.startswith('text/') or mime == 'application/javascript' else ''))
        self.send_header('Cache-Control', 'no-store' if file.name == 'index.html' else 'public, max-age=3600')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == '__main__':
    if not 1024 <= PORT <= 65535:
        raise SystemExit('Porta invalida')
    backend.init()
    print(f'Bem Salgado desktop: http://127.0.0.1:{PORT}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORT), DesktopHandler).serve_forever()
