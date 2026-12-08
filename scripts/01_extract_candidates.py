#!/usr/bin/env python3
"""
Step 1 of the replication package: extract candidate methods from cloned Git repositories.

A method is a candidate only if
  * it is 3 to 40 lines long (signature included),
  * it is not a getter/setter, constructor, dunder method, test, `main`, or an abstract method,
  * EVERY line of the method was first authored AND committed on/after the cutoff date
    (default 2026-07-01, i.e. after the June 2026 training-data cutoff of Claude Sonnet 5.5),
    according to `git blame`. Lines attributed to a shallow-clone boundary commit are rejected,
    because boundary commits hide the true age of the line.

Usage:
    python3 01_extract_candidates.py REPO_DIR LANGUAGE(java|python) OUT.jsonl [CUTOFF_YYYY-MM-DD]
"""
import ast
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

MIN_LINES, MAX_LINES = 3, 40
SKIP_DIRS = {"test", "tests", "testing", "node_modules", "vendor", "build", "target", "docs", "examples", "benchmark", "benchmarks", "generated", "third_party"}


def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="replace").stdout


def changed_files(repo, cutoff, exts):
    out = run(["git", "log", f"--since={cutoff}", "--name-only", "--diff-filter=AM", "--pretty=format:"], repo)
    files = sorted({f.strip() for f in out.splitlines() if f.strip().endswith(exts)})
    keep = []
    for f in files:
        parts = {p.lower() for p in Path(f).parts[:-1]}
        name = Path(f).name.lower()
        if parts & SKIP_DIRS or name.startswith("test_") or name.endswith(("_test.py", "test.java", "tests.java", "it.java")):
            continue
        if (Path(repo) / f).is_file():
            keep.append(f)
    return keep


def blame_lines(repo, path):
    """Return {line_no: (author_time, committer_time, is_boundary)} using porcelain output."""
    out = run(["git", "blame", "--porcelain", "--", path], repo)
    info, res, cur = {}, {}, None
    lines = out.split("\n")
    i = 0
    while i < len(lines):
        ln = lines[i]
        m = re.match(r"^([0-9a-f]{40}) \d+ (\d+)", ln)
        if m:
            sha, final = m.group(1), int(m.group(2))
            rec = info.setdefault(sha, {"author": None, "committer": None, "boundary": False})
            i += 1
            while i < len(lines) and not lines[i].startswith("\t"):
                k = lines[i]
                if k.startswith("author-time "):
                    rec["author"] = int(k.split()[1])
                elif k.startswith("committer-time "):
                    rec["committer"] = int(k.split()[1])
                elif k == "boundary":
                    rec["boundary"] = True
                i += 1
            res[final] = sha
        i += 1
    return {n: (info[s]["author"], info[s]["committer"], info[s]["boundary"]) for n, s in res.items()}


def all_new(blame, start, end, cutoff_ts):
    times = []
    for n in range(start, end + 1):
        b = blame.get(n)
        if not b or b[2] or b[0] is None or b[1] is None:
            return None
        if b[0] < cutoff_ts or b[1] < cutoff_ts:
            return None
        times.append(max(b[0], b[1]))
    return min(times), max(times)


# ----------------------------------------------------------------- Python
def python_methods(src):
    tree = ast.parse(src)
    lines = src.split("\n")
    out = []

    def visit(node, cls=None):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, ast.ClassDef):
                visit(ch, ch.name)
            elif isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                start = (ch.decorator_list[0].lineno if ch.decorator_list else ch.lineno)
                end = ch.end_lineno
                name = ch.name
                if name.startswith("__") or name.startswith("test") or name in {"main", "setUp", "tearDown"}:
                    continue
                decos = [ast.unparse(d) for d in ch.decorator_list]
                if any(d in {"property", "abstractmethod", "overload"} or d.endswith(".setter") or d.endswith(".getter") for d in decos):
                    continue
                out.append(dict(name=name, start=start, end=end, cls=cls, code="\n".join(lines[start - 1:end])))
                # nested functions are not analysed
            else:
                visit(ch, cls)

    visit(tree)
    return out


# ------------------------------------------------------------------- Java
def java_methods(src):
    import tree_sitter_java
    from tree_sitter import Language, Parser
    parser = Parser(Language(tree_sitter_java.language()))
    data = src.encode("utf-8")
    tree = parser.parse(data)
    out = []

    def walk(node, cls=None):
        if node.type in ("class_declaration", "enum_declaration", "record_declaration", "interface_declaration"):
            nm = node.child_by_field_name("name")
            cls = data[nm.start_byte:nm.end_byte].decode() if nm else cls
        if node.type == "method_declaration":
            nm = node.child_by_field_name("name")
            body = node.child_by_field_name("body")
            name = data[nm.start_byte:nm.end_byte].decode()
            if body is not None and name not in {"main", "toString", "equals", "hashCode", "compareTo", "clone"}:
                text = data[node.start_byte:node.end_byte].decode()
                if "@Test" not in text and "@Override" not in text.split("{")[0]:
                    out.append(dict(name=name, start=node.start_point[0] + 1, end=node.end_point[0] + 1, cls=cls, code=text))
        for ch in node.children:
            walk(ch, cls)

    walk(tree.root_node)
    return out


def trivial_accessor(name, code):
    n_stmts = code.count(";")
    return bool(re.match(r"^(get|set|is|has)[A-Z_]", name)) and n_stmts <= 2


def main():
    repo, lang, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    cutoff = sys.argv[4] if len(sys.argv) > 4 else "2026-07-01"
    cutoff_ts = int(datetime.strptime(cutoff, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())
    exts = (".java",) if lang == "java" else (".py",)
    extractor = java_methods if lang == "java" else python_methods
    repo_name = Path(repo).name
    head = run(["git", "rev-parse", "HEAD"], repo).strip()
    n_files = n_all = n_kept = 0
    with open(out_path, "w", encoding="utf-8") as fh:
        for f in changed_files(repo, cutoff, exts):
            n_files += 1
            try:
                src = (Path(repo) / f).read_text(encoding="utf-8")
                methods = extractor(src)
            except Exception:
                continue
            if not methods:
                continue
            blame = blame_lines(repo, f)
            for m in methods:
                n_all += 1
                nl = m["end"] - m["start"] + 1
                if not (MIN_LINES <= nl <= MAX_LINES) or len(m["name"]) < 4:
                    continue
                if lang == "java" and trivial_accessor(m["name"], m["code"]):
                    continue
                span = all_new(blame, m["start"], m["end"], cutoff_ts)
                if not span:
                    continue
                n_kept += 1
                rec = dict(repo=repo_name, commit=head, path=f, language=lang, name=m["name"], cls=m["cls"],
                           start_line=m["start"], end_line=m["end"], n_lines=nl,
                           first_committed=datetime.fromtimestamp(span[0], timezone.utc).strftime("%Y-%m-%d"),
                           last_committed=datetime.fromtimestamp(span[1], timezone.utc).strftime("%Y-%m-%d"),
                           code=m["code"])
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"{repo_name}: files={n_files} methods={n_all} candidates={n_kept}")


if __name__ == "__main__":
    main()
