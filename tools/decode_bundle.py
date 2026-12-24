#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""解密 bundle 里的凯撒文案：u(`密文`,7321) -> u(`明文`,7321)。

供 tools/extract.js 抽 i18n 词条用（extract.js 只认明文）。
用法：python3 tools/decode_bundle.py [输入js] [输出js]
"""
import re
import sys
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'original', 'js', 'game-DULgU3LV.orig.js')
OUT = sys.argv[2] if len(sys.argv) > 2 else '/tmp/ra_game_dec.js'


def l_shift(s, t):
    out = []
    for ch in s:
        i = ord(ch)
        if 19968 <= i <= 40869:
            out.append(chr((i - 19968 + t) % 20902 + 19968))
        elif 97 <= i <= 122:
            out.append(chr((i - 97 + t) % 26 + 97))
        elif 65 <= i <= 90:
            out.append(chr((i - 65 + t) % 26 + 65))
        else:
            out.append(ch)
    return ''.join(out)


def main():
    s = open(IN, encoding='utf-8', errors='replace').read()
    n = 0

    def repl(m):
        nonlocal n
        n += 1
        return '`' + l_shift(m.group(1), -7321) + '`'

    s = re.sub(r'u\(`([^`]*)`,7321\)', repl, s)
    open(OUT, 'w', encoding='utf-8').write(s)
    print('解密 %d 处 -> %s' % (n, OUT))


if __name__ == '__main__':
    main()
