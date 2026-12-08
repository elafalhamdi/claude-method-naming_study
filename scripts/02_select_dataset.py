#!/usr/bin/env python3
"""
Step 2: build the final dataset (M01-M30) from the candidate files of step 1.

Pipeline
  1. read all candidates/*.jsonl
  2. quality filters (see FILTERS below) + comment/docstring stripping + name masking
  3. exclude duplicates (same name in same repository, or identical normalised body)
  4. seeded random sampling per repository quota, 15 Java + 15 Python
  5. 6 further candidates (3 Java + 3 Python) are kept aside as FEW-SHOT examples (never evaluated)
  6. write dataset/dataset.jsonl, dataset/dataset.csv, dataset/fewshot.jsonl

Usage:
    python3 02_select_dataset.py CANDIDATES_DIR OUT_DIR [SEED]
"""
import ast
import csv
import hashlib
import io
import json
import random
import re
import sys
import textwrap
import tokenize
from collections import defaultdict
from pathlib import Path

REPO_INFO = {  # directory name -> (GitHub slug, SPDX licence)
    "Java_TheAlgorithms": ("TheAlgorithms/Java", "MIT"),
    "Python_TheAlgorithms": ("TheAlgorithms/Python", "MIT"),
    "apache_commons-lang": ("apache/commons-lang", "Apache-2.0"),
    "apache_commons-io": ("apache/commons-io", "Apache-2.0"),
    "apache_commons-collections": ("apache/commons-collections", "Apache-2.0"),
    "apache_commons-codec": ("apache/commons-codec", "Apache-2.0"),
    "apache_commons-text": ("apache/commons-text", "Apache-2.0"),
    "google_gson": ("google/gson", "Apache-2.0"),
    "google_guava": ("google/guava", "Apache-2.0"),
    "pydantic_pydantic": ("pydantic/pydantic", "MIT"),
    "pallets_click": ("pallets/click", "BSD-3-Clause"),
    "python-attrs_attrs": ("python-attrs/attrs", "MIT"),
}
# repository quotas for the evaluation set
QUOTA = {
    "java": {"Java_TheAlgorithms": 6, "apache_commons-lang": 3, "apache_commons-io": 2,
             "apache_commons-collections": 1, "apache_commons-codec": 1, "google_gson": 1, "google_guava": 1},
    "python": {"Python_TheAlgorithms": 10, "pydantic_pydantic": 5, "pallets_click": 0, "python-attrs_attrs": 0},
}
GENERIC = {"accept", "scan", "reset", "init", "run", "solution", "main", "update", "check", "apply", "builder",
           "readobject", "writeobject", "iterator", "close", "copy", "clear", "values", "build"}
SIDE_EFFECT = re.compile(r"\b(plot|show|print|display|benchmark|visuali[sz]e)\w*", re.I)
MASK = "<MASK>"


def strip_python(code):
    code = textwrap.dedent(code)
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    fn = tree.body[0]
    drop = set()
    body = fn.body
    if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
            and isinstance(body[0].value.value, str):
        drop.update(range(body[0].lineno, body[0].end_lineno + 1))
    lines = code.split("\n")
    kept = [l for i, l in enumerate(lines, 1) if i not in drop]
    code = "\n".join(kept)
    # remove comments with tokenize
    out, last = [], None
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(code).readline))
    except Exception:
        return None
    cl = code.split("\n")
    for t in toks:
        if t.type == tokenize.COMMENT:
            r, c = t.start
            cl[r - 1] = cl[r - 1][:c].rstrip()
    code = "\n".join(l for l in cl if l.strip() != "" or True)
    code = re.sub(r"\n\s*\n\s*\n", "\n\n", code)
    code = "\n".join(l for l in code.split("\n"))
    # drop lines that became empty only because a whole-line comment was removed
    final = []
    for orig, new in zip(textwrap.dedent("\n".join(kept)).split("\n"), code.split("\n")):
        if orig.strip().startswith("#") and not new.strip():
            continue
        final.append(new)
    return "\n".join(l for l in final if l.strip()).strip("\n")


def strip_java(code):
    import tree_sitter_java
    from tree_sitter import Language, Parser
    parser = Parser(Language(tree_sitter_java.language()))
    src = "class X {\n" + code + "\n}"
    data = src.encode()
    tree = parser.parse(data)
    spans = []

    def walk(n):
        if n.type in ("line_comment", "block_comment"):
            spans.append((n.start_byte, n.end_byte))
        for c in n.children:
            walk(c)

    walk(tree.root_node)
    for s, e in sorted(spans, reverse=True):
        data = data[:s] + data[e:]
    text = data.decode()
    text = text[len("class X {\n"):-len("\n}")]
    lines = [l.rstrip() for l in text.split("\n")]
    lines = [l for l in lines if l.strip()]
    return "\n".join(lines)


def mask(code, name, lang):
    return re.sub(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])", MASK, code)


def norm_body(code):
    return re.sub(r"\s+", "", code)


def main():
    cand_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 2026
    out_dir.mkdir(parents=True, exist_ok=True)
    pool = defaultdict(list)
    seen_bodies, seen_names = set(), set()
    for f in sorted(cand_dir.glob("*.jsonl")):
        key = f.stem
        if key not in REPO_INFO:
            continue
        counts = defaultdict(int)
        rows = [json.loads(l) for l in open(f, encoding="utf-8")]
        for r in rows:
            counts[r["name"]] += 1
        for r in rows:
            name, lang = r["name"], r["language"]
            if counts[name] > 1 or name.lower() in GENERIC or name.startswith("_") or name.startswith("test"):
                continue
            if SIDE_EFFECT.search(name) or len(name) < 5:
                continue
            clean = strip_python(r["code"]) if lang == "python" else strip_java(r["code"])
            if not clean:
                continue
            body_lines = [l for l in clean.split("\n") if l.strip()]
            if not (5 <= len(body_lines) <= 40):
                continue
            if lang == "python" and re.search(r"\b(print|input|plt|fig|ax)\b\s*[\.(]", clean):
                continue
            if lang == "java" and re.search(r"System\.(out|err)", clean):
                continue
            h = norm_body(mask(clean, name, lang))
            if h in seen_bodies:
                continue
            seen_bodies.add(h)
            r = dict(r)
            r["clean_code"] = clean
            pool[(lang, key)].append(r)

    rnd = random.Random(seed)
    chosen, fewshot = [], []
    for lang in ("java", "python"):
        for key, q in QUOTA[lang].items():
            items = pool[(lang, key)]
            items.sort(key=lambda r: (r["path"], r["start_line"]))
            rnd.shuffle(items)
            # avoid taking two methods from the same file where possible
            picked, files, sigs = [], set(), set()
            def sig(r):
                m = re.search(r"\(.*?\)", r["clean_code"], re.S)
                return re.sub(r"\s+", "", m.group(0)) if m else r["name"]
            for r in items:
                if len(picked) == q:
                    break
                if r["path"] in files or sig(r) in sigs:
                    continue
                picked.append(r)
                files.add(r["path"])
                sigs.add(sig(r))
            for r in items:
                if len(picked) == q:
                    break
                if r not in picked:
                    picked.append(r)
            chosen += picked
            print(f"{lang:6s} {key:28s} pool={len(items):4d} chosen={len(picked)}")
            rest = [r for r in items if r not in picked]
            if key in ("Java_TheAlgorithms", "apache_commons-lang", "Python_TheAlgorithms", "pydantic_pydantic"):
                if rest and len([x for x in fewshot if x["language"] == lang]) < 3:
                    fewshot.append(rest[0])

    used_files = {(r['repo'], r['path']) for r in chosen}
    fewshot[:] = [f for f in fewshot if (f['repo'], f['path']) not in used_files]
    for lang in ("java", "python"):
        big = "Java_TheAlgorithms" if lang == "java" else "Python_TheAlgorithms"
        have = [x for x in fewshot if x["language"] == lang]
        extra = [r for r in pool[(lang, big)] if r not in chosen and r not in fewshot and (r['repo'], r['path']) not in used_files]
        while len(have) < 3 and extra:
            r = extra.pop(rnd.randrange(len(extra)))
            fewshot.append(r)
            have.append(r)
    rnd.shuffle(chosen)
    for i, r in enumerate(chosen, 1):
        r["id"] = f"M{i:02d}"
    assert len(chosen) == 30, len(chosen)

    def record(r, with_id=True):
        slug, lic = REPO_INFO[r["repo_key"]]
        url = f"https://github.com/{slug}/blob/{r['commit']}/{r['path']}#L{r['start_line']}-L{r['end_line']}"
        d = dict(id=r.get("id"), language=r["language"], repository=f"https://github.com/{slug}", licence=lic,
                 commit=r["commit"], file=r["path"], lines=f"{r['start_line']}-{r['end_line']}",
                 permalink=url, first_committed=r["first_committed"], enclosing_class=r["cls"],
                 original_name=r["name"], n_lines=len([l for l in r["clean_code"].split("\n") if l.strip()]),
                 masked_code=mask(r["clean_code"], r["name"], r["language"]))
        return d

    for r in chosen + fewshot:
        r["repo_key"] = r["repo"]
    ds = [record(r) for r in sorted(chosen, key=lambda x: x["id"])]
    fs = []
    for j, r in enumerate(fewshot, 1):
        d = record(r)
        d["id"] = f"F{j:02d}"
        fs.append(d)
    with open(out_dir / "dataset.jsonl", "w", encoding="utf-8") as fh:
        for d in ds:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    with open(out_dir / "fewshot.jsonl", "w", encoding="utf-8") as fh:
        for d in fs:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    with open(out_dir / "dataset.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ds[0].keys()))
        w.writeheader()
        w.writerows(ds)
    print("written", len(ds), "evaluation methods and", len(fs), "few-shot examples")


if __name__ == "__main__":
    main()
