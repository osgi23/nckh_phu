"""Does the packaged UF-GA-PFCM (2_models_code) return the frozen round-12 numbers?
Usage: DIR_TEST_SETS OUT WORKERS SEEDS   | report OUT"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2]/"2_models_code")]
FROZEN = HERE.parent/"data/ablation/vong12_fresh12.jsonl"


def job(a):
    from common.registry import fit_method
    from purple_main_model.uf_ga_pfcm import ari
    i, name, folder, seeds = a; z = np.load(Path(folder)/(name.replace("/", "_")+".npz")); y = z["y"]; keep = y > 0
    v = []
    for s in range(seeds):                                 # same generator as vong12_run.job
        r = fit_method("UF-GA-PFCM", z["X"], int(z["k"]), np.random.default_rng([12600, i, s]), {})
        v.append(ari(y[keep]-1, np.unique(r.labels(), return_inverse=True)[1][keep]))
    return {"dataset": name, "ari": float(np.mean(v))}


if __name__ == "__main__":
    if sys.argv[1] != "report":
        from vong12_fresh import names
        T = [(i, n, sys.argv[1], int(sys.argv[4])) for i, n in enumerate(names())]
        with Pool(int(sys.argv[3])) as p, open(sys.argv[2], "w") as fh:
            for r in p.imap_unordered(job, T, chunksize=1):
                fh.write(json.dumps(r)+"\n"); fh.flush()
    old = {r["dataset"]: r["ari"]["GA"] for r in map(json.loads, open(FROZEN))}
    new = {r["dataset"]: r["ari"] for r in map(json.loads, open(sys.argv[2]))}
    d = np.array([new[n]-old[n] for n in new])
    print(f"{len(d)} bộ | đã công bố {np.mean([old[n] for n in new]):.4f} | bản đóng gói {np.mean(list(new.values())):.4f} | "
          f"trùng (<1e-9) {(abs(d) < 1e-9).sum()} | lệch lớn nhất {abs(d).max():.4f}")
    print("lệch:", {n: round(new[n]-old[n], 4) for n in new if abs(new[n]-old[n]) >= 1e-9})
