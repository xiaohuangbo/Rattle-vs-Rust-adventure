# -*- coding: utf-8 -*-
"""Validate en_18.json against chunk_18.json."""
import io, json, os, re, sys

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "chunk_18.json")
OUT = os.path.join(BASE, "en_18.json")

fails = []

src_raw = io.open(SRC, encoding="utf-8").read()
items = json.loads(src_raw)

out_raw = io.open(OUT, encoding="utf-8").read()
if out_raw.lstrip().startswith("```"):
    fails.append("output contains markdown code fence")
if "//" in out_raw.split("\n")[0]:
    fails.append("output first line looks like a comment")
try:
    out = json.loads(out_raw)
except Exception as e:
    fails.append("output is not valid JSON: %s" % e)
    out = {}

print("== 1. JSON valid ==")
print("parsed OK, top-level type:", type(out).__name__)

print("== 2. counts ==")
print("input items:", len(items), "| output entries:", len(out))
if len(items) != len(out):
    fails.append("count mismatch: %d vs %d" % (len(items), len(out)))

print("== 3. coverage / byte-exact keys ==")
missing = []
for it in items:
    zh = it["zh"]
    if zh not in out:
        missing.append(zh)
extra = [k for k in out if k not in {it["zh"] for it in items}]
print("missing:", len(missing), "| extra keys:", len(extra))
for m in missing:
    print("  MISSING:", repr(m))
for e in extra:
    print("  EXTRA:", repr(e))
if missing:
    fails.append("missing=%d" % len(missing))
if extra:
    fails.append("extra keys=%d" % len(extra))

print("== 4. all values are strings ==")
nonstr = [k for k, v in out.items() if not isinstance(v, str)]
print("non-string values:", len(nonstr))
if nonstr:
    fails.append("non-string values=%d" % len(nonstr))

print("== 5. residual CJK in values ==")
cjk = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\u3040-\u30ff\uac00-\ud7af]")
pathish = re.compile(r"\.rs$|\.patch$|\.json$|\.py$|\.js$|\.md$")
bad = []
for k, v in out.items():
    if cjk.search(v):
        bad.append((k, v))
print("values with residual CJK:", len(bad))
for k, v in bad:
    print("  ", repr(k), "->", repr(v))
if bad:
    fails.append("residual CJK=%d" % len(bad))

print("== 6. placeholder set equality ==")
ph = re.compile(r"\{[^{}\s]+\}")
ph_bad = []
for it in items:
    zh = it["zh"]
    v = out.get(zh)
    if v is None:
        continue
    a, b = sorted(ph.findall(zh)), sorted(ph.findall(v))
    if a != b:
        ph_bad.append((zh, a, b))
print("placeholder mismatches:", len(ph_bad))
for zh, a, b in ph_bad:
    print("  ", repr(zh), "src", a, "en", b)
if ph_bad:
    fails.append("placeholder mismatch=%d" % len(ph_bad))

print("== 7. HTML tags preserved ==")
tag = re.compile(r"</?[a-zA-Z][^<>]*>")
tag_bad = []
for it in items:
    zh = it["zh"]
    v = out.get(zh)
    if v is None:
        continue
    if sorted(tag.findall(zh)) != sorted(tag.findall(v)):
        tag_bad.append((zh, tag.findall(zh), tag.findall(v)))
print("tag mismatches:", len(tag_bad))
for zh, a, b in tag_bad:
    print("  ", repr(zh), "src", a, "en", b)
if tag_bad:
    fails.append("tag mismatch=%d" % len(tag_bad))

print("== 8. code markers / indentation preserved ==")
mk_bad = []
for it in items:
    zh = it["zh"]
    v = out.get(zh)
    if v is None:
        continue
    if zh.startswith(" ") != v.startswith(" "):
        mk_bad.append(("leading-space", zh, v))
    for mark in ("//", "`", "\\n"):
        if (mark in zh) != (mark in v):
            mk_bad.append((mark, zh, v))
print("marker mismatches:", len(mk_bad))
for m in mk_bad:
    print("  ", m)
if mk_bad:
    fails.append("marker mismatch=%d" % len(mk_bad))

print("== 9. no em dash / fullwidth punctuation in values ==")
punct = re.compile(r"[\u2014\u2013\uff01\uff1f\uff0c\u3002\u3001\uff1b\uff1a\u201c\u201d\u2018\u2019\uff08\uff09\u300c\u300d\u2026]")
p_bad = [(k, v) for k, v in out.items() if punct.search(v)]
print("values with em dash / fullwidth punctuation:", len(p_bad))
for k, v in p_bad:
    print("  ", repr(k), "->", repr(v))
if p_bad:
    fails.append("bad punctuation=%d" % len(p_bad))

print("== 10. glossary terms ==")
terms = {
    "\u87f9": "crab", "\u91cd\u5199": "rewrite",
    "\u96f6\u6210\u672c\u62bd\u8c61": "zero-cost abstraction",
    "\u501f\u7528\u68c0\u67e5\u5668": "borrow checker",
    "\u62a4\u76fe": "Block", "\u50b2\u6162": "Arrogance",
    "\u5220\u724c": "Remove", "\u5347\u7ea7": "upgrade",
    "\u4f9d\u8d56\u5305": "dependency package",
    "\u5185\u5b58\u5b89\u5168\u5940\u575b": "Memory Safety Altar",
    "\u4fe1\u5f92": "believer", "\u4e0a\u7ebf": "ship it",
    "\u4e3b\u64ad\u6a21\u5f0f": "Streamer Mode",
    "\u767d\u65d7": "plain white flag",
}
hits = 0
for k, v in out.items():
    for zh_t, en_t in terms.items():
        if zh_t in k:
            hits += 1
            if en_t.lower() not in v.lower():
                print("  TERM CHECK:", repr(k), "contains", zh_t, "-> expect", en_t, "| got", repr(v))
print("source entries containing a glossary term:", hits)

print()
if fails:
    print("RESULT: FAIL")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("RESULT: PASS (valid JSON, count match, missing=0, no residual CJK, placeholders/tags/markers preserved)")
print("written:", len(out), "missing:", len(missing))