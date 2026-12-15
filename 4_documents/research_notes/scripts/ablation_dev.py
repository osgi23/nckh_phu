"""Phase 2-3: 2^5 factorial ablation of the SD-MGA-PFCM components (ported
from branch main) on the DEVELOPMENT suite only, plus matched baselines.

Factors (all on top of corrected_reference = fitness fcm_reference):
  D  center_selection=dispersion, dispersion_cap=True        (main H2, capped)
  S  separation_regularizer=0.05 absolute + degenerate barrier (main H1 as-is)
  L  lamarckian=True                                          (main H3)
  B  main's parameter bounds and b=0.1                        (main config)
  G  selection=linear + mutation_precision_range              (main GA operators)
Cell "00000" is the baseline; seeds are those of screen.py, so it must match
the earlier screens bit-for-bit.

Extra arms (same seeds):
  m4_faithful : configs/main_sd_mga_pfcm.json as published on main (pop 50 x
                gen 60, uncapped D-DPC)
  wsweep      : label-free fuzzifier selection + one PFCM run, no GA
  multistart  : R Forgy restarts of PFCM (a=b=1, w=eta=2), best by the same
                fcm_reference objective the GA minimises. Budget-matched:
                R*max_iter ~= population*(generations+1) single steps.

No labels are used by any arm. Labels only enter quality().
Usage: ablation_dev.py OUT.jsonl [SEEDS] [WORKERS]
"""
import copy
import itertools
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

CODE = Path(__file__).resolve().parents[3]/"2_models_code"
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(Path(__file__).resolve().parent))

FACTORS = "DSLBG"
MAIN_BOUNDS = {"a": [0.5, 5.0], "b": [0.001, 0.5], "w": [1.1, 3.0], "eta": [1.1, 3.0]}


def base_cfg():
    cfg = json.loads((CODE/"configs"/"corrected_reference.json").read_text())
    cfg.update(population=80, generations=100, use_gpu=False)
    return cfg


def cell_cfg(bits):
    cfg = base_cfg()
    on = dict(zip(FACTORS, bits))
    if on["D"] == "1":
        cfg.update(center_selection="dispersion", dispersion_cap=True)
    if on["S"] == "1":
        cfg.update(separation_regularizer=0.05, separation_mode="absolute",
                   penalize_degenerate_centers=True, min_center_distance=0.02)
    if on["L"] == "1":
        cfg.update(lamarckian=True)
    if on["B"] == "1":
        cfg.update(parameter_bounds=copy.deepcopy(MAIN_BOUNDS), a=1.0, b=0.1)
    if on["G"] == "1":
        cfg.update(selection="linear", mutation_precision_range=True)
    return cfg


def datasets():
    from common.data import load_dataset
    from gaussian_data import make_study, make_replicate, condition_slug
    out = []
    for order, slug in enumerate(["pima", "rice", "wifi"], start=101):
        X, y, meta = load_dataset(slug)
        out.append((slug, order, X, y, meta["paper_k"]))
    synth = [(3, 2, 1.5), (3, 2, 2.5), (4, 5, 2.0), (4, 5, 3.0),
             (6, 2, 2.0), (8, 2, 2.0), (8, 5, 3.0)]
    clean = condition_slug(0.0)
    for order, (nc, dims, sep) in enumerate(synth, start=201):
        study = make_study(nc=nc, dimensions=dims, samples=500, rates=(0.0,), seed=2026)
        study["center_separation"] = sep
        arrays = make_replicate(study, 0)
        out.append((f"gauss_nc{nc}_L{dims}_sep{sep}", order,
                    arrays["X_scaled_"+clean], arrays["y_"+clean], nc))
    return out


def multistart(X, k, cfg, rng):
    from common.numerics import memberships, solve_pfcm, squared_distance
    restarts = max(int(round(cfg["population"]*(cfg["generations"]+1)/cfg["max_iter"])), 1)
    best, best_score = None, np.inf
    for _ in range(restarts):
        centres = X[rng.choice(len(X), k, replace=False)].copy()
        res = solve_pfcm(X, centres, dict(cfg, a=1.0, b=1.0, w=2.0, eta=2.0))
        d2 = squared_distance(X, res.centers)
        u = memberships(d2, 2.0)
        score = float((u**2*d2).sum())
        if score < best_score:
            best, best_score = res, score
    return best, {"restarts": restarts}


def run_task(task):
    arm, slug, order, k, run = task
    from sklearn.metrics import adjusted_mutual_info_score
    from common.metrics import quality
    from common.registry import fit_method
    X, y = DATA[slug]
    cfg = base_cfg()
    seed = int(np.random.SeedSequence([cfg["seed"], order, run]).generate_state(1)[0])
    rng = np.random.default_rng(seed)
    started = time.perf_counter()
    extra = {}
    if arm == "m4_faithful":
        cfg = json.loads((CODE/"configs"/"main_sd_mga_pfcm.json").read_text())
        cfg.update(use_gpu=False)
        res = fit_method("DP-GA-PFCM", X, k, rng, cfg)
    elif arm == "wsweep":
        from common.consensus import select_fuzzifier
        from common.density_peak import density_peak_centers
        from common.numerics import solve_pfcm
        w, info = select_fuzzifier(X, k, copy.deepcopy(cfg), rng)
        anchors, _ = density_peak_centers(X, k, cfg)
        res = solve_pfcm(X, anchors.copy(), dict(cfg, a=1.0, b=1.0, w=w, eta=2.0))
        extra = {"w_selected": w, "w_fell_back": info["fell_back"]}
    elif arm == "multistart":
        res, extra = multistart(X, k, cfg, rng)
    else:
        cfg = cell_cfg(arm)
        res = fit_method("DP-GA-PFCM", X, k, rng, cfg)
        extra = {"w": res.diagnostics["best_chromosome"][-2]}
    labels = res.labels(cfg["hard_labels"])
    return {"arm": arm, "dataset": slug, "run": run+1, "seed": seed, "k": k,
            "n": int(len(X)), "seconds": time.perf_counter()-started,
            "ami": float(adjusted_mutual_info_score(y, labels)),
            **quality(y, labels), **extra}


DATA = {}


def init_worker(data):
    DATA.update(data)


def main():
    out = Path(sys.argv[1])
    seeds = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else os.cpu_count()
    sets = datasets()
    data = {slug: (X, y) for slug, _, X, y, _ in sets}
    arms = ["".join(b) for b in itertools.product("01", repeat=len(FACTORS))]
    arms += ["m4_faithful", "wsweep", "multistart"]
    done = set()
    if out.exists():
        for line in out.read_text().splitlines():
            r = json.loads(line)
            done.add((r["arm"], r["dataset"], r["run"]))
    tasks = [(arm, slug, order, k, run) for slug, order, _, _, k in sets
             for run in range(seeds) for arm in arms
             if (arm, slug, run+1) not in done]
    # Longest datasets first so the pool does not end on one straggler.
    size = {slug: len(X) for slug, (X, _) in data.items()}
    tasks.sort(key=lambda t: -size[t[1]])
    print(f"{len(tasks)} tasks, {len(done)} already done", file=sys.stderr, flush=True)
    with Pool(workers, initializer=init_worker, initargs=(data,)) as pool, out.open("a") as fh:
        for i, rec in enumerate(pool.imap_unordered(run_task, tasks, chunksize=1), 1):
            fh.write(json.dumps(rec)+"\n")
            fh.flush()
            if i % 50 == 0:
                print(f"{i}/{len(tasks)}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
