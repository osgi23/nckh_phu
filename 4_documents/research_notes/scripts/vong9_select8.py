"""Exact round-8 pool (11 candidates, round-8 features) on the 21 round-9 real
sets, so that SELECT of round 8 is compared as it was frozen.
Usage: vong9_select8.py OUT.jsonl"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import vong8_pool as v8
from vong9_fresh import items, load


def run(t):
    from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score
    from common.metrics import quality
    X, y, k = load(t[1], t[2])
    seed = int(np.random.SeedSequence([2026, 8000, t[2]]).generate_state(1)[0])
    c = v8.candidates(X, k, seed)
    f, ds = v8.features(X, k, c)
    return {"suite": "fresh9", "dataset": t[1], "run": 1, "failed": c.get("_failed", {}), "ds": ds, "feats": f,
            "ari": {a: float(adjusted_rand_score(y, c[a])) for a in f}, "ami": {a: float(adjusted_mutual_info_score(y, c[a])) for a in f},
            "purity": {a: quality(y, c[a])["accuracy_purity"] for a in f}}


if __name__ == "__main__":
    with Pool(4) as p:
        Path(sys.argv[1]).write_text("\n".join(json.dumps(r) for r in p.imap(run, items(), chunksize=1))+"\n")
