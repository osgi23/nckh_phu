"""Round 2: compare candidate methods suggested by the new findings, on the
suites declared in vong2_khai_bao.md. No labels are used by any method or
arbiter; labels only enter the metrics.

Base solutions per (dataset, seed):
  P0 baseline corrected_reference (pop 80 x gen 100)
  P1 C* = P0 + Lamarckian
  P2 M4 of branch main, as published (pop 50 x gen 60, uncapped D-DPC)
  P3 M4 with capped D-DPC (dispersion_cap=True)
  WS w-sweep (label-free fuzzifier selection + one PFCM run, no GA)
Arbiters (pick one of the candidate partitions; never create a new one):
  A_dip(P1|P0)  pre-declared rule A of round 1
  A_dip(P2|P0)  same rule with M4 as the k-full candidate
  A_split(P1|P0) rule A with a sample-split dip test (Gao, Bien & Witten 2024)
  BIC{P0,P2}, ICL{P0,P2}, BIC{all}, ICL{all}: diagonal Gaussian mixture
      initialised at each candidate partition and refined by EM; lowest
      criterion wins (BIC: Schwarz; ICL: Biernacki et al. 2000 = BIC + 2*entropy)
  SIL{P0,P2}  silhouette, reference only (known to favour merged solutions)
Usage: compare_methods.py SUITE OUT.jsonl [SEEDS] [WORKERS] [DATA_DIR]
"""
import copy
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CODE = HERE.parents[2]/"2_models_code"
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(HERE))

from arbiter_dev import ALPHA, rule_a  # noqa: E402

BASE = json.loads((CODE/"configs"/"corrected_reference.json").read_text())
BASE.update(population=80, generations=100, use_gpu=False)
M4 = json.loads((CODE/"configs"/"main_sd_mga_pfcm.json").read_text())
M4.update(use_gpu=False)

FRESH = {
    "fcps": ["atom", "chainlink", "hepta", "lsun", "target", "tetra", "twodiamonds", "wingnut"],
    "sipu": ["a1", "pathbased", "r15", "spiral"],
    "wut": ["cross", "graph", "mk1", "mk2", "mk3", "mk4", "smile", "twosplashes", "windows",
            "x1", "x2", "x3", "z1", "z2", "z3"],
    "graves": ["dense", "fuzzyx", "line", "parabolic", "ring", "ring_outliers", "zigzag"],
}
UCI = ["ionosphere", "sonar", "statlog", "wdbc", "yeast"]


def minmax(X):
    lo, hi = X.min(axis=0), X.max(axis=0)
    return (X-lo)/np.where(hi > lo, hi-lo, 1.0)


def load_cdv1(data_dir, path):
    X = np.loadtxt(Path(data_dir)/f"{path}.data.gz", ndmin=2)
    y = np.loadtxt(Path(data_dir)/f"{path}.labels0.gz", dtype=int)
    return minmax(X), y, int(len(np.unique(y[y > 0])))


def suite_items(suite, data_dir):
    """Yield (tag, order, loader-args). Orders/seeds match earlier scripts."""
    if suite == "dev":
        from ablation_dev import datasets
        return [(slug, order, ("dev", slug)) for slug, order, _, _, _ in datasets()]
    if suite == "arb":
        from arbiter_dev import arbiter_suite
        return [(tag, order, ("arb", tag)) for tag, order, _ in arbiter_suite()]
    if suite == "test":
        from common.data import dataset_names, load_dataset
        return [(s, load_dataset(s)[2]["table1_order"], ("paper", s))
                for s in dataset_names("su_dung")]
    if suite == "uci":
        return [(n, 500+i, ("cdv1", f"uci/{n}")) for i, n in enumerate(UCI)]
    if suite == "fresh":
        items, order = [], 700
        for battery, names in FRESH.items():
            for n in names:
                items.append((f"{battery}/{n}", order, ("cdv1", f"{battery}/{n}")))
                order += 1
        return items
    raise ValueError(suite)


def load_item(spec, data_dir):
    kind, key = spec
    if kind == "dev":
        from ablation_dev import datasets
        for slug, _, X, y, k in datasets():
            if slug == key:
                return X, y, k
    if kind == "arb":
        from arbiter_dev import arbiter_suite, make_arb
        for tag, order, s in arbiter_suite():
            if tag == key:
                return make_arb(s, int(np.random.SeedSequence([2026, order, 999]).generate_state(1)[0]))
    if kind == "paper":
        from common.data import load_dataset
        X, y, meta = load_dataset(key)
        return X, y, meta["paper_k"]
    if kind == "cdv1":
        return load_cdv1(data_dir, key)
    raise ValueError(spec)


def dip_split(X, a, b, rng):
    """Sample-splitting version of the rule-A dip test (after Gao, Bien &
    Witten 2024): the projection axis is estimated on a random half of the
    pooled pair and the dip test is run on the other half only. This removes
    the reuse of the same points for the direction; the labels themselves
    were still formed on all points, so it is a partial remedy only."""
    import diptest
    idx = np.flatnonzero(a | b)
    if len(idx) < 8:
        return True
    perm = rng.permutation(idx)
    fit, held = perm[:len(perm)//2], perm[len(perm)//2:]
    fa, fb = fit[a[fit]], fit[b[fit]]
    if len(fa) == 0 or len(fb) == 0:
        return True
    axis = X[fb].mean(axis=0)-X[fa].mean(axis=0)
    norm = np.linalg.norm(axis)
    if norm < 1e-12 or len(held) < 4:
        return True
    _, p = diptest.diptest(X[held] @ axis/norm)
    return bool(p > ALPHA)


def rule_a_split(X, zk, zu, k, rng):
    """Rule A with dip_split in place of the full-data dip test."""
    import itertools
    if len(np.unique(zu)) >= k:
        return zk
    majority = {c: np.bincount(zu[zk == c]).argmax() for c in np.unique(zk)}
    pairs = [(i, j) for i, j in itertools.combinations(sorted(majority), 2)
             if majority[i] == majority[j]]
    if pairs and all(dip_split(X, zk == i, zk == j, rng) for i, j in pairs):
        return zu
    return zk


def gmm_criteria(X, z):
    """BIC and ICL of a diagonal GMM started at partition z (EM-refined)."""
    from sklearn.mixture import GaussianMixture
    labels = np.unique(z)
    n, d = X.shape
    floor = 1e-3*X.var(axis=0).mean()+1e-9
    means = np.array([X[z == c].mean(axis=0) for c in labels])
    var = np.array([X[z == c].var(axis=0) if (z == c).sum() > 1 else np.zeros(d) for c in labels])
    var = np.maximum(var, floor)
    weights = np.array([(z == c).mean() for c in labels])
    gm = GaussianMixture(n_components=len(labels), covariance_type="diag", weights_init=weights,
                         means_init=means, precisions_init=1.0/var, reg_covar=floor,
                         max_iter=100, random_state=0)
    try:
        gm.fit(X)
    except Exception:
        return np.inf, np.inf
    bic = float(gm.bic(X))
    tau = np.clip(gm.predict_proba(X), 1e-300, 1.0)
    entropy = float(-(tau*np.log(tau)).sum())
    return bic, bic+2.0*entropy


def silhouette(X, z):
    from sklearn.metrics import silhouette_score
    if len(np.unique(z)) < 2:
        return -1.0
    if len(X) > 3000:
        idx = np.random.default_rng(0).choice(len(X), 3000, replace=False)
        return float(silhouette_score(X[idx], z[idx]))
    return float(silhouette_score(X, z))


def run_task(task):
    suite, tag, order, run, spec, data_dir = task
    from sklearn.metrics import adjusted_mutual_info_score
    from common.consensus import select_fuzzifier
    from common.density_peak import density_peak_centers
    from common.metrics import quality
    from common.numerics import solve_pfcm
    from common.registry import fit_method
    X, y, k = load_item(spec, data_dir)
    keep = y > 0 if suite in ("uci", "fresh") else np.ones(len(y), bool)
    seed = int(np.random.SeedSequence([BASE["seed"], order, run]).generate_state(1)[0])
    rec = {"suite": suite, "dataset": tag, "run": run+1, "seed": seed, "k": k, "n": int(len(X))}
    sols, secs = {}, {}

    def fit(name, cfg):
        t = time.perf_counter()
        sols[name] = fit_method("DP-GA-PFCM", X, k, np.random.default_rng(seed),
                                copy.deepcopy(cfg)).labels(cfg["hard_labels"])
        secs[name] = time.perf_counter()-t

    fit("P0", BASE)
    fit("P1", dict(BASE, lamarckian=True))
    fit("P2", M4)
    fit("P3", dict(M4, dispersion_cap=True))
    t = time.perf_counter()
    rng = np.random.default_rng(seed)
    w, _ = select_fuzzifier(X, k, copy.deepcopy(BASE), rng)
    anchors, _ = density_peak_centers(X, k, BASE)
    sols["WS"] = solve_pfcm(X, anchors.copy(), dict(BASE, a=1.0, b=1.0, w=w, eta=2.0)).labels(
        BASE["hard_labels"])
    secs["WS"] = time.perf_counter()-t

    crit = {name: gmm_criteria(X, z) for name, z in sols.items() if name != "WS"}
    for name, (b, i) in crit.items():
        rec[f"{name}_bic"], rec[f"{name}_icl"] = b, i

    sols["A_dip_P1"], _ = rule_a(X, sols["P1"], sols["P0"], k)
    sols["A_dip_P2"], _ = rule_a(X, sols["P2"], sols["P0"], k)
    sols["A_split_P1"] = rule_a_split(X, sols["P1"], sols["P0"], k,
                                      np.random.default_rng([seed, 7]))
    for tagc, j in (("BIC", 0), ("ICL", 1)):
        for group, names in (("02", ("P0", "P2")), ("all", ("P0", "P1", "P2", "P3"))):
            pick = min(names, key=lambda n: crit[n][j])
            sols[f"{tagc}_{group}"] = sols[pick]
            rec[f"{tagc}_{group}_pick"] = pick
    sil = {n: silhouette(X, sols[n]) for n in ("P0", "P2")}
    pick = max(sil, key=sil.get)
    sols["SIL_02"] = sols[pick]
    rec["SIL_02_pick"] = pick

    for name, z in sols.items():
        q = quality(y[keep], z[keep])
        rec[f"{name}_ari"] = q["ari"]
        rec[f"{name}_ami"] = float(adjusted_mutual_info_score(y[keep], z[keep]))
        rec[f"{name}_purity"] = q["accuracy_purity"]
        rec[f"{name}_clusters"] = int(len(np.unique(z)))
    for name, s in secs.items():
        rec[f"{name}_seconds"] = s
    return rec


def main():
    suite, out = sys.argv[1], Path(sys.argv[2])
    seeds = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else os.cpu_count()
    data_dir = sys.argv[5] if len(sys.argv) > 5 else "/home/user/gagolews/clustering-data-v1"
    done = set()
    if out.exists():
        done = {(r["dataset"], r["run"]) for r in map(json.loads, out.read_text().splitlines())}
    items = suite_items(suite, data_dir)
    tasks = [(suite, tag, order, run, spec, data_dir) for tag, order, spec in items
             for run in range(seeds) if (tag, run+1) not in done]
    print(f"{len(tasks)} tasks", file=sys.stderr, flush=True)
    with Pool(workers) as pool, out.open("a") as fh:
        for rec in pool.imap_unordered(run_task, tasks, chunksize=1):
            fh.write(json.dumps(rec)+"\n")
            fh.flush()


if __name__ == "__main__":
    main()
