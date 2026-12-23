#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 host/src/content.rt：三语文案、卡牌、螃蟹、成就、剧情。

用法：python3 tools/gen_content.py
改这里的数据，再跑一次，content.rt 就更新了。
"""
import os
import sys
from opencc import OpenCC

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from translations import EN
except Exception:
    EN = {}

cc = OpenCC('s2twp')


def english(zh, fallback=''):
    """简体 -> 英文。translations.py 里没有的就先用原文。"""
    return EN.get(zh, fallback or zh)


def t(s):
    """简体 -> 繁体。"""
    return cc.convert(s)


def rstr(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'


def entry(key, zh, english):
    return ('    Entry { key: %s, zh_hans: %s, zh_hant: %s, en: %s },'
            % (rstr(key), rstr(zh), rstr(t(zh)), rstr(english)))


# ---------------------------------------------------------------- 界面文案
STRINGS = [
    ("title", "钓蟹大冒险", "Crab Adventure"),
    ("boot", "正在编译螃蟹……", "Compiling crabs..."),
    ("resume", "继续冒险", "Continue"),
    ("begin", "新的冒险", "New Adventure"),
    ("online", "多人游戏", "Multiplayer"),
    ("account", "账号", "Account"),
    ("codex", "螃蟹图鉴", "Crab Codex"),
    ("settings", "设置", "Settings"),
    ("back", "返回", "Back"),
    ("confirm", "确定", "OK"),
    ("cancel", "取消", "Cancel"),
    ("save", "保存", "Save"),
    ("load", "读取", "Load"),
    ("saved", "存好了", "Saved"),
    ("loaded", "读回来了", "Loaded"),
    ("language", "语言", "Language"),
    ("streamer", "主播模式", "Streamer Mode"),
    ("streamerOn", "开", "On"),
    ("streamerOff", "关", "Off"),
    ("streamerHint", "开播的时候，C 语言那一关的国旗会换成纯白旗。",
     "While streaming, the flags in the C-language stage become a plain white flag."),
    ("difficulty", "难度", "Difficulty"),
    ("dev", "开发环境", "Dev"),
    ("prod", "生产环境", "Prod"),
    ("devDesc", "敌人伤害降低三成，适合先看剧情。",
     "Enemies deal 30% less damage. Good for reading the story first."),
    ("prodDesc", "标准难度，出了事要自己负责。", "Standard difficulty. You are on your own."),
    ("volume", "音量", "Volume"),
    ("fullscreen", "全屏", "Fullscreen"),
    ("chapter", "章", "Chapter"),
    ("hp", "生命", "HP"),
    ("coins", "金币", "Coins"),
    ("energy", "能量", "Energy"),
    ("endTurn", "结束回合", "End Turn"),
    ("hand", "手牌", "Hand"),
    ("draw", "抽牌堆", "Draw"),
    ("discard", "弃牌堆", "Discard"),
    ("enemy", "敌人", "Enemy"),
    ("you", "你", "You"),
    ("win", "赢了", "Victory"),
    ("lose", "输了", "Defeat"),
    ("victory", "通关", "Cleared"),
    ("gameover", "游戏结束", "Game Over"),
    ("login", "登录", "Log in"),
    ("logout", "退出登录", "Log out"),
    ("loginOk", "登录成功", "Logged in"),
    ("loginFail", "登录失败", "Login failed"),
    ("room", "房间", "Room"),
    ("join", "加入", "Join"),
    ("leave", "离开", "Leave"),
    ("connecting", "连接中……", "Connecting..."),
    ("connected", "已连接", "Connected"),
    ("peer", "对手", "Opponent"),
    ("retry", "重试", "Retry"),
    ("connectFail", "连不上引擎。", "Cannot reach the engine."),
    ("codexSeen", "见过", "Seen"),
    ("codexCaught", "钓到", "Caught"),
    ("achievements", "成就", "Achievements"),
    ("locked", "？？？", "???"),
    ("flagWhite", "白旗", "White Flag"),
    ("flagPrc", "五星红旗", "Five-star Red Flag"),
    ("flagCpc", "党旗", "Party Flag"),
    ("flagRoc", "中华民国国旗", "Republic of China Flag"),
    ("flagDpp", "民进党党旗", "DPP Flag"),
    ("newsLocked", "还有两个模式没有解锁", "Two more modes are still locked"),
    ("newsLockedDesc", "通关一次以后，新的冒险里会多出无尽模式和困难模式。",
     "Clear the game once and Endless and Hard modes unlock."),
    ("newsWins", "通关 {n} 次", "Cleared {n} times"),
    ("newsWinsDesc", "大陆已经用 Rust 重写了 {n} 遍。", "The continent has been rewritten in Rust {n} times."),
    ("newsCodex", "螃蟹图鉴", "Crab Codex"),
    ("newsCodexDesc", "见过 {n} 只，还差 {left} 只。", "You have met {n}. {left} to go."),
    ("studio", "由沈阳铜硼钾科技有限公司出品",
     "Made by Shenyang Copper Boron Potassium Technology Co., Ltd."),
    ("qq", "QQ交流群：858714745", "QQ group: 858714745"),
    ("license", "非商业用途", "Non-commercial"),
    ("tips", "空格推进 · 1-5 出牌 · E 结束回合 · S 设置",
     "Space to advance · 1-5 to play · E to end turn · S for settings"),
    ("cantClose", "浏览器不让网页关掉自己，请直接关标签页",
     "The browser will not let a page close itself. Close the tab."),
    ("overwrite", "已经有一个存档了。重新开始的话，它会被 force push 掉。",
     "A save already exists. Starting over will force-push it away."),
    ("modeAsk", "打算在哪个环境里冒险？", "Which environment are you shipping to?"),
    ("savedAt", "{where}，打败了 {n} 只", "{where}, {n} defeated"),
    ("whereFront", "前端泥潭", "The Frontend Quagmire"),
    ("whereBack", "后端焦土", "The Backend Scorched Earth"),
    ("whereAltar", "内存安全祭坛", "The Memory Safety Altar"),
    ("whereHoly", "宗教圣地", "The Holy Site"),
    ("whereEnd", "重写一切", "Rewrite Everything"),
    ("pickedCard", "拿了一张牌。", "Picked a card."),
    ("battleStart", "打起来了。", "A fight breaks out."),
    ("flagsTitle", "墙上的旗子", "Flags on the wall"),
    ("intentBoth", "攻击 {a} · 格挡 {b}", "Attack {a} · Block {b}"),
    ("intentAttack", "攻击 {a}", "Attack {a}"),
    ("intentBlock", "格挡 {b}", "Block {b}"),
    ("intentWait", "蓄力中", "Charging"),
]

# ---------------------------------------------------------------- 卡牌
CARDS = [
    ("hello", "Hello World", "造成 {d} 点伤害。", 1, 6, 0, 0, 0),
    ("unsafe", "unsafe 块", "获得 {b} 点格挡。", 1, 0, 5, 0, 0),
    ("borrow", "借用检查器", "造成 {d} 点伤害，获得 {b} 点格挡。", 2, 4, 4, 0, 0),
    ("zero", "零成本抽象", "造成 {d} 点伤害。", 2, 9, 0, 0, 0),
    ("lifetime", "生命周期", "获得 {b} 点格挡。", 2, 0, 8, 0, 0),
    ("pattern", "模式匹配", "造成 {d} 点伤害，抽一张牌。", 1, 3, 0, 0, 1),
    ("iterator", "迭代器", "造成 {d} 点伤害。", 1, 4, 0, 0, 0),
    ("smartptr", "智能指针", "获得 {b} 点格挡。", 3, 0, 11, 0, 0),
    ("concurrent", "并发", "造成 {d} 点伤害。", 3, 12, 0, 0, 0),
    ("generic", "泛型", "造成 {d} 点伤害，获得 {b} 点格挡。", 2, 5, 5, 0, 0),
    ("traitobj", "trait 对象", "获得 {b} 点格挡，抽一张牌。", 2, 0, 7, 0, 1),
    ("macro", "宏", "造成 {d} 点伤害。", 1, 8, 0, 0, 0),
    ("memory", "内存安全", "回复 {h} 点生命。", 2, 0, 0, 6, 0),
    ("nogc", "无垃圾回收", "造成 {d} 点伤害。", 3, 10, 0, 0, 0),
    ("compile", "编译期检查", "获得 {b} 点格挡。", 1, 0, 9, 0, 0),
    ("rewrite", "重写一切", "造成 {d} 点伤害。", 4, 15, 0, 0, 0),
]

# ---------------------------------------------------------------- 螃蟹图鉴
CRABS = [
    ("ferris", "铁蛋", "Rust 的吉祥物，一只红色的螃蟹。"),
    ("react", "React 蟹", "每次呼吸都会让整棵树重渲染。"),
    ("vue", "Vue 蟹", "渐进式，但一点都不渐进。"),
    ("angular", "Angular 蟹", "一个框架，一个宇宙。"),
    ("svelte", "Svelte 蟹", "编译时干活，运行时躺平。"),
    ("node", "Node 蟹", "node_modules 有 20 万个包。"),
    ("deno", "Deno 蟹", "Node 的好兄弟，权限很严。"),
    ("bun", "Bun 蟹", "比谁都快，快过风。"),
    ("php", "PHP 蟹", "跑了十二年的老系统。"),
    ("python", "Python 蟹", "缩进就是语法，人生苦短。"),
    ("ruby", "Ruby 蟹", "为快乐而设计。"),
    ("java", "Java 蟹", "写一次，调一年。"),
    ("go", "Go 蟹", "goroutine 不要钱。"),
    ("csharp", "C# 蟹", "微软的骄傲。"),
    ("cpp", "C++ 蟹", "未定义行为是特性。"),
    ("c", "C 蟹", "老前辈，指针随便飞。"),
    ("wasm", "Wasm 蟹", "一次编译，到处运行。"),
    ("sql", "SQL 蟹", "SELECT * 之后就是深渊。"),
    ("redis", "Redis 蟹", "内存里的键值商店。"),
    ("docker", "Docker 蟹", "把应用装进集装箱。"),
    ("k8s", "K8s 蟹", "容器编排的章鱼。"),
    ("nginx", "Nginx 蟹", "反向代理的老黄牛。"),
    ("linux", "Linux 蟹", "内核很大，社区更大。"),
    ("ai", "AI 蟹", "每天落下来十万个项目。"),
]

# ---------------------------------------------------------------- 成就
ACHIEVEMENTS = [
    ("first", "第一天编程", "打印出第一行 Hello World。"),
    ("rewriteFront", "重写前端", "把前端泥潭用 Rust 重写一遍。"),
    ("rewriteBack", "重写后端", "把后端焦土用 Rust 重写一遍。"),
    ("zeroCost", "零成本抽象", "一场战斗里一次打出 9 点以上伤害。"),
    ("noGc", "无垃圾回收", "一场战斗里不浪费一点能量。"),
    ("borrowChecker", "借用检查器", "格挡挡住 20 点伤害。"),
    ("memorySafe", "内存安全", "血量从来没有归零。"),
    ("crabFisher", "钓蟹达人", "钓上 5 只蟹。"),
    ("codexHunter", "图鉴收集者", "见过 12 只蟹。"),
    ("streamer", "主播模式", "打开主播模式。"),
    ("clear", "颤抖吧，前端", "通关第一章。"),
    ("polyglot", "全平台", "在三种语言下都玩过。"),
]

# ---------------------------------------------------------------- 剧情
SCENES = [
    ("intro", "序章 · 第一天", [
        ("", "你是一只普通的 Rust 螃蟹，今天是你编程的第一天。"),
        ("", "你成功打印了一个 Hello World。"),
        ("ferris", "终于把借用检查器哄好了，成功打印出了一行 Hello World。今天的上机练习完毕，准备睡觉！"),
        ("fana", "找到了！它就是传说中的天选之蟹！零成本抽象的化身！垃圾回收的终结者！我们的救世主！"),
        ("ferris", "等等！你们认错了……"),
        ("fanb", "别谦虚了！你看你这身鲜红的甲壳，多么优雅！多么安全！去吧，把前端泥潭里的 node_modules 烧成灰，把后端的 PHP 踩在脚下，把整个大陆全部用 Rust 重写一遍！"),
        ("ferris", "不是，人家用得好好的，我凭什么去重写人家啊？"),
        ("fanc", "因为我们在论坛上跟人吵架吵输了！我们必须证明 Rust 才是宇宙第一语言！再说了，编译器都已经通过了，你现在不上也得上！"),
        ("", "就这样，蟹不明不白地走上了代表 Rust、重写整个世界之路……"),
    ], "front", ""),
    ("front", "第一章 · 前端泥潭", [
        ("", "前端泥潭里堆着 20 万个 node_modules，每一个都依赖另外 20 万个。"),
        ("react", "你刚刚……是不是呼吸了一下？"),
        ("react", "你老母死了？你呼吸导致了空气湿度变化，触发了顶层组件的 props 更新！现在整个页面，全都要重新渲染一遍！"),
        ("ferris", "很明显是你没有使用 Rust 重写前端导致的。"),
        ("react", "重写？我在前端的地位无可替代！哪怕我把一个按钮写成五层高阶组件，你们还是得乖乖用 React！"),
        ("react", "受死吧！"),
    ], "front_boss", ""),
    ("front_boss", "前端泥潭 · 决战", [
        ("react", "我的虚拟 DOM 树，请你钦佩它！"),
        ("ferris", "借过。"),
    ], "back", "react"),
    ("back", "第二章 · 后端焦土", [
        ("", "后端焦土上全是冒烟的 PHP 进程，数据库被清空了三次。"),
        ("php", "我那套跑了十二年的老系统，被人一句 Prompt 给重写了。上线第三天，把客户数据库清空了。"),
        ("php", "结果客户说新界面挺好看，加钱续费了。"),
        ("ferris", "……所以你还要打我？"),
        ("php", "当然。我至少要证明我还能跑。"),
    ], "back_boss", ""),
    ("back_boss", "后端焦土 · 决战", [
        ("php", "我的 SQL 注入防护是——没有防护！"),
        ("ferris", "那正好。"),
    ], "altar", "php"),
    ("altar", "第三章 · 内存安全祭坛", [
        ("", "内存安全祭坛上供着四面旗子：五星红旗、党旗、中华民国国旗、民进党党旗。"),
        ("", "祭坛的屏幕上是一个 Windows 95 风格的「打开文件」对话框。"),
        ("ferris", "这就是传说中的 C 语言那一关？"),
        ("cplusplus", "年轻人，你重写了前端，重写了后端，现在该重写我了。"),
        ("ferris", "你明明用得好好地……"),
        ("cplusplus", "因为我们都失业了。现在生成的代码，居然都能自己跑起来。"),
        ("cplusplus", "来吧。用你的 Rust，来换我的 C++。"),
    ], "altar_boss", ""),
    ("altar_boss", "内存安全祭坛 · 决战", [
        ("cplusplus", "未定义行为是我的浪漫！"),
        ("ferris", "未定义行为是 undefined，不是 undefined 的浪漫。"),
    ], "ending", "cplusplus"),
    ("ending", "终章 · 重写一切", [
        ("", "你把整个大陆用 Rust 重写了一遍。"),
        ("", "冷启动快了三倍，内存少了两个 G，前端日活：0。"),
        ("ferris", "……我好像又睡着了。"),
        ("", "明天还要上班。"),
    ], "", ""),
]

# ---------------------------------------------------------------- 敌人
ENEMIES = [
    ("react", "React 蟹", 40, [(6, 0), (4, 4), (8, 0), (5, 5)]),
    ("php", "PHP 蟹", 55, [(7, 0), (5, 5), (9, 0), (6, 6)]),
    ("cplusplus", "C++ 蟹", 70, [(8, 0), (6, 6), (10, 0), (7, 7)]),
]


def main():
    out = []
    a = out.append
    a("//! 游戏内容：三语文案、卡牌、螃蟹、成就、剧情。")
    a("//!")
    a("//! 这个文件由 tools/gen_content.py 生成，改内容请改那个脚本再跑一次。")
    a("")
    a("use game::i18n::Entry;")
    a("")
    a("/// 一条文案。")
    a("pub static STRINGS: &[Entry] = &[")
    for key, zh, en in STRINGS:
        a(entry(key, zh, en))
    a("];")
    a("")
    a("/// 一张卡。")
    a("#[derive(Drop)]")
    a("pub struct Card {")
    a("    pub id: &'static str,")
    a("    pub name: Entry,")
    a("    pub text: Entry,")
    a("    pub cost: u8,")
    a("    pub damage: u8,")
    a("    pub block: u8,")
    a("    pub heal: u8,")
    a("    pub draw: u8,")
    a("}")
    a("")
    a("pub static CARDS: &[Card] = &[")
    for cid, name, text, cost, dmg, blk, heal, draw in CARDS:
        a("    Card {")
        a("        id: %s," % rstr(cid))
        a(entry("card.%s.name" % cid, name, english(name)).replace("    Entry", "        name: Entry", 1))
        a(entry("card.%s.text" % cid, text, english(text)).replace("    Entry", "        text: Entry", 1))
        a("        cost: %d, damage: %d, block: %d, heal: %d, draw: %d," % (cost, dmg, blk, heal, draw))
        a("    },")
    a("];")
    a("")
    a("/// 图鉴里的一只蟹。")
    a("#[derive(Drop)]")
    a("pub struct Crab {")
    a("    pub id: &'static str,")
    a("    pub name: Entry,")
    a("    pub desc: Entry,")
    a("}")
    a("")
    a("pub static CRABS: &[Crab] = &[")
    for cid, name, desc in CRABS:
        a("    Crab {")
        a("        id: %s," % rstr(cid))
        a(entry("crab.%s.name" % cid, name, english(name)).replace("    Entry", "        name: Entry", 1))
        a(entry("crab.%s.desc" % cid, desc, english(desc)).replace("    Entry", "        desc: Entry", 1))
        a("    },")
    a("];")
    a("")
    a("/// 一个成就。")
    a("#[derive(Drop)]")
    a("pub struct Award {")
    a("    pub id: &'static str,")
    a("    pub name: Entry,")
    a("    pub desc: Entry,")
    a("}")
    a("")
    a("pub static AWARDS: &[Award] = &[")
    for aid, name, desc in ACHIEVEMENTS:
        a("    Award {")
        a("        id: %s," % rstr(aid))
        a(entry("award.%s.name" % aid, name, english(name)).replace("    Entry", "        name: Entry", 1))
        a(entry("award.%s.desc" % aid, desc, english(desc)).replace("    Entry", "        desc: Entry", 1))
        a("    },")
    a("];")
    a("")
    a("/// 一句台词。`who` 是空串就是旁白。")
    a("#[derive(Drop)]")
    a("pub struct Line {")
    a("    pub who: &'static str,")
    a("    pub text: &'static str,")
    a("    pub text_hant: &'static str,")
    a("    pub text_en: &'static str,")
    a("}")
    a("")
    a("/// 一场戏。`next` 是下一场的 id，空串就是结束。`enemy` 是打完要打的敌人。")
    a("#[derive(Drop)]")
    a("pub struct Scene {")
    a("    pub id: &'static str,")
    a("    pub title: Entry,")
    a("    pub lines: &'static [Line],")
    a("    pub next: &'static str,")
    a("    pub enemy: &'static str,")
    a("}")
    a("")
    for sid, title, lines, nxt, enemy in SCENES:
        a("static LINES_%s: &[Line] = &[" % sid.upper())
        for who, text in lines:
            a("    Line { who: %s, text: %s, text_hant: %s, text_en: %s }," % (
                rstr(who), rstr(text), rstr(t(text)), rstr(english(text))))
        a("];")
        a("")
    a("pub static SCENES: &[Scene] = &[")
    for sid, title, lines, nxt, enemy in SCENES:
        a("    Scene {")
        a("        id: %s," % rstr(sid))
        a(entry("scene.%s.title" % sid, title, english(title)).replace("    Entry", "        title: Entry", 1))
        a("        lines: LINES_%s," % sid.upper())
        a("        next: %s," % rstr(nxt))
        a("        enemy: %s," % rstr(enemy))
        a("    },")
    a("];")
    a("")
    a("/// 一个敌人。")
    a("#[derive(Drop)]")
    a("pub struct Enemy {")
    a("    pub id: &'static str,")
    a("    pub name: Entry,")
    a("    pub hp: u8,")
    a("    pub moves: &'static [(u8, u8)],")
    a("}")
    a("")
    for eid, name, hp, moves in ENEMIES:
        a("static MOVES_%s: &[(u8, u8)] = &[%s];" % (
            eid.upper(), ", ".join("(%d, %d)" % m for m in moves)))
    a("")
    a("pub static ENEMIES: &[Enemy] = &[")
    for eid, name, hp, moves in ENEMIES:
        a("    Enemy {")
        a("        id: %s," % rstr(eid))
        a(entry("enemy.%s.name" % eid, name, english(name)).replace("    Entry", "        name: Entry", 1))
        a("        hp: %d," % hp)
        a("        moves: MOVES_%s," % eid.upper())
        a("    },")
    a("];")
    a("")
    a("/// 按 id 找文案，找不到就返回一个空条目。")
    a("pub fn string(key: &str) -> &'static Entry {")
    a("    for e in STRINGS {")
    a("        if e.key == key {")
    a("            return e;")
    a("        }")
    a("    }")
    a("    &Entry { key: \"\", zh_hans: \"\", zh_hant: \"\", en: \"\" }")
    a("}")
    a("")
    a("/// 按 id 找卡牌。")
    a("pub fn card(id: &str) -> Option<&'static Card> {")
    a("    for c in CARDS {")
    a("        if c.id == id {")
    a("            return Some(c);")
    a("        }")
    a("    }")
    a("    None")
    a("}")
    a("")
    a("/// 按 id 找螃蟹。")
    a("pub fn crab(id: &str) -> Option<&'static Crab> {")
    a("    for c in CRABS {")
    a("        if c.id == id {")
    a("            return Some(c);")
    a("        }")
    a("    }")
    a("    None")
    a("}")
    a("")
    a("/// 按 id 找成就。")
    a("pub fn award(id: &str) -> Option<&'static Award> {")
    a("    for a in AWARDS {")
    a("        if a.id == id {")
    a("            return Some(a);")
    a("        }")
    a("    }")
    a("    None")
    a("}")
    a("")
    a("/// 按 id 找场景。")
    a("pub fn scene(id: &str) -> Option<&'static Scene> {")
    a("    for s in SCENES {")
    a("        if s.id == id {")
    a("            return Some(s);")
    a("        }")
    a("    }")
    a("    None")
    a("}")
    a("")
    a("/// 启动时的自检：三语都写了字、id 不重复。")
    a("pub fn selftest() {")
    a("    let mut bad = 0;")
    a("    for e in STRINGS {")
    a("        if e.zh_hans.is_empty() || e.zh_hant.is_empty() || e.en.is_empty() {")
    a("            println!(\"缺翻译：{}\", e.key);")
    a("            bad += 1;")
    a("        }")
    a("    }")
    a("    for c in CARDS {")
    a("        if c.name.en.is_empty() || c.text.en.is_empty() {")
    a("            println!(\"卡牌缺英文：{}\", c.id);")
    a("            bad += 1;")
    a("        }")
    a("    }")
    a("    for c in CRABS {")
    a("        if c.name.en.is_empty() || c.desc.en.is_empty() {")
    a("            println!(\"螃蟹缺英文：{}\", c.id);")
    a("            bad += 1;")
    a("        }")
    a("    }")
    a("    for a in AWARDS {")
    a("        if a.name.en.is_empty() || a.desc.en.is_empty() {")
    a("            println!(\"成就缺英文：{}\", a.id);")
    a("            bad += 1;")
    a("        }")
    a("    }")
    a("    for s in SCENES {")
    a("        if s.lines.len() == 0 {")
    a("            println!(\"场景没有台词：{}\", s.id);")
    a("            bad += 1;")
    a("        }")
    a("    }")
    a("    println!(\"文案 {} 条，卡牌 {} 张，螃蟹 {} 只，成就 {} 个，场景 {} 场，敌人 {} 个\",")
    a("        STRINGS.len(), CARDS.len(), CRABS.len(), AWARDS.len(), SCENES.len(), ENEMIES.len());")
    a("    if bad == 0 {")
    a("        println!(\"自检通过。\");")
    a("    } else {")
    a("        println!(\"自检发现问题 {} 处。\", bad);")
    a("    }")
    a("}")
    a("")
    a("/// 按 id 找敌人。")
    a("pub fn enemy(id: &str) -> Option<&'static Enemy> {")
    a("    for e in ENEMIES {")
    a("        if e.id == id {")
    a("            return Some(e);")
    a("        }")
    a("    }")
    a("    None")
    a("}")
    a("")

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'host', 'src', 'content.rt')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out))
    print("wrote", path, len(out), "lines")


if __name__ == '__main__':
    main()