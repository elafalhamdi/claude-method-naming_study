#!/usr/bin/env python3
"""
Live demo for the presentation: name ONE method with the three strategies and compare with the original.
    python3 demo.py M07           # uses the saved results (no API call, works offline)
    python3 demo.py M07 --live    # calls Claude live (needs ANTHROPIC_API_KEY)
"""
import sys

from common import ROOT, extract_name, load_jsonl
from prompts import STRATEGIES, build

mid = sys.argv[1] if len(sys.argv) > 1 else "M01"
live = "--live" in sys.argv
data = {m["id"]: m for m in load_jsonl(ROOT / "dataset" / "dataset.jsonl")}
m = data[mid]
print(f"=== {mid} ({m['language']}) from {m['repository']}  lines {m['lines']}\n")
print(m["masked_code"], "\n")
saved = {(r["id"], r["strategy"]): r for r in load_jsonl(ROOT / "results" / "claude_raw.jsonl") if r["run"] == 0} \
    if not live else {}
shots = [s for s in load_jsonl(ROOT / "dataset" / "fewshot.jsonl") if s["language"] == m["language"]][:3]
if live:
    import anthropic
    client = anthropic.Anthropic()
for s in STRATEGIES:
    if live:
        sysm, user = build(s, m["language"], m["masked_code"], shots)
        r = client.messages.create(model="claude-sonnet-5-5", max_tokens=300, temperature=0, system=sysm,
                                   messages=[{"role": "user", "content": user}])
        name = extract_name("".join(b.text for b in r.content if b.type == "text"), m["language"])
    else:
        name = saved[(mid, s)]["suggested_name"]
    print(f"{s:22s} -> {name}")
print(f"{'ORIGINAL':22s} -> {m['original_name']}")
