"""Phase 5: single run on the 10 paper benchmarks with the configuration
frozen after phase 4 (see khai_bao_truoc_giai_doan_2_4.md and the phase 4
note). Seeds are those of final_test.py, so the baseline arm must reproduce
final_test.jsonl's base_ari bit-for-bit.

Arms per (dataset, seed):
  zu   baseline corrected_reference (pop 80 x gen 100)
  zk   C* = baseline + overrides (frozen)
  a, b the pre-declared dip-test arbiters applied to (zk, zu)
  m4   configs/main_sd_mga_pfcm.json as published on branch main
Usage: test_frozen.py OUT.jsonl '<C* overrides json>' [RUNS] [WORKERS]
"""
import copy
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

from arbiter_dev import rule_a, rule_a_sym, rule_b  # noqa: E402

BASE = json.loads((CODE/"configs"/"corrected_reference.json").read_text())
BASE.update(population=80, generations=100, use_gpu=False)
M4 = json.loads((CODE/"configs"/"main_sd_mga_pfcm.json").read_text())
M4.update(use_gpu=False)


def run_task(task):
    slug, order, run, overrides = task
    from common.data import load_dataset
    X, y, meta = load_dataset(slug)
    seed = int(np.random.SeedSequence([BASE["seed"], meta["table1_order"], run]).generate_state(1)[0])
    rec = {"dataset": slug, "run": run+1, "seed": seed, "k": meta["paper_k"], "n": int(len(X))}
    return evaluate_arms(X, y, meta["paper_k"], seed, overrides, rec)


def evaluate_arms(X, y, k, seed, overrides, rec):
    from sklearn.metrics import adjusted_mutual_info_score
    from common.metrics import quality
    from common.registry import fit_method
    t = time.perf_counter()
    zu = fit_method("DP-GA-PFCM", X, k, np.random.default_rng(seed),
                    copy.deepcopy(BASE)).labels(BASE["hard_labels"])
    rec["zu_seconds"] = time.perf_counter()-t
    cstar = dict(copy.deepcopy(BASE), **overrides)
    t = time.perf_counter()
    zk = fit_method("DP-GA-PFCM", X, k, np.random.default_rng(seed),
                    cstar).labels(cstar["hard_labels"])
    rec["zk_seconds"] = time.perf_counter()-t
    t = time.perf_counter()
    m4 = fit_method("DP-GA-PFCM", X, k, np.random.default_rng(seed),
                    copy.deepcopy(M4)).labels(M4["hard_labels"])
    rec["m4_seconds"] = time.perf_counter()-t
    za, ia = rule_a(X, zk, zu, k)
    zb, ib = rule_b(X, zk)
    zs, is_ = rule_a_sym(X, zk, zu)  # exploratory, not pre-declared
    for name, z in (("zu", zu), ("zk", zk), ("a", za), ("b", zb), ("s", zs), ("m4", m4)):
        q = quality(y, z)
        rec[f"{name}_ari"] = q["ari"]
        rec[f"{name}_purity"] = q["accuracy_purity"]
        rec[f"{name}_nmi"] = q["nmi"]
        rec[f"{name}_ami"] = float(adjusted_mutual_info_score(y, z))
        rec[f"{name}_clusters"] = q["observed_clusters"]
    rec.update(ia)
    rec.update(ib)
    rec.update(is_)
    return rec


def main():
    from common.data import dataset_names, load_dataset
    out = Path(sys.argv[1])
    overrides = json.loads(sys.argv[2])
    runs = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else os.cpu_count()
    done = set()
    if out.exists():
        done = {(r["dataset"], r["run"]) for r in map(json.loads, out.read_text().splitlines())}
    tasks = []
    for slug in dataset_names("su_dung"):
        _, _, meta = load_dataset(slug)
        tasks += [(slug, meta["table1_order"], run, overrides) for run in range(runs)
                  if (slug, run+1) not in done]
    print(f"{len(tasks)} tasks", file=sys.stderr, flush=True)
    with Pool(workers) as pool, out.open("a") as fh:
        for rec in pool.imap_unordered(run_task, tasks, chunksize=1):
            fh.write(json.dumps(rec)+"\n")
            fh.flush()


if __name__ == "__main__":
    main()
