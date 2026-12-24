#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全量同步原版素材：以线上 `packs/index-*.json` 的 scenes 清单为准，逐个补齐。

为什么之前漏了：原版把大部分素材装进 AES-GCM 的 .pak 里，前端通过 packs 清单按
scene 懒加载。后来上游更新第三章，scenes 清单里多了 55 个 ch3/*.glb、alameda 视频、
ch3sky、boom 帧、ch3news、新卡牌/蟹图/圣物/音效等，本地没重新同步清单，于是
一进第三章就报 `assets/stages/ch3/box_rust.glb 404`。

本脚本干三件事：
  1. 读本地 index.html 的 <link id="packs">（没有就拉线上 index.html）拿清单。
  2. 遍历清单里所有 scenes，缺哪个下哪个（线上同时保留散文件，直接按相对路径抓）。
  3. 额外补齐不在 pack 清单里的：assets/music/ 各组曲目（从 bundle 的音乐表解析）、
     assets/video/、bundle 里的字面量路径。
最后做一次校验：scenes 缺失数必须为 0。

用法：
  python3 tools/sync_assets.py            # 下载缺失
  python3 tools/sync_assets.py --check    # 只检查不下载
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = 'https://cubk.cn/rust-adventure/'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(HERE, 'original')
ASSETS = os.path.join(ORIG, 'assets')
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}


def get(rel, timeout=120, retries=4):
    last = None
    for _ in range(retries):
        try:
            req = urllib.request.Request(BASE + rel, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
                cl = r.headers.get('Content-Length')
                if cl and len(data) != int(cl):
                    raise IOError('short read %d/%s' % (len(data), cl))
                return data
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            last = e
        except Exception as e:  # noqa: BLE001
            last = e
        time.sleep(1.5)
    raise last


def pack_manifest():
    """拿当前生效的 pack 清单。"""
    local = os.path.join(ORIG, 'packs')
    rel = None
    for html in (os.path.join(ORIG, 'index.html'),):
        try:
            src = open(html, encoding='utf-8').read()
            m = re.search(r'<link id="packs"[^>]+href="([^"]+)"', src)
            if m:
                rel = m.group(1).replace('/rust-adventure/', '').lstrip('/')
        except OSError:
            pass
    if not rel:
        raise SystemExit('找不到 index.html 里的 <link id="packs">')
    dst = os.path.join(local, os.path.basename(rel))
    # 每次都以线上为准刷新清单，上游新增 pack 时这里能跟上
    data = get(rel)
    os.makedirs(local, exist_ok=True)
    with open(dst, 'wb') as f:
        f.write(data)
    return json.loads(data)


def music_parts(bundle):
    """解析 ua={...} 音乐表里每组用到的曲目名（audio 文件不在 pack 清单里）。"""
    s = open(bundle, encoding='utf-8', errors='replace').read()
    i = s.find('ua={')
    if i < 0:
        return {}

    def obj_at(src, start):
        d = 0
        instr = None
        for j in range(start, len(src)):
            ch = src[j]
            if instr:
                if ch == instr:
                    instr = None
                continue
            if ch in '`\'"':
                instr = ch
                continue
            if ch == '{':
                d += 1
            elif ch == '}':
                d -= 1
                if d == 0:
                    return src[start:j + 1], j
        return '', -1

    body, _ = obj_at(s, i + 3)
    out = {}
    j = 1
    n = len(body) - 1
    while j < n:
        if body[j] in '`\'"':
            q = body[j]
            j += 1
            while j < n and body[j] != q:
                j += 1
            j += 1
            continue
        m = re.match(r'([A-Za-z_$][\w$]*):\{', body[j:])
        if not m:
            j += 1
            continue
        name = m.group(1)
        sub, end = obj_at(s, i + 3 + j + m.end() - 1)
        parts = set()
        for pm in re.finditer(r'parts:\{', sub):
            pb, _ = obj_at(sub, pm.end() - 1)
            parts |= set(re.findall(r'([A-Za-z0-9_]+):\[', pb))
        for tm in re.finditer(r'tunes:\{', sub):
            tb, _ = obj_at(sub, tm.end() - 1)
            parts |= set(re.findall(r'`([^`]+)`', tb))
        for om in re.finditer(r'order:(?:`([^`]*)`|\[([^\]]*)\])', sub):
            blob = om.group(1) or om.group(2)
            parts |= set(re.findall(r'`([^`]+)`', blob))
            parts |= set(x for x in blob.split('.') if x)
        for hm in re.finditer(r'hold:\[([^\]]*)\]', sub):
            parts |= set(re.findall(r'`([^`]+)`', hm.group(1)))
        out[name] = sorted(p for p in parts if re.fullmatch(r'[a-z0-9_]+', p))
        j = end + 1
    return out


EXT_RE = re.compile(r'\.(webp|png|jpg|jpeg|svg|mp3|mp4|json|glb|gltf|woff2|woff|ttf|hdr|bin|wasm|txt)$')


def literal_paths(bundle):
    s = open(bundle, encoding='utf-8', errors='replace').read()
    return sorted(p for p in set(re.findall(r'assets/[A-Za-z0-9_./-]+', s)) if EXT_RE.search(p))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', help='只检查，不下载')
    ap.add_argument('--workers', type=int, default=12)
    args = ap.parse_args()

    man = pack_manifest()
    scenes = sorted({x for p in man['packs'] for x in p[2]})
    # 自动找当前主 bundle（每次上游更新哈希都变，别写死）
    cands = [f for f in os.listdir(os.path.join(ORIG, 'js'))
             if re.fullmatch(r'game-[A-Za-z0-9_-]+\.orig\.js', f)]
    if not cands:
        raise SystemExit('找不到 game-*.orig.js，先跑 tools/fetch_original.py')
    bundle = os.path.join(ORIG, 'js', sorted(cands)[-1])
    print('bundle:', os.path.basename(bundle))
    music = music_parts(bundle) if os.path.exists(bundle) else {}
    need = list(scenes)
    for g, parts in music.items():
        need += ['music/%s/%s.mp3' % (g, p) for p in parts]
    if os.path.exists(bundle):
        for rel in literal_paths(bundle):
            if not rel.endswith('/'):
                need.append(rel[len('assets/'):])
    need = sorted(set(need))

    missing = [r for r in need if not (os.path.exists(os.path.join(ASSETS, r)) and os.path.getsize(os.path.join(ASSETS, r)) > 0)]
    print('清单总文件: %d  缺失: %d' % (len(need), len(missing)))
    if not missing or args.check:
        if missing:
            for m in missing[:50]:
                print('  MISS', m)
            return 1
        return 0

    failed = []

    def dl(rel):
        dst = os.path.join(ASSETS, rel)
        try:
            data = get('assets/' + rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, 'wb') as f:
                f.write(data)
            return rel, len(data)
        except urllib.error.HTTPError as e:
            return rel, 'HTTP %d' % e.code
        except Exception as e:  # noqa: BLE001
            return rel, 'ERR %s' % e

    done = 0
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        for rel, res in ex.map(dl, missing):
            done += 1
            if isinstance(res, int):
                print('  [%d/%d] %s %.0fKB' % (done, len(missing), rel, res / 1024), flush=True)
            else:
                failed.append((rel, res))
                print('  [%d/%d] FAIL %s %s' % (done, len(missing), rel, res), flush=True)
    if failed:
        print('失败 %d 个：' % len(failed))
        for rel, why in failed:
            print('  ', rel, why)
        return 1
    print('全部补齐。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
