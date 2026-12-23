# -*- coding: utf-8 -*-
import json, re, io, sys

SRC = "/home/xiaohuangbo/workspace/diaoxiedazuozhan_rattle/tools/i18n/chunk_02.json"
DST = "/home/xiaohuangbo/workspace/diaoxiedazuozhan_rattle/tools/i18n/en_02.json"

EN = [
"// Not expired",  # 0
"0 lines",  # 1
"1 wk",  # 2
"The boss became a comment. It's still out there \u2014 it just doesn't run anymore.",  # 3
"RxJS Combo Palm",  # 4
"left-pad got yanked",  # 5
"{names} and {n} others",  # 6
"{name} disconnected",  # 7
"{who} started a vote",  # 8
"...wait, no, it's",  # 9
"...here's the helm. The bills too.",  # 10
"\u201c{name}\u201d is void \u2014 no refund",  # 11
"Everything is a file",  # 12
"50% chance to upgrade 3 random cards, 50% chance to lose 14 HP",  # 13
"100K a month in 3 hours",  # 14
"Next bill: {m} gold, charged {n} steps from now",  # 15
"Second run,",  # 16
"Nothing happens. After you play it, it goes to the discard pile and comes back later to apologize.",  # 17
"What you pushed last time \u2014 my server is still counting the lines.",  # 18
"The {n} of you, out on a beach, beating up a sea urchin over which programming language is best.",  # 19
"What does that word above your head mean? Wishing us luck?",  # 20
"Hold on, let me new a CrabBattleStrategyFactoryProvider.",  # 21
"Clone Crab",  # 22
"Full rollout",  # 23
"Memory leaks no longer cost you HP.",  # 24
"Remove 2 cards",  # 25
"Removed cards never come back. Thinner deck, faster good cards.",  # 26
"Remove",  # 27
"Don't move. Let me pull it out of my memory first.",  # 28
"Don't touch that file \u2014 it still runs.",  # 29
"Quit being modest! Look at that bright-red shell \u2014 how elegant, how safe! Go on: burn the frontend swamp's node_modules to ash, trample the backend PHP underfoot, and rewrite the entire continent in Rust!",  # 30
"2s left",  # 31
"Artisan Spirit",  # 32
"Go to the Fake Rust Ruins",  # 33
"Go read the Wiki",  # 34
"References: [1] Hot hot hot hot hot hot",  # 35
"You can only take one. They're keeping the rest.",  # 36
"Backend, time we set you straight.",  # 37
"Vending Machine",  # 38
"Yeah. If it's too strong to beat, just use it \u2014 saves the effort.",  # 39
"Shh. The moon just went to sleep.",  # 40
"400,000 lines. Unreadable.",  # 41
"Back to the Room",  # 42
"At end of turn, lose {n} HP ignoring Block, then this stack decreases by 1.",  # 43
"Sit and rest a bit. Are you shaking from no sleep, or the next bill?",  # 44
"The continent has already been rewritten in Rust {n} times.",  # 45
"Done",  # 46
"Save",  # 47
"It handed you the helm, then went to sleep. First time in four years without its phone.",  # 48
"Sorry... I'm... getting... disconnected...",  # 49
"Run a {heal}-unit capability-rollback repair on the current container. The build is single-use \u2014 no relaunching after acceptance.",  # 50
"Export Video",  # 51
"Offline",  # 52
"Turn Ended",  # 53
"Parallel execution units and unit tests run as two tracks; after normalization, both ship together.",  # 54
"Pops up an error dialog; each one left open deals 3 damage",  # 55
"We only collect certain error info \u2014 then we'll beat the boss for you.",  # 56
"We're open source.",  # 57
"We're here to protect the respected DeepSeek users, and to clear this area out.",  # 58
"I understand",  # 59
"Myself. I haven't signed in yet.",  # 60
"The sunglasses are so nobody can tell it's running bytecode too.",  # 61
"Clear Hard Mode",  # 62
"Copy a card in hand {copies} times; the copies are temporary and cost 0 this turn.",  # 63
"Block",  # 64
"Card packs the resistance saved up",  # 65
"fingerprint_normalize_tmp.rs",  # 66
"Press Del",  # 67
"Damage Taken",  # 68
"Fearless Concurrency",  # 69
"Max HP +5",  # 70
"Six Figures a Month: an Indie Dev Course",  # 71
"Here \u2014 let me optimize your hand too.",  # 72
"Desktop",  # 73
"Downloading dependencies...",  # 74
"Wufeng Flying Kick",  # 75
"At the start of your turn, gain {v} stacks of Feel.",  # 76
"At the end of your turn, valuation rises {n}%.",  # 77
"The first time you lose HP each combat, draw 2 cards.",  # 78
"Ignore the first 3 junk cards they stuff at you each combat.",  # 79
"Every 2 cards played: heal 3 HP, deal {n} damage to all enemies.",  # 80
"Lose 1 per step and {b} per fight. At 0, it auto-charges your gold, and every bill costs more than the last. Fall short and you get downgraded to the free plan.",  # 81
"DPP Party Flag",  # 82
"Nobody noticed.",  # 83
"Does nothing. Exhausts when played.",  # 84
"The swamp was drained, the boxes emptied, and every crooked block snapped into line. Cold start, three times faster.",  # 85
"In Game",  # 86
"Tap a card to compare before and after upgrading.",  # 87
"The cat glanced at you.",  # 88
"Blind Paste",  # 89
"You can't see what the enemy will do next. After the fight, pick 1 card from 4.",  # 90
"Instant Reply",  # 91
"Chapter Two",  # 92
"Fool the Client",  # 93
"Self-Service Top-Up",  # 94
"Gain 25 gold",  # 95
"Gain {craft} stacks of Feel. Autocomplete now costs only half the Feel.",  # 96
"Bodhisattva's Guard",  # 97
"Camp \u2014 once per floor",  # 98
"Seen {n} of {all}.",  # 99
"Seen every crab",  # 100
"Account",  # 101
"In a Rush",  # 102
"Dario! I'm a loyal customer! I've used Claude for years \u2014 take me along!",  # 103
"No autocomplete this turn.",  # 104
"Keep this card, no charge. And don't ask me about compatibility.",  # 105
"This ship carries twenty containers. Want to guess what's inside?",  # 106
"This wall has no collision.",  # 107
"Process exited. Please re-describe your problem.",  # 108
"Gives a dependency package",  # 109
"Deals damage equal to your Block, {dmg} right now.",  # 110
"So I'll merge it?",  # 111
"Crab Adventure",  # 112
"Locks the {n} cards you're holding.",  # 113
"Image... 4 whole G... just one script inside...",  # 114
"(Welfare claim #{n})",  # 115
"(No last words here)",  # 116
]

with io.open(SRC, encoding="utf-8") as f:
    data = json.load(f)

assert isinstance(data, list), "source is not a list"
assert len(EN) == len(data), "length mismatch: EN=%d src=%d" % (len(EN), len(data))

out = {}
for idx, item in enumerate(data):
    zh = item["zh"]
    en = EN[idx]
    assert isinstance(zh, str) and isinstance(en, str)
    # placeholder check: every {xxx} in zh must appear in en
    ph_zh = sorted(re.findall(r"\{[^{}]*\}", zh))
    ph_en = sorted(re.findall(r"\{[^{}]*\}", en))
    assert ph_zh == ph_en, "placeholder mismatch at i=%d %r: %s vs %s" % (idx, zh, ph_zh, ph_en)
    # html tag check
    tg_zh = re.findall(r"</?[a-zA-Z][^>]*>", zh)
    tg_en = re.findall(r"</?[a-zA-Z][^>]*>", en)
    assert tg_zh == tg_en, "tag mismatch at i=%d %r" % (idx, zh)
    out[zh] = en

with io.open(DST, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
    f.write("\n")

print("entries:", len(out))