# -*- coding: utf-8 -*-
"""Build en_08.json from chunk_08.json.

Keys are taken verbatim from the source `zh` field (byte-identical), values come
from the EN list below, indexed by `i`. Order is preserved so the file diffs clean.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "chunk_08.json")
DST = os.path.join(HERE, "en_08.json")

EN = [
    # 0 N.parse.rows[14][1]  (fake BSOD banner)
    "!ubcrab.sys has stopped working",
    # 1 b.x_guard.code
    "// Same as above",
    # 2 tt.dk_brick.code
    "// Found on the ground",
    # 3 nt.Star  (card text)
    "A 0-cost temp card. When played, draw 1 card.",
    # 4 rt.zb_wrapper.open[1]  (mojibake joke)
    "200 OK 200 OK 200 \u00ef\u00bf\u00bd\u00ef\u00bf\u00bd",
    # 5 N.hot.list[1][1]
    "23.01M",
    # 6 et.evac.end[2][1]
    "After the AI vanished, I could do nothing. Couldn't write code, couldn't fix bugs, couldn't even find the way out.",
    # 7 I.bannerAgain
    "RIIR (rewrite it in Rust again)",
    # 8 D9.scenes.h_react_after[4][1]
    "...I looked. It's really deleted.",
    # 9 et.babble.tail[0]
    "...Wait, that's not right.",
    # 10 N.boss.cplusplus.before[3][1]
    "...Let me just look at your code. Driver: read its logic.",
    # 11 N.boss.kubernetes.before[6][1]
    "\"If validation fails, immediately trigger the gate circuit breaker and degrade back to the manual finger-counting fallback plan.\" You wrote four thousand words to compute 1+2?",
    # 12 b.transmute.text
    "Turn a card in hand into a random Epic or Legendary card. It costs 0 this turn.",
    # 13 P.three
    "Three in a row!",
    # 14 ae.stable.after.refuse
    "See you in two years.",
    # 15 Te.debtDraw
    "Two latent Bugs got shuffled into your draw pile",
    # 16 N.spec.filler[9]
    "Shipping with known bugs is strictly forbidden.",
    # 17 N.chat.history[9]  (typo joke, keep it)
    "Why Wrold",
    # 18 F.peek.buy
    "Buy",
    # 19 D.chair[0]
    "Ergonomic chair",
    # 20 D.one_index[0]
    "1-indexed array",
    # 21 rt.indie.moves.course[0]
    "Paid course",
    # 22 rt.ultraman.moves.raise[1]
    "Valuation up 15%, +2 Hype",
    # 23 $7.ultra[1]
    "The valuation survived. The resistance picked you back up.",
    # 24 y.vuejs.open  (two-way binding pun)
    "You move, I move. You add, I add. That's two-way binding.",
    # 25 ae.stable.say
    "There's a card in your deck that's too new. I'll swap it for a stable one. Stable means the card is gone.",
    # 26 N.open.bsod
    "Your pig has run into a problem. We won't collect any information. There's too much of it.",
    # 27 l.react_before.lines[2][1]
    "Did your mom die? Your breathing changed the air humidity, which triggered a props update on the top-level component! Now the entire game has to re-render! Do you know how painful it is to drop a frame?!",
    # 28 Z7.ultraman_before.lines[2][1]
    "You son of a\u2014 how many people did you put out of a job?",
    # 29 y.linux.moves.mod
    "Kernel module",
    # 30 rt.sonnet.moves.code
    "Write code",
    # 31 ue.projectRows.divs[0]
    "The div on the page at that moment",
    # 32 tt.dk_bandage.text
    "Bandage a bite on your hand. Gain {block} Block.",
    # 33 kl.t_rock[0]
    "Monolith",
    # 34 et.gates.madindie
    "To the Wrapper Wasteland",
    # 35 h.thorns
    "Thorns",
    # 36 N.bill.cantCancel
    "The cancel button is on menu layer 14. Contact customer service on a business day.",
    # 37 rt.indie.moves.trial[1]
    "Call in two free crabs",
    # 38 b.leakmem.text
    "If it's still in your hand at end of turn, you lose 2 HP.",
    # 39 we.rest[1]
    "Restore half your HP",
    # 40 P.service[0]
    "Online support",
    # 41 O.go[0]
    "Mole Crab",
    # 42 ae.wait.say
    "Sit down, wait with me. He said he'd come today.",
    # 43 ge.box[1]
    "AI-powered, ten times faster than the original",
    # 44 F.bench.copy.done
    "One more: {names}",
    # 45 Z7.k8s_before.lines[2][1]
    "Bro, including you there are only {m} services total. Can't you just buy a lightweight cloud server for thirty bucks a month and run them?",
    # 46 N.slopNames[6]  (filename)
    "Contract_of_Contracts.rs",
    # 47 l.omega_rally_end[3][1]
    "Fine. Give it to me. All of it.",
    # 48 ae.wait.options[1][1]
    "It gives you its seat. Restore 12 HP.",
    # 49 y.javascript.trait[1]
    "Its intent shows as undefined. You only find out the number when it hits.",
    # 50 ae.oneline.options[1][1]
    "It explained. You gain 30 gold in compensation.",
    # 51 N.death[1]
    "It said this code couldn't panic.",
    # 52 N.asks.x_scale[1][1]  (filename)
    "scheduled_task.yaml",
    # 53 N.intro.lines[10][1]
    "And so, Zhu copied everything over and set off down a rewrite road he couldn't even read himself.",
    # 54 A.bash[0]
    "Paid to Quit",
    # 55 Se.menu[7]
    "Help",
    # 56 st.cite[0]
    "Hallucination Crab",
    # 57 rt.viberust.moves.push[1]
    "Permanently add a latent Bug to your deck",
    # 58 se.repos[11][3]
    "Three nanoseconds faster",
    # 59 u.wasm.first[0]
    "I can look like any language, just don't zoom in.",
    # 60 Z7.prologue.lines[1][1]
    "I'm unemployed. Generated webpages can now actually center and align things.",
    # 61 be.php.first[1]
    "I'll pull the stablest piece off mine for you. It's not fast, and it's not pretty, but it's never once broken.",
    # 62 N.open.php
    "My code ran for twelve years. Yours lasted twelve seconds.",
    # 63 M.gray[1]
    "All enemies gain an extra trait. Restore 6 more HP after each combat.",
    # 64 P.hurt
    "Prickly -{n}",
    # 65 P_.score.kills
    "Crabs defeated",
    # 66 et.babble.junk[3]
    "Translate this line into English and back",
    # 67 rt.agent.moves.report[1]
    "Block +15",
    # 68 l.ruins.lines[0][1]
    "Per doctrine, you rewrote the frontend swamp in Rust.",
    # 69 tt.inj_virus.name
    "Prompt Virus",
    # 70 Se.sources[1]
    "Webcam",
    # 71 rt.painter.moves.call[0]
    "Call for backup",
    # 72 P_.errors.name
    "Nickname must be 2 to 16 characters, using only letters, numbers, and underscores.",
    # 73 c.legal.tos
    "Terms of Service",
    # 74 N.spec.filler[1]
    "This iteration's scope is strictly converged on a single-point capability.",
    # 75 tt.ds_kick.text
    "Liang Wufeng kicks out, dealing {dmg} damage and applying {vuln} stacks of Vulnerable.",
    # 76 te.wrapped[1]
    "Gain Block at the start of each turn.",
    # 77 P.bet[1]
    "{n} gold per hook",
    # 78 h.revive[1]
    "Nobody knows why",
    # 79 N.hot.list[1][2]
    "Boiling",
    # 80 O.cloudflare[1]
    "Traffic's on me, good sir \u2014 have some tea first.",
    # 81 rt.opus.moves.think[0]
    "Deep Thinking",
    # 82 at.confuse[0]
    "Obfuscate",
    # 83 tt.s_open.text
    "Clear the hype; valuation drops {pct}%.",
    # 84 P.start
    "Click anywhere to start fishing",
    # 85 b.baozi.name
    "Hot Baozi",
    # 86 ct.indie_mad
    "Indie Dev Crab",
    # 87 d.pets[2]
    "The cat yawns. It doesn't care what language you use.",
    # 88 l.cpp_before.lines[4][1]
    "Now, let me show you my power.",
    # 89 P.miss[1]
    "Lifetime too short",
    # 90 N.passerby.ferris2[0]
    "Rust written by AI still counts as Rust! Whether it runs is up to you \u2014 I just retweet it.",
    # 91 l.ending[7][1]
    "Written in JavaScript.",
    # 92 N.intro.lines[6][1]
    "Can't read it. But it's long, so it must be impressive.",
    # 93 P_.kick.sure
    "Confirm kick",
    # 94 O.debian[1]
    "Stable-branch software is rock solid, because the authors retired.",
    # 95 h.ambushed[1]
    "Start turn 1 with an extra Alert SMS in hand",
    # 96 w.rare
    "Fine",
    # 97 F.wipeError
    "Asset loading failed",
    # 98 kl.p_pair[0]
    "Pair Programming",
    # 99 st.viberust[0]
    "Stitch Crab",
    # 100 l.encore.lines[8][1]
    "And it never stops! You rewrite one tile and it generates another right behind you, every one a different shape!",
    # 101 kl.t_cover[2]
    "Gain {block} Block. Damage your ally doesn't block this turn hits your Block first.",
    # 102 O.unsafe[0]
    "Raw Pointer Crab",
    # 103 ae.fund.options[1][0]
    "Make them pay",
    # 104 rt.painter.moves.expose[1]
    "Apply 1 stack of Vulnerable to you",
    # 105 O.elixir[1]
    "Let it crash. I'll restart it.",
    # 106 et.flinch
    "Flinch",
    # 107 ae.sudo.options[0][0]
    "Enter password",
    # 108 O.typescript[1]
    "This type infers to never. So does your life.",
    # 109 O.scala[1]
    "This code has six ways to write it. I know all six. You can't read any.",
    # 110 Te.citeHurt
    "Violated {name}",
    # 111 P_.errors.offline
    "Can't connect to the server.",
    # 112 kl.p_light[2]
    "Deal {dmg} damage and apply {vuln} stacks of Deprecation.",
    # 113 E.riir[0]
    "Rewrite Warning",
    # 114 N.asks.x_free[1][1]  (filename)
    "zero_cost_(paid).rs",
    # 115 b.zero_cost.name
    "Zero-Cost Abstraction",
    # 116 rt.zb_gradient.dead[0]
    "Color... all... #000000",
]


def main():
    with open(SRC, encoding="utf-8") as f:
        rows = json.load(f)

    assert len(rows) == len(EN), "count mismatch: src=%d en=%d" % (len(rows), len(EN))

    out = {}
    for row, en in zip(rows, EN):
        zh = row["zh"]
        assert isinstance(en, str) and en, "empty EN at i=%s" % row["i"]
        out[zh] = en

    assert len(out) == len(rows), "duplicate zh keys would drop entries"

    with open(DST, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    print("wrote %d entries -> %s" % (len(out), DST))


if __name__ == "__main__":
    main()