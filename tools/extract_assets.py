#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从原版 game-*.js 里静态提取素材清单（种子），供 fetch_assets.py 递归抓取。

提取口径（全部来自 bundle 里的真实引用）：
  crabs     assets/manifest.json 的 52 个 id        -> assets/crabs/crab_<id>.webp
  cards     Ul 的键 + 全部 pic: 值                   -> assets/cards/<名>.webp
  weapons   Jd 表的 img（含数组）                    -> assets/weapons/<名>.webp
  ui        H1() 的 7 个 + vend                      -> assets/ui/<名>.webp
  ide       O() 的 14 个 + max/restore               -> assets/ide/<名>.svg
  snd       s.play()/rr()/nr() 真正 fetch 的 13 个   -> assets/snd/<名>.mp3
            （V() 那些是 WebAudio 合成，没有文件）
  music     pn 表每组的 parts/tunes/order/hold       -> assets/music/<组>/<段>.mp3
  stages    .prop()/.b()/.h() 的模型名               -> assets/stages/<名>.glb | <名>/model.gltf
  pbr       pbr 材质名                               -> assets/stages/<名>/{color,normal,arm}.webp
  sky       每个场景的 sky.hdr                       -> assets/stages/<场景>/sky.hdr
  portraits Sj 目录，只有 dario + frame 三件套
gltf 的 .bin / textures 侧车文件由 fetch_assets.py 递归发现。

用法：python3 tools/extract_assets.py [bundle.js] [out.json]
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(HERE, 'original')


def grab(src, pat):
    m = re.search(pat, src)
    if not m:
        return ''
    i = src.index('{', m.start())
    d = 0
    for j in range(i, len(src)):
        if src[j] == '{':
            d += 1
        elif src[j] == '}':
            d -= 1
            if d == 0:
                return src[i:j + 1]
    return ''


def obj_at(src, start):
    """start 指向 '{'，返回 (正文, 结束下标)。"""
    d = 0
    for j in range(start, len(src)):
        if src[j] == '{':
            d += 1
        elif src[j] == '}':
            d -= 1
            if d == 0:
                return src[start:j + 1], j
    return '', -1


def music_parts(pn):
    """pn 表里每组音乐的所有段落名。"""
    out = {}
    for m in re.finditer(r'([A-Za-z_$][\w$]*):\{v:(?:0x[0-9a-fA-F]+|\d+),', pn):
        g = m.group(1)
        body, _ = obj_at(pn, pn.index('{', m.start()))
        parts = set()
        pm = re.search(r'parts:\{', body)
        if pm:
            pb, _ = obj_at(body, pm.end() - 1)
            parts |= set(re.findall(r'([A-Za-z0-9_]+):\[', pb))
        for t in re.finditer(r'tunes:\{', body):
            tb, _ = obj_at(body, t.end() - 1)
            parts |= set(re.findall(r'`([^`]+)`', tb))
        for o in re.findall(r'order:(?:`([^`]*)`|\[([^\]]*)\])', body):
            blob = o[0] or o[1]
            parts |= set(re.findall(r'`([^`]+)`', blob)) | set(x for x in blob.split('.') if x)
        for h in re.findall(r'hold:\[([^\]]*)\]', body):
            parts |= set(re.findall(r'`([^`]+)`', h))
        out[g] = sorted(p for p in parts if re.fullmatch(r'[a-z0-9_]+', p))
    return out


def main():
    bundle = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ORIG, 'js', 'game-DGQ50V3O.orig.js')
    outp = sys.argv[2] if len(sys.argv) > 2 else '/tmp/assetlist.json'
    s = open(bundle, encoding='utf-8', errors='replace').read()

    man = json.load(open(os.path.join(ORIG, 'assets', 'manifest.json'), encoding='utf-8'))
    crabs = [c['id'] for c in man['crabs']]
    bgs = sorted(set(re.findall(r'`(bg_[a-z0-9_]+)`', s)))
    props5 = ['rod', 'hand', 'coin', 'hook', 'cat']

    # Ul 里的卡牌可能用 jl/Ml/zl/Rl/Wl/Pl 任意工厂，还有 Object.assign(Ul,{...}) 追加的，
    # 所以这里按「对象顶层键」直接切，别按工厂名匹配（按工厂名会漏掉一多半）。
    i = s.index('Ul={')
    Ul, _ = obj_at(s, i + 3)
    def _top_keys(inner):
        out = set(); depth = 0; instr = None; buf = ''
        for ch in inner:
            if instr:
                buf += ch
                if ch == instr: instr = None
                continue
            if ch in '`\"\'': instr = ch; buf += ch; continue
            if ch in '{[(': depth += 1; buf += ch; continue
            if ch in '}])': depth -= 1; buf += ch; continue
            if ch == ',' and depth == 0:
                m = re.match(r'\s*([A-Za-z_$][\w$]*)\s*:', buf)
                if m: out.add(m.group(1))
                buf = ''; continue
            buf += ch
        m = re.match(r'\s*([A-Za-z_$][\w$]*)\s*:', buf)
        if m: out.add(m.group(1))
        return out
    card_ids = _top_keys(Ul[1:-1])
    for m in re.finditer(r'Object\.assign\(Ul,\{', s):
        b2, _ = obj_at(s, m.end() - 1)
        card_ids |= _top_keys(b2[1:-1])
    card_ids |= set(re.findall(r'Gd\(\s*`([^`]+)`', s))
    card_ids |= set(re.findall(r'Ul\[\s*`([^`]+)`', s))
    card_pics = re.findall(r'\bpic:`([^`]+)`', s)
    cards = sorted(set(card_ids) | set(card_pics))

    Jd = grab(s, r'\bJd=\{')
    wimgs = set(re.findall(r'\bimg:`([^`]+)`', Jd))
    for a in re.findall(r'\bimg:\[([^\]]+)\]', Jd):
        wimgs |= set(re.findall(r'`([^`]+)`', a))

    ui7 = ['shop', 'moon', 'press', 'shredder', 'sign', 'wheel', 'roll']
    ide = set(re.findall(r'`assets/ide/([a-z0-9_]+)\.svg`', s))
    ide |= {'app', 'gutter', 'hide', 'info', 'menu', 'min', 'max', 'restore',
            'news', 'ok', 'project', 'run', 'search', 'settings', 'todowin', 'x'}
    snd = set()
    for pat in [r'\.play\(\s*`([a-z0-9_]+)`', r'\brr\(\s*`([a-z0-9_]+)`', r'\bnr\(\s*`([a-z0-9_]+)`']:
        snd |= set(re.findall(pat, s))
    # 剧情行 {snd:X} 走 rr() 的也是真文件（angry 等）；jingle 走 rr()
    snd |= set(re.findall(r'snd:`([a-z0-9_]+)`', s)) & {'angry'}
    snd |= set(re.findall(r'jingle:`([a-z0-9_]+)`', s))
    music = ['rally', 'donttouch']

    # 依赖包图标：Mf 的每个 id 都是 assets/relics/<id>.webp
    i = s.index('Mf={')
    Mf, _ = obj_at(s, i + 3)
    relic_ids = sorted(set(re.findall(r'(?:^|,)\s*([A-Za-z_][\w$]*)\s*:\s*\{\s*rarity:', Mf)))

    # 武器特效标记：Jd 的 mark 值
    wmarks = set(re.findall(r'\bmark:`([^`]+)`', Jd))

    # Cheat Engine 窗口图标
    ce_icons = {'icon', 'logo'} | set(re.findall(r'\bl\(\s*`(process|load|save|add|clear)`', s))

    # 章节 2 的大场景模型 + ultraman（loadSet 走 assets/stages/<名>.glb）
    ch2 = set(re.findall(r'\bch2_(?:bg|tile)_[a-z0-9_]+(?=`)', s))
    ch2 |= set(re.findall(r'`(ch2_[a-z0-9_]+)`', s))
    ch2 |= {'ultraman'}

    # 剧情 cast/who/face/crab 用到的额外蟹图（部分在 live 上不存在，抓时自动跳过）
    extra_crabs = set(re.findall(r'\bcrab:`([^`]+)`', s))
    extra_crabs |= set(re.findall(r'\bface:`([^`]+)`', s))
    extra_crabs |= set(re.findall(r'cast:\[[^\]]*?id:`([^`]+)`', s))
    extra_crabs |= {'ferris_back', 'dschan', 'atm', 'gpt', 'lwf', 'lwu', 'zhu', 'indie'}

    i = s.index('pn={')
    pn, _ = obj_at(s, i + 3)
    mgroups = music_parts(pn)

    props3d = set(re.findall(r'\.prop\(\s*`([^`]+)`', s))
    props3d |= set(re.findall(r'(?<![\w$.])h\(\s*`([a-z0-9_]+)`', s))
    props3d |= set(re.findall(r'(?<![\w$.])b\(\s*`([a-z0-9_]+)`', s))
    glb6 = {'detour', 'rack', 'pinion', 'pier', 'memory', 'cargo'}

    # pbr 材质：pbr 被解构成 c/o/i/v 等，取这些变量后面跟的 snake_case 字面量
    pbrvars = set(re.findall(r'pbr:([A-Za-z_$][\w$]*)', s))
    mats = set()
    for v in pbrvars:
        mats |= set(re.findall(r'(?<![\w$.])%s\(\s*`([a-z][a-z0-9]*_[a-z0-9_]+)`' % re.escape(v), s))
    # 场景名（sky.hdr 用）
    scenes = set(re.findall(r'_?setup\(\[[^\]]*\],\[[^\]]*\],`([a-z0-9_]+)`', s))
    scenes |= set(re.findall(r'\[\[[^\]]*\],\[[^\]]*\],`([a-z0-9_]+)`,[\d.]+,', s))
    scenes |= set(re.findall(r'`(rooftop_night|industrial_sunset|hangar_interior|abandoned_hall_01)`', s))

    portraits = ['frame', 'frame_n', 'frame_h', 'dario']

    L = set()
    for c in crabs:
        L.add('assets/crabs/crab_%s.webp' % c)
    for b in bgs:
        L.add('assets/bg/%s.jpg' % b)
    for p in props5:
        L.add('assets/props/%s.png' % p)
    for a in cards:
        L.add('assets/cards/%s.webp' % a)
    for w in wimgs:
        L.add('assets/weapons/%s.webp' % w)
    for m in wmarks:
        L.add('assets/weapons/%s.webp' % m)
    for r in relic_ids:
        L.add('assets/relics/%s.webp' % r)
    for c in extra_crabs:
        L.add('assets/crabs/crab_%s.webp' % c)
    for c in ch2:
        L.add('assets/stages/%s.glb' % c)
    for x in ce_icons:
        L.add('assets/win/ce-%s.png' % x)
    for u in ui7:
        L.add('assets/ui/%s.webp' % u)
    L |= {'assets/ui/vend/body.webp', 'assets/ui/vend/flap.webp'}
    for x in ide:
        L.add('assets/ide/%s.svg' % x)
    for x in snd:
        L.add('assets/snd/%s.mp3' % x)
    for m in music:
        L.add('assets/music/%s.mp3' % m)
    for g, parts in mgroups.items():
        for p in parts:
            L.add('assets/music/%s/%s.mp3' % (g, p))
    for w in ['icon', 'logo']:
        L.add('assets/win/ce-%s.png' % w)
    for w in ['icon', 'bar', 'dir', 'star', 'on']:
        L.add('assets/win/rh-%s.png' % w)
    L |= {'assets/win/cmd.png', 'assets/win/vscode.svg'}
    for c in ['grafana', 'prometheus', 'aws']:
        L.add('assets/stages/cluster/%s.svg' % c)
    for p in portraits:
        L.add('assets/stages/portraits/%s.webp' % p)
    for p in props3d:
        L.add('assets/stages/%s.glb' % p if p in glb6 else 'assets/stages/%s/model.gltf' % p)
    for m in mats:
        for f in ['color', 'normal', 'arm']:
            L.add('assets/stages/%s/%s.webp' % (m, f))
    for sc in scenes:
        L.add('assets/stages/%s/sky.hdr' % sc)
    L |= {'assets/stages/hongqi.glb', 'assets/stages/ch2/rain.png'}
    for x in ['pro', 'agi', 'join', '7t', 'sora', 'stargate']:
        L.add('assets/stages/oai/%s.webp' % x)
    for x in ['game', 'editor']:
        L.add('assets/stages/finale/%s.webp' % x)
    L |= {'assets/stages/takeout/front.webp', 'assets/stages/takeout/roo.webp'}
    L |= {'assets/relics/deepseek.webp', 'assets/relics/copilot.webp',
          'assets/video/ng_car.mp4', 'assets/chat/openai.svg',
          'assets/fonts/Inter.woff2',
          'assets/fonts/JetBrainsMonoNerd-Regular.woff2',
          'assets/fonts/JetBrainsMonoNerd-Bold.woff2',
          'assets/manifest.json',
          'js/helvetiker_bold.typeface-DtA4BcQz.json'}

    L = sorted(L)
    json.dump(L, open(outp, 'w'), indent=0)
    print('seed: %d -> %s' % (len(L), outp))
    print('  music groups: %s' % {g: len(p) for g, p in mgroups.items()})
    print('  pbr mats: %d  scenes: %d  snd: %d  ide: %d' % (len(mats), len(scenes), len(snd), len(ide)))
    return 0


if __name__ == '__main__':
    sys.exit(main())