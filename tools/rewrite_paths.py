#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把原版前端里的 /rust-adventure/ 绝对路径改写成 /。

原版是部署在 https://cubk.cn/rust-adventure/ 下的，Vite 把 base 写死成了
`/rust-adventure/`。我们本地/打包后是挂在根路径上跑，所以要把这层前缀去掉，
否则 CSS 预加载、ide 图标、helvetiker 字体、/api/ 全都会 404。

改的是构建产物（original/js/*.js），不动 .orig.js 备份。

用法：python3 tools/rewrite_paths.py
"""
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(HERE, 'original', 'js')
OLD = '/rust-adventure/'
NEW = '/'


def main():
    changed = 0
    for name in sorted(os.listdir(JS)):
        if name.endswith('.orig.js'):
            continue
        if not (name.endswith('.js') or name.endswith('.css')):
            continue
        path = os.path.join(JS, name)
        s = open(path, encoding='utf-8').read()
        n = s.count(OLD)
        if not n:
            continue
        open(path, 'w', encoding='utf-8').write(s.replace(OLD, NEW))
        print('%-34s %d 处' % (name, n))
        changed += n
    print('共改写 %d 处' % changed)
    return 0


if __name__ == '__main__':
    sys.exit(main())