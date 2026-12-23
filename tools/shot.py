#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 Firefox 的 WebDriver BiDi 协议驱动页面：等加载、跑 JS、截图。

为什么不用 `firefox --headless --screenshot`：那个在 load 事件就按快门，
游戏这时候还卡在 boot 画面。BiDi 可以等我们自己的条件（比如 boot 消失）。

Firefox 162 的 --remote-debugging-port 开的是 BiDi，不是 CDP。

用法：
  python3 tools/shot.py --url http://127.0.0.1:8787/ --out /tmp/a.png \
      --wait-js "!!!document.getElementById('boot')" --wait-ms 2500 \
      --eval "window.__applyLang(1)"
"""
import argparse
import base64
import json
import os
import socket
import struct
import subprocess
import sys
import time
import urllib.request

FF = os.environ.get('FIREFOX', 'firefox')


# ---------------------------------------------------------------- websocket
class WS:
    def __init__(self, url, timeout=60):
        assert url.startswith('ws://')
        rest = url[5:]
        hostport, _, path = rest.partition('/')
        host, _, port = hostport.partition(':')
        self.sock = socket.create_connection((host, int(port or 80)), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        req = ('GET /%s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\n'
               'Connection: Upgrade\r\nSec-WebSocket-Key: %s\r\n'
               'Sec-WebSocket-Version: 13\r\n\r\n' % (path, hostport, key))
        self.sock.sendall(req.encode())
        buf = b''
        while b'\r\n\r\n' not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError('handshake failed')
            buf += chunk
        head, _, self.buf = buf.partition(b'\r\n\r\n')
        if b'101' not in head.split(b'\r\n')[0]:
            raise RuntimeError('handshake rejected: %r' % head[:200])

    def _recv(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise RuntimeError('socket closed')
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, text):
        payload = text.encode()
        mask = os.urandom(4)
        n = len(payload)
        if n < 126:
            head = struct.pack('!BB', 0x81, 0x80 | n)
        elif n < 65536:
            head = struct.pack('!BBH', 0x81, 0x80 | 126, n)
        else:
            head = struct.pack('!BBQ', 0x81, 0x80 | 127, n)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(head + mask + masked)

    def recv(self):
        while True:
            b1, b2 = self._recv(2)
            op = b1 & 0x0F
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack('!H', self._recv(2))[0]
            elif n == 127:
                n = struct.unpack('!Q', self._recv(8))[0]
            if b2 & 0x80:
                mask = self._recv(4)
                data = bytes(c ^ mask[i % 4] for i, c in enumerate(self._recv(n)))
            else:
                data = self._recv(n)
            if op == 0x8:
                raise RuntimeError('closed by peer')
            if op == 0x9:
                continue
            if op in (0x1, 0x2):
                return data.decode('utf-8', 'replace')


class BiDi:
    def __init__(self, ws):
        self.ws = ws
        self.id = 0

    def call(self, method, params=None, timeout=120):
        self.id += 1
        mid = self.id
        self.ws.send(json.dumps({'id': mid, 'method': method, 'params': params or {}}))
        end = time.time() + timeout
        while time.time() < end:
            msg = json.loads(self.ws.recv())
            if msg.get('id') == mid:
                if 'error' in msg:
                    raise RuntimeError('%s: %s' % (method, msg['error']))
                return msg.get('result', {})
        raise RuntimeError('timeout waiting for %s' % method)


def wait_port(port, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        try:
            s = socket.create_connection(('127.0.0.1', port), timeout=1)
            s.close()
            return True
        except Exception:  # noqa: BLE001
            time.sleep(0.4)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', required=True)
    ap.add_argument('--out', default='/tmp/shot.png')
    ap.add_argument('--port', type=int, default=9333)
    ap.add_argument('--wait-ms', type=int, default=0)
    ap.add_argument('--wait-js', default='')
    ap.add_argument('--wait-timeout', type=int, default=90)
    ap.add_argument('--eval', action='append', default=[])
    ap.add_argument('--eval-file', action='append', default=[],
                    help='从文件读 JS 表达式（避免 shell 转义问题）')
    ap.add_argument('--width', type=int, default=1400)
    ap.add_argument('--height', type=int, default=900)
    ap.add_argument('--profile', default='')
    ap.add_argument('--keep', action='store_true')
    a = ap.parse_args()

    prof = a.profile or ('/tmp/bidi-profile-%d' % a.port)
    if not a.profile:
        subprocess.run(['rm', '-rf', prof], check=False)
    os.makedirs(prof, exist_ok=True)
    proc = subprocess.Popen(
        [FF, '--headless', '--remote-debugging-port', str(a.port),
         '--profile', prof, '--window-size=%d,%d' % (a.width, a.height), 'about:blank'],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not wait_port(a.port):
            raise SystemExit('!! BiDi 端口 %d 没起来' % a.port)
        ws = WS('ws://127.0.0.1:%d/session' % a.port)
        b = BiDi(ws)
        b.call('session.new', {'capabilities': {}})
        ctx = b.call('browsingContext.create', {'type': 'tab'})['context']
        b.call('browsingContext.navigate',
               {'context': ctx, 'url': a.url, 'wait': 'complete'}, timeout=180)

        if a.wait_js:
            end = time.time() + a.wait_timeout
            ok = False
            while time.time() < end:
                try:
                    r = b.call('script.evaluate', {
                        'expression': a.wait_js, 'target': {'context': ctx},
                        'awaitPromise': False, 'resultOwnership': 'none'})
                    if r.get('result', {}).get('value'):
                        ok = True
                        break
                except Exception:  # noqa: BLE001
                    pass
                time.sleep(0.5)
            print('wait-js %s => %s' % (a.wait_js[:60], 'OK' if ok else 'TIMEOUT'))

        evals = list(a.eval)
        for path in a.eval_file:
            evals.append(open(path, encoding='utf-8').read())
        for js in evals:
            r = b.call('script.evaluate', {
                'expression': js, 'target': {'context': ctx},
                'awaitPromise': True, 'resultOwnership': 'none'})
            print('eval %s => %s' % (js[:70], json.dumps(r.get('result', {}))[:200]))

        if a.wait_ms:
            time.sleep(a.wait_ms / 1000.0)

        try:
            r = b.call('script.evaluate', {
                'expression': 'JSON.stringify(window.__errs||[])',
                'target': {'context': ctx}, 'awaitPromise': False,
                'resultOwnership': 'none'})
            errs = r.get('result', {}).get('value')
            if errs and errs != '[]':
                print('页面错误:', errs)
            else:
                print('页面错误: 无')
        except Exception as e:  # noqa: BLE001
            print('收集错误失败:', e)

        shot = b.call('browsingContext.captureScreenshot', {'context': ctx})
        with open(a.out, 'wb') as f:
            f.write(base64.b64decode(shot['data']))
        print('截图 ->', a.out, os.path.getsize(a.out), 'bytes')
    finally:
        if not a.keep:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except Exception:  # noqa: BLE001
                proc.kill()
    return 0


if __name__ == '__main__':
    sys.exit(main())