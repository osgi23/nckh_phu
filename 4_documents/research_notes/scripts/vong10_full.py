"""Frozen round-10 pool: the 18 candidates of round 9, INCLUDING the genetic
methods SP-DP-GA-PFCM (SP) and SD-MGA-PFCM (M4) of the project.
Usage: vong10_full.py sim|fresh10 OUT.jsonl WORKERS
sim = training tables 0..1199; the 16 cheap partitions are reused from
vong10_pool, SP and M4 are run. Partitions are saved next to the others."""
import copy
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import vong8_pool as v8
import vong9_pool as v9
import vong10_pool as v10

LAB = v10.LAB.parent/"lab10full"


def run(t):
    from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score
    from common.metrics import quality
    from common.registry import fit_method
    try:
        X, y, k, keep = v10.load(t)
        if t[0] == "sim":
            z = np.load(v10.LAB/(t[0]+"_"+t[1].replace("/", "_")+".npz"))
            c = {a: z[a].astype(int) if a in z.files else None for a in v9.CANDS if a not in ("SP", "M4")}
            for a, m, cfg in (("SP", "SP-DP-GA-PFCM", v8.BASE), ("M4", "DP-GA-PFCM", v8.M4)):
                q = fit_method(m, X, k, np.random.default_rng(0), copy.deepcopy(cfg)).labels("membership")
                c[a] = np.unique(np.asarray(q), return_inverse=True)[1]
        else:
            c = v9.candidates(X, k, 0)
        feats, ds = v9.features(X, k, c)
    except Exception as e:
        return {"suite": t[0], "dataset": t[1], "error": f"{type(e).__name__}: {e}"[:300]}
    LAB.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(LAB/(t[0]+"_"+t[1].replace("/", "_")+".npz"), X=X, y=y, **{a: c[a].astype(np.int16) for a in feats})
    rec = {"suite": t[0], "dataset": t[1], "run": 1, "n": len(X), "dim": int(X.shape[1]), "k_": int(k),
           "failed": c.get("_failed", {}), "ds": ds, "feats": feats, "ari": {}, "ami": {}, "purity": {}}
    for a in feats:
        rec["ari"][a] = float(adjusted_rand_score(y[keep], c[a][keep]))
        rec["ami"][a] = float(adjusted_mutual_info_score(y[keep], c[a][keep]))
        rec["purity"][a] = quality(y[keep], c[a][keep])["accuracy_purity"]
    return rec


if __name__ == "__main__":
    out = Path(sys.argv[2])
    done = {json.loads(l)["dataset"] for l in out.read_text().splitlines()} if out.exists() else set()
    todo = [t for t in v10.items(sys.argv[1], 1200) if t[1] not in done]
    print(len(todo), "tasks", file=sys.stderr, flush=True)
    with Pool(int(sys.argv[3])) as p, out.open("a") as fh:
        for r in p.imap_unordered(run, todo, chunksize=1):
            fh.write(json.dumps(r)+"\n"); fh.flush()
