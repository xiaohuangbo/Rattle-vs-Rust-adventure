#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""官方服务器代理：把本地的 /api/* 和 WebSocket 转发到 cubk.cn。

为什么需要它
------------
Rattle 引擎没有 TLS，也没有子进程能力（std::process 只有 exit/id）。
所以「引擎直接连官方」这条路走不通，只能拆成两段：

    浏览器 ──明文──> Rattle 引擎 ──明文──> 本 helper ──TLS──> cubk.cn

引擎只做明文转发，TLS 和 Origin 伪装都在这里做。

为什么 Origin 要伪装
--------------------
官方只认 `Origin: https://cubk.cn`：

    Origin: http://127.0.0.1:8787  -> 403 {"error":"origin"}
    Origin: https://cubk.cn        -> 200 / 101

所以每一跳上游都要把 Origin 换成 https://cubk.cn。

用法
----
    python3 tools/upstream.py [--port 8788] [--upstream cubk.cn]

然后引擎用 `--upstream 127.0.0.1:8788` 指过来。

登录
----
官方会话是 cookie，OAuth 回调固定跳回 cubk.cn，本地没法自动截获。
所以流程是：浏览器打开 /connect -> 在 cubk.cn 登录 -> 把 cookie 粘回来。
"""
import argparse
import base64
import hashlib
import http.client
import http.server
import json
import os
import socket
import ssl
import struct
import subprocess
import sys
import threading
import time
import urllib.parse

UPSTREAM_HOST = 'cubk.cn'
UPSTREAM_BASE = '/rust-adventure'
ORIGIN = 'https://cubk.cn'
UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120 Safari/537.36')

HERE = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(HERE, '..', 'build', 'upstream.json')

WS_GUID = '258EAFA5-E914-47DA-95CA-C5AB0DC85B11'


# ---------------------------------------------------------------- 状态

def load_state():
    try:
        with open(STATE_FILE, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {'cookie': '', 'name': ''}


def save_state(st):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False)


# ---------------------------------------------------------------- 自动捕获

CAPTURE = {'proc': None, 'done': False, 'ok': False, 'message': ''}


def list_browsers():
    """探测本机装了哪些浏览器。"""
    try:
        if HERE not in sys.path:
            sys.path.insert(0, HERE)
        import capture_cookie
        return capture_cookie.find_browsers()
    except Exception:
        return []


def start_capture(browser='auto'):
    """起 capture_cookie.py，开一个浏览器让用户登录。"""
    if CAPTURE['proc'] is not None and CAPTURE['proc'].poll() is None:
        return False
    CAPTURE.update({'proc': None, 'done': False, 'ok': False, 'message': '正在打开浏览器……'})
    script = os.path.join(HERE, 'capture_cookie.py')
    if not os.path.isfile(script):
        CAPTURE.update({'done': True, 'message': '找不到 capture_cookie.py'})
        return False
    proc = subprocess.Popen(
        [sys.executable, script, '--browser', browser, '--timeout', '300'],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=ROOT)
    CAPTURE['proc'] = proc
    threading.Thread(target=_watch_capture, args=(proc,), daemon=True).start()
    return True


def _watch_capture(proc):
    try:
        for line in proc.stdout:
            text = line.strip()
            if not text:
                continue
            CAPTURE['message'] = text
            if '捕获成功' in text:
                CAPTURE['ok'] = True
    except Exception:
        pass
    finally:
        CAPTURE['done'] = True


# ---------------------------------------------------------------- 上游 HTTP

def upstream_request(method, path, body, cookie, timeout=20):
    """打一发 HTTPS 到 cubk.cn，返回 (status, headers, body_bytes)。"""
    ctx = ssl.create_default_context()
    conn = http.client.HTTPSConnection(UPSTREAM_HOST, 443, timeout=timeout, context=ctx)
    headers = {
        'Origin': ORIGIN,
        'Referer': ORIGIN + UPSTREAM_BASE + '/',
        'User-Agent': UA,
        'Accept': 'application/json, text/plain, */*',
    }
    if cookie:
        headers['Cookie'] = cookie
    data = body.encode('utf-8') if body else None
    if data:
        headers['Content-Type'] = 'application/json'
        headers['Content-Length'] = str(len(data))
    try:
        conn.request(method, UPSTREAM_BASE + path, body=data, headers=headers)
        r = conn.getresponse()
        payload = r.read()
        return r.status, dict(r.getheaders()), payload
    finally:
        conn.close()


# ---------------------------------------------------------------- WebSocket 帧

def ws_handshake_server(sock, key):
    accept = base64.b64encode(hashlib.sha1((key + WS_GUID).encode()).digest()).decode()
    sock.sendall((
        'HTTP/1.1 101 Switching Protocols\r\n'
        'Upgrade: websocket\r\n'
        'Connection: Upgrade\r\n'
        'Sec-WebSocket-Accept: %s\r\n\r\n' % accept
    ).encode())


def ws_handshake_client(sock, host, path, cookie):
    key = base64.b64encode(os.urandom(16)).decode()
    req = (
        'GET %s HTTP/1.1\r\n'
        'Host: %s\r\n'
        'Upgrade: websocket\r\n'
        'Connection: Upgrade\r\n'
        'Sec-WebSocket-Key: %s\r\n'
        'Sec-WebSocket-Version: 13\r\n'
        'Origin: %s\r\n'
        'User-Agent: %s\r\n'
        '%s'
        '\r\n'
    ) % (path, host, key, ORIGIN, UA,
         ('Cookie: %s\r\n' % cookie) if cookie else '')
    sock.sendall(req.encode())
    buf = b''
    while b'\r\n\r\n' not in buf:
        chunk = sock.recv(4096)
        if not chunk:
            raise RuntimeError('上游握手失败')
        buf += chunk
    head, _, rest = buf.partition(b'\r\n\r\n')
    if b'101' not in head.split(b'\r\n')[0]:
        raise RuntimeError('上游拒绝：%r' % head[:120])
    return rest


def ws_read(sock, buf):
    """读一帧，返回 (opcode, payload, 剩余buf)。"""
    def need(n):
        nonlocal buf
        while len(buf) < n:
            chunk = sock.recv(65536)
            if not chunk:
                raise ConnectionError('closed')
            buf += chunk
        out, buf = buf[:n], buf[n:]
        return out

    h = need(2)
    op = h[0] & 0x0F
    masked = h[1] & 0x80
    n = h[1] & 0x7F
    if n == 126:
        n = struct.unpack('!H', need(2))[0]
    elif n == 127:
        n = struct.unpack('!Q', need(8))[0]
    mask = need(4) if masked else b'\0\0\0\0'
    data = bytearray(need(n))
    if masked:
        for i in range(len(data)):
            data[i] ^= mask[i % 4]
    return op, bytes(data), buf


def ws_write(sock, opcode, payload):
    head = bytearray([0x80 | opcode])
    n = len(payload)
    if n < 126:
        head.append(n)
    elif n < 65536:
        head.append(126)
        head += struct.pack('!H', n)
    else:
        head.append(127)
        head += struct.pack('!Q', n)
    sock.sendall(bytes(head) + payload)


# ---------------------------------------------------------------- WS 桥

def bridge_ws(client_sock, path, cookie):
    """浏览器 <-> cubk.cn 的帧级桥。"""
    ctx = ssl.create_default_context()
    raw = socket.create_connection((UPSTREAM_HOST, 443), timeout=20)
    up = ctx.wrap_socket(raw, server_hostname=UPSTREAM_HOST)
    rest = ws_handshake_client(up, UPSTREAM_HOST, UPSTREAM_BASE + path, cookie)

    done = threading.Event()

    def up_to_client():
        buf = rest
        try:
            while not done.is_set():
                op, payload, buf = ws_read(up, buf)
                if op == 0x8:
                    break
                if op == 0x9:
                    ws_write(up, 0xA, payload)
                    continue
                if op in (0x1, 0x2):
                    ws_write(client_sock, 0x1, payload)
        except Exception:
            pass
        finally:
            done.set()
            try:
                client_sock.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass

    def client_to_up():
        buf = b''
        try:
            while not done.is_set():
                op, payload, buf = ws_read(client_sock, buf)
                if op == 0x8:
                    break
                if op == 0x9:
                    ws_write(client_sock, 0xA, payload)
                    continue
                if op in (0x1, 0x2):
                    ws_write(up, 0x1, payload)
        except Exception:
            pass
        finally:
            done.set()
            try:
                up.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass

    t = threading.Thread(target=up_to_client, daemon=True)
    t.start()
    client_to_up()
    done.set()
    try:
        up.close()
    except Exception:
        pass


# ---------------------------------------------------------------- HTTP 服务

class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    server_version = 'crab-upstream/1.0'

    def log_message(self, fmt, *args):
        sys.stderr.write('[upstream] ' + (fmt % args) + '\n')

    # ---- 页面

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == '/connect':
            return self.page_connect()
        if path == '/status':
            return self.page_status()
        if path == '/capture/status':
            return self.capture_status()
        if path == '/browsers':
            return self.browsers_page()
        # WebSocket：浏览器发的是 Upgrade 请求，走帧级桥。
        if (self.headers.get('Upgrade') or '').lower() == 'websocket':
            return self.upgrade(path)
        if path.startswith('/api/'):
            return self.proxy('GET')
        return self.send_error(404)

    def upgrade(self, path):
        key = self.headers.get('Sec-WebSocket-Key')
        if not key:
            return self.send_error(400)
        st = load_state()
        # 先跟浏览器握手，再连上游。
        self.connection.settimeout(None)
        ws_handshake_server(self.connection, key)
        try:
            bridge_ws(self.connection, path, st.get('cookie', ''))
        except Exception as e:
            self.log_message('ws bridge 结束：%s', e)
        self.close_connection = True

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if path == '/connect':
            return self.save_cookie()
        if path == '/capture/start':
            return self.capture_start()
        if path.startswith('/api/'):
            return self.proxy('POST')
        return self.send_error(404)

    def do_OPTIONS(self):
        self.send_response(204)
        self.cors()
        self.send_header('Content-Length', '0')
        self.end_headers()

    def cors(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'content-type')

    # ---- 转发

    def proxy(self, method):
        length = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(length).decode('utf-8') if length else ''
        st = load_state()
        try:
            status, headers, payload = upstream_request(
                method, self.path, body, st.get('cookie', ''))
        except Exception as e:
            out = json.dumps({'error': 'upstream', 'detail': str(e)}).encode()
            self.send_response(502)
            self.cors()
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(out)))
            self.end_headers()
            self.wfile.write(out)
            return
        self.send_response(status)
        self.cors()
        ctype = headers.get('Content-Type') or headers.get('content-type') or 'application/json'
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    # ---- 登录页

    def page_connect(self):
        st = load_state()
        cookie = st.get('cookie', '')
        ok = 'ok' if cookie else 'bad'
        html = """<!doctype html><meta charset="utf-8"><title>连接官方服务器</title>
<style>body{font:15px/1.75 Inter,Microsoft YaHei UI,sans-serif;max-width:640px;margin:56px auto;padding:0 22px;color:#1b1f3b}
h1{font-size:22px}code{background:#f2f4f8;padding:2px 6px;border-radius:4px;font-size:13px}
.box{background:#f7f8fa;border:1px solid #e3e6ec;border-radius:8px;padding:16px;margin:18px 0}
input[type=password]{width:100%;box-sizing:border-box;padding:10px;font:13px/1.4 Consolas,monospace;
border:1px solid #c9cdd6;border-radius:6px}
button{background:#3574f0;color:#fff;border:0;padding:10px 20px;border-radius:6px;font-size:14px;cursor:pointer}
.ok{color:#1a7f37}.bad{color:#b42318}
ol{padding-left:22px}li{margin:8px 0}</style>
<h1>连接官方服务器</h1>
<p>账号和多人房间走 <b>cubk.cn</b> 的官方后端。本地引擎只做明文转发，TLS 和 Origin 伪装由这个代理完成。</p>
<div class="box">
<p>当前状态：<b class="__OK__">__STATE__</b></p>
</div>
<h2>怎么拿 cookie</h2>
<ol>
<li>在同一个浏览器里打开 <a href="https://cubk.cn/rust-adventure/" target="_blank">cubk.cn/rust-adventure</a> 并登录。</li>
<li>按 <code>F12</code> → <b>Application / 应用</b> → <b>Cookies</b> → <code>https://cubk.cn</code>。</li>
<li>找到会话 cookie（名字类似 <code>crab_session</code>），复制 <b>Name=Value</b>。</li>
<li>粘到下面，点「保存并测试」。</li>
</ol>
<h2>方式一：自动捕获（推荐）</h2>
<p>点下面这个按钮，会开一个浏览器窗口。你在里面正常登录 cubk.cn，
Python 会通过调试协议直接读 cookie（HttpOnly 也能读），登录完自动存下来。</p>
<p><button type="button" onclick="location.href='/browsers'">自动捕获（选择浏览器）</button></p>
<p id="cap" style="font:13px/1.6 Consolas,monospace;color:#5a5d6b"></p>

<h2>方式二：手动粘贴</h2>
<form method="post" action="/connect">
<input type="password" name="cookie" placeholder="crab_session=xxxxx; 其它=yyyyy" value="__COOKIE__">
<p><button type="submit">保存并测试</button></p>
</form>
<p><a href="/status">查看连接状态</a></p>
<script>
async function startCapture(){
  document.getElementById('cap').textContent = '正在启动……';
  await fetch('/capture/start', {method:'POST'});
  const t = setInterval(async () => {
    const s = await (await fetch('/capture/status')).json();
    document.getElementById('cap').textContent = s.message || '';
    if (s.done) {
      clearInterval(t);
      document.getElementById('cap').textContent = s.ok ? '捕获成功，正在刷新……' : '没捕获到，请用下面的手动方式。';
      if (s.ok) setTimeout(() => location.reload(), 1200);
    }
  }, 1000);
}
</script>
"""
        html = (html.replace('__OK__', ok)
                    .replace('__STATE__', '已配置' if cookie else '未配置')
                    .replace('__COOKIE__', cookie))
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(html.encode())))
        self.end_headers()
        self.wfile.write(html.encode())

    def save_cookie(self):
        length = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(length).decode('utf-8')
        form = urllib.parse.parse_qs(body)
        cookie = (form.get('cookie') or [''])[0].strip()
        st = load_state()
        st['cookie'] = cookie
        save_state(st)
        # 立刻测一下
        note = ''
        if cookie:
            try:
                status, _, payload = upstream_request('GET', '/api/me', '', cookie)
                note = '官方 /api/me 返回 %d：%s' % (status, payload[:160].decode('utf-8', 'replace'))
            except Exception as e:
                note = '连接失败：%s' % e
        html = """<!doctype html><meta charset="utf-8"><title>已保存</title>
<style>body{font:15px/1.75 Inter,Microsoft YaHei UI,sans-serif;max-width:640px;margin:56px auto;padding:0 22px;color:#1b1f3b}</style>
<h1>已保存</h1><p>__NOTE__</p><p><a href="/">回到游戏</a> · <a href="/connect">重新配置</a></p>
""".replace('__NOTE__', note)
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(html.encode())))
        self.end_headers()
        self.wfile.write(html.encode())

    def capture_start(self):
        length = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(length).decode('utf-8') if length else ''
        form = urllib.parse.parse_qs(body)
        browser = (form.get('browser') or ['auto'])[0]
        ok = start_capture(browser)
        body = json.dumps({'started': ok, 'message': CAPTURE['message']}).encode()
        self.send_response(200)
        self.cors()
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def browsers_page(self):
        rows = []
        for key, label, exe in list_browsers():
            rows.append('<li><b>%s</b> <code>%s</code> '
                        '<button onclick="pick(\'%s\')">用它登录</button></li>'
                        % (label, exe, key))
        if not rows:
            rows.append('<li>没找到 Firefox / Chrome / Edge / Brave。请用下面的手动粘贴。</li>')
        html = ('<!doctype html><meta charset="utf-8"><title>选择浏览器</title>'
                '<style>body{font:15px/1.75 Inter,Microsoft YaHei UI,sans-serif;max-width:640px;'
                'margin:56px auto;padding:0 22px;color:#1b1f3b}code{background:#f2f4f8;'
                'padding:2px 6px;border-radius:4px;font-size:13px}'
                'button{background:#3574f0;color:#fff;border:0;padding:8px 16px;'
                'border-radius:6px;cursor:pointer}</style>'
                '<h1>用哪个浏览器登录？</h1><ul>' + ''.join(rows) + '</ul>'
                '<script>function pick(b){fetch("/capture/start",{method:"POST",'
                'headers:{"content-type":"application/x-www-form-urlencoded"},'
                'body:"browser="+b}).then(()=>{document.body.innerHTML='
                '"<h1>已启动</h1><p>请在打开的窗口里登录，完成后会自动保存。</p>"})}</script>')
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(html.encode())))
        self.end_headers()
        self.wfile.write(html.encode())

    def capture_status(self):
        body = json.dumps({
            'done': CAPTURE['done'],
            'ok': CAPTURE['ok'],
            'message': CAPTURE['message'],
        }).encode()
        self.send_response(200)
        self.cors()
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def page_status(self):
        st = load_state()
        cookie = st.get('cookie', '')
        lines = ['cookie: ' + ('已配置' if cookie else '未配置')]
        if cookie:
            try:
                status, _, payload = upstream_request('GET', '/api/me', '', cookie)
                lines.append('/api/me -> %d %s' % (status, payload[:200].decode('utf-8', 'replace')))
            except Exception as e:
                lines.append('/api/me -> 失败 %s' % e)
        try:
            ctx = ssl.create_default_context()
            raw = socket.create_connection((UPSTREAM_HOST, 443), timeout=10)
            up = ctx.wrap_socket(raw, server_hostname=UPSTREAM_HOST)
            rest = ws_handshake_client(up, UPSTREAM_HOST, UPSTREAM_BASE + '/api/hall', cookie)
            ws_write(up, 0x1, b'{"t":"list"}')
            op, payload, _ = ws_read(up, rest)
            lines.append('/api/hall -> %s' % payload[:160].decode('utf-8', 'replace'))
            up.close()
        except Exception as e:
            lines.append('/api/hall -> 失败 %s' % e)
        body = '<pre style="font:13px/1.7 Consolas,monospace">' + '\n'.join(lines) + '</pre>'
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body.encode())))
        self.end_headers()
        self.wfile.write(body.encode())


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    global UPSTREAM_HOST
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8788)
    ap.add_argument('--upstream', default=UPSTREAM_HOST)
    a = ap.parse_args()
    UPSTREAM_HOST = a.upstream
    srv = Server(('127.0.0.1', a.port), Handler)
    print('官方代理在 http://127.0.0.1:%d （上游 %s）' % (a.port, UPSTREAM_HOST))
    print('登录配置：http://127.0.0.1:%d/connect' % a.port)
    srv.serve_forever()


if __name__ == '__main__':
    main()