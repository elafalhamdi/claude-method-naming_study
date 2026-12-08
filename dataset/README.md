# Dataset (30 methods)

* `dataset.jsonl` / `dataset.csv` - the 30 evaluation methods M01-M30 (15 Java, 15 Python) with the masked code,
  original name, repository URL, licence, commit, file, line range and a permalink.
* `fewshot.jsonl` - 6 methods (3 Java, 3 Python) used ONLY as solved examples in the few-shot prompt.
  They come from files that are not used in the evaluation set.

## How it was built (scripts/01 and scripts/02)
1. Shallow clones of 16 open-source repositories (MIT, Apache-2.0, BSD-3-Clause licences) were made on 2026-11-30; 9 of them
   contribute methods to the final dataset (the others had too few qualifying methods).
2. `01_extract_candidates.py` parsed every Java/Python file changed after 2026-07-01 and kept methods of 3-40 lines that are
   not getters/setters, constructors, dunder methods, tests, `main`, `toString/equals/hashCode`, or abstract.
   A method is kept only if `git blame` shows that EVERY line was authored and committed on or after 2026-07-01,
   i.e. after the June 2026 training-data cutoff of Claude Sonnet 5.5. Boundary commits of the shallow clone are rejected.
3. `02_select_dataset.py` removed all comments and docstrings, masked the name (also recursive calls) with `<MASK>`,
   dropped generic names (e.g. `accept`, `reset`), underscore-prefixed names, methods with I/O side effects, duplicates and
   methods with fewer than 5 code lines, then drew a seeded (seed 2026) sample per repository.
4. All 30 methods were re-checked with a separate `git blame` pass (all lines committed 2026-07-30 .. 2026-11-27).

Each record keeps the original (unmasked) name only in `original_name`; it is never sent to the model.
Source code remains under the licence of its repository (see the `licence` field).
