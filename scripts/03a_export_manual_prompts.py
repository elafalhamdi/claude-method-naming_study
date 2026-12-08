#!/usr/bin/env python3
"""
Manual route (no API key): write the 90 prompts as text files to paste into claude.ai.
Output: manual/prompts_all.txt and manual/prompts_person1..5.txt (18 prompts each) + manual/answers_template.txt
Rule: use a NEW chat for EVERY prompt. Paste the whole block between the lines, copy Claude's full reply back.
"""
import os

from common import ROOT, load_jsonl
from prompts import STRATEGIES, build

data = load_jsonl(ROOT / "dataset" / "dataset.jsonl")
shots = {l: [s for s in load_jsonl(ROOT / "dataset" / "fewshot.jsonl") if s["language"] == l][:3] for l in ("java", "python")}
out = ROOT / "manual"
os.makedirs(out, exist_ok=True)
blocks, tmpl = [], []
for m in data:
    for s in STRATEGIES:
        sysm, user = build(s, m["language"], m["masked_code"], shots[m["language"]])
        blocks.append((m["id"], s, f"{sysm}\n\n{user}"))
        tmpl.append(f"### {m['id']} | {s}\n\n")


def fmt(i, b):
    return f"{'=' * 70}\nPROMPT {i} of 90  -  {b[0]} | {b[1]}   (NEW CHAT, paste everything below the line)\n{'-' * 70}\n{b[2]}\n\n"


PH = "(PASTE CLAUDE'S REPLY HERE, replacing this line)"
combined = "".join(fmt(i + 1, b) + f"### {b[0]} | {b[1]}\n{PH}\n\n" for i, b in enumerate(blocks))
(out / "STEP1_prompts_and_answers.txt").write_text(combined, encoding="utf-8")
(out / "prompts_all.txt").write_text("".join(fmt(i + 1, b) for i, b in enumerate(blocks)), encoding="utf-8")
for p in range(5):
    chunk = list(enumerate(blocks))[p * 18:(p + 1) * 18]
    (out / f"prompts_person{p + 1}.txt").write_text("".join(fmt(i + 1, b) for i, b in chunk), encoding="utf-8")
(out / "answers_template.txt").write_text("".join(tmpl), encoding="utf-8")
print("written to", out)
