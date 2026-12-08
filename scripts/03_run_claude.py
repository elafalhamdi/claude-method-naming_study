#!/usr/bin/env python3
"""
Step 3: run Claude on the 30 masked methods with the three prompt strategies (30 x 3 = 90 requests),
plus a stability re-run of a subset.

Usage (needs your own key):
    export ANTHROPIC_API_KEY=sk-ant-...
    python3 03_run_claude.py                      # full run  -> results/claude_raw.jsonl, claude_names.csv
    python3 03_run_claude.py --repeat 10          # also re-run 10 methods x 3 strategies (stability check)
    python3 03_run_claude.py --dry-run            # prints the first prompt of each strategy, calls nothing

Settings used in the study: model claude-sonnet-5-5, temperature 0, max_tokens 300.
The script is resumable: finished (id, strategy, run) triples are skipped.
"""
import argparse
import csv
import datetime as dt
import json
import os
import random
import sys
import time

from common import ROOT, extract_name, load_jsonl
from prompts import STRATEGIES, build

MODEL = "claude-sonnet-5-5"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--repeat", type=int, default=0, help="number of methods to re-run for the stability check")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "results"))
    ap.add_argument("--mock", action="store_true", help="TESTING ONLY: fake answers, never use for results")
    a = ap.parse_args()

    data = load_jsonl(ROOT / "dataset" / "dataset.jsonl")
    shots = {l: [s for s in load_jsonl(ROOT / "dataset" / "fewshot.jsonl") if s["language"] == l][:3]
             for l in ("java", "python")}
    out = os.path.join(a.out, "claude_raw.jsonl")
    os.makedirs(a.out, exist_ok=True)

    jobs = [(m, s, 0) for m in data for s in STRATEGIES]
    if a.repeat:
        rnd = random.Random(7)
        subset = rnd.sample(data, a.repeat)
        jobs += [(m, s, 1) for m in subset for s in STRATEGIES]

    if a.dry_run:
        for s in STRATEGIES:
            m = data[0]
            sysm, user = build(s, m["language"], m["masked_code"], shots[m["language"]])
            print(f"######## {s} (method {m['id']})\n[system] {sysm}\n[user]\n{user}\n")
        print(f"{len(jobs)} requests would be sent to {a.model}")
        return

    done = set()
    if os.path.exists(out):
        for r in load_jsonl(out):
            done.add((r["id"], r["strategy"], r["run"]))

    client = None
    if not a.mock:
        import anthropic
        client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY

    with open(out, "a", encoding="utf-8") as fh:
        for n, (m, s, run) in enumerate(jobs, 1):
            if (m["id"], s, run) in done:
                continue
            sysm, user = build(s, m["language"], m["masked_code"], shots[m["language"]])
            for attempt in range(5):
                try:
                    if a.mock:
                        text, resp_id, usage = "Name: mockName" if m["language"] == "java" else "Name: mock_name", "mock", {}
                    else:
                        r = client.messages.create(model=a.model, max_tokens=300, temperature=0, system=sysm,
                                                   messages=[{"role": "user", "content": user}])
                        text = "".join(b.text for b in r.content if getattr(b, "type", "") == "text")
                        resp_id, usage = r.id, {"in": r.usage.input_tokens, "out": r.usage.output_tokens}
                    break
                except Exception as e:  # rate limit / transient
                    print("retry", attempt, type(e).__name__, e, file=sys.stderr)
                    time.sleep(2 ** attempt)
            else:
                raise SystemExit("too many failures")
            rec = dict(id=m["id"], language=m["language"], strategy=s, run=run, model=a.model, temperature=0,
                       date=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), response_id=resp_id,
                       usage=usage, system=sysm, prompt=user, raw_answer=text,
                       suggested_name=extract_name(text, m["language"]), mock=a.mock)
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            print(f"[{n}/{len(jobs)}] {m['id']} {s:20s} -> {rec['suggested_name']}")

    rows = [r for r in load_jsonl(out) if r["run"] == 0]
    with open(os.path.join(a.out, "claude_names.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "language", "strategy", "suggested_name"])
        for r in rows:
            w.writerow([r["id"], r["language"], r["strategy"], r["suggested_name"]])
    print("done ->", out)


if __name__ == "__main__":
    main()
