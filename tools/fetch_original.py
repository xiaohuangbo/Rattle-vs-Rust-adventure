#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把原版《钓蟹大冒险》的整个前端扒下来：index.html、js、css、全部素材。

像素级复刻的前提：画面用的就是原版自己的代码和素材，一点不改。

用法：python3 tools/fetch_original.py
输出：original/
"""
import os
import re
import sys
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor

BASE = 'https://cubk.cn/rust-adventure/'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'original')
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}


def get(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def save(rel, data):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)
    return path


def fetch(rel):
    """抓一个相对路径，成功就落盘并返回相对路径。"""
    try:
        data = get(BASE + rel)
    except Exception:
        return None
    if not data:
        return None
    save(rel, data)
    return rel


def main():
    os.makedirs(OUT, exist_ok=True)

    # 1) index.html
    html = get(BASE).decode('utf-8')
    save('index.html', html.encode('utf-8'))
    print('index.html', len(html))

    # 2) index.html 里引用的 js / css
    refs = set(re.findall(r'(?:src|href)="(/rust-adventure/[^"]+)"', html))
    for r in refs:
        rel = r.replace('/rust-adventure/', '')
        got = fetch(rel)
        print('  ', 'OK ' if got else 'MISS', rel)

    # 3) 从打包后的 js 里抽所有素材名
    bundle = ''
    for rel in sorted(refs):
        if rel.endswith('.js'):
            p = os.path.join(OUT, rel.replace('/rust-adventure/', ''))
            if os.path.exists(p):
                bundle += open(p, encoding='utf-8', errors='replace').read()

    lits = set()
    for m in re.finditer(r'[`"\']([A-Za-z0-9_./-]{1,60})[`"\']', bundle):
        lits.add(m.group(1))
    cands = sorted(x for x in lits if re.fullmatch(r'[a-z0-9][a-z0-9_.-]{0,40}', x))
    print('候选名', len(cands))

    # 4) 明确写出来的 assets/... 路径
    direct = set(re.findall(r'assets/[A-Za-z0-9_./-]+\.(?:webp|png|jpg|svg|mp3|mp4|woff2?|ttf|glb|json)', bundle))
    direct |= set(re.findall(r'assets/[A-Za-z0-9_./-]+\.(?:webp|png|jpg|svg|mp3|mp4|woff2?|ttf|glb|json)', html))
    print('直接路径', len(direct))

    # 5) 拼出来的路径：按目录 + 扩展名探
    dirs = {
        'assets/ui/': ['.webp'],
        'assets/crabs/': ['.webp'],
        'assets/props/': ['.png'],
        'assets/relics/': ['.webp'],
        'assets/video/': ['.mp4'],
        'assets/chat/': ['.svg'],
        'assets/music/': ['.mp3'],
        'assets/snd/': ['.mp3'],
        'assets/ide/': ['.svg'],
        'assets/fonts/': ['.woff2', '.woff', '.ttf'],
        'assets/win/': ['.png', '.svg', '.ttf', '.woff', '.webp'],
    }
    stage_dirs = ['takeout', 'oai', 'ch2', 'finale', 'cluster', 'portraits']
    for d in stage_dirs:
        dirs['assets/stages/%s/' % d] = ['.webp', '.png', '.svg', '.glb']
    dirs['assets/stages/'] = ['.glb', '.webp', '.png']

    jobs = []
    for rel in direct:
        jobs.append(rel)
    for prefix, exts in dirs.items():
        for c in cands:
            for e in exts:
                jobs.append(prefix + c + e)

    print('待探', len(jobs))

    found = []
    done = 0
    with ThreadPoolExecutor(max_workers=32) as ex:
        for rel in ex.map(fetch, jobs):
            done += 1
            if rel:
                found.append(rel)
            if done % 2000 == 0:
                print('  ...', done, '已找到', len(found))
                sys.stdout.flush()

    print('找到素材', len(found))
    total = sum(os.path.getsize(os.path.join(OUT, r)) for r in found)
    print('素材总大小 %.1f MB' % (total / 1048576))
    with open(os.path.join(OUT, 'FILES.txt'), 'w') as f:
        f.write('\n'.join(sorted(found)))


if __name__ == '__main__':
    main()