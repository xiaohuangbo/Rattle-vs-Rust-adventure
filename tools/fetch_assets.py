#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""递归抓原版素材：种子清单 + glTF 的 .bin / textures 侧车文件。

像素级复刻的前提：素材用的就是原版自己的，一个都不能少。
glTF 的 model.gltf 会引用同目录的 xxx.bin 和 textures/*.webp，必须跟着抓。

用法：python3 tools/fetch_assets.py [seed.json]
"""
import json
import os
import posixpath
import sys
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor

BASE = 'https://cubk.cn/rust-adventure/'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'original')
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}


def get(rel, timeout=40):
    req = urllib.request.Request(BASE + rel, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fetch(rel):
    path = os.path.join(OUT, rel)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return rel, 'cached', os.path.getsize(path)
    try:
        data = get(rel)
    except urllib.error.HTTPError as e:
        return rel, 'HTTP %d' % e.code, 0
    except Exception as e:  # noqa: BLE001
        return rel, 'ERR %s' % e, 0
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)
    return rel, 'ok', len(data)


def gltf_refs(rel):
    """读已落盘的 gltf，返回它引用的相对路径（相对 original/）。"""
    path = os.path.join(OUT, rel)
    if not os.path.exists(path):
        return []
    try:
        doc = json.load(open(path, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return []
    base = posixpath.dirname(rel)
    out = []
    for b in doc.get('buffers', []) or []:
        uri = b.get('uri')
        if uri and not uri.startswith('data:'):
            out.append(posixpath.normpath(posixpath.join(base, uri)))
    for im in doc.get('images', []) or []:
        uri = im.get('uri')
        if uri and not uri.startswith('data:'):
            out.append(posixpath.normpath(posixpath.join(base, uri)))
    return out


def main():
    seed = sys.argv[1] if len(sys.argv) > 1 else '/tmp/assetlist.json'
    queue = list(json.load(open(seed)))
    seen = set(queue)
    ok = miss = 0
    misses = []
    round_no = 0
    while queue:
        round_no += 1
        newrefs = []
        with ThreadPoolExecutor(max_workers=24) as ex:
            for rel, st, size in ex.map(fetch, queue):
                if st in ('ok', 'cached'):
                    ok += 1
                    if rel.endswith('.gltf'):
                        newrefs.extend(gltf_refs(rel))
                else:
                    miss += 1
                    misses.append((rel, st))
        queue = []
        for r in newrefs:
            if r not in seen:
                seen.add(r)
                queue.append(r)
        print('round %d: fetched %d, discovered %d sidecars' % (round_no, len(seen), len(queue)))
    print('ok/cached: %d   miss: %d' % (ok, miss))
    for rel, st in sorted(misses):
        print('  MISS %-62s %s' % (rel, st))
    json.dump(sorted(seen), open('/tmp/assetlist_full.json', 'w'), indent=0)
    json.dump([r for r, _ in misses], open('/tmp/asset_misses.json', 'w'), indent=0)
    return 0


if __name__ == '__main__':
    sys.exit(main())