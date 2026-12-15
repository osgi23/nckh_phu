"""Phase 4: label-free arbiter between a k-constrained solution Z_k (config
C*) and the unconstrained baseline Z_u, exactly as pre-declared in
khai_bao_truoc_giai_doan_2_4.md. alpha = 0.05 is fixed; nothing is tuned.

Rule A: if Z_u has k clusters -> Z_k. Otherwise, for every pair of Z_k
clusters that Z_u merges (same majority Z_u label), project the union onto the
line joining the two means and run Hartigan's dip test. All merged pairs
unimodal (p > alpha) -> Z_u, else Z_k.
Rule B: on Z_k alone, repeatedly merge the closest pair (by mean distance)
whose projection is unimodal, until no pair is.

Suites: "arb" = the pre-declared synthetic arbiter suite; "dev" = the
original dev suite of screen.py (baseline never merges there).
Usage: arbiter_dev.py OUT.jsonl '<C* overrides json>' [SEEDS] [WORKERS] [suites]
"""
import copy
import itertools
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

CODE = Path(__file__).resolve().parents[3]/"2_models_code"
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(Path(__file__).resolve().parent))

ALPHA = 0.05


def base_cfg():
    cfg = json.loads((CODE/"configs"/"corrected_reference.json").read_text())
    cfg.update(population=80, generations=100, use_gpu=False)
    return cfg


def minmax(X):
    lo, hi = X.min(axis=0), X.max(axis=0)
    return (X-lo)/np.where(hi > lo, hi-lo, 1.0)


def arbiter_suite():
    """Pre-declared configurations. Returns list of (tag, order, maker)."""
    out = []
    order = 300
    for sep, dims in itertools.product((3.0, 4.0), (2, 5)):
        out.append((f"tiny_sep{sep}_D{dims}", order, ("tiny", sep, dims)))
        order += 1
    for sep in (2.5, 3.0):
        out.append((f"iris_like_sep{sep}", order, ("iris", sep, 4)))
        order += 1
    for sep in (3.0, 4.0):
        out.append((f"square4_sep{sep}", order, ("square", sep, 4)))
        order += 1
    return out


def make_arb(spec, seed):
    kind, sep, dims = spec
    rng = np.random.default_rng(seed)
    if kind == "tiny":
        sizes = [140, 80, 50, 35, 20, 6, 3, 3]
        big = 5
        radius = sep/(2*np.sin(np.pi/big))  # adjacent big centres `sep` apart
        centres = np.zeros((8, dims))
        for i in range(big):
            centres[i, 0] = radius*np.cos(2*np.pi*i/big)
            centres[i, 1] = radius*np.sin(2*np.pi*i/big)
        for t, host in zip(range(big, 8), (0, 1, 2)):
            u = rng.normal(size=dims)
            centres[t] = centres[host]+1.5*u/np.linalg.norm(u)
    elif kind == "iris":
        sizes = [50, 50, 50]
        centres = np.zeros((3, dims))
        centres[0, 0] = 6.0
        centres[2, 1] = sep
    else:
        sizes = [50]*4
        centres = np.zeros((4, dims))
        centres[1, 0] = centres[3, 0] = sep
        centres[2, 1] = centres[3, 1] = sep
    X = np.vstack([rng.normal(c, 1.0, (n, dims)) for c, n in zip(centres, sizes)])
    y = np.repeat(np.arange(len(sizes)), sizes)
    return minmax(X), y, len(sizes)


def dip_unimodal(X, a, b):
    import diptest
    ca, cb = X[a].mean(axis=0), X[b].mean(axis=0)
    axis = cb-ca
    norm = np.linalg.norm(axis)
    if norm < 1e-12:
        return True, 1.0
    proj = np.r_[X[a] @ axis, X[b] @ axis]/norm
    if len(proj) < 4:
        return True, 1.0
    _, p = diptest.diptest(proj)
    return bool(p > ALPHA), float(p)


def rule_a(X, zk, zu, k):
    if len(np.unique(zu)) >= k:
        return zk, {"a_reason": "zu_full_k"}
    majority = {c: np.bincount(zu[zk == c]).argmax() for c in np.unique(zk)}
    pairs = [(i, j) for i, j in itertools.combinations(sorted(majority), 2)
             if majority[i] == majority[j]]
    if not pairs:
        return zk, {"a_reason": "no_merged_pair"}
    tests = [dip_unimodal(X, zk == i, zk == j) for i, j in pairs]
    if all(u for u, _ in tests):
        return zu, {"a_reason": "all_unimodal", "a_pairs": len(pairs)}
    return zk, {"a_reason": "some_bimodal", "a_pairs": len(pairs),
                "a_unimodal": sum(u for u, _ in tests)}


def rule_a_sym(X, z1, z2):
    """EXPLORATORY, added after phase 4 (not pre-declared). Rule A assumed the
    constrained solution never has fewer clusters; Lamarckian C* broke that.
    Symmetric form: let `many` be the solution with more clusters and `few`
    the other. Same dip test on the pairs of `many` that `few` merges: all
    unimodal -> few, else many. Equal counts -> z1."""
    n1, n2 = len(np.unique(z1)), len(np.unique(z2))
    if n1 == n2:
        return z1, {"s_reason": "equal_counts"}
    many, few = (z1, z2) if n1 > n2 else (z2, z1)
    majority = {c: np.bincount(few[many == c]).argmax() for c in np.unique(many)}
    pairs = [(i, j) for i, j in itertools.combinations(sorted(majority), 2)
             if majority[i] == majority[j]]
    if not pairs:
        return many, {"s_reason": "no_merged_pair"}
    if all(dip_unimodal(X, many == i, many == j)[0] for i, j in pairs):
        return few, {"s_reason": "all_unimodal"}
    return many, {"s_reason": "some_bimodal"}


def rule_b(X, zk):
    z = zk.copy()
    merges = 0
    while len(np.unique(z)) > 1:
        labels = np.unique(z)
        means = {c: X[z == c].mean(axis=0) for c in labels}
        pairs = sorted(itertools.combinations(labels, 2),
                       key=lambda p: np.linalg.norm(means[p[0]]-means[p[1]]))
        for i, j in pairs:
            if dip_unimodal(X, z == i, z == j)[0]:
                z[z == j] = i
                merges += 1
                break
        else:
            break
    return z, {"b_merges": merges}


def run_task(task):
    suite, tag, order, run, overrides = task
    from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score
    from common.registry import fit_method
    cfg0 = base_cfg()
    if suite == "arb":
        X, y, k = make_arb(SPECS[tag], int(np.random.SeedSequence([2026, order, 999]).generate_state(1)[0]))
    else:
        X, y, k = DEV[tag]
    seed = int(np.random.SeedSequence([cfg0["seed"], order, run]).generate_state(1)[0])
    zu = fit_method("DP-GA-PFCM", X, k, np.random.default_rng(seed),
                    copy.deepcopy(cfg0)).labels(cfg0["hard_labels"])
    cstar = dict(copy.deepcopy(cfg0), **overrides)
    zk = fit_method("DP-GA-PFCM", X, k, np.random.default_rng(seed),
                    cstar).labels(cstar["hard_labels"])
    za, ia = rule_a(X, zk, zu, k)
    zb, ib = rule_b(X, zk)
    zs, is_ = rule_a_sym(X, zk, zu)
    rec = {"suite": suite, "dataset": tag, "run": run+1, "seed": seed, "k": k, "n": int(len(X))}
    for name, z in (("zu", zu), ("zk", zk), ("a", za), ("b", zb), ("s", zs)):
        rec[f"{name}_ari"] = float(adjusted_rand_score(y, z))
        rec[f"{name}_ami"] = float(adjusted_mutual_info_score(y, z))
        rec[f"{name}_clusters"] = int(len(np.unique(z)))
    rec.update(ia)
    rec.update(ib)
    rec.update(is_)
    return rec


SPECS, DEV = {}, {}


def init_worker(specs, dev):
    SPECS.update(specs)
    DEV.update(dev)


def main():
    out = Path(sys.argv[1])
    overrides = json.loads(sys.argv[2])
    seeds = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else os.cpu_count()
    suites = sys.argv[5].split(",") if len(sys.argv) > 5 else ["arb", "dev"]
    specs = {tag: spec for tag, _, spec in arbiter_suite()}
    dev = {}
    tasks = []
    if "arb" in suites:
        tasks += [("arb", tag, order, run, overrides)
                  for tag, order, _ in arbiter_suite() for run in range(seeds)]
    if "dev" in suites:
        from ablation_dev import datasets
        for slug, order, X, y, k in datasets():
            dev[slug] = (X, y, k)
            tasks += [("dev", slug, order, run, overrides) for run in range(seeds)]
    done = set()
    if out.exists():
        for line in out.read_text().splitlines():
            r = json.loads(line)
            done.add((r["suite"], r["dataset"], r["run"]))
    tasks = [t for t in tasks if (t[0], t[1], t[3]+1) not in done]
    print(f"{len(tasks)} tasks", file=sys.stderr, flush=True)
    with Pool(workers, initializer=init_worker, initargs=(specs, dev)) as pool, out.open("a") as fh:
        for rec in pool.imap_unordered(run_task, tasks, chunksize=1):
            fh.write(json.dumps(rec)+"\n")
            fh.flush()


if __name__ == "__main__":
    main()
