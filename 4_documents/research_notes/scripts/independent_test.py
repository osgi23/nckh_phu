"""Independent confirmation of the frozen configuration on datasets the
project never used (declared in xac_nhan_doc_lap.md before running).

Source: Gagolewski's clustering-data-v1 benchmark suite (SoftwareX 2022,
doi 10.1016/j.softx.2022.101270), battery "uci", every dataset except those
already in the paper's test set (ecoli, glass, wine): ionosphere, sonar,
statlog, wdbc, yeast. k = number of reference classes; features min-max scaled
as in common/data.py. Same arms as test_frozen.py.
Usage: independent_test.py DATA_DIR OUT.jsonl '<C* overrides>' [RUNS] [WORKERS]
"""
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_frozen import BASE, evaluate_arms  # noqa: E402

DATASETS = ["ionosphere", "sonar", "statlog", "wdbc", "yeast"]


def load(data_dir, name):
    X = np.loadtxt(Path(data_dir)/f"{name}.data.gz", ndmin=2)
    y = np.loadtxt(Path(data_dir)/f"{name}.labels0.gz", dtype=int)
    lo, hi = X.min(axis=0), X.max(axis=0)
    X = (X-lo)/np.where(hi > lo, hi-lo, 1.0)
    return X, y, int(len(np.unique(y[y > 0])))


def run_task(task):
    data_dir, name, order, run, overrides = task
    X, y, k = load(data_dir, name)
    seed = int(np.random.SeedSequence([BASE["seed"], order, run]).generate_state(1)[0])
    rec = {"dataset": name, "run": run+1, "seed": seed, "k": k, "n": int(len(X))}
    return evaluate_arms(X, y, k, seed, overrides, rec)


def main():
    data_dir, out = sys.argv[1], Path(sys.argv[2])
    overrides = json.loads(sys.argv[3])
    runs = int(sys.argv[4]) if len(sys.argv) > 4 else 30
    workers = int(sys.argv[5]) if len(sys.argv) > 5 else os.cpu_count()
    done = set()
    if out.exists():
        done = {(r["dataset"], r["run"]) for r in map(json.loads, out.read_text().splitlines())}
    tasks = [(data_dir, name, 500+i, run, overrides) for i, name in enumerate(DATASETS)
             for run in range(runs) if (name, run+1) not in done]
    sizes = {name: len(load(data_dir, name)[0]) for name in DATASETS}
    tasks.sort(key=lambda t: -sizes[t[1]])
    print(f"{len(tasks)} tasks", file=sys.stderr, flush=True)
    with Pool(workers) as pool, out.open("a") as fh:
        for rec in pool.imap_unordered(run_task, tasks, chunksize=1):
            fh.write(json.dumps(rec)+"\n")
            fh.flush()


if __name__ == "__main__":
    main()
