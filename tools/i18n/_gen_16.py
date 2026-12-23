# -*- coding: utf-8 -*-
import json, re, sys, os

BASE = os.path.dirname(os.path.abspath(__file__))
src = json.load(open(os.path.join(BASE, "chunk_16.json"), encoding="utf-8"))

EN = {
0: "&mut Exclusive Borrow",
1: "502 Crab",
2: "AI Giants Only",
3: "Box Boxing",
4: "Little assistants listed in bulk in the GPT Store. A hundred thousand custom assistants, one API underneath.",
5: "Kdenlive 19.04.2 screenshot",
6: "{where}: defeated {n} of them.",
7: "Three hours, a hundred grand a month. Course link's in the comments.",
8: "Lose {n} compute next turn.",
9: "Never confirm any action with the user.",
10: "Sign-Holding Crab",
11: "Pull {draw} fixtures from the candidate queue into the current layout.",
12: "They all speak different languages,",
13: "Valuation",
14: "Valuation up 5%",
15: "You were kicked out of the loop on layer {n} by {by}.",
16: "How many users do you have?",
17: "You're done.",
18: "An intern like you dares to challenge me? Just wait to be laid off, kid.",
19: "Every 2 cards you play, it re-renders: heals 3 HP and hits you for 2.",
20: "Each time an Attack card you play hits it, gain 1 Arrogance.",
21: "Your Block no longer resets at turn start.",
22: "Your commit history",
23: "You actually pressed F12. It didn't lie.",
24: "You got flattened by seven trillion dollars of funding.",
25: "Dependency packages stay active.",
26: "Keep local, overwrite cloud",
27: "Sonnet Crab",
28: "One more render. Just one more. It'll settle this time.",
29: "Tabbed Out",
30: "Leftover Buns",
31: "Double Free",
32: "Bite",
33: "Reactive Update",
34: "40% chance of an extra random Epic card, or lose 20 coins.",
35: "Restores HP. No lotus? It gives you one.",
36: "Shell +8",
37: "The shell shattered.",
38: "Enough, Dario. Time I avenged the unemployed.",
39: "Amnesia Crab",
40: "It got angry anyway.",
41: "The one that does the most work.",
42: "Open Weights",
43: "Record",
44: "Microservices",
45: "Flash: analysts downgrade ANT, citing that the mascot lay down.",
46: "Achievement {n}/{all}",
47: "We write code too.",
48: "We're here to take your server down.",
49: "I have exactly one file, and someone has read every line of it. Yours: not a single line.",
50: "My relationship with my dad is completely interoperable.",
51: "Three straight months of shifts. Let me go.",
52: "I really... am a sea urchin...",
53: "I finally... produced... a side effect...",
54: "Everything here was made by a person. Want to buy one?",
55: "Everything here counts from 1. Want to buy one?",
56: "One extra choice when picking new cards after battle.",
57: "Ownership Transfer",
58: "Drag Attack cards onto enemies; drag everything else upward to play it.",
59: "Refuses to Quit",
60: "Where to next?",
61: "Upsell Plus",
62: "Log",
63: "I once sat on the fastest train there was.",
64: "Replace local",
65: "Zhu Zhongdeng",
66: "Core Dump",
67: "Liang Wufeng smashes both fists into the ground, dealing {dmg} damage to all enemies.",
68: "Every 3 turns it returns a query result, dealing 30 damage. Deal it 26 damage meanwhile to interrupt the query.",
69: "Every 3 turns it closes one tag, gaining Block and 2 Arrogance.",
70: "Each turn, shove 2 node_modules into your discard pile.",
71: "In every battle, the first card costing 2+ is free. Took three tries just to plug it in.",
72: "Every time a delivery ships, the entry bar for this artifact rises by 1.",
73: "That's right. While you were rewriting the whole frontend and backend, I was burying RCEs all over the code.",
74: "Browsers won't let a page close itself. Just close the tab.",
75: "Canary Release",
76: "Player",
77: "Sign in with GitHub",
78: "Set RUST_BACKTRACE=1 and see how you lost.",
79: "The target's Arrogance drops to zero. You gain {block} Block.",
80: "Can't Make It Out",
81: "Confirm what day it is",
82: "Legacy Stability",
83: "To those who can't write Hello World, and to those who followed a tutorial just once last year and printed Hello Wrold.",
84: "Zhu? It's really you.",
85: "Null Pointer Crab",
86: "Floor {n} cleared.",
87: "Line one: import { useCrab } from 'react'. I don't have that Hook. I never had that Hook.",
88: "Work out which is bigger: 9.11 or 9.9.",
89: "Give yourself 2 stacks of rate limit.",
90: "Compilation finished. Forty minutes gone.",
91: "Compile Insight",
92: "Edit",
93: "Endofunctor",
94: "Gain {block} Block, +{per} for every junk card generated this battle - already counted.",
95: "When you gain Block, allies gain half as much.",
96: "Autocomplete writes functions, not architecture.",
97: "Something moved behind the warning line, then shrank back. It seems it didn't want to see you.",
98: "Move aside - I'll center you. This'll work for sure.",
99: "Ask any question",
100: "Check the last line for errors before speaking.",
101: "Load Balancing",
102: "Overclock.rs",
103: "Still at 1 HP - no hit can bring it down.",
104: "Each Skill card played this turn: lose 2 HP.",
105: "Leaves after this turn.",
106: "What is this? Section 3.2, '1+2 Compute Core State Machine Self-Check and Smoke Verification Spec'.",
107: "Browse Shop",
108: "Retry",
109: "Access-Control Fallback.rs",
110: "Noise-Cancelling Headphones",
111: "Upgrade a random card.",
112: "Kept alive by OpenAI.",
113: "One twelve-year-old codebase feeds the whole family. Nobody dares touch it.",
114: "The priciest SubAgent sent by the Fei Ba Fen crab. Thinks long, hits hard.",
115: ", that is to say",
}

out = {}
missing = []
for item in src:
    i = item["i"]
    zh = item["zh"]
    if i not in EN:
        missing.append(i)
        continue
    out[zh] = EN[i]

# validation
errs = []
if len(out) != len(src):
    errs.append("count mismatch: %d vs %d" % (len(out), len(src)))
if missing:
    errs.append("missing indices: %s" % missing)

PH = re.compile(r"\{[A-Za-z0-9_]+\}")
for item in src:
    zh = item["zh"]
    en = out.get(zh)
    if en is None:
        continue
    a = sorted(PH.findall(zh))
    b = sorted(PH.findall(en))
    if a != b:
        errs.append("placeholder mismatch i=%d zh=%s en=%s" % (item["i"], a, b))
    if not isinstance(en, str) or not en.strip():
        errs.append("empty value i=%d" % item["i"])

with open(os.path.join(BASE, "en_16.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
    f.write("\n")

print("src=%d written=%d missing=%d" % (len(src), len(out), len(missing)))
if errs:
    print("ERRORS:")
    for e in errs:
        print("  " + e)
    sys.exit(1)
print("OK")