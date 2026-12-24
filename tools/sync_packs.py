#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""同步 packs 体系：拉线上清单，下新增 .pak，删下线 .pak，逐个校验尺寸。

上游每次更新都可能重切 pack（新增/删除/换哈希），只镜像“新增”会越积越乱，
所以这里做全量对齐：本地 packs/ 目录最终 = 线上清单声明的那一份。

用法：python3 tools/sync_packs.py [--check]
"""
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
PACKS = os.path.join(HERE, 'original', 'packs')
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36',
      'Referer': BASE}


def get(rel, timeout=120, retries=4):
    last = None
    for _ in range(retries):
        try:
            req = urllib.request.Request(BASE + rel, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
                cl = r.headers.get('Content-Length')
                if cl and len(data) != int(cl):
                    raise IOError('short %d/%s' % (len(data), cl))
                return data
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            last = e
        except Exception as e:  # noqa: BLE001
            last = e
        time.sleep(1.5)
    raise last


def manifest_rel():
    src = open(os.path.join(HERE, 'original', 'index.html'), encoding='utf-8').read()
    m = re.search(r'<link id="packs"[^>]+href="([^"]+)"', src)
    if not m:
        raise SystemExit('index.html 里没有 <link id="packs">')
    return m.group(1).lstrip('/')


def main():
    check = '--check' in sys.argv
    rel = manifest_rel()
    data = get(rel)
    man = json.loads(data)
    dst = os.path.join(PACKS, os.path.basename(rel))
    if not check:
        os.makedirs(PACKS, exist_ok=True)
        with open(dst, 'wb') as f:
            f.write(data)
    print('清单:', rel, ' pak数:', len(man['packs']))

    want = {p[0]: p[1] for p in man['packs']}
    local = {f for f in os.listdir(PACKS) if f.endswith('.pak')}
    missing = [(n, want[n]) for n in want if n not in local or os.path.getsize(os.path.join(PACKS, n)) != want[n]]
    stale = sorted(local - set(want))
    print('待下载: %d  待删除: %d' % (len(missing), len(stale)))
    if check:
        for n, sz in missing[:20]:
            print('  MISS', n, sz)
        for n in stale[:20]:
            print('  STALE', n)
        return 1 if (missing or stale) else 0

    def dl(item):
        n, sz = item
        d = get('packs/' + n)
        if len(d) != sz:
            return n, 'SIZE %d != %d' % (len(d), sz)
        with open(os.path.join(PACKS, n), 'wb') as f:
            f.write(d)
        return n, len(d)

    done = 0
    bad = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        for n, res in ex.map(dl, missing):
            done += 1
            if isinstance(res, int):
                print('  [%d/%d] %s %.2fMB' % (done, len(missing), n, res / 1e6), flush=True)
            else:
                bad.append((n, res))
                print('  [%d/%d] FAIL %s %s' % (done, len(missing), n, res), flush=True)
    for n in stale:
        os.unlink(os.path.join(PACKS, n))
        print('  删除下线包', n)

    # 终校验
    err = 0
    for n, sz in want.items():
        p = os.path.join(PACKS, n)
        if not os.path.exists(p) or os.path.getsize(p) != sz:
            print('!! 校验失败', n)
            err += 1
    total = sum(want.values())
    print('校验完成: %d 个 pak, %.1f MB, 失败 %d' % (len(want), total / 1e6, err + len(bad)))
    return 1 if (err or bad) else 0


if __name__ == '__main__':
    sys.exit(main())
