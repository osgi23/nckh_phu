"""Analyse test_frozen.jsonl (phase 5). w-sweep is joined from final_test.jsonl
(same seeds). Per dataset: paired Wilcoxon over seeds vs baseline, Holm over
the 10 datasets per arm. Dataset level (n=10): Wilcoxon, 90% bootstrap CI and
ROPE +-0.01. Reliability: SD over seeds and its log ratio vs baseline.
Usage: analyze_test.py TEST.jsonl FINAL_TEST.jsonl [metric]
"""
import json
import sys

import numpy as np
from scipy.stats import wilcoxon

PAPER_ARI = 0.5581
RNG = np.random.default_rng(2026)
LABEL = {"zu": "baseline (Z_u)", "zk": "C* Lamarckian (Z_k)", "a": "rule A (pre-declared)",
         "s": "A_sym (exploratory)", "b": "rule B (rejected on dev)",
         "m4": "M4 of branch main", "sweep": "w-sweep (no GA)"}


def holm(p):
    order = np.argsort(p)
    out, run = np.empty(len(p)), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(p)-rank)*p[i]))
        out[i] = run
    return out


def wil(d):
    d = np.asarray(d)
    return 1.0 if np.allclose(d, 0) else float(wilcoxon(d).pvalue)


def ci(v, reps=10000):
    v = np.asarray(v)
    m = RNG.choice(v, (reps, len(v))).mean(axis=1)
    return np.quantile(m, [0.05, 0.95])


def main():
    rows = [json.loads(l) for l in open(sys.argv[1])]
    ft = {(r["dataset"], r["run"]): r for r in map(json.loads, open(sys.argv[2]))}
    metric = sys.argv[3] if len(sys.argv) > 3 else "ari"
    for r in rows:
        f = ft.get((r["dataset"], r["run"]))
        if f and f["seed"] == r["seed"]:
            r[f"sweep_{metric}"] = f.get(f"sweep_{metric}")
            r["sweep_clusters"] = f.get("sweep_clusters")
            r["_base_match"] = abs(f["base_ari"]-r["zu_ari"]) < 1e-12
    match = [r.get("_base_match") for r in rows]
    print(f"# Test, metric = {metric}, {len(rows)} records; baseline reproduces final_test.jsonl: "
          f"{sum(bool(m) for m in match)}/{len(rows)}\n")
    sets = sorted({r["dataset"] for r in rows})
    arms = ["zu", "zk", "a", "s", "b", "m4"]
    if all(r.get(f"sweep_{metric}") is not None for r in rows):
        arms.append("sweep")
    val = {a: {d: np.array([r[f"{a}_{metric}"] for r in sorted(rows, key=lambda x: x["run"])
                            if r["dataset"] == d]) for d in sets} for a in arms}
    cl = {a: {d: np.array([r[f"{a}_clusters"] for r in rows if r["dataset"] == d]) for d in sets}
          for a in arms}
    k = {r["dataset"]: r["k"] for r in rows}

    print("## Summary (dataset level, n = 10)\n")
    print(f"| Arm | mean {metric} | Δ vs baseline | 90% CI | +/- | Wilcoxon p | ROPE ±0.01 |"
          " mean SD | log SD ratio | datasets better (Holm<0.05) | worse |")
    print("|---|---:|---:|---|---:|---:|---|---:|---:|---:|---:|")
    for a in arms:
        means = np.array([val[a][d].mean() for d in sets])
        base = np.array([val["zu"][d].mean() for d in sets])
        diff = means-base
        lo, hi = ci(diff)
        sd = np.array([val[a][d].std(ddof=1) for d in sets])
        sdb = np.array([val["zu"][d].std(ddof=1) for d in sets])
        lsr = np.mean(np.log((sd+1e-4)/(sdb+1e-4)))
        if a == "zu":
            better = worse = "—"
        else:
            p = holm([wil(val[a][d]-val["zu"][d]) for d in sets])
            better = sum(p[i] < 0.05 and diff[i] > 0 for i in range(len(sets)))
            worse = sum(p[i] < 0.05 and diff[i] < 0 for i in range(len(sets)))
        print(f"| {LABEL[a]} | {means.mean():.4f} | {diff.mean():+.4f} | [{lo:+.4f}, {hi:+.4f}] |"
              f" {sum(diff > 1e-9)}/{sum(diff < -1e-9)} | {wil(diff):.3f} |"
              f" {'yes' if -0.01 < lo and hi < 0.01 else 'no'} | {sd.mean():.4f} | {lsr:+.2f} |"
              f" {better} | {worse} |")
    if metric == "ari":
        print(f"\nPaper (Kuo et al. 2023, Table 12, A2): {PAPER_ARI}")

    print("\n## Per dataset (mean ± SD over seeds; [mean observed clusters])\n")
    print("| Dataset | k | " + " | ".join(LABEL[a] for a in arms) + " |")
    print("|---|---:|" + "---:|"*len(arms))
    for d in sets:
        cells = []
        for a in arms:
            v = val[a][d]
            star = ""
            if a != "zu":
                p = wil(v-val["zu"][d])
                star = "*" if p*len(sets) < 0.05 else ""
            cells.append(f"{v.mean():.3f}±{v.std(ddof=1):.3f}{star} [{cl[a][d].mean():.1f}]")
        print(f"| {d} | {k[d]} | " + " | ".join(cells) + " |")
    print("\n`*` = Bonferroni-significant vs baseline over seeds (conservative stand-in for Holm).")
    if "a_reason" in rows[0]:
        from collections import Counter
        print("\nRule A decisions:", dict(Counter(r["a_reason"] for r in rows)))
        print("A_sym decisions:", dict(Counter(r["s_reason"] for r in rows)))


if __name__ == "__main__":
    main()
