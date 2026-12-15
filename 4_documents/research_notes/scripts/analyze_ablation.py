"""Analyse the dev factorial (ablation_dev.py output).

Primary inference is at DATASET level (n = number of datasets): per dataset,
average the paired on-minus-off difference over seeds and over the other
factors' levels, then a two-sided Wilcoxon over datasets, Holm-corrected over
the five factors. Equivalence: 90% bootstrap CI of the dataset-level mean
inside the ROPE [-0.01, +0.01] ARI. Reliability: per dataset, SD over seeds,
compared as log SD ratio (on/off) with a bootstrap CI over datasets.

Usage: analyze_ablation.py IN.jsonl [metric]
"""
import itertools
import json
import sys
from collections import defaultdict

import numpy as np
from scipy.stats import wilcoxon

FACTORS = "DSLBG"
NAMES = {"D": "D-DPC (capped)", "S": "H1 separation + barrier", "L": "Lamarckian",
         "B": "main's bounds, b=0.1", "G": "linear selection + k in {4..20}"}
ROPE = 0.01
RNG = np.random.default_rng(2026)


def holm(pvalues):
    order = np.argsort(pvalues)
    adjusted = np.empty(len(pvalues))
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvalues)-rank)*pvalues[i]))
        adjusted[i] = running
    return adjusted


def boot_ci(values, level=0.90, reps=10000):
    values = np.asarray(values)
    draws = RNG.choice(values, (reps, len(values)), replace=True).mean(axis=1)
    lo, hi = np.quantile(draws, [(1-level)/2, 1-(1-level)/2])
    return float(lo), float(hi)


def wil(diff):
    diff = np.asarray(diff)
    if np.allclose(diff, 0):
        return 1.0
    return float(wilcoxon(diff).pvalue)


def main():
    path = sys.argv[1]
    metric = sys.argv[2] if len(sys.argv) > 2 else "ari"
    rows = [json.loads(l) for l in open(path)]
    val = {(r["arm"], r["dataset"], r["run"]): r[metric] for r in rows}
    ncl = {(r["arm"], r["dataset"], r["run"]): r["observed_clusters"] for r in rows}
    kk = {r["dataset"]: r["k"] for r in rows}
    sets = sorted({r["dataset"] for r in rows})
    runs = sorted({r["run"] for r in rows})
    cells = ["".join(b) for b in itertools.product("01", repeat=5)]
    complete = all((c, d, s) in val for c in cells for d in sets for s in runs)
    print(f"# Dev factorial, metric = {metric}, {len(sets)} datasets x {len(runs)} seeds,"
          f" complete = {complete}\n")

    # Main effects
    print("## Main effects (on - off), dataset level\n")
    print("| Factor | mean Δ | 90% CI | datasets +/- | Wilcoxon p | Holm p | in ROPE ±0.01 |"
          " log SD ratio (90% CI) |")
    print("|---|---:|---|---:|---:|---:|---|---|")
    stats = []
    for f, name in NAMES.items():
        i = FACTORS.index(f)
        per_set, sdr = [], []
        for d in sets:
            diffs, sd_on, sd_off = [], [], []
            for c in cells:
                if c[i] != "1":
                    continue
                off = c[:i]+"0"+c[i+1:]
                a = [val.get((c, d, s)) for s in runs]
                b = [val.get((off, d, s)) for s in runs]
                if None in a or None in b:
                    continue
                diffs += list(np.subtract(a, b))
                sd_on.append(np.std(a, ddof=1))
                sd_off.append(np.std(b, ddof=1))
            if diffs:
                per_set.append(np.mean(diffs))
                sdr.append(np.log((np.mean(sd_on)+1e-4)/(np.mean(sd_off)+1e-4)))
        stats.append((f, name, per_set, sdr))
    ps = holm([wil(s[2]) for s in stats])
    for (f, name, per_set, sdr), ph in zip(stats, ps):
        lo, hi = boot_ci(per_set)
        slo, shi = boot_ci(sdr)
        pos = sum(x > 1e-9 for x in per_set)
        neg = sum(x < -1e-9 for x in per_set)
        print(f"| {f}: {name} | {np.mean(per_set):+.4f} | [{lo:+.4f}, {hi:+.4f}] | {pos}/{neg} |"
              f" {wil(per_set):.3f} | {ph:.3f} | {'yes' if -ROPE < lo and hi < ROPE else 'no'} |"
              f" {np.mean(sdr):+.2f} [{slo:+.2f}, {shi:+.2f}] |")

    # Two-factor interactions, dataset level
    print("\n## Two-factor interactions (dataset-level mean of the 2x2 contrast)\n")
    print("| Pair | mean | 90% CI | Wilcoxon p |")
    print("|---|---:|---|---:|")
    for f, g in itertools.combinations(FACTORS, 2):
        i, j = FACTORS.index(f), FACTORS.index(g)
        per_set = []
        for d in sets:
            con = []
            for c in cells:
                if c[i] == "1" and c[j] == "1":
                    def at(x, y):
                        z = list(c); z[i] = x; z[j] = y
                        return "".join(z)
                    for s in runs:
                        v = [val.get((at(x, y), d, s)) for x, y in ("11", "10", "01", "00")]
                        if None not in v:
                            con.append(v[0]-v[1]-v[2]+v[3])
            if con:
                per_set.append(np.mean(con)/2)
        lo, hi = boot_ci(per_set)
        print(f"| {f}x{g} | {np.mean(per_set):+.4f} | [{lo:+.4f}, {hi:+.4f}] | {wil(per_set):.3f} |")

    # Arms
    arms = ["00000", "11111", "m4_faithful", "wsweep", "multistart"]
    best = max(cells, key=lambda c: np.mean([val.get((c, d, s), np.nan) for d in sets for s in runs]))
    if best not in arms:
        arms.insert(2, best)
    print(f"\n## Arms (best factorial cell by dev mean = {best})\n")
    print("| Arm | mean " + metric + " | Δ vs 00000 | datasets +/- | Wilcoxon p | mean SD over seeds |"
          " runs with < k clusters |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    base = {d: np.mean([val[("00000", d, s)] for s in runs]) for d in sets}
    for arm in arms:
        if not all((arm, d, s) in val for d in sets for s in runs):
            print(f"| {arm} | (incomplete) | | | | | |")
            continue
        m = {d: np.mean([val[(arm, d, s)] for s in runs]) for d in sets}
        diff = [m[d]-base[d] for d in sets]
        sd = np.mean([np.std([val[(arm, d, s)] for s in runs], ddof=1) for d in sets])
        low = sum(ncl[(arm, d, s)] < kk[d] for d in sets for s in runs)
        print(f"| {arm} | {np.mean(list(m.values())):.4f} | {np.mean(diff):+.4f} |"
              f" {sum(x > 1e-9 for x in diff)}/{sum(x < -1e-9 for x in diff)} |"
              f" {wil(diff):.3f} | {sd:.4f} | {low}/{len(sets)*len(runs)} |")

    print("\n## Per dataset (mean over seeds)\n")
    print("| Dataset | k | " + " | ".join(arms) + " |")
    print("|---|---:|" + "---:|"*len(arms))
    for d in sets:
        cellsv = []
        for arm in arms:
            v = [val.get((arm, d, s)) for s in runs]
            cellsv.append("—" if None in v else f"{np.mean(v):.3f}±{np.std(v, ddof=1):.3f}")
        print(f"| {d} | {kk[d]} | " + " | ".join(cellsv) + " |")


if __name__ == "__main__":
    main()
