#!/usr/bin/env python3
"""Manual AI-judge route: import ChatGPT's JSON replies.
Usage: python3 06b_import_judge.py results/judge_answers.txt "ChatGPT <model name shown in the app>"
File format: blocks starting with a line  'JUDGE PROMPT n'  or '### M01' followed by ChatGPT's reply (JSON, code fences allowed)."""
import csv
import json
import re
import sys

from common import ROOT, load_jsonl

path, model = sys.argv[1], sys.argv[2]
text = open(path, encoding="utf-8").read()
data = load_jsonl(ROOT / "dataset" / "dataset.jsonl")
cands = json.load(open(ROOT / "results" / "candidates.json"))
parts = re.split(r"(?mi)^[ \t=#]*JUDGE PROMPT (\d+)[^\n]*$|^[ \t#]*(M\d\d)[ \t]*$", text)
got = {}
# re.split with two groups returns [pre, g1, g2, body, ...]
for i in range(1, len(parts), 3):
    key = data[int(parts[i]) - 1]["id"] if parts[i] else parts[i + 1]
    got[key] = parts[i + 2]
rows, raw, bad = [], [], []
for m in data:
    body = got.get(m["id"])
    if not body:
        bad.append((m["id"], "missing")); continue
    mm = re.search(r"\{.*\}", body, re.S)
    try:
        ratings = json.loads(mm.group(0))["ratings"]
        for c in cands[m["id"]]:
            r = ratings[c["label"]]
            vals = [int(r["clarity"]), int(r["purpose"]), int(r["accuracy"])]
            assert all(1 <= v <= 5 for v in vals)
            rows.append([m["id"], c["label"], *vals])
        raw.append({"id": m["id"], "model_used": model, "answer": body.strip()})
    except Exception as e:
        bad.append((m["id"], f"unreadable: {type(e).__name__}"))
if bad:
    print("PROBLEMS:", bad); sys.exit(1)
with open(ROOT / "results" / "judge_ratings.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["id", "label", "clarity", "purpose", "accuracy"]); w.writerows(rows)
with open(ROOT / "results" / "judge_raw.jsonl", "w", encoding="utf-8") as fh:
    for r in raw:
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")
print("imported ratings for", len(raw), "methods;", len(rows), "name ratings; judge:", model)
