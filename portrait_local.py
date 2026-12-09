"""Serve the interactive page on loopback or prepare a portable ornament file."""

import argparse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Lock
from urllib.error import URLError
from urllib.parse import urlsplit

from portrait_processor import MAX_BYTES, PortraitError, prepare_portrait

ROOT = Path(__file__).resolve().parent
ASSETS = {
    '/': ('index.html', 'text/html; charset=utf-8'),
    '/index.html': ('index.html', 'text/html; charset=utf-8'),
    '/portrait.js': ('portrait.js', 'text/javascript; charset=utf-8'),
    '/portrait.css': ('portrait.css', 'text/css; charset=utf-8'),
    '/vendor/three-r128.min.js': ('vendor/three-r128.min.js', 'text/javascript; charset=utf-8'),
    '/vendor/confetti-1.9.3.js': ('vendor/confetti-1.9.3.js', 'text/javascript; charset=utf-8'),
}
INFERENCE = Lock()


class PortraitHandler(BaseHTTPRequestHandler):
    def reply(self, status, payload, mime='application/json', send_body=True):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        if send_body:
            self.wfile.write(payload)

    def json_reply(self, status, content):
        self.reply(status, json.dumps(content).encode())

    def local_host(self):
        port = self.server.server_port
        return self.headers.get('Host', '') in (f'127.0.0.1:{port}', f'localhost:{port}')

    def asset(self, send_body):
        if not self.local_host():
            self.reply(HTTPStatus.FORBIDDEN, b'', send_body=send_body)
            return
        path = urlsplit(self.path).path
        if path == '/api/health':
            self.reply(HTTPStatus.OK, b'{"service":"mochi-tree-portrait"}', send_body=send_body)
            return
        if path not in ASSETS:
            self.reply(HTTPStatus.NOT_FOUND, b'', send_body=send_body)
            return
        filename, mime = ASSETS[path]
        self.reply(HTTPStatus.OK, (ROOT / filename).read_bytes(), mime, send_body=send_body)

    def do_GET(self):
        self.asset(send_body=True)

    def do_HEAD(self):
        self.asset(send_body=False)

    def do_POST(self):
        if urlsplit(self.path).path != '/api/portrait':
            self.json_reply(HTTPStatus.NOT_FOUND, {'error': 'server'})
            return
        origin = self.headers.get('Origin')
        if not self.local_host() or origin not in (None, 'http://' + self.headers['Host']):
            self.json_reply(HTTPStatus.FORBIDDEN, {'error': 'server'})
            return
        if self.headers.get('Content-Type') != 'application/octet-stream':
            self.json_reply(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {'error': 'format'})
            return
        try:
            size = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            size = 0
        if not 0 < size <= MAX_BYTES:
            self.json_reply(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {'error': 'size'})
            return
        try:
            data = self.rfile.read(size)
            with INFERENCE:
                result = prepare_portrait(data)
        except PortraitError as error:
            self.json_reply(HTTPStatus.UNPROCESSABLE_ENTITY, {'error': str(error)})
        except (URLError, TimeoutError) as error:
            self.log_error('Local model could not be loaded: %s', error)
            self.json_reply(HTTPStatus.SERVICE_UNAVAILABLE, {'error': 'model'})
        except (RuntimeError, OSError) as error:
            self.log_error('Local portrait processing failed: %s', error)
            self.json_reply(HTTPStatus.INTERNAL_SERVER_ERROR, {'error': 'error'})
        else:
            self.json_reply(HTTPStatus.OK, result)


def read_photo(path):
    with path.open('rb') as photo:
        return photo.read(MAX_BYTES + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    serve = commands.add_parser('serve', help='run the page and local photo processor')
    serve.add_argument('--port', type=int, default=8765)
    process = commands.add_parser('process', help='create a .portrait.json file for static previews')
    process.add_argument('photo', type=Path)
    process.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.command == 'process':
        try:
            result = prepare_portrait(read_photo(args.photo))
            with args.output.open('x', encoding='utf-8') as output:
                json.dump(result, output, ensure_ascii=False)
        except (OSError, PortraitError, RuntimeError) as error:
            parser.exit(1, f'Could not create ornament: {error}\n')
        print(args.output)
        return
    with ThreadingHTTPServer(('127.0.0.1', args.port), PortraitHandler) as server:
        print(f'MochiTree preview: http://127.0.0.1:{server.server_port}/', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
