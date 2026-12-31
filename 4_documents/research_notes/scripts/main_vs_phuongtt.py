"""Head-to-head: branch main's method (M4 = SD-MGA-PFCM) against branch
phuongtt's method (SP = SP-DP-GA-PFCM), same data, same seeds, same metrics.

Suites
  parity  M0 and M4 re-run with main's own seeds (1000..1002) on main's 8 sets,
          to check that this code reproduces main's ablation_30runs_raw.csv
  paper   the 10 data sets of the paper, 30 seeds of final_test.py: runs SP and
          KM_K (k-means on SP's embedding) and M0 (main's baseline); P0 and M4
          are already in test_frozen.jsonl with the same seeds
  fresh   confirmation sets of rounds 4-6 (193 sets, 647 runs): runs M4 only,
          with the recorded seeds; P0, A_KMGA and KM_K are in the records
Reading rule, fixed before running: ARI is the main metric, data sets are the
unit, Wilcoxon + 95% bootstrap CI; "better" needs p < 0.05 and CI excluding 0.
Neither method was tuned on the fresh sets. The round-5 sets (made by others)
are the least biased evidence. No multiplicity correction: descriptive.
Usage: main_vs_phuongtt.py SUITE OUT.jsonl [WORKERS]   (use OMP_NUM_THREADS=1)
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
sys.path.insert(0, str(HERE))

import vong4_compare as v4  # noqa: E402
import vong5_compare as v5  # noqa: E402
import vong6_compare as v6  # noqa: E402
from compare_methods import BASE, CODE, M4  # noqa: E402

DATA = HERE.parent/"data"/"ablation"
M0 = json.loads((CODE/"configs"/"paper_table5.json").read_text())
M0.update(population=50, generations=60, use_gpu=False)   # as run_ablation_30runs.py on main
FRESH = {"r4": "vong4_fresh_v2.jsonl", "r5": "vong5_fresh_v2.jsonl", "r6": "vong6_fresh.jsonl"}


def read(name):
    return [json.loads(line) for line in (DATA/name).read_text().splitlines()]


def tasks_of(suite):
    from common.data import dataset_names, load_dataset
    if suite == "parity":
        return [(suite, s, 0, r, 1000+r, ("M0", "M4")) for r in range(3)
                for s in ("iris", "wine", "flame", "seed", "glass", "ecoli", "breast_tissue", "jain")]
    if suite == "paper":
        out = []
        for slug in dataset_names("su_dung"):
            order = load_dataset(slug)[2]["table1_order"]
            for r in range(30):
                seed = int(np.random.SeedSequence([BASE["seed"], order, r]).generate_state(1)[0])
                out.append((suite, slug, order, r, seed, ("M0", "SP", "KM_K")))
        return out
    orders = {}
    for rnd, mod, name in (("r4", v4, "fresh4"), ("r5", v5, "fresh5"), ("r6", v6, "fresh6")):
        for it in mod.items(name):
            orders[(rnd, it[-2])] = it[-1]
    return [(rnd, r["dataset"], orders[(rnd, r["dataset"])], r["run"]-1, r["seed"], ("M4",))
            for rnd, f in FRESH.items() for r in read(f)]


def run_task(task):
    suite, path, order, run, seed, arms = task
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_mutual_info_score
    from common.data import load_dataset
    from common.metrics import quality
    from common.registry import fit_method
    from purple_main_model.sp_dp_ga_pfcm import embed
    if suite in ("parity", "paper"):
        X, y, meta = load_dataset(path)
        k, keep = meta["paper_k"], np.ones(len(X), bool)
    else:
        X, y, k = v6.load(path, order) if suite == "r6" else v5.load(path, order)
        keep = y > 0
    rec = {"suite": suite, "dataset": path, "run": run+1, "seed": seed, "k": int(k), "n": int(len(X))}
    for arm in arms:
        t = time.perf_counter()
        if arm == "KM_K":
            z = KMeans(k, n_init=10, random_state=0).fit_predict(embed(X, k))
        else:
            name, cfg = {"M0": ("DP-GA-PFCM", M0), "M4": ("DP-GA-PFCM", M4), "SP": ("SP-DP-GA-PFCM", BASE)}[arm]
            z = fit_method(name, X, k, np.random.default_rng(seed), copy.deepcopy(cfg)).labels("membership")
        rec[f"{arm}_seconds"] = time.perf_counter()-t
        q = quality(y[keep], z[keep])
        rec.update({f"{arm}_ari": q["ari"], f"{arm}_purity": q["accuracy_purity"], f"{arm}_nmi": q["nmi"],
                    f"{arm}_ami": float(adjusted_mutual_info_score(y[keep], z[keep])),
                    f"{arm}_clusters": int(len(np.unique(z)))})
    return rec


def main():
    suite, out = sys.argv[1], Path(sys.argv[2])
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else os.cpu_count()
    done = set()
    if out.exists():
        done = {(r["suite"], r["dataset"], r["run"]) for r in map(json.loads, out.read_text().splitlines())}
    todo = [t for t in tasks_of(suite) if (t[0], t[1], t[3]+1) not in done]
    print(f"{len(todo)} tasks", file=sys.stderr, flush=True)
    with Pool(workers) as pool, out.open("a") as fh:
        for rec in pool.imap_unordered(run_task, todo, chunksize=1):
            fh.write(json.dumps(rec)+"\n")
            fh.flush()


if __name__ == "__main__":
    main()
