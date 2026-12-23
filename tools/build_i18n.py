#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 original/js/i18n-map.js：简体原文 -> [繁中, 英文]。

数据源：
  文案全集  reference/strings.json（tools/extract.js 抽的「对象路径 -> 字符串」）
  繁中      OpenCC s2twp 自动转
  英文      tools/i18n/en_*.json（蜂群翻译产物，键是逐字不变的中文原文）

用法：python3 tools/build_i18n.py
输出：original/js/i18n-map.js
"""
import glob
import json
import os
import re
import sys

from opencc import OpenCC

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(HERE, 'reference', 'strings.json')
I18N = os.path.join(HERE, 'tools', 'i18n')
OUT = os.path.join(HERE, 'original', 'js', 'i18n-map.js')

CJK = re.compile(r'[\u4e00-\u9fff]')

# 原版里没有、由我们新增的文案。
EXTRA = [
    '主播模式',
    '白旗',
    '语言',
    '简体中文',
    '繁體中文',
    'English',
    '开播的时候，C 语言那一关的国旗会换成纯白旗。',
    # 剧情改动后产生的新文案（原版是「用 JavaScript 写的。」）
    '用 Rattle CN 写的。',
    'Rattle CN 和 Vue 代码',
]

# 这些不走蜂群翻译，英文直接给定（繁中仍然由 OpenCC 转，避免手写错字）。
MANUAL_EN = {
    '用 Rattle CN 写的。': 'Written in Rattle CN.',
    'Rattle CN 和 Vue 代码': 'Rattle CN and Vue code',
    '主播模式': 'Streamer Mode',
    '白旗': 'plain white flag',
    '语言': 'Language',
    '简体中文': 'Simplified Chinese',
    '繁體中文': 'Traditional Chinese',
    'English': 'English',
    '开播的时候，C 语言那一关的国旗会换成纯白旗。':
        'Go live and the flags in the C stage turn plain white.',
}

cc = OpenCC('s2twp')


def main():
    d = json.load(open(REF, encoding='utf-8'))
    strs = set()
    for v in d.values():
        if isinstance(v, str) and CJK.search(v) and len(v) < 400:
            strs.add(v)
    strs |= set(EXTRA)

    en = {}
    for path in sorted(glob.glob(os.path.join(I18N, 'en_*.json'))):
        try:
            en.update(json.load(open(path, encoding='utf-8')))
        except Exception as e:  # noqa: BLE001
            print('!! 跳过 %s: %s' % (path, e))
    # 手工给定优先：新增文案和剧情改动后的文案不走蜂群。
    en.update(MANUAL_EN)

    table = {}
    missing = []
    for zh in sorted(strs):
        hant = cc.convert(zh)
        english = en.get(zh)
        if not english:
            missing.append(zh)
            english = zh
        table[zh] = [hant, english]

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('// 由 tools/build_i18n.py 生成：简体原文 -> [繁中, 英文]\n')
        f.write('window.__I18N = ')
        json.dump(table, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('词条 %d  英文待补 %d' % (len(table), len(missing)))
    if missing:
        for m in missing[:20]:
            print('   待补', m[:70])
        json.dump(missing, open('/tmp/i18n_missing.json', 'w'), ensure_ascii=False, indent=0)
    print('写出 %s %.1f KB' % (OUT, os.path.getsize(OUT) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())