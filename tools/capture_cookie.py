#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自动捕获 cubk.cn 的会话 cookie（Firefox / Chrome / Edge / Brave 都支持）。

为什么能这么做
--------------
两条路，都不需要 MITM、不需要装 CA、不需要改系统：

  Firefox  -> WebDriver BiDi 的 `storage.getCookies`
  Chrome / Edge / Brave -> DevTools 协议的 `Network.getAllCookies`

两者都能读**全部** cookie，包括 HttpOnly 的——而 HttpOnly 正是
document.cookie 读不到、油猴脚本也拿不到的那种。

所以流程是：

    开一个浏览器（带调试端口）
      -> 用户像平常一样在 cubk.cn 登录
      -> Python 每秒轮询 cookie
      -> 看到会话 cookie 就存下来

用法
----
    python3 tools/capture_cookie.py                    # 自动挑一个浏览器
    python3 tools/capture_cookie.py --browser chrome   # 指定
    python3 tools/capture_cookie.py --list             # 看有哪些浏览器
    python3 tools/capture_cookie.py --headless         # 无头（测试用）

输出
----
    build/upstream.json 的 cookie 字段（跟 tools/upstream.py 共用）。
"""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# cookie 是**用户级**设置，不能跟着安装目录走。
# 放在 ~/.config/crab-adventure/ 下，仓库副本、dist 副本、解压出来的包全都读同一份。
# 想用别的位置：设 CRAB_STATE 环境变量。
STATE_FILE = os.environ.get(
    'CRAB_STATE',
    os.path.join(os.path.expanduser('~'), '.config', 'crab-adventure', 'upstream.json'))
PROFILE_DIR = os.path.join(os.path.dirname(STATE_FILE), 'login-profile')
LOGIN_URL = 'https://cubk.cn/rust-adventure/'

# OAuth 流程的中间态，不是会话本身。
NOT_SESSION = {'crab_auth'}

# (key, 显示名, 可执行文件名列表, 各平台绝对路径)
BROWSERS = [
    ('firefox', 'Firefox',
     ['firefox', 'firefox-esr'],
     ['/Applications/Firefox.app/Contents/MacOS/firefox',
      r'C:\Program Files\Mozilla Firefox\firefox.exe',
      r'C:\Program Files (x86)\Mozilla Firefox\firefox.exe']),
    ('chrome', 'Chrome',
     ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser'],
     [r'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
      r'C:\Program Files\Google\Chrome\Application\chrome.exe',
      r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
      os.path.expanduser('~/.local/bin/chrome')]),
    ('edge', 'Edge',
     ['microsoft-edge', 'microsoft-edge-stable', 'msedge'],
     [r'/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
      r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
      r'C:\Program Files\Microsoft\Edge\Application\msedge.exe']),
    ('brave', 'Brave',
     ['brave-browser', 'brave'],
     [r'/Applications/Brave Browser.app/Contents/MacOS/Brave Browser',
      r'C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe']),
]


def load_shot():
    path = os.path.join(HERE, 'shot.py')
    spec = importlib.util.spec_from_file_location('shot', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def find_browsers():
    """返回 [(key, label, exe_path), ...]，按 Firefox -> Chrome -> Edge -> Brave。"""
    out = []
    for key, label, cmds, paths in BROWSERS:
        exe = None
        for c in cmds:
            p = shutil.which(c)
            if p:
                exe = p
                break
        if exe is None:
            for p in paths:
                if p and os.path.isfile(p):
                    exe = p
                    break
        if exe:
            out.append((key, label, exe))
    return out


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


def normalize(cookies):
    """把 BiDi / CDP 两种格式的 cookie 统一成 {name, value, domain, path, httpOnly}。"""
    out = []
    for c in cookies:
        v = c.get('value')
        if isinstance(v, dict):
            v = v.get('value') or ''
        out.append({
            'name': c.get('name') or '',
            'value': v or '',
            'domain': (c.get('domain') or '').lstrip('.'),
            'path': c.get('path') or '/',
            'httpOnly': bool(c.get('httpOnly')),
        })
    return out


def pick_session(cookies):
    """挑出最像会话的那个 cookie。返回 (name, value) 或 None。"""
    best = None
    for c in cookies:
        name = c['name']
        if name in NOT_SESSION or not c['value']:
            continue
        if c['domain'] and 'cubk.cn' not in c['domain']:
            continue
        low = name.lower()
        score = 0
        for kw in ('session', 'token', 'auth', 'me', 'user', 'login'):
            if kw in low:
                score += 10
        if len(c['value']) > 20:
            score += 1
        if best is None or score > best[0]:
            best = (score, name, c['value'])
    if best is None:
        return None
    return best[1], best[2]


def build_cookie_header(cookies):
    parts = []
    for c in cookies:
        if c['name'] in NOT_SESSION or not c['value']:
            continue
        if c['domain'] and 'cubk.cn' not in c['domain']:
            continue
        parts.append('%s=%s' % (c['name'], c['value']))
    return '; '.join(parts)


def finish(cookies):
    found = pick_session(cookies)
    if not found:
        return False
    name, _ = found
    st = load_state()
    st['cookie'] = build_cookie_header(cookies)
    st['name'] = name
    save_state(st)
    print('捕获成功：%s（%d 个 cookie）' % (name, len(cookies)))
    print('已写入 %s' % STATE_FILE)
    return True


# ---------------------------------------------------------------- Firefox (BiDi)

def capture_firefox(exe, url, timeout, headless, port):
    shot = load_shot()
    prof = os.path.join(PROFILE_DIR, 'firefox')
    os.makedirs(prof, exist_ok=True)
    args = [exe, '--profile', prof, '--remote-debugging-port', str(port),
            '--window-size=1200,820']
    if headless:
        args.insert(1, '--headless')
    args.append('about:blank')
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not shot.wait_port(port, timeout=60):
            print('!! BiDi 端口没起来')
            return 1
        b = shot.BiDi(shot.WS('ws://127.0.0.1:%d/session' % port))
        b.call('session.new', {'capabilities': {}})
        ctx = b.call('browsingContext.create', {'type': 'tab'})['context']
        b.call('browsingContext.navigate',
               {'context': ctx, 'url': url, 'wait': 'complete'}, timeout=120)
        return wait_loop(lambda: normalize(b.call('storage.getCookies', {}).get('cookies', [])),
                         timeout)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


# ---------------------------------------------------------------- Chrome / Edge (CDP)

def cdp_ws_url(port, timeout=30):
    """拿 DevTools 的 websocket 地址。"""
    end = time.time() + timeout
    while time.time() < end:
        try:
            with urllib.request.urlopen('http://127.0.0.1:%d/json/version' % port, timeout=2) as r:
                return json.loads(r.read().decode()).get('webSocketDebuggerUrl')
        except Exception:
            time.sleep(0.4)
    return None


def capture_cdp(exe, url, timeout, headless, port):
    shot = load_shot()
    prof = os.path.join(PROFILE_DIR, 'chromium')
    os.makedirs(prof, exist_ok=True)
    args = [exe, '--remote-debugging-port=%d' % port,
            '--user-data-dir=%s' % prof,
            '--no-first-run', '--no-default-browser-check',
            '--window-size=1200,820']
    if headless:
        args.append('--headless=new')
    args.append('about:blank')
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ws_url = cdp_ws_url(port)
        if not ws_url:
            print('!! DevTools 端口没起来')
            return 1
        ws = shot.WS(ws_url)
        seq = [0]

        def call(method, params=None):
            seq[0] += 1
            mid = seq[0]
            ws.send(json.dumps({'id': mid, 'method': method, 'params': params or {}}))
            while True:
                msg = json.loads(ws.recv())
                if msg.get('id') == mid:
                    return msg

        # 开一个标签页
        call('Target.createTarget', {'url': url})
        time.sleep(2)

        def get_cookies():
            # 新版 Chrome 弃用了 Network.getAllCookies，优先用 Storage.getCookies。
            for method in ('Storage.getCookies', 'Network.getAllCookies'):
                try:
                    r = call(method)
                    cs = r.get('result', {}).get('cookies')
                    if cs is not None:
                        return normalize(cs)
                except Exception:
                    continue
            return []

        return wait_loop(get_cookies, timeout)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


# ---------------------------------------------------------------- 轮询

def wait_loop(get_cookies, timeout):
    deadline = time.time() + timeout
    last = ''
    while time.time() < deadline:
        try:
            cookies = get_cookies()
        except Exception:
            time.sleep(1.5)
            continue
        if finish(cookies):
            return 0
        note = '已看到 %d 个 cookie，还没等到会话' % len(cookies)
        if note != last:
            print(note)
            last = note
        time.sleep(1.5)
    print('!! 超时了，没等到会话 cookie。')
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--browser', default='auto',
                    help='firefox / chrome / edge / brave / auto')
    ap.add_argument('--port', type=int, default=9460)
    ap.add_argument('--timeout', type=int, default=300)
    ap.add_argument('--headless', action='store_true')
    ap.add_argument('--url', default=LOGIN_URL)
    ap.add_argument('--list', action='store_true')
    a = ap.parse_args()

    found = find_browsers()
    if a.list:
        for key, label, exe in found:
            print('%-8s %-10s %s' % (key, label, exe))
        return 0
    if not found:
        print('!! 没找到 Firefox / Chrome / Edge / Brave。')
        print('   装一个，或者用手动粘贴 cookie 的方式。')
        return 1

    if a.browser == 'auto':
        key, label, exe = found[0]
    else:
        hit = [b for b in found if b[0] == a.browser]
        if not hit:
            print('!! 没找到 %s。可用的：%s' % (a.browser, ', '.join(b[0] for b in found)))
            return 1
        key, label, exe = hit[0]

    print('用 %s 打开登录页……' % label)
    print('请在窗口里登录 cubk.cn（Google 或 GitHub），登录完自动继续。')
    print('最多等 %d 秒。' % a.timeout)

    if key == 'firefox':
        return capture_firefox(exe, a.url, a.timeout, a.headless, a.port)
    return capture_cdp(exe, a.url, a.timeout, a.headless, a.port)


if __name__ == '__main__':
    sys.exit(main())