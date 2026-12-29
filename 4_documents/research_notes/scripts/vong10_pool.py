"""Round-10 pool: no genetic search. SP7 = k-means on the embedding of
SP-DP-GA-PFCM (equal to it within 0.003 on every suite so far); M4 left out.
Otherwise the candidates and features of round 9. Partitions are saved too.
Usage: vong10_pool.py SUITE OUT.jsonl [WORKERS] [N_SIM]
SUITE = sim | old (all previously used sets, 1 run) | fresh10"""
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vong8_pool as v8  # noqa: E402
import vong9_pool as v9  # noqa: E402

CANDS = ["SP7"]+[c for c in v9.CANDS if c not in ("SP", "M4")]
LAB = Path(os.environ.get("VONG10_LABELS", "/tmp/claude-0/s/338693907690/scratchpad/lab10"))


def candidates(X, k):
    """v9 candidates with the two GA searches replaced by the cheap embedding k-means."""
    from sklearn.cluster import KMeans
    import common.registry as reg
    from purple_main_model.sp_dp_ga_pfcm import embed
    fit = reg.fit_method

    class _R:
        def __init__(self, z): self.z = z
        def labels(self, _=None): return self.z
    reg.fit_method = lambda name, X, k, rng, cfg: _R(
        KMeans(k, n_init=10, random_state=0).fit_predict(embed(X, k)) if name.startswith("SP") else np.zeros(len(X), int))
    try:
        c = v9.candidates(X, k, 0)
    finally:
        reg.fit_method = fit
    c["SP7"] = c.pop("SP"); c.pop("M4")
    return c


def features(X, k, c):
    old, v9.CANDS = v9.CANDS, CANDS
    try:
        return v9.features(X, k, c)
    finally:
        v9.CANDS = old


def items(suite, n_sim=1200):
    if suite == "sim":
        return [("sim", f"sim/{i:04d}", i) for i in range(n_sim)]
    if suite == "old":
        return [t[:3] for t in v9.items("dev")+v9.items("fresh9")+v9.items("fresh8")+v9.items("paper")[:10]]
    from vong10_fresh import items as fi
    return fi()


def load(t):
    if t[0] == "sim":
        from vong10_sim import sim
        X, y, k = sim(t[2])
    elif t[0] == "fresh10":
        from vong10_fresh import load as fl
        X, y, k = fl(t[1], t[2])
    else:
        return v9.load(t)
    return X, y, k, y > 0


def run(t):
    from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score
    from common.metrics import quality
    try:
        X, y, k, keep = load(t)
        c = candidates(X, k)
        feats, ds = features(X, k, c)
    except Exception as e:
        return {"suite": t[0], "dataset": t[1], "error": f"{type(e).__name__}: {e}"[:300]}
    LAB.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(LAB/(t[0]+"_"+t[1].replace("/", "_")+".npz"), X=X.astype(np.float32), y=y, **{a: c[a].astype(np.int16) for a in feats})
    rec = {"suite": t[0], "dataset": t[1], "run": 1, "n": len(X), "dim": int(X.shape[1]), "k_": int(k),
           "failed": c.get("_failed", {}), "ds": ds, "feats": feats, "ari": {}, "ami": {}, "purity": {}}
    for a in feats:
        rec["ari"][a] = float(adjusted_rand_score(y[keep], c[a][keep]))
        rec["ami"][a] = float(adjusted_mutual_info_score(y[keep], c[a][keep]))
        rec["purity"][a] = quality(y[keep], c[a][keep])["accuracy_purity"]
    return rec


def main():
    suite, out = sys.argv[1], Path(sys.argv[2])
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else os.cpu_count()
    done = {json.loads(l)["dataset"] for l in out.read_text().splitlines()} if out.exists() else set()
    todo = [t for t in items(suite, int(sys.argv[4]) if len(sys.argv) > 4 else 1200) if t[1] not in done]
    print(len(todo), "tasks", file=sys.stderr, flush=True)
    with Pool(workers) as pool, out.open("a") as fh:
        for rec in pool.imap_unordered(run, todo, chunksize=1):
            fh.write(json.dumps(rec)+"\n"); fh.flush()


if __name__ == "__main__":
    main()
