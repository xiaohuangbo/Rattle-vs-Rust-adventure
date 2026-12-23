#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build en_11.json from chunk_11.json with a hand-written EN list (index-aligned)."""
import json
import re
import sys

BASE = "/home/xiaohuangbo/workspace/diaoxiedazuozhan_rattle/tools/i18n"

EN = [
    "// Next",
    "// Omitted here",
    "24h Change",
    "3 unconfirmed dependencies were mixed in as candidates.",
    "RIIR (rewrite everything in Rust)",
    "crab.exe is not responding",
    "if err != nil, just leave it alone.",
    "×{x}  Caught: {n}",
    "Handwritten Code Guide",
    "Written in one night. Nobody has ever looked at it.",
    "Go, rattle! Take out these old fossils!",
    "Not a Crab",
    "For this requirement, it ended up lugging around 1.2 GB.",
    "Nothing happens",
    "Today",
    "Right from the start, crab",
    "Read back from the hard drive",
    "Play Later",
    "Fake Rust Highlands",
    "The valuation is still there. The resistance got you back on your feet.",
    "You all reek of AI!",
    "You kept 1 HP",
    "You go first... how did you... actually go first...",
    "Draw 1 fewer card each turn, but gain 1 more compute.",
    "While you have 2 or more debuffs, attack cards cost 1 less.",
    "Play Again",
    "Iced Americano",
    "The fresh batch is gone. The next steamer is in 1.4.",
    "That undefined crab up front is a relative of mine. I wrapped a type around it, and it stopped misbehaving. Most of the time.",
    "Card Binder Pages",
    "Send",
    "Just a Shell Left",
    "Summon a SubAgent",
    "Um, I think it should be...",
    "Stack Trace",
    "Copy which one?",
    "Copy Card",
    "The shell was bought. Inside is a single line of fetch. It already raised three rounds.",
    "A halo above, auspicious clouds below. A fifth of the internet's misery passes by it.",
    "Weird. On my machine, you've already lost.",
    "Storage... space... insufficient...",
    "It seems to be stuck...",
    "Deal damage equal to your Block to all enemies. It is now {dmg}.",
    "And so, without quite knowing how, the crab walked onto the road of representing Rust and rewriting the whole world...",
    "If it crashes, someone will restart it. When the bill is due, nobody looks after it.",
    "This incident has been logged.",
    "Caught {n} so far",
    "Write me a very polite letter that insults all of them",
    "And freeze 2 units of boundary contract for the peer as well.",
    "Junk",
    "Launch Event",
    "Zhang Mengyuan",
    "Shove 2 Latent Bugs into your draw pile",
    "We are building general intelligence for the benefit of all mankind.",
    "We did it!",
    "I've been writing C++ for thirty years. I have seen memory leaks, I have seen wild pointers, but I have never seen code written like yours! This thing doesn't have any logic at all — my driver hit a segmentation fault on the third line!",
    "I just came to watch the fun...",
    "At the start of combat, all enemies gain 4 rewrite warnings.",
    "Defeat the Hook Addict Crab",
    "Block is drained first, then your shell. The shell does not reset at the start of the turn.",
    "Execute Plan",
    "Rewrite all of them! You decide how — I'll handle the forwarding.",
    "Copy the {copies} most expensive cards from your discard pile into your hand. The copies are temp cards and cost 0 this turn.",
    "Run it as-is.",
    "Pick a card and I'll compile it for you.",
    "Pick two cards you don't want, and I'll delete them for you. No meeting required.",
    "Your next {n} attacks hit a random enemy. If there is no other enemy, they hit you.",
    "Wrap Up",
    "Count the r's in strawberry: 3 or 2?",
    "Supply-Cut Crab",
    "New Livestream",
    "Self-Hosted",
    "Each artifact delivered in this iteration raises the entry threshold by 1.",
    "Gain 2 extra compute on the first turn of each combat.",
    "Not a single line of code has ever been reviewed.",
    "Is a sea urchin a crab after all?",
    "Clean Up Redundancy",
    "Ignite",
    "Priest Crab",
    "Cat",
    "Player HP",
    "Now the demo is over. Time to butcher you.",
    "Now, there is still more for you to rewrite.",
    "Set RUST_BACKTRACE=1 to see exactly how you lost",
    "Use the stamping press to upgrade one card.",
    "User90127",
    "Interface, SIL OFL 1.1",
    "Login failed. Please try again.",
    "Push straight to main",
    "To yourself.",
    "Line three says 'must make it explicit that 1+2=3 doesn't prove 1+3=4'. To prove it, my driver wrote its own stack straight through!",
    "Cardboard Box",
    "Finally coaxed the borrow checker to cooperate and printed one line of Hello World. Cheers!",
    "Give {riir} stacks of rewrite warning.",
    "Gain Block on yourself; it probably won't line up",
    "Keep Going",
    "It compiles. Compiling it again still won't make it any smaller.",
    "The boss watched the monitoring dashboard I vibes-coded, thought our tech was absolutely elite, and just gave me a promotion.",
    "Capsule Shop",
    "Leech.rs",
    "Completion becomes Generate: pick one of the cards you played recently and copy it into your hand as a temp card costing 0.",
    "Seen {n}, {left} to go.",
    "Rate-Limit You",
    "Please choose an item",
    "Back",
    "{n} more people",
    "There was supposed to be a crab here.",
    "High Beams",
    "After clearing it once, Endless Mode and Hard Mode will be added to new adventures.",
    "Deal {dmg} damage. Each hit taken during the last enemy turn adds {per} damage.",
    "That index... I've been adding it for three years... and the ticket still isn't approved...",
    "Then why don't you turn it off?",
    "Rewrite Everything.rs",
    "Not enough coins",
    "So sorry!",
    "So sorry, you're right, it is a sea urchin. It does support generics, though.",
    "Damn! He actually walked away on his own!",
]

with open(f"{BASE}/chunk_11.json", encoding="utf-8") as f:
    chunk = json.load(f)

chunk.sort(key=lambda e: e["i"])

if len(EN) != len(chunk):
    print(f"FATAL: EN list has {len(EN)} entries, chunk has {len(chunk)}", file=sys.stderr)
    sys.exit(1)

out = {}
problems = []
for i, entry in enumerate(chunk):
    zh = entry["zh"]
    en = EN[i]
    if not isinstance(en, str) or not en:
        problems.append(f"i={i} empty/non-string EN")
    if zh in out:
        problems.append(f"i={i} duplicate zh key: {zh!r}")
    out[zh] = en
    # placeholder check
    zh_ph = sorted(re.findall(r"\{[^{}\s]+\}", zh))
    en_ph = sorted(re.findall(r"\{[^{}\s]+\}", en))
    if zh_ph != en_ph:
        problems.append(f"i={i} placeholder mismatch {zh_ph} vs {en_ph} :: {zh!r} -> {en!r}")
    # html tag check
    zh_tags = sorted(re.findall(r"</?[a-zA-Z][^>]*>", zh))
    en_tags = sorted(re.findall(r"</?[a-zA-Z][^>]*>", en))
    if zh_tags != en_tags:
        problems.append(f"i={i} tag mismatch {zh_tags} vs {en_tags} :: {zh!r}")
    # markdown/code token check
    for tok in ("`", "**", "\\n", "$"):
        if zh.count(tok) != en.count(tok):
            problems.append(f"i={i} token {tok!r} count {zh.count(tok)} vs {en.count(tok)} :: {zh!r} -> {en!r}")

with open(f"{BASE}/en_11.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
    f.write("\n")

print(f"written={len(out)} expected={len(chunk)}")
for p in problems:
    print("PROBLEM:", p)