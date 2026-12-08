#!/usr/bin/env python3
"""
Manual route: turn the answers pasted from claude.ai into results/claude_raw.jsonl (same format as 03_run_claude.py).
Usage: python3 03b_import_manual.py results/manual_answers.txt "Claude Sonnet 5.5 (claude.ai, as shown in the app)"
answers file format:   ### M01 | zero_shot
                       <Claude's full reply>
"""
import csv
import datetime as dt
import json
import re
import sys

from common import ROOT, extract_name, load_jsonl
from prompts import STRATEGIES, build

path, model = sys.argv[1], sys.argv[2]
text = open(path, encoding="utf-8").read()
parts = re.split(r"(?m)^###\s*(M\d\d)\s*\|\s*(\w+)\s*$", text)
data = {m["id"]: m for m in load_jsonl(ROOT / "dataset" / "dataset.jsonl")}
shots = {l: [s for s in load_jsonl(ROOT / "dataset" / "fewshot.jsonl") if s["language"] == l][:3] for l in ("java", "python")}
recs, missing = [], []
got = {}
for i in range(1, len(parts), 3):
    body = re.split(r"(?m)^={20,}\s*$", parts[i + 2])[0].strip()   # stop where the next prompt block starts
    if body.startswith("(PASTE CLAUDE"):
        body = ""
    got[(parts[i], parts[i + 1])] = body
for mid, m in data.items():
    for s in STRATEGIES:
        ans = got.get((mid, s), "")
        if not ans:
            missing.append((mid, s))
            continue
        sysm, user = build(s, m["language"], m["masked_code"], shots[m["language"]])
        recs.append(dict(id=mid, language=m["language"], strategy=s, run=0, model=model, temperature="default (not controllable in claude.ai)",
                         date=dt.date.today().isoformat(), response_id="manual", usage={}, system=sysm, prompt=user,
                         raw_answer=ans, suggested_name=extract_name(ans, m["language"]), mock=False))
if missing:
    print("MISSING answers for:", missing)
    sys.exit(1)
(ROOT / "results").mkdir(exist_ok=True)
with open(ROOT / "results" / "claude_raw.jsonl", "w", encoding="utf-8") as fh:
    for r in recs:
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")
with open(ROOT / "results" / "claude_names.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["id", "language", "strategy", "suggested_name"])
    for r in recs:
        w.writerow([r["id"], r["language"], r["strategy"], r["suggested_name"]])
empty = [r["id"] + "/" + r["strategy"] for r in recs if not r["suggested_name"]]
print("imported", len(recs), "answers; names that could not be extracted:", empty or "none")
