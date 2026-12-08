#!/usr/bin/env python3
"""Manual AI-judge route (ChatGPT, no API key). Writes manual/JUDGE_prompts.txt: 30 prompts, one per method, to paste in
30 NEW chats. Needs results/candidates.json (step 04)."""
import json

from common import ROOT, load_jsonl
from importlib import import_module

PROMPT = import_module("06_ai_judge").PROMPT
data = load_jsonl(ROOT / "dataset" / "dataset.jsonl")
cands = json.load(open(ROOT / "results" / "candidates.json"))
out = []
for i, m in enumerate(data, 1):
    names = "\n".join(f"{c['label']}: {c['name']}" for c in cands[m["id"]])
    p = PROMPT.format(lang=m["language"].title(), fence=m["language"], code=m["masked_code"], names=names)
    out.append(f"===== JUDGE PROMPT {i} ({m['id']}) =====\n\n{p.strip()}\n\n\n")
(ROOT / "manual").mkdir(exist_ok=True)
(ROOT / "manual" / "JUDGE_prompts.txt").write_text("".join(out), encoding="utf-8")
print("written manual/JUDGE_prompts.txt with", len(out), "prompts")
