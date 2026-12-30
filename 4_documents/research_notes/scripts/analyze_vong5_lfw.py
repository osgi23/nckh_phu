# -*- coding: utf-8 -*-
"""Statistical analysis for Round 5 LFW-DP-GA-PFCM confirmation test (clean + noise stress)."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[3]
PAPER_CSV = ROOT / "2_models_code" / "reference" / "paper_metrics.csv"


def holm_adjust(pvals):
    m = len(pvals)
    order = np.argsort(pvals)
    adj = np.empty(m, dtype=float)
    running = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, pvals[idx] * (m - rank))
        running = max(running, val)
        adj[idx] = running
    return adj


def paired_wilcoxon(x, y):
    diff = np.asarray(x, dtype=float) - np.asarray(y, dtype=float)
    if np.all(np.abs(diff) < 1e-12):
        return 1.0
    return float(wilcoxon(diff, alternative="two-sided", zero_method="wilcox").pvalue)


def bootstrap_ci(diff, n_boot=10000, seed=2026):
    rng = np.random.default_rng(seed)
    diff = np.asarray(diff, dtype=float)
    idx = rng.integers(0, len(diff), (n_boot, len(diff)))
    means = diff[idx].mean(axis=1)
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def load_paper_ref(metric_key):
    ref = {}
    with open(PAPER_CSV, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["stage"] == "2" and row["method"] == "DP-GA-PFCM" and row["metric"] == metric_key:
                ref[row["dataset"]] = float(row["mean"])
    return ref


def analyze_file(path, title, metric="ari"):
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    datasets = sorted({r["dataset"] for r in rows})
    arms = ["p0", "m4", "lfw_m4", "lfw_p0"]

    paper_metric_map = {"ari": "ari", "purity": "accuracy_purity", "nmi": "nmi"}
    paper_ref = load_paper_ref(paper_metric_map[metric]) if metric in paper_metric_map else {}

    by_ds = {d: {a: [] for a in arms} for d in datasets}
    for r in rows:
        for a in arms:
            by_ds[r["dataset"]][a].append(r[f"{a}_{metric}"])

    print(f"\n================ {title} ({metric.upper()}, n_ds={len(datasets)}) ================")
    header = f"{'Dataset':15s} | {'Paper':6s} | {'P0 (80x100)':13s} | {'M4 (50x60)':13s} | {'LFW_M4 (50x60)':14s} | {'LFW_P0 (80x100)':15s} | {'Δ(LFW-P0)':9s} | {'pH(P0)':8s} | {'Δ(LFW-M4)':9s} | {'pH(M4)':8s}"
    print(header)
    print("-" * len(header))

    p_vs_p0 = [paired_wilcoxon(by_ds[d]["lfw_m4"], by_ds[d]["p0"]) for d in datasets]
    p_vs_m4 = [paired_wilcoxon(by_ds[d]["lfw_m4"], by_ds[d]["m4"]) for d in datasets]
    ph_p0 = holm_adjust(p_vs_p0)
    ph_m4 = holm_adjust(p_vs_m4)

    ds_means = {a: [] for a in arms}
    ds_sds = {a: [] for a in arms}

    for i, d in enumerate(datasets):
        vals = {}
        for a in arms:
            arr = np.asarray(by_ds[d][a])
            ds_means[a].append(float(arr.mean()))
            ds_sds[a].append(float(arr.std(ddof=1)))
            vals[a] = f"{arr.mean():.4f}±{arr.std(ddof=1):.3f}"
        dp0 = ds_means["lfw_m4"][-1] - ds_means["p0"][-1]
        dm4 = ds_means["lfw_m4"][-1] - ds_means["m4"][-1]
        pref = f"{paper_ref[d]:.3f}" if d in paper_ref else "  —   "
        sig_p0 = "*" if ph_p0[i] < 0.05 else " "
        sig_m4 = "*" if ph_m4[i] < 0.05 else " "
        print(
            f"{d:15s} | {pref:6s} | {vals['p0']:13s} | {vals['m4']:13s} | "
            f"{vals['lfw_m4']:14s} | {vals['lfw_p0']:15s} | "
            f"{dp0:+9.4f} | {ph_p0[i]:.2e}{sig_p0} | {dm4:+9.4f} | {ph_m4[i]:.2e}{sig_m4}"
        )

    print("-" * len(header))
    paper_mean = np.mean([paper_ref[d] for d in datasets if d in paper_ref]) if paper_ref else np.nan
    print(
        f"{'MEAN':15s} | {paper_mean:6.4f} | "
        f"{np.mean(ds_means['p0']):.4f} (SD {np.mean(ds_sds['p0']):.3f}) | "
        f"{np.mean(ds_means['m4']):.4f} (SD {np.mean(ds_sds['m4']):.3f}) | "
        f"{np.mean(ds_means['lfw_m4']):.4f} (SD {np.mean(ds_sds['lfw_m4']):.3f}) | "
        f"{np.mean(ds_means['lfw_p0']):.4f} (SD {np.mean(ds_sds['lfw_p0']):.3f})"
    )

    # Dataset-level paired tests (primary H1a & H1b with Holm over 2)
    diff_p0 = np.asarray(ds_means["lfw_m4"]) - np.asarray(ds_means["p0"])
    diff_m4 = np.asarray(ds_means["lfw_m4"]) - np.asarray(ds_means["m4"])
    diff_lp0 = np.asarray(ds_means["lfw_p0"]) - np.asarray(ds_means["p0"])
    p_raw = [paired_wilcoxon(ds_means["lfw_m4"], ds_means["p0"]),
             paired_wilcoxon(ds_means["lfw_m4"], ds_means["m4"])]
    p_h = holm_adjust(p_raw)
    ci_p0 = bootstrap_ci(diff_p0)
    ci_m4 = bootstrap_ci(diff_m4)
    ci_lp0 = bootstrap_ci(diff_lp0)
    p_lp0 = paired_wilcoxon(ds_means["lfw_p0"], ds_means["p0"])

    print(f"\nDataset-level summary ({metric.upper()}, n={len(datasets)}):")
    print(f"  H1a LFW_M4 - P0 : Δ={diff_p0.mean():+.4f}, 95% CI=[{ci_p0[0]:+.4f}, {ci_p0[1]:+.4f}], p={p_raw[0]:.4f}, p_Holm={p_h[0]:.4f}, wins={(diff_p0>0).sum()}/{len(datasets)} (sig+={( (diff_p0>0)&(ph_p0<0.05) ).sum()}, sig-={( (diff_p0<0)&(ph_p0<0.05) ).sum()})")
    print(f"  H1b LFW_M4 - M4 : Δ={diff_m4.mean():+.4f}, 95% CI=[{ci_m4[0]:+.4f}, {ci_m4[1]:+.4f}], p={p_raw[1]:.4f}, p_Holm={p_h[1]:.4f}, wins={(diff_m4>0).sum()}/{len(datasets)} (sig+={( (diff_m4>0)&(ph_m4<0.05) ).sum()}, sig-={( (diff_m4<0)&(ph_m4<0.05) ).sum()})")
    print(f"  Abl LFW_P0 - P0 : Δ={diff_lp0.mean():+.4f}, 95% CI=[{ci_lp0[0]:+.4f}, {ci_lp0[1]:+.4f}], p={p_lp0:.4f}, wins={(diff_lp0>0).sum()}/{len(datasets)}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        for m in ("ari", "purity", "ami"):
            analyze_file(p, Path(p).stem, metric=m)
