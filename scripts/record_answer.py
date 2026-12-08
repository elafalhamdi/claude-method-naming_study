#!/usr/bin/env python3
"""python3 record_answer.py N "reply text"  -> store the reply for prompt number N (1-90) in results/manual_answers.txt"""
import re, sys
from common import ROOT
n, reply = int(sys.argv[1]), sys.argv[2].strip()
p = ROOT / "results" / "manual_answers.txt"
t = p.read_text(encoding="utf-8")
blocks = re.findall(r"(?m)^### (M\d\d \| \w+)$", t)
head = blocks[n - 1]
pat = re.compile(r"(?m)^(### " + re.escape(head) + r")\n(.*?)(?=\n={20,}|\Z)", re.S)
t2, k = pat.subn(lambda m: m.group(1) + "\n" + reply + "\n", t, count=1)
assert k == 1
p.write_text(t2, encoding="utf-8")
print("saved", n, head)
