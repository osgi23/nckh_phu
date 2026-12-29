"""Round-11 comparison, same fitness and same number of evaluations.
  GA    tournament + uniform crossover + mutation; GA-X: no crossover
  GA0   the project's genetic_algorithm, unchanged; RS random search
  HC    (1+20) hill climbing; GA-W GA with all column weights fixed to 1
Usage: MODEL OUT.jsonl WORKERS BUDGET SEEDS dev A:B | fresh DIR"""
import json
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import vong11_ga as g
import vong11_train as tr

KINDS = ["GA", "RS", "HC", "GA0", "GA-X", "GA-W"]


def load(t):
    if t[0] == "sim":
        from vong11_sim import sim
        return sim(t[1])
    z = np.load(t[1]); return z["X"], z["y"], int(z["k"])


def job(a):
    from sklearn.metrics import adjusted_mutual_info_score
    from common.metrics import quality
    from vong11_base import baselines
    t, i, budget, seeds = a
    try:
        X, y, k = load(t); keep = y > 0; Z = baselines(X, k)
        out = {"dataset": f"sim/{t[1]}" if t[0] == "sim" else Path(t[1]).stem.replace("_", "/"), "n": len(X), "dim": X.shape[1], "k_": k, "fit": {}, "ari": {}, "ami": {}, "purity": {}}
        sc = lambda z: (g.ari(y[keep]-1, z[keep]), adjusted_mutual_info_score(y[keep], z[keep]), quality(y[keep], z[keep])["accuracy_purity"])
        R = {c: [(None, *sc(z))] for c, z in Z.items()}
        for kind in KINDS:
            R[kind] = []
            for s in range(seeds):
                S = g.search(g.Problem(X, k, kind != "GA-W"), tr.predict, "GA" if kind == "GA-W" else kind, np.random.default_rng([11500, i, s]), budget)
                R[kind].append((2-S.best[0], *sc(S.best[1])))
            out.setdefault("evals", {})[kind] = S.evaluations
        for c, v in R.items():
            if v[0][0] is not None:
                out["fit"][c] = float(np.mean([q[0] for q in v]))
            for j, m in enumerate(("ari", "ami", "purity")):
                out[m][c] = float(np.mean([q[j+1] for q in v]))
        return out
    except Exception as e:
        return {"dataset": str(t[1]), "error": f"{type(e).__name__}: {e}"[:300]}


def report(path):
    from scipy.stats import wilcoxon
    from analyze_vong3 import boot_ci
    import vong8_select as s
    R = s.read(path); print(len(R), "lỗi:", [r for r in R if "error" in r]); R = [r for r in R if "error" not in r]
    C = list(R[0]["ari"]); v = {c: np.array([r["ari"][c] for r in R]) for c in C}; d = np.array([r["dim"] for r in R])
    G = [("tất cả", d > 0), ("d≤10", d <= 10), ("11–25", (d > 10) & (d <= 25)), (">25", d > 25)]
    print("| | "+" | ".join(f"{n} ({i.sum()})" for n, i in G)+" | fitness |\n|---|"+"---:|"*5)
    for c in C:
        f = np.mean([r["fit"][c] for r in R]) if c in R[0]["fit"] else np.nan
        print(f"| {c} | "+" | ".join(f"{v[c][i].mean():.4f}" for _, i in G)+f" | {f:.4f} |")
    for b in C:
        if b != "GA":
            x = v["GA"]-v[b]; lo, hi = boot_ci(x)
            print(f"GA − {b}: {x.mean():+.4f} [{lo:+.4f}, {hi:+.4f}] p={wilcoxon(x).pvalue if np.any(x) else 1:.2g} {(x > .01).sum()}/{(abs(x) <= .01).sum()}/{(x < -.01).sum()}")


if __name__ == "__main__":
    if sys.argv[1] == "report":
        report(Path(sys.argv[2])); sys.exit()
    tr.M = pickle.load(open(sys.argv[1], "rb"))
    out, w, B, N = Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    if sys.argv[6] == "dev":
        a, b = map(int, sys.argv[7].split(":")); T = [("sim", i) for i in range(a, b)]
    else:
        from vong11_fresh import names
        T = [("file", str(Path(sys.argv[7])/(n.replace("/", "_")+".npz"))) for n in names()]
    done = {json.loads(l)["dataset"] for l in out.read_text().splitlines()} if out.exists() else set()
    T = [(t, i, B, N) for i, t in enumerate(T) if (f"sim/{t[1]}" if t[0] == "sim" else Path(t[1]).stem.replace("_", "/")) not in done]
    with Pool(w) as p, out.open("a") as fh:
        for r in p.imap_unordered(job, T, chunksize=1):
            fh.write(json.dumps(r)+"\n"); fh.flush()
