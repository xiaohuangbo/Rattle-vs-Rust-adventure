#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""下载新版的资源包体系：packs/index-*.json + 全部 .pak。

原版现在把部分素材（主要是 stages 的 glb/gltf 侧车贴图）装进 AES-GCM 加密的
.pak 包里。清单里给了 hosts（外部 CDN）和 ports，但在 http 源（我们的本地
引擎）下前端只会按相对路径 `packs/` 取包，所以只要把整包镜像下来就离线可用。
解密密钥就在清单 JSON 的 key 字段里，运行时用 WebCrypto 解，我们不用管。

用法：python3 tools/fetch_packs.py [清单URL]
默认清单从 original/index.html 的 <link id="packs"> 里读。
输出：original/packs/
"""
import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = 'https://cubk.cn/rust-adventure/'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'original', 'packs')
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36',
      'Referer': BASE}


def get(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def manifest_rel():
    """从 original/index.html 或新版 index.html 里找清单相对路径。"""
    for html in (os.path.join(HERE, 'original', 'index.html'), '/tmp/new_index.html'):
        try:
            src = open(html, encoding='utf-8').read()
        except OSError:
            continue
        m = re.search(r'<link id="packs"[^>]+href="([^"]+)"', src)
        if m:
            return m.group(1).replace('/rust-adventure/', '')
    return None


def local_ok(rel, size):
    p = os.path.join(OUT, rel)
    return os.path.isfile(p) and os.path.getsize(p) == size


def fetch_one(rel):
    data = get(BASE + rel)
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f:
        f.write(data)
    return rel, len(data)


def main():
    rel = manifest_rel()
    if not rel:
        # 兜底：直接用线上当前清单
        rel = 'packs/index-62b3c4bf4c.json'
    print('清单:', rel)
    os.makedirs(OUT, exist_ok=True)
    data = get(BASE + rel)
    man = json.loads(data)
    save_manifest = os.path.join(OUT, rel.split('/')[-1])
    with open(save_manifest, 'wb') as f:
        f.write(data)
    packs = man.get('packs', [])
    total = sum(int(p[1]) for p in packs)
    print('pak 数量:', len(packs), ' 总大小: %.1f MB' % (total / 1e6))
    files, scenes = [], set()
    for p in packs:
        files.append(p[0])
        for x in p[2]:
            scenes.add(x)
    print('包内文件总数:', len(scenes))
    todo = [n for n in files if not local_ok(n, dict((x[0], x[1]) for x in packs)[n])]
    print('待下载:', len(todo))
    done = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(fetch_one, 'packs/' + n): n for n in todo}
        for fu in as_completed(futs):
            rel2, n = fu.result()
            done += 1
            print('  [%d/%d] %s %.2fMB' % (done, len(todo), rel2, n / 1e6), flush=True)
    # 校验
    bad = 0
    sizes = dict((x[0], x[1]) for x in packs)
    for n, want in sizes.items():
        if not local_ok(n, want):
            bad += 1
            print('!! 尺寸不对:', n)
    print('校验完成，坏包数:', bad)


if __name__ == '__main__':
    main()
