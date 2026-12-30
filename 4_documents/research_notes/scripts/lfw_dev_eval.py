# -*- coding: utf-8 -*-
"""Step 2 evaluation of LFW-DP-GA-PFCM on Controlled Diagnostic Demos + DEV datasets ONLY.
Strictly does NOT touch the 10 paper test datasets or 5 independent UCI datasets.
"""
import copy
import json
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_mutual_info_score
from sklearn.mixture import GaussianMixture

ROOT = Path(__file__).resolve().parents[3]
CODE = ROOT / "2_models_code"
sys.path.insert(0, str(CODE))

from common.data import load_dataset
from common.metrics import quality
from common.registry import fit_method

OUT_DATA = ROOT / "4_documents" / "research_notes" / "data" / "lfw_dev_eval.jsonl"
OUT_DATA.parent.mkdir(parents=True, exist_ok=True)


def minmax(X):
    lo, hi = X.min(axis=0), X.max(axis=0)
    span = np.where(hi > lo, hi - lo, 1.0)
    return (X - lo) / span


def build_diagnostic_demos():
    """Controlled datasets with clear, explainable ground-truth mechanisms."""
    rng = np.random.default_rng(2026)
    demos = []

    # Demo 1: 2D Anisotropic Clusters (tall narrow vs wide flat vs compact)
    # Euclidean spherical PFCM cuts across the elongated clusters; LFW adapts per-cluster axes.
    c1 = rng.normal([0.20, 0.50], [0.025, 0.24], (140, 2))
    c2 = rng.normal([0.62, 0.22], [0.22, 0.025], (140, 2))
    c3 = rng.normal([0.62, 0.78], [0.22, 0.025], (140, 2))
    X1 = minmax(np.vstack([c1, c2, c3]))
    y1 = np.repeat([0, 1, 2], 140)
    demos.append(("demo1_aniso_2d", X1, y1, 3, len(y1)))

    # Demo 2: Multi-Subspace 4D + 4 Pure Noise Dimensions (8D total)
    # Each cluster is compact on a different subset of axes; 4 extra dimensions are uniform noise.
    covs = [
        np.diag([0.01, 0.01, 0.01, 0.01]),
        np.diag([0.25, 0.25, 0.015, 0.015]),
        np.diag([0.015, 0.015, 0.25, 0.25]),
    ]
    means = [
        np.array([0.0, 0.0, 0.0, 0.0]),
        np.array([1.2, 1.2, 0.0, 0.0]),
        np.array([0.0, 0.0, 1.2, 1.2]),
    ]
    X2_sig = np.vstack([rng.multivariate_normal(m, c, 140) for m, c in zip(means, covs)])
    X2 = minmax(np.hstack([X2_sig, rng.uniform(0, 1, (420, 4))]))
    y2 = np.repeat([0, 1, 2], 140)
    demos.append(("demo2_subspace_4d+4n", X2, y2, 3, len(y2)))

    # Demo 3: Demo 2 + 15% Uniform Outliers (tests PFCM typicality T advantage over GMM/K-means!)
    n_out = 63  # 15% of 420
    X3 = np.vstack([X2, rng.uniform(0, 1, (n_out, X2.shape[1]))])
    demos.append(("demo3_subspace+15%out", X3, y2, 3, len(y2)))

    return demos


def build_dev_suite():
    """Real DEV datasets (rice, wifi, pima) - clean, +5 noise dims, +10% outliers."""
    rng = np.random.default_rng(777)
    suite = []
    for dname in ("rice", "wifi", "pima"):
        X, y, meta = load_dataset(dname)
        k = meta["paper_k"]
        # Subsample rice to 1200 stratified points for fast GA screening (keeps exact class balance)
        if len(X) > 1500:
            idx = []
            for cls in np.unique(y):
                c_idx = np.flatnonzero(y == cls)
                take = int(round(1200 * len(c_idx) / len(X)))
                idx.append(rng.choice(c_idx, size=take, replace=False))
            sel = np.sort(np.concatenate(idx))
            X_use, y_use = X[sel], y[sel]
        else:
            X_use, y_use = X, y
        suite.append((f"dev_{dname}_clean", X_use, y_use, k, len(X_use)))
        X_n = np.hstack([X_use, rng.uniform(0, 1, (len(X_use), 5))])
        suite.append((f"dev_{dname}_+5noise", X_n, y_use, k, len(X_use)))
        n_out = max(15, int(round(0.10 * len(X_use))))
        X_o = np.vstack([X_use, rng.uniform(0, 1, (n_out, X_use.shape[1]))])
        suite.append((f"dev_{dname}_+10%out", X_o, y_use, k, len(X_use)))
    return suite


def main():
    p0_base = json.loads((CODE / "configs" / "corrected_reference.json").read_text(encoding="utf-8"))
    m4_base = json.loads((CODE / "configs" / "main_sd_mga_pfcm.json").read_text(encoding="utf-8"))

    # Use matched GA budget across all methods (population=30, generations=30) for clean dev screening
    ga_budget = dict(population=30, generations=30, runs=1, use_gpu=False)

    methods = {
        "P0_Euc": dict(copy.deepcopy(p0_base), **ga_budget, metric_mode="euclidean"),
        "M4_Euc": dict(copy.deepcopy(m4_base), **ga_budget, metric_mode="euclidean"),
        "LFW_P0_r15": dict(copy.deepcopy(p0_base), **ga_budget, metric_mode="diag_mahalanobis", cov_reg=0.15, max_cond=50.0),
        "LFW_M4_r15": dict(copy.deepcopy(m4_base), **ga_budget, metric_mode="diag_mahalanobis", cov_reg=0.15, max_cond=50.0),
        "LFW_M4_r25": dict(copy.deepcopy(m4_base), **ga_budget, metric_mode="diag_mahalanobis", cov_reg=0.25, max_cond=30.0),
    }

    seeds = [1000, 1001, 1002, 1003, 1004]
    all_cases = build_diagnostic_demos() + build_dev_suite()

    t0 = time.perf_counter()
    records = []

    print(f"{'Dataset':24s} | {'P0_Euc':12s} | {'M4_Euc':12s} | {'LFW_P0_r15':12s} | {'LFW_M4_r15':12s} | {'LFW_M4_r25':12s} | {'KM':6s} | {'GMM':6s}")
    print("-" * 116)

    for cname, X, y, k, n_eval in all_cases:
        # Reference K-means & GMM (5 seeds mean)
        km_aris, gmm_aris = [], []
        for s in seeds:
            km_aris.append(quality(y, KMeans(k, n_init=10, random_state=s).fit_predict(X)[:n_eval])["ari"])
            gmm_aris.append(quality(y, GaussianMixture(k, n_init=3, random_state=s).fit_predict(X)[:n_eval])["ari"])

        row_str = [f"{cname:24s}"]
        for mname, cfg in methods.items():
            aris, purs, amis, times = [], [], [], []
            for s in seeds:
                ts = time.perf_counter()
                res = fit_method("DP-GA-PFCM", X, k, np.random.default_rng(s), copy.deepcopy(cfg))
                dt = time.perf_counter() - ts
                labels_eval = res.labels(cfg.get("hard_labels", "membership"))[:n_eval]
                q = quality(y, labels_eval)
                ami = float(adjusted_mutual_info_score(y, labels_eval))
                aris.append(q["ari"])
                purs.append(q["accuracy_purity"])
                amis.append(ami)
                times.append(dt)
                records.append({
                    "case": cname,
                    "method": mname,
                    "seed": s,
                    "ari": q["ari"],
                    "ami": ami,
                    "nmi": q["nmi"],
                    "purity": q["accuracy_purity"],
                    "runtime": dt,
                    "k_obs": int(len(np.unique(labels_eval))),
                    "metric_weights": res.diagnostics.get("metric_weights"),
                })
            row_str.append(f"{np.mean(aris):.3f}±{np.std(aris, ddof=1):.3f}")
        row_str.append(f"{np.mean(km_aris):.3f}")
        row_str.append(f"{np.mean(gmm_aris):.3f}")
        print(" | ".join(row_str), flush=True)

    with open(OUT_DATA, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")

    print(f"\nDone in {time.perf_counter() - t0:.1f}s. Saved {len(records)} records to {OUT_DATA}")


if __name__ == "__main__":
    main()
