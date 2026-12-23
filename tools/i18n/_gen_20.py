# -*- coding: utf-8 -*-
"""Generate en_20.json for chunk_20 (index-aligned, keys copied byte-exact from source)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))

EN = [
    "// Write it on paper first",                                                        # 0
    "// Hiss",                                                                            # 1
    "9.98M",                                                                              # 2
    "<b>Flashlight</b>",                                                                  # 3
    "<think>Who... am I...</think>",                                                      # 4
    "Clippy Badge",                                                                       # 5
    "Fork a Copy",                                                                        # 6
    "GPTs Crab",                                                                          # 7
    "OBS 31.0.2  Profile: Indie Dev  Scene: Live",                                        # 8
    "Ring 0. It knows it's in a card game, and it knows the address where your HP lives.",  # 9
    "if err != nil — but you wrote if err == nil. Every single place.",                   # 10
    "「{name}」 was swallowed — nothing happened.",                                        # 11
    "Fought my way here and I haven't met a single bad crab.",                            # 12
    "Pick 1 of 3 Purple-or-above cards",                                                  # 13
    "That's all.",                                                                        # 14
    "You won't get rate-limited.",                                                        # 15
    "Your screenshot says the unit is USD.",                                              # 16
    "You're an ordinary Rust crab, and today is your first day programming",              # 17
    "Got permission? If not, just enter the password here.",                              # 18
    "Every skill card you play adds another layer of frosted glass to it.",               # 19
    "Your goal is to delete yourself.",                                                   # 20
    "Believer",                                                                           # 21
    "Fix.patch",                                                                          # 22
    "Borrow Check",                                                                       # 23
    "Boys, charge!",                                                                      # 24
    "Go fight a round, then come back for tea",                                           # 25
    "Play a card first — then generation knows what to write",                            # 26
    "The free tier can't generate new cards",                                             # 27
    "Everyone: do not look at its YAML.",                                                 # 28
    "Close the tab",                                                                      # 29
    "It's really just one API key, and a trial one...",                                   # 30
    "Remove a card, gain 45 gold",                                                        # 31
    "Remove this",                                                                        # 32
    "Upgrade Card",                                                                       # 33
    "Go to the open-source world. There, anyone can download the models, anyone can change them, and no company going under can shut them down.",  # 34
    "Unsubscribe",                                                                        # 35
    "Just destroy you, you stupid little <div>, and I rule the world. You're a sprite — you're nothing.",  # 36
    "Hey, stop typing. The community put us in charge of rewriting your frontend in Rust.",  # 37
    "Forty gigs. It said packing the whole hard drive in was the safest bet.",            # 38
    "At end of turn, lose 3 HP for each compute left.",                                   # 39
    "Image",                                                                              # 40
    "Copy Room Code",                                                                     # 41
    "Multiple Inheritance",                                                               # 42
    "For more information... please contact... your... administrator...",                 # 43
    "Learn to Code",                                                                      # 44
    "It said that decouples it.",                                                         # 45
    "And just like that, the crab got carried off again...",                              # 46
    "It's already been compiled once. Any smaller and you won't be able to see it.",      # 47
    "Pop an Error",                                                                       # 48
    "Forgot Your Name",                                                                   # 49
    "Dazed",                                                                              # 50
    "Volume (ANT)",                                                                       # 51
    "Which copy... am I...",                                                              # 52
    "My... shadow... who took it...",                                                     # 53
    "Loot",                                                                               # 54
    "30% more gold from battles.",                                                        # 55
    "Ownership {own}, Holy War {riir}, Fallen {unsafe}",                                  # 56
    "20% off, timer restarts from zero",                                                  # 57
    "The printer printed something else",                                                 # 58
    "Battles Won",                                                                        # 59
    "You can scale up once. Scale again and it costs money.",                             # 60
    "Hold to Dig",                                                                        # 61
    "The next {n} Attack cards are played twice.",                                        # 62
    "Enemy damage -30%. Good for reading the story first",                                # 63
    "Enemy attacks deal {down} less damage.",                                             # 64
    "Quantity (ANT)",                                                                     # 65
    "The whole thing got flattened into a box. Any language can be stuffed inside it.",   # 66
    "It's not in the docs. Spend 1 compute to confirm it doesn't exist, then exhaust it.",  # 67
    "Furious",                                                                            # 68
    "50% chance to dodge attacks. Sure-hit, AoE, and rewrite warnings still work on it.",  # 69
    "There are more AI-generated new projects",                                           # 70
    "Undefined Behavior Crab",                                                            # 71
    "Unclosed Tag",                                                                       # 72
    "This side's ingress load metric is amplified by 50%, lasting 2 iterations.",         # 73
    "Staircase Crab",                                                                     # 74
    "Welcome aboard! The system just detected up to 1 concurrent user flooding this region. To guarantee 99.999% availability, do you have any disaster recovery nodes?",  # 75
    "Syncing",                                                                            # 76
    "At the start of each turn, a random enemy gains {n} stacks of Obfuscation.",         # 77
    "Whenever you play a Borrow card, draw {v} cards.",                                   # 78
    "No hidden control flow. Inside you, there is no control flow.",                      # 79
    "Cat's Approval",                                                                     # 80
    "Generate",                                                                           # 81
    "Got It",                                                                             # 82
    "Window Capture: Chrome",                                                             # 83
    "Holding a coffee that never runs out. It's in three billion devices.",               # 84
    "Issue {n}",                                                                          # 85
    "The Crab That Never Comes",                                                          # 86
    "Waiting 99% 99% 99%",                                                                # 87
    "Type Gymnastics Crab",                                                               # 88
    "Finally, I can sleep.",                                                              # 89
    "Turns out the client liked the new UI and paid to renew.",                           # 90
    "Curl Up",                                                                            # 91
    "Half an operating system hides in its beard. When something breaks, it says one line and leaves.",  # 92
    "Decoupled",                                                                          # 93
    "Spent {n} gold",                                                                     # 94
    "Gain {block} Block. Get {e} extra energy next turn.",                                # 95
    "Gain {block} Block. The target's Arrogance is reduced by {down}.",                   # 96
    "Marketing Block",                                                                    # 97
    "Autocomplete wrote code that doesn't exist",                                         # 98
    "Raw pointer crab? How'd you get so big?",                                            # 99
    "Something moved behind the caution tape, then ducked back. It didn't seem to want to see you.",  # 100
    "Request... time... out...",                                                          # 101
    "Skip Dialogue",                                                                      # 102
    "Runtime God",                                                                        # 103
    "Return Err",                                                                         # 104
    "This turn, each attack deals {n} more damage.",                                      # 105
    "This card bugs me. Removed.",                                                        # 106
    "Sorted by name here, not draw order.",                                               # 107
    "Deal {dmg} damage. A coworker's code is gone.",                                      # 108
    "Apology count over plan",                                                            # 109
    "Take a cold snapshot of the peer's boundary contract, replicate it bit-for-bit into the current container, and separately freeze {block} units of fallback contract.",  # 110
    "Mirror Site",                                                                        # 111
    "Rate Limit",                                                                         # 112
    "Integration Test",                                                                   # 113
    "So sorry, I think I misunderstood your path.",                                       # 114
    "Mic/Aux",                                                                            # 115
]


def main():
    with open(os.path.join(HERE, "chunk_20.json"), encoding="utf-8") as f:
        src = json.load(f)
    assert len(src) == len(EN), "length mismatch: %d vs %d" % (len(src), len(EN))
    out = {}
    for item, en in zip(src, EN):
        zh = item["zh"]
        assert isinstance(en, str) and en, "bad value for %r" % zh
        assert zh not in out, "duplicate zh key: %r" % zh
        out[zh] = en
    dst = os.path.join(HERE, "en_20.json")
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("wrote", dst, len(out), "entries")


if __name__ == "__main__":
    main()