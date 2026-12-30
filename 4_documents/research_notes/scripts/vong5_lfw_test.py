# -*- coding: utf-8 -*-
"""Round 5 pre-registered confirmation test for LFW-DP-GA-PFCM on the 10 paper datasets.

Runs 4 paired arms per (dataset, seed):
  p0     : corrected_reference (80x100, euclidean) - matches test_frozen.jsonl zu bit-for-bit
  m4     : main_sd_mga_pfcm (50x60, euclidean)     - matches test_frozen.jsonl m4 bit-for-bit
  lfw_m4 : lfw_sd_mga_pfcm (50x60, diag_mahalanobis, cov_reg=0.15, max_cond=50) [PRIMARY]
  lfw_p0 : corrected_reference + diag_mahalanobis (80x100, cov_reg=0.15, max_cond=50)

Optional noise stress mode (--noise-dims 5) appends D_noise uniform U(0,1) features
to test feature-noise robustness on the exact same 10 benchmarks.
"""
import argparse
import copy
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from sklearn.metrics import adjusted_mutual_info_score

ROOT = Path(__file__).resolve().parents[3]
CODE = ROOT / "2_models_code"
sys.path.insert(0, str(CODE))

P0_CFG = json.loads((CODE / "configs" / "corrected_reference.json").read_text(encoding="utf-8"))
P0_CFG.update(population=80, generations=100, use_gpu=False)

M4_CFG = json.loads((CODE / "configs" / "main_sd_mga_pfcm.json").read_text(encoding="utf-8"))
M4_CFG.update(use_gpu=False)

LFW_M4_CFG = json.loads((CODE / "configs" / "lfw_sd_mga_pfcm.json").read_text(encoding="utf-8"))
LFW_M4_CFG.update(use_gpu=False)

LFW_P0_CFG = dict(copy.deepcopy(P0_CFG), metric_mode="diag_mahalanobis", cov_reg=0.15, max_cond=50.0)


def run_task(task):
    slug, run, noise_dims = task
    from common.data import load_dataset
    from common.metrics import quality
    from common.registry import fit_method

    X, y, meta = load_dataset(slug)
    k = meta["paper_k"]
    if noise_dims > 0:
        seed = int(np.random.SeedSequence([P0_CFG["seed"], 9000 + meta["table1_order"], run]).generate_state(1)[0])
        noise_rng = np.random.default_rng(int(np.random.SeedSequence([9999, meta["table1_order"], run]).generate_state(1)[0]))
        X = np.hstack([X, noise_rng.uniform(0.0, 1.0, (len(X), noise_dims))])
    else:
        seed = int(np.random.SeedSequence([P0_CFG["seed"], meta["table1_order"], run]).generate_state(1)[0])

    rec = {
        "dataset": slug,
        "run": run + 1,
        "seed": seed,
        "k": k,
        "n": int(len(X)),
        "d": int(X.shape[1]),
        "noise_dims": noise_dims,
    }

    arms = (
        ("p0", P0_CFG),
        ("m4", M4_CFG),
        ("lfw_m4", LFW_M4_CFG),
        ("lfw_p0", LFW_P0_CFG),
    )
    for name, cfg in arms:
        t0 = time.perf_counter()
        res = fit_method("DP-GA-PFCM", X, k, np.random.default_rng(seed), copy.deepcopy(cfg))
        rec[f"{name}_seconds"] = time.perf_counter() - t0
        labels = res.labels(cfg.get("hard_labels", "membership"))
        q = quality(y, labels)
        rec[f"{name}_ari"] = q["ari"]
        rec[f"{name}_purity"] = q["accuracy_purity"]
        rec[f"{name}_nmi"] = q["nmi"]
        rec[f"{name}_ami"] = float(adjusted_mutual_info_score(y, labels))
        rec[f"{name}_clusters"] = q["observed_clusters"]
        if name == "lfw_m4" and run == 0:
            rec["lfw_m4_weights_seed1"] = res.diagnostics.get("metric_weights")
    return rec


def main():
    from common.data import dataset_names

    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--noise-dims", type=int, default=0)
    parser.add_argument("--workers", type=int, default=min(16, os.cpu_count() or 4))
    args = parser.parse_args()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if args.out.exists():
        for line in args.out.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done.add((r["dataset"], r["run"]))

    tasks = []
    for slug in dataset_names("su_dung"):
        for run in range(args.runs):
            if (slug, run + 1) not in done:
                tasks.append((slug, run, args.noise_dims))

    print(f"Starting {len(tasks)} tasks (runs={args.runs}, noise_dims={args.noise_dims}, workers={args.workers})", flush=True)
    t0 = time.perf_counter()
    completed = 0
    with Pool(args.workers) as pool, args.out.open("a", encoding="utf-8") as fh:
        for rec in pool.imap_unordered(run_task, tasks, chunksize=1):
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            completed += 1
            if completed % 30 == 0 or completed == len(tasks):
                print(f"  [{completed}/{len(tasks)}] elapsed={time.perf_counter() - t0:.1f}s", flush=True)
    print(f"Finished all tasks in {time.perf_counter() - t0:.1f}s -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
