#!/usr/bin/env python3
"""Merge similarity_output.csv (computed in Colab with all-MiniLM-L6-v2) into results/metrics.csv.
Usage: python3 07b_merge_similarity.py path/to/similarity_output.csv"""
import csv
import sys

from common import ROOT, load_jsonl, normalise

sim = {(r["id"], r["strategy"]): float(r["similarity"]) for r in csv.DictReader(open(sys.argv[1]))}
data = {m["id"]: m for m in load_jsonl(ROOT / "dataset" / "dataset.jsonl")}
rows = list(csv.DictReader(open(ROOT / "results" / "claude_names.csv")))
with open(ROOT / "results" / "metrics.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["id", "language", "strategy", "original", "suggested", "exact_match", "similarity", "hit_0.7", "embedder"])
    for r in rows:
        o = data[r["id"]]["original_name"]
        s = sim[(r["id"], r["strategy"])]
        em = int(normalise(o) == normalise(r["suggested_name"]) and bool(r["suggested_name"]))
        w.writerow([r["id"], r["language"], r["strategy"], o, r["suggested_name"], em, round(s, 4), int(s >= 0.7), "all-MiniLM-L6-v2"])
print("metrics.csv written:", len(rows), "rows")
