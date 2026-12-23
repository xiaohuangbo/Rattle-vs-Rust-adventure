#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把待翻译的中文文案切成若干块，交给蜂群并行翻英文。

输入：reference/strings.json（tools/extract.js 抽的「对象路径 -> 字符串」）
输出：tools/i18n/chunk_NN.json   每块 [{i, zh, key, path}]
      tools/i18n/glossary.json   术语表（所有子代理共用，保证用词一致）
      tools/i18n/manifest.json   分块清单

分块按长度排序后轮询分配，长句和短句均匀散开，不会出现某一块全是硬骨头。

用法：python3 tools/build_i18n_chunks.py [chunk_size]
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(HERE, 'reference', 'strings.json')
OUT = os.path.join(HERE, 'tools', 'i18n')

CJK = re.compile(r'[\u4e00-\u9fff]')

# 新功能的文案不在原版里，单独补进来。
EXTRA = [
    '主播模式',
    '白旗',
    '语言',
    '简体中文',
    '繁體中文',
    'English',
    '开播的时候，C 语言那一关的国旗会换成纯白旗。',
    '开',
    '关',
]

GLOSSARY = {
    '蟹': 'crab',
    '螃蟹': 'crab',
    '蟹老师': 'Crab Teacher',
    '重写': 'rewrite',
    '零成本抽象': 'zero-cost abstraction',
    '借用检查器': 'borrow checker',
    '借用检查': 'borrow check',
    '护盾': 'Block',
    '傲慢': 'Arrogance',
    '删牌': 'Remove',
    '升级牌': 'Upgrade',
    '升级': 'upgrade',
    '依赖包': 'dependency package',
    '内存安全祭坛': 'Memory Safety Altar',
    '信徒': 'believer',
    '编译': 'compile',
    '上线': 'ship it',
    '掉线': 'disconnect',
    '报错': 'error',
    '电池': 'battery',
    '前端': 'frontend',
    '后端': 'backend',
    '服务器': 'server',
    '云账单': 'cloud bill',
    '直播间': 'livestream',
    '主播': 'streamer',
    '旗': 'flag',
    '国旗': 'national flag',
    '纯白旗': 'plain white flag',
    '存档': 'save',
    '图鉴': 'codex',
    '成就': 'achievement',
    '难度': 'difficulty',
    '开发环境': 'Dev',
    '生产环境': 'Prod',
    '语言': 'Language',
    '设置': 'Settings',
    '返回': 'Back',
    '确定': 'OK',
    '取消': 'Cancel',
    '保存': 'Save',
    '读取': 'Load',
    '关闭': 'Close',
    '全屏': 'Fullscreen',
    '声音': 'Sound',
    '动画': 'Animation',
    '主菜单': 'Main Menu',
    '继续冒险': 'Continue',
    '新的冒险': 'New Adventure',
    '多人游戏': 'Multiplayer',
    '账号': 'Account',
    '帮助': 'Help',
    '提示': 'Tip',
    '回合': 'turn',
    '抽牌': 'draw',
    '弃牌': 'discard',
    '伤害': 'damage',
    '反伤': 'thorns',
    '生命': 'HP',
    '最大生命': 'max HP',
    '金币': 'coins',
    '战利品': 'loot',
    '商店': 'shop',
    '路线': 'route',
    '关卡': 'stage',
    '敌人': 'enemy',
    '攻击': 'attack',
    '防御': 'defense',
    '状态': 'status',
    '易伤': 'Vulnerable',
    '脆弱': 'Weak',
    '力量': 'Strength',
    '敏捷': 'Dexterity',
    '持续伤害': 'DoT',
    '静默': 'Silence',
    '燃烧': 'Burn',
    '中毒': 'Poison',
}


def key_of(path):
    """从 'A.bash[0]' / '$7.lines[3]' 里取最后一段有意义的键名。"""
    m = re.findall(r'([A-Za-z_$][\w$]*)\s*(?:\[\d+\])?\s*$', path)
    return m[0] if m else ''


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 120
    d = json.load(open(REF, encoding='utf-8'))

    # 同一个中文可能在多处出现，挑一个键名最有信息量的路径当上下文。
    best = {}
    for path, val in d.items():
        if not isinstance(val, str) or not CJK.search(val):
            continue
        if len(val) > 400:
            continue
        k = key_of(path)
        cur = best.get(val)
        score = (len(k), -len(path))
        if cur is None or score > cur[0]:
            best[val] = (score, k, path)

    items = []
    for val, (_, k, path) in best.items():
        items.append({'zh': val, 'key': k, 'path': path})
    for extra in EXTRA:
        if extra not in best:
            items.append({'zh': extra, 'key': 'ui', 'path': '(new)'})

    # 长度排序后轮询分块：长句短句均匀散开。
    items.sort(key=lambda x: (-len(x['zh']), x['zh']))
    chunks = [[] for _ in range((len(items) + size - 1) // size)]
    for idx, it in enumerate(items):
        chunks[idx % len(chunks)].append(it)
    for c in chunks:
        c.sort(key=lambda x: x['zh'])

    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):
        if old.startswith('chunk_') or old.startswith('en_'):
            os.remove(os.path.join(OUT, old))

    manifest = []
    for n, c in enumerate(chunks):
        for i, it in enumerate(c):
            it['i'] = i
        name = 'chunk_%02d.json' % n
        json.dump(c, open(os.path.join(OUT, name), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=0)
        manifest.append({'chunk': name, 'out': 'en_%02d.json' % n, 'n': len(c)})

    json.dump(GLOSSARY, open(os.path.join(OUT, 'glossary.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    json.dump(manifest, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('待翻 %d 条 -> %d 块（每块 <=%d）' % (len(items), len(chunks), size))
    return 0


if __name__ == '__main__':
    sys.exit(main())