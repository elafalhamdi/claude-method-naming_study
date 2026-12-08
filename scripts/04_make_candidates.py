#!/usr/bin/env python3
"""
Step 4: build the blind candidate sets used by BOTH the human survey and the AI judge.
For every method: the original name + the (distinct) names Claude suggested with the three strategies,
shuffled with a fixed seed and labelled A, B, C, D. The key is written to a separate file.

Outputs: results/candidates.json (blind: labels + names, no sources)
         results/candidate_key.csv (label -> source; keep AWAY from raters)
         survey/survey_methods.csv (the 20 methods shown to humans: 10 Java + 10 Python, seeded)
"""
import csv
import json
import random
import sys

from common import ROOT, load_jsonl

SEED = 20260
data = load_jsonl(ROOT / "dataset" / "dataset.jsonl")
names = {}
for r in load_jsonl(ROOT / "results" / "claude_raw.jsonl"):
    if r["run"] == 0:
        names[(r["id"], r["strategy"])] = r["suggested_name"]

rnd = random.Random(SEED)
cands, key = {}, []
for m in data:
    pool = {}  # name -> list of sources
    pool.setdefault(m["original_name"], []).append("original")
    for s in ("zero_shot", "few_shot", "summarise_then_name"):
        n = names.get((m["id"], s), "")
        if n:
            pool.setdefault(n, []).append(s)
    items = list(pool.items())
    rnd.shuffle(items)
    cands[m["id"]] = []
    for label, (n, src) in zip("ABCD", items):
        cands[m["id"]].append({"label": label, "name": n})
        key.append([m["id"], label, n, "+".join(src)])

json.dump(cands, open(ROOT / "results" / "candidates.json", "w"), indent=1)
with open(ROOT / "results" / "candidate_key.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["id", "label", "name", "source"])
    w.writerows(key)

# the 20 survey methods: 10 Java + 10 Python
rs = random.Random(SEED + 1)
java = [m["id"] for m in data if m["language"] == "java"]
py = [m["id"] for m in data if m["language"] == "python"]
sel = sorted(rs.sample(java, 10) + rs.sample(py, 10))
with open(ROOT / "survey" / "survey_methods.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["id"])
    for i in sel:
        w.writerow([i])
print("candidate sets:", len(cands), " survey methods:", sel)
