"""Round 14, our side (round-12 method, frozen; fitness 2_models_code/models/uf_fitness.npz).
 UF     GA, 16 informed starts, 300 evaluations        UF-RS  random search, same everything
 UF-    GA without the informed starts                 START  best of the 60 starting partitions
 PFIT   the same GA, starts and budget with PoAC's fitness: its forest on its dataset
        meta-features + silhouette + Davies-Bouldin of the partition (min-max table)
META.json: {file stem: PoAC meta-features}, FOREST: PoAC's forest repacked (vong14_pack.py)
Usage: NPZ_DIR OUT WORKERS SEEDS META.json FOREST [A:B]"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import vong11_ga as g11
import vong12_ga as g
from vong13_run import FOREST, fitness, load_forest


def poac(meta, forest):
    from sklearn.metrics import davies_bouldin_score, silhouette_score
    F = load_forest(forest)

    def loss(P, Z, _):
        q = [(silhouette_score(P.X, z), davies_bouldin_score(P.X, z)) if len(set(z)) > 1 else None for z in Z]
        v = F.predict(np.array([[*meta, *(t or (-1, 99))] for t in q], np.float32))
        return np.where([t is None for t in q], 99., 2-v)
    return loss


def job(a):
    i, path, seeds, meta, forest = a; z = np.load(path); X, y, k = np.ascontiguousarray(z["X"]), z["y"], int(z["k"]); keep = y > 0
    out = {"dataset": path.stem.replace("_", "/", 1), "n": len(X), "dim": X.shape[1], "k_": k, "ari": {}, "oracle": {}}
    A = lambda q: g11.ari(y[keep]-1, q[2][keep])
    try:
        R = {}
        for s in range(seeds):
            for c, inf, kind, f in (("UF", True, "GA", fitness), ("UF-RS", True, "RS", fitness), ("UF-", False, "GA", fitness), ("PFIT", True, "GA", poac(meta, forest))):
                S = g.search(g.Problem(X, k, inf), f, kind, np.random.default_rng([14600, i, s]), 300)
                L = [q[0] for q in S.log]; R.setdefault(c, []).append((A(S.log[int(np.argmin(L))]), max(map(A, S.log))))
                if c == "UF":
                    R.setdefault("START", []).append((A(S.log[int(np.argmin(L[:60]))]), max(map(A, S.log[:60]))))
        for c, r in R.items():
            out["ari"][c], out["oracle"][c] = map(float, np.mean(r, 0))
    except Exception as e:
        out = {"dataset": out["dataset"], "error": f"{type(e).__name__}: {e}"[:300]}
    return out


if __name__ == "__main__":
    F = sorted(Path(sys.argv[1]).glob("*.npz")); out = Path(sys.argv[2]); meta = json.load(open(sys.argv[5])); load_forest(FOREST); load_forest(sys.argv[6])
    a, b = map(int, sys.argv[7].split(":")) if len(sys.argv) > 7 else (0, len(F))
    done = {json.loads(q)["dataset"] for q in out.read_text().splitlines()} if out.exists() else set()
    T = [(i, p, int(sys.argv[4]), meta[p.stem], sys.argv[6]) for i, p in list(enumerate(F))[a:b] if p.stem.replace("_", "/", 1) not in done]
    with Pool(int(sys.argv[3])) as P, out.open("a") as h:
        for r in P.imap_unordered(job, T, chunksize=1):
            h.write(json.dumps(r)+"\n"); h.flush()
