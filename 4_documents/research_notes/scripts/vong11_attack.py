"""Post-hoc checks of round 11 (not declared; descriptive).
 budget MODEL DIR OUT W   RS and HC with 1200 evaluations against GA with 300, sets with n <= 450
 old MODEL OUT W          frozen GA / RS / HC / GA-W on the paper's 10 sets and used real sets, n <= 1000
 report"""
import json
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import vong11_ga as g
import vong11_train as tr
import vong8_select as s
from vong11_fresh import names


def budget(a):
    f, i = a; z = np.load(f); X, y, k = z["X"], z["y"], int(z["k"]); m = y > 0; o = {}
    for kind, b in (("GA", 300), ("RS", 1200), ("HC", 1200), ("GA", 1200)):
        v = []; t = time.time()
        for q in range(2):
            S = g.search(g.Problem(X, k), tr.predict, kind, np.random.default_rng([11500, i, q]), b); v.append((g.ari(y[m]-1, S.best[1][m]), 2-S.best[0]))
        o[f"{kind}{b}"] = [*np.mean(v, 0).tolist(), (time.time()-t)/2]
    return {"dataset": Path(f).stem.replace("_", "/"), "n": len(X), "dim": X.shape[1], "r": o}


def old(a):
    import vong10_pool as v10
    from vong10_select import group
    from vong11_base import sparse_kmeans
    t, i = a; X, y, k, keep = v10.load(t)
    y = np.unique(y, return_inverse=True)[1]; o = {}
    if len(X) > 1000 or not keep.all():
        return {"dataset": t[1], "skip": len(X)}
    for kind in ("GA", "RS", "HC", "GA-W"):
        o[kind] = float(np.mean([g.ari(y, g.search(g.Problem(X, k, kind != "GA-W"), tr.predict, "GA" if kind == "GA-W" else kind, np.random.default_rng([11600, i, q]), 300).best[1]) for q in range(2)]))
    o["SPKM"] = float(g.ari(y, sparse_kmeans(X, k)))
    return {"suite": t[0], "dataset": t[1], "group": group({"suite": t[0], "dataset": t[1]}), "n": len(X), "dim": X.shape[1], "ari": o}


def go(fn, T, out, w):
    with Pool(w) as p, Path(out).open("w") as fh:
        for r in p.imap_unordered(fn, T, chunksize=1):
            fh.write(json.dumps(r)+"\n"); fh.flush()


if __name__ == "__main__":
    c = sys.argv[1]
    if c != "report":
        tr.M = pickle.load(open(sys.argv[2], "rb"))
    if c == "budget":
        F = [str(Path(sys.argv[3])/(n.replace("/", "_")+".npz")) for n in names()]
        go(budget, [(f, i) for i, f in enumerate(F) if len(np.load(f)["X"]) <= 450 and "rclust" in f], sys.argv[4], int(sys.argv[5]))
    elif c == "old":
        import vong10_pool as v10
        from vong10_select import group
        T = [t for t in v10.items("old") if group({"suite": t[0], "dataset": t[1]}) in ("bài báo", "thực")]
        go(old, [(t, i) for i, t in enumerate(T)], sys.argv[3], int(sys.argv[4]))
    else:
        from scipy.stats import wilcoxon
        from analyze_vong3 import boot_ci
        def cmp(x):
            lo, hi = boot_ci(x); return f"{x.mean():+.4f} [{lo:+.4f}, {hi:+.4f}] p={wilcoxon(x).pvalue if np.any(x) else 1:.2g}"
        R = s.read(s.DATA/"vong11_fresh11.jsonl"); v = {c: np.array([r["ari"][c] for r in R]) for c in R[0]["ari"]}
        for b in ("RS", "HC", "SP", "SPKM", "GMMT"):
            x = np.sort(v["GA"]-v[b]); print(f"GA − {b}, bỏ 10 bộ lợi nhất: {x[:-10].mean():+.4f}; 5 bộ tệ nhất {x[:5].round(2).tolist()}")
        print("ARI ≥ 0.99:", {c: int((x >= .99).sum()) for c, x in v.items()}, "/", len(R))
        B = s.read(s.DATA/"vong11_attack_budget.jsonl"); K = list(B[0]["r"]); u = {k: np.array([r["r"][k] for r in B]) for k in K}
        print(len(B), "bộ rclust n ≤ 450:", {k: dict(zip(("ari", "fitness", "giây"), x.mean(0).round(4).tolist())) for k, x in u.items()})
        for k in K[1:]:
            print(f"GA300 − {k}: {cmp(u['GA300'][:, 0]-u[k][:, 0])}")
        O = s.read(s.DATA/"vong11_old_mo_ta.jsonl"); print("bỏ vì n > 1000:", [r["dataset"] for r in O if "skip" in r])
        P = {(r["suite"], r["dataset"]): r["ari"] for r in s.read(s.DATA/"vong10_old_mo_ta.jsonl")}
        for q in ("bài báo", "thực"):
            Q = [{**r["ari"], **{c: P[(r["suite"], r["dataset"])][c] for c in ("SP", "M4", "KMX", "GMMF", "SELECT10", "LFGA")}} for r in O if r.get("group") == q]
            print(q, len(Q), {c: round(float(np.mean([z[c] for z in Q])), 4) for c in Q[0]})
