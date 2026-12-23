#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按候选名探测并下载原版素材。用法：python3 tools/probe_assets.py"""
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = 'https://cubk.cn/rust-adventure/'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'original')
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}


def fetch(rel):
    try:
        req = urllib.request.Request(BASE + rel, headers=UA)
        with urllib.request.urlopen(req, timeout=20) as r:
            data = r.read()
    except Exception:
        return None
    if not data:
        return None
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)
    return rel


def main():
    cands = [l.strip() for l in open('/tmp/cands.txt') if l.strip()]
    direct = [l.strip() for l in open('/tmp/direct.txt') if l.strip()]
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
    for d in ['takeout', 'oai', 'ch2', 'finale', 'cluster', 'portraits']:
        dirs['assets/stages/%s/' % d] = ['.webp', '.png', '.svg', '.glb']
    dirs['assets/stages/'] = ['.glb', '.webp', '.png']

    jobs = list(direct)
    for prefix, exts in dirs.items():
        for c in cands:
            for e in exts:
                jobs.append(prefix + c + e)
    print('待探', len(jobs))
    sys.stdout.flush()

    found = []
    done = 0
    with ThreadPoolExecutor(max_workers=48) as ex:
        for rel in ex.map(fetch, jobs):
            done += 1
            if rel:
                found.append(rel)
            if done % 5000 == 0:
                print('  ...', done, '找到', len(found))
                sys.stdout.flush()

    print('找到', len(found))
    total = sum(os.path.getsize(os.path.join(OUT, r)) for r in found)
    print('总大小 %.1f MB' % (total / 1048576))
    with open(os.path.join(OUT, 'FILES.txt'), 'w') as f:
        f.write('\n'.join(sorted(set(found))))


if __name__ == '__main__':
    main()