"""Local, in-memory bridge for the ID6 simulator. Python 3.9+, no dependencies."""
import argparse
import ipaddress
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
import socket
from threading import Lock, Timer
import time
import webbrowser

HERE = Path(__file__).resolve().parent
NETWORKS = [ipaddress.ip_network(net) for net in
            ('127.0.0.0/8', '192.168.0.0/16', '10.0.0.0/8', '172.16.0.0/12')]


def valid(p):
    if type(p) is not dict or set(p) != {'page', 'theme', 'target', 'slots'}:
        return False
    if any(type(p[k]) is not int for k in ('page', 'theme', 'target')):
        return False
    slots = p['slots']
    return (p['page'] in range(-1, 7) and p['theme'] in range(4)
            and p['target'] in range(6000, 8001, 100)
            and type(slots) is list and len(slots) == 9
            and all(type(n) is int and n in range(32) for n in slots)
            and len(set(slots)) == 9)


class Bridge(ThreadingHTTPServer):
    def __init__(self, host, port):
        if not any(ipaddress.IPv4Address(host) in net for net in NETWORKS):
            raise ValueError('仅支持本机回环或私有 IPv4 地址')
        html = (HERE / 'iDriveDeck-Simulator.html').read_text(encoding='utf8')
        client = (HERE / 'lan.js').read_text(encoding='utf8')
        self.html = html.replace('</html>', '<script>'+client+'</script></html>').encode()
        self.lock = Lock()
        self.code = str(secrets.randbelow(90000000) + 10000000)
        self.reader = secrets.token_urlsafe(32)
        self.writer = secrets.token_urlsafe(32)
        self.attempts = []
        self.paired = False
        self.state = None
        self.revision = 0
        self.last = self.seen = self.ack = -1
        super().__init__((host, port), Handler)
        self.origin = 'http://%s:%d' % self.server_address

    def process(self, path, auth, data):
        now = time.monotonic()
        with self.lock:
            if path == '/pair':
                self.attempts = [v for v in self.attempts if now-v < 60]
                if self.paired:
                    return 409, {}
                if len(self.attempts) >= 8:
                    return 429, {}
                if not isinstance(data, dict) or data.get('code') != self.code:
                    self.attempts.append(now)
                    return 403, {}
                self.paired = True
                return 200, {'key': self.writer}
            if path == '/display' and auth == 'Bearer '+self.reader:
                self.seen = now
                if isinstance(data, dict) and data.get('revision') == self.revision:
                    self.ack = self.revision
                return 200, {'state': self.state, 'revision': self.revision,
                             'online': self.last >= 0 and now-self.last < 4,
                             'code': '' if self.paired else self.code}
            if path == '/send' and self.paired and auth == 'Bearer '+self.writer:
                if not valid(data):
                    return 400, {}
                if data != self.state:
                    self.state = data
                    self.revision += 1
                self.last = now
                return 200, {'revision': self.revision, 'ack': self.ack,
                             'online': self.seen >= 0 and now-self.seen < 4}
            return 403, {}


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *args):
        pass

    def reply(self, status, obj):
        page = isinstance(obj, bytes)
        body = obj if page else json.dumps(obj).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8' if page else 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        return 'http://'+self.headers.get('Host','') == self.server.origin

    def do_GET(self):
        if self.allowed() and self.path == '/':
            return self.reply(200, self.server.html)
        self.reply(404, {})

    def do_POST(self):
        if not self.allowed() or self.headers.get('Origin') != self.server.origin:
            return self.reply(403, {})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 1024 or self.headers.get_content_type() != 'application/json':
                return self.reply(400, {})
            data = json.loads(self.rfile.read(size))
        except (ValueError, RecursionError):
            return self.reply(400, {})
        self.reply(*self.server.process(self.path, self.headers.get('Authorization'), data))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--host', help='Computer private IPv4 address')
    ap.add_argument('--port', default=8765, type=int)
    ap.add_argument('--no-browser', action='store_true')
    args = ap.parse_args()
    if not args.host:
        try:
            guess = socket.gethostbyname(socket.gethostname())
        except OSError:
            guess = '127.0.0.1'
        args.host = input(f'输入电脑的 Wi-Fi IPv4 地址（回车使用 {guess}） ').strip() or guess
    with Bridge(args.host, args.port) as server:
        url = server.origin+'/#simulator='+server.reader
        print('电脑专用链接（请勿分享）', url)
        print('手机浏览器打开', server.origin, ' 配对码', server.code, flush=True)
        if args.host.startswith('127.'):
            print('回环模式仅可在本机测试。跨设备使用请重启并输入电脑的局域网地址。')
        if not args.no_browser:
            Timer(.4, webbrowser.open, args=[url]).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
