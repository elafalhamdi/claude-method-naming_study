"""Shared helpers: name normalisation, name splitting, dataset loading, name extraction."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def split_identifier(name):
    """camelCase / PascalCase / snake_case -> list of lower-case words."""
    name = name.replace("<MASK>", "")
    parts = re.split(r"[_\W]+", name)
    words = []
    for p in parts:
        words += re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", p)
    return [w.lower() for w in words if w]


def normalise(name):
    """Exact-match key: lower-case words joined, so fooBar == foo_bar == FooBar."""
    return "".join(split_identifier(name))


def extract_name(text, language):
    """Take the model answer and return one valid identifier (or '')."""
    if not text:
        return ""
    m = re.search(r"(?im)^\s*(?:final\s+)?(?:method\s+)?name\s*[:=]\s*`?([A-Za-z_][A-Za-z0-9_]*)`?", text)
    if m:
        return m.group(1)
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    for line in reversed(lines):
        line = line.strip("`*_ ")
        m = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)(\(\))?", line)
        if m:
            return m.group(1)
    m = re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)(?:\(\))?`", text)
    return m[-1] if m else ""


def convention(language):
    return "camelCase" if language == "java" else "snake_case"
