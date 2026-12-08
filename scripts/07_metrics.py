#!/usr/bin/env python3
"""
Step 7: automatic metrics for every (method, strategy): exact match (case/separator-insensitive) and cosine similarity
of sentence embeddings (all-MiniLM-L6-v2) between the original and the suggested name split into words;
hit = similarity >= 0.7. Output: results/metrics.csv
Needs:  pip install sentence-transformers   (downloads the model once)
"""
import argparse
import csv

from common import ROOT, load_jsonl, normalise, split_identifier

ap = argparse.ArgumentParser()
ap.add_argument("--lexical-fallback", action="store_true", help="TESTING ONLY: word-overlap instead of embeddings")
a = ap.parse_args()

data = {m["id"]: m for m in load_jsonl(ROOT / "dataset" / "dataset.jsonl")}
runs = [r for r in load_jsonl(ROOT / "results" / "claude_raw.jsonl") if r["run"] == 0]

pairs = [(" ".join(split_identifier(data[r["id"]]["original_name"])), " ".join(split_identifier(r["suggested_name"])))
         for r in runs]
if a.lexical_fallback:
    def sim(x, y):
        X, Y = set(x.split()), set(y.split())
        return len(X & Y) / len(X | Y) if X | Y else 0.0
    sims = [sim(x, y) for x, y in pairs]
    method = "lexical-fallback (TEST ONLY)"
else:
    from sentence_transformers import SentenceTransformer, util
    model = SentenceTransformer("all-MiniLM-L6-v2")
    ea = model.encode([p[0] for p in pairs], convert_to_tensor=True, normalize_embeddings=True)
    eb = model.encode([p[1] for p in pairs], convert_to_tensor=True, normalize_embeddings=True)
    sims = [float(util.cos_sim(ea[i], eb[i])) for i in range(len(pairs))]
    method = "all-MiniLM-L6-v2"

with open(ROOT / "results" / "metrics.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["id", "language", "strategy", "original", "suggested", "exact_match", "similarity", "hit_0.7", "embedder"])
    for r, s in zip(runs, sims):
        o = data[r["id"]]["original_name"]
        em = int(normalise(o) == normalise(r["suggested_name"]) and bool(r["suggested_name"]))
        w.writerow([r["id"], r["language"], r["strategy"], o, r["suggested_name"], em, round(s, 4), int(s >= 0.7), method])
print("metrics.csv written with", len(runs), "rows using", method)
