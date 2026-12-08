#!/usr/bin/env python3
"""
Step 8: analysis, tables and figures.
Inputs : results/metrics.csv, results/candidate_key.csv, results/judge_ratings.csv,
         results/human_responses.csv  (Google Forms export, one row per rater; optional until the survey is done)
Outputs: results/summary_tables.md, results/stats.json, figures/fig_main.png, figures/fig_scatter.png
Statistics: Wilcoxon signed-rank (paired by method) with Holm correction over the 3 strategy pairs, rank-biserial effect
size, Spearman correlations, Krippendorff's alpha (ordinal) for raters, AI-vs-human agreement on the shared methods.
"""
import csv
import itertools
import json
import re
import sys
from collections import defaultdict

import numpy as np
import pandas as pd
from scipy import stats

from common import ROOT

STR = ["zero_shot", "few_shot", "summarise_then_name"]
LAB = {"zero_shot": "Zero-shot", "few_shot": "Few-shot", "summarise_then_name": "Summarise-then-name", "original": "Original"}
CRITS = ["clarity", "purpose", "accuracy"]
(ROOT / "figures").mkdir(exist_ok=True)


def holm(ps):
    order = np.argsort(ps)
    m = len(ps)
    adj, running = [None] * m, 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * ps[i])
        adj[i] = min(1.0, running)
    return adj


def wilcoxon_pair(x, y):
    d = np.asarray(x) - np.asarray(y)
    d = d[d != 0]
    if len(d) < 1:
        return dict(n=0, p=1.0, rbc=0.0)
    ranks = stats.rankdata(np.abs(d))
    wp, wm = ranks[d > 0].sum(), ranks[d < 0].sum()
    p = stats.wilcoxon(d, zero_method="wilcox", method="auto").pvalue
    return dict(n=int(len(d)), p=float(p), rbc=float((wp - wm) / (wp + wm)))


def krippendorff_alpha_ordinal(mat):
    """mat: raters x units array with NaN for missing; ordinal metric, values 1..5."""
    mat = np.asarray(mat, float)
    vals = np.arange(1, 6)
    o = np.zeros((5, 5))
    for u in range(mat.shape[1]):
        col = mat[:, u]
        col = col[~np.isnan(col)].astype(int)
        m = len(col)
        if m < 2:
            continue
        for i in range(m):
            for j in range(m):
                if i != j:
                    o[col[i] - 1, col[j] - 1] += 1.0 / (m - 1)
    nv = o.sum(1)
    n = nv.sum()
    if n <= 1:
        return float("nan")

    def d2(c, k):  # ordinal difference
        lo, hi = min(c, k), max(c, k)
        return (nv[lo:hi + 1].sum() - (nv[lo] + nv[hi]) / 2) ** 2
    do = sum(o[c, k] * d2(c, k) for c in range(5) for k in range(5)) / n
    de = sum(nv[c] * nv[k] * d2(c, k) for c in range(5) for k in range(5)) / (n * (n - 1))
    return float(1 - do / de) if de else float("nan")


def md_table(df, floatfmt="{:.2f}"):
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(floatfmt.format(v) if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(out)


def main():
    R = ROOT / "results"
    met = pd.read_csv(R / "metrics.csv")
    key = pd.read_csv(R / "candidate_key.csv")
    lang = met.drop_duplicates("id").set_index("id")["language"]
    report, S = [], {}

    # ---------- automatic metrics
    rows = []
    for s in STR:
        for L in ("all", "java", "python"):
            d = met[met.strategy == s] if L == "all" else met[(met.strategy == s) & (met.language == L)]
            rows.append([LAB[s], L, len(d), d.exact_match.mean(), d.similarity.mean(), d["hit_0.7"].mean()])
    auto = pd.DataFrame(rows, columns=["Strategy", "Lang", "n", "EM", "Sim.", "Hit@0.7"])
    report += ["## Automatic metrics", md_table(auto), ""]
    S["auto"] = auto.to_dict("records")
    thr = []
    for s_ in STR:
        d = met[met.strategy == s_]
        thr.append([LAB[s_], d.similarity.median()] + [(d.similarity >= t).mean() for t in (0.5, 0.6, 0.7, 0.8, 0.9)])
    T_thr = pd.DataFrame(thr, columns=["Strategy", "Median sim.", ">=0.5", ">=0.6", ">=0.7", ">=0.8", ">=0.9"])
    report += ["## Similarity at several thresholds (share of suggestions)", md_table(T_thr), ""]
    S["thresholds"] = T_thr.to_dict("records")

    # ---------- per-candidate scores (judge, humans)
    # map each candidate to the strategies that produced it ("original" counts as its own source)
    key["sources"] = key.source.str.split("+")
    ai = pd.read_csv(R / "judge_ratings.csv") if (R / "judge_ratings.csv").exists() else None
    hum = None
    hp = R / "human_responses.csv"
    raters = None
    if hp.exists():
        raw = pd.read_csv(hp)
        recs = []
        pat = re.compile(r"^(M\d\d) \| (Clarity|Purpose|Accuracy) \[Name ([A-D])\]$")
        for ridx, row in raw.iterrows():
            for col, val in row.items():
                m = pat.match(str(col).strip())
                if m and pd.notna(val):
                    recs.append([ridx, m.group(1), m.group(3), m.group(2).lower(), int(str(val).strip()[0])])
        hum = pd.DataFrame(recs, columns=["rater", "id", "label", "crit", "score"])
        prof = []
        for c in ["Education level", "Major", "Programming experience", "Java skill", "Python skill", "Professional experience"]:
            if c in raw.columns:
                vc = raw[c].value_counts()
                prof.append(f"- {c}: " + ", ".join(f"{k} ({v})" for k, v in vc.items()))
        if prof:
            report += ["## Rater profile", *prof, ""]
        S["n_raters"] = int(hum.rater.nunique())
        # Krippendorff alpha per criterion
        alphas = {}
        for c in CRITS:
            d = hum[hum.crit == c]
            units = sorted(set(zip(d.id, d.label)))
            mat = np.full((hum.rater.nunique(), len(units)), np.nan)
            ridx_map = {r: i for i, r in enumerate(sorted(hum.rater.unique()))}
            uidx = {u: i for i, u in enumerate(units)}
            for _, r in d.iterrows():
                mat[ridx_map[r.rater], uidx[(r.id, r.label)]] = r.score
            alphas[c] = krippendorff_alpha_ordinal(mat)
        S["krippendorff_alpha"] = alphas
        report += ["## Inter-rater reliability (Krippendorff's alpha, ordinal)",
                   md_table(pd.DataFrame([alphas]), "{:.2f}"), ""]

    def per_candidate(df, who):
        """mean over criteria (and raters) for each (id,label) -> dataframe id,label,score"""
        if who == "ai":
            d = df.copy()
            d["score"] = d[CRITS].mean(axis=1)
            return d[["id", "label", "score"]]
        d = df.groupby(["id", "label"]).score.mean().reset_index()
        return d

    scores = {}
    if ai is not None:
        scores["AI judge"] = per_candidate(ai, "ai")
    if hum is not None:
        scores["Human"] = per_candidate(hum, "human")

    # ---------- table with strategy x language scores
    def source_scores(sc):
        """for each id and source -> score"""
        m = sc.merge(key[["id", "label", "sources"]], on=["id", "label"])
        out = defaultdict(dict)
        for _, r in m.iterrows():
            for src in r.sources:
                out[r.id][src] = r.score
        return out

    sstat = {}
    for who, sc in scores.items():
        ss = source_scores(sc)
        sstat[who] = ss
        rows = []
        for s in ["original"] + STR:
            for L in ("all", "java", "python"):
                vals = [v[s] for i, v in ss.items() if s in v and (L == "all" or lang[i] == L)]
                rows.append([LAB[s], L, len(vals), float(np.mean(vals)) if vals else float("nan")])
        t = pd.DataFrame(rows, columns=["Source", "Lang", "n", f"{who} mean (1-5)"])
        report += [f"## {who} ratings (mean of clarity, purpose, accuracy)", md_table(t), ""]
        S[who] = t.to_dict("records")

    # ---------- pairwise tests
    tests = []
    def run_tests(name, getter, ids):
        res = []
        for a, b in itertools.combinations(STR, 2):
            xs, ys = [], []
            for i in ids:
                va, vb = getter(i, a), getter(i, b)
                if va is not None and vb is not None:
                    xs.append(va); ys.append(vb)
            w = wilcoxon_pair(xs, ys)
            res.append((a, b, w))
        adj = holm([r[2]["p"] for r in res])
        for (a, b, w), pa in zip(res, adj):
            tests.append([name, f"{LAB[a]} vs {LAB[b]}", w["n"], w["p"], pa, w["rbc"]])
    simmap = {(r.id, r.strategy): r.similarity for r in met.itertuples()}
    all_ids = sorted(lang.index)
    run_tests("Similarity (30)", lambda i, s: simmap.get((i, s)), all_ids)
    for who, ss in sstat.items():
        ids = sorted(ss.keys())
        run_tests(f"{who}", lambda i, s, ss=ss: ss.get(i, {}).get(s), ids)
    T = pd.DataFrame(tests, columns=["Measure", "Comparison", "n (non-tied)", "p", "p (Holm)", "rank-biserial r"])
    report += ["## Pairwise Wilcoxon signed-rank tests (Holm-corrected per measure)", md_table(T, "{:.3f}"), ""]
    S["tests"] = T.to_dict("records")

    # ---------- correlations
    corr = []
    sim_cand = []
    for r in met.itertuples():
        sim_cand.append((r.id, r.strategy, r.similarity))
    if "Human" in sstat:
        xs, ys = [], []
        for i, s, v in sim_cand:
            h = sstat["Human"].get(i, {}).get(s)
            if h is not None:
                xs.append(v); ys.append(h)
        if len(xs) > 2:
            rho, p = stats.spearmanr(xs, ys)
            corr.append(["Human vs similarity", len(xs), rho, p])
    if "Human" in sstat and "AI judge" in sstat:
        xs, ys = [], []
        for sc_i, hv in sstat["Human"].items():
            for s, v in hv.items():
                a = sstat["AI judge"].get(sc_i, {}).get(s)
                if a is not None:
                    xs.append(v); ys.append(a)
        if len(xs) > 2:
            rho, p = stats.spearmanr(xs, ys)
            corr.append(["Human vs AI judge (shared methods)", len(xs), rho, p])
    if "AI judge" in sstat:
        xs, ys = [], []
        for i, s, v in sim_cand:
            a = sstat["AI judge"].get(i, {}).get(s)
            if a is not None:
                xs.append(v); ys.append(a)
        rho, p = stats.spearmanr(xs, ys)
        corr.append(["AI judge vs similarity", len(xs), rho, p])
    if corr:
        C = pd.DataFrame(corr, columns=["Pair", "n", "Spearman rho", "p"])
        report += ["## Spearman correlations", md_table(C, "{:.3f}"), ""]
        S["correlations"] = C.to_dict("records")

    (R / "summary_tables.md").write_text("\n".join(report), encoding="utf-8")
    json.dump(S, open(R / "stats.json", "w"), indent=1, default=float)

    # ---------- figures
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(9, 2.8))
    x = np.arange(3)
    ax[0].bar(x, [met[met.strategy == s].similarity.mean() for s in STR], color="#4C78A8")
    ax[0].set_title("Mean embedding similarity"); ax[0].set_ylim(0, 1)
    ax[1].bar(x, [met[met.strategy == s].exact_match.mean() for s in STR], color="#F58518")
    ax[1].set_title("Exact match rate"); ax[1].set_ylim(0, 1)
    if "AI judge" in sstat or "Human" in sstat:
        w = 0.38
        for k, (who, col) in enumerate([w_ for w_ in (("Human", "#54A24B"), ("AI judge", "#B279A2")) if w_[0] in sstat]):
            vals = [np.mean([v[s] for v in sstat[who].values() if s in v]) for s in STR]
            ax[2].bar(x + (k - 0.5) * w, vals, w, label=who, color=col)
        ax[2].legend(fontsize=7); ax[2].set_ylim(1, 5); ax[2].set_title("Mean quality rating (1-5)")
    for a_ in ax:
        a_.set_xticks(x); a_.set_xticklabels(["Zero", "Few", "Sum.-name"], fontsize=8)
    plt.tight_layout(); plt.savefig(ROOT / "figures" / "fig_main.png", dpi=200); plt.close()

    if "Human" in sstat:
        xs, ys, cs = [], [], []
        for i, s, v in sim_cand:
            h = sstat["Human"].get(i, {}).get(s)
            if h is not None:
                xs.append(v); ys.append(h); cs.append(lang[i])
        fig, a_ = plt.subplots(figsize=(3.4, 2.8))
        for L, col in (("java", "#4C78A8"), ("python", "#F58518")):
            a_.scatter([x_ for x_, c in zip(xs, cs) if c == L], [y_ for y_, c in zip(ys, cs) if c == L], s=14, label=L.title(), color=col)
        a_.set_xlabel("Embedding similarity to original"); a_.set_ylabel("Mean human rating"); a_.legend(fontsize=7)
        plt.tight_layout(); plt.savefig(ROOT / "figures" / "fig_scatter.png", dpi=200); plt.close()
    print("analysis written to results/summary_tables.md and figures/")


if __name__ == "__main__":
    main()
