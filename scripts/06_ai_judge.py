#!/usr/bin/env python3
"""
Step 6: AI judge. Rates every candidate name of all 30 methods on clarity, purpose and accuracy (1-5), blind
(shuffled labels, no source information), temperature 0.

Usage:
    export OPENAI_API_KEY=sk-...
    python3 06_ai_judge.py                     # default judge model: gpt-4.1
    python3 06_ai_judge.py --model gpt-4.1-2025-04-14
NOTE: the plan named GPT-4.1. If that model is no longer available when you run this, pass the current OpenAI model
with --model and record the deviation in the report (the script logs the model that actually answered).
"""
import argparse
import csv
import json
import os
import sys
import time

from common import ROOT, load_jsonl

PROMPT = """You are an experienced software engineer reviewing method names.
Below is a {lang} method whose real name was hidden, followed by candidate names.
Rate EACH candidate name from 1 (very poor) to 5 (excellent) on three criteria:
- clarity: the name is easy to read and understand;
- purpose: the name expresses what the method is for;
- accuracy: the name is functionally correct, consistent with what the code really does.
Judge every name independently. Return ONLY JSON of the form
{{"ratings": {{"A": {{"clarity": 1-5, "purpose": 1-5, "accuracy": 1-5}}, ...}}}}

```{fence}
{code}
```

Candidate names:
{names}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gpt-4.1")
    ap.add_argument("--mock", action="store_true", help="TESTING ONLY")
    a = ap.parse_args()
    data = load_jsonl(ROOT / "dataset" / "dataset.jsonl")
    cands = json.load(open(ROOT / "results" / "candidates.json"))
    out_raw = ROOT / "results" / "judge_raw.jsonl"
    client = None
    if not a.mock:
        from openai import OpenAI
        client = OpenAI()
    rows = []
    with open(out_raw, "w", encoding="utf-8") as raw:
        for m in data:
            names = "\n".join(f"{c['label']}: {c['name']}" for c in cands[m["id"]])
            prompt = PROMPT.format(lang=m["language"].title(), fence=m["language"], code=m["masked_code"], names=names)
            for attempt in range(5):
                try:
                    if a.mock:
                        txt = json.dumps({"ratings": {c["label"]: {"clarity": 3, "purpose": 3, "accuracy": 3} for c in cands[m["id"]]}})
                        used = "mock"
                    else:
                        r = client.chat.completions.create(model=a.model, temperature=0,
                                                           response_format={"type": "json_object"},
                                                           messages=[{"role": "user", "content": prompt}])
                        txt, used = r.choices[0].message.content, r.model
                    ratings = json.loads(txt)["ratings"]
                    break
                except Exception as e:
                    print("retry", attempt, type(e).__name__, e, file=sys.stderr)
                    time.sleep(2 ** attempt)
            else:
                raise SystemExit("judge failed for " + m["id"])
            raw.write(json.dumps({"id": m["id"], "model_requested": a.model, "model_used": used, "prompt": prompt,
                                  "answer": txt}, ensure_ascii=False) + "\n")
            for c in cands[m["id"]]:
                rt = ratings[c["label"]]
                rows.append([m["id"], c["label"], rt["clarity"], rt["purpose"], rt["accuracy"]])
            print(m["id"], "ok")
    with open(ROOT / "results" / "judge_ratings.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "label", "clarity", "purpose", "accuracy"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
