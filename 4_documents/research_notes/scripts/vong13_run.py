"""Round 13. Method frozen since round 12 (fitness: 2_models_code/models/uf_fitness.npz).
 t2  same GA, starts, budget (300) and fitness; only the clustering step changes:
     PFCM (as is), FCM (typicality off, b = 0), HARD (hard assignment), NONE (start partition)
 t3  GA, RS, HC x with/without the 16 known recipes x 0, 5, 15, 30 noisy columns, with the
     answer after 100, 300 and 620 evaluations; GA11, RS11: round-11 method (300)
Usage: t2|t3 DIR OUT WORKERS SEEDS A:B [MODEL11]   |   t3sim|t2sim ... on training-type tables (timing, code check)"""
import json
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import vong11_ga as g11
import vong12_ga as g

sys.path.insert(0, str(Path(__file__).resolve().parents[3]/"2_models_code"))
from common.packed_forest import load_forest  # noqa: E402

FOREST = str(Path(__file__).resolve().parents[3]/"2_models_code"/"models"/"uf_fitness.npz")
LEVELS, BUDGETS, M11 = (0, 5, 15, 30), (100, 300, 620), None
base_pfcm = g.pfcm
STEP = {"PFCM": base_pfcm,
        "FCM": lambda S, k, z0, kind, gam, vol, b, w, eta: base_pfcm(S, k, z0, kind, gam, vol, 0., w, eta),
        "HARD": lambda S, k, z0, kind, gam, vol, b, w, eta: base_pfcm(S, k, z0, kind, gam, vol, 0., 1.001, eta),
        "NONE": lambda S, k, z0, *_: z0}


def fitness(P, Z, F):
    return 2-load_forest(FOREST).predict(P.rows(Z, F))


def fitness11(P, Z, F):
    return 2-M11.predict(P.rows(Z, F))


def answers(S, y, budgets):
    """ARI (and fitness) of the best chromosome seen within each budget; best of all visited."""
    keep = y > 0; L = np.array([q[0] for q in S.log]); out = []
    for B in budgets:
        j = int(np.argmin(L[:B])); out.append((g11.ari(y[keep]-1, S.log[j][2][keep]), 2-L[j]))
    return out


def t2(a):
    i, name, X, y, k, seeds = a; g.pfcm = base_pfcm; out = {"dataset": name, "n": len(X), "dim": X.shape[1], "k_": k, "ari": {}, "fit": {}, "oracle": {}}
    keep = y > 0
    try:
        for c, step in STEP.items():
            g.pfcm = step; v = []
            for s in range(seeds):
                S = g.search(g.Problem(X, k), fitness, "GA", np.random.default_rng([13600, i, s]), 300)
                v.append((*answers(S, y, (300,))[0], max(g11.ari(y[keep]-1, q[2][keep]) for q in S.log)))
            for d, x in zip(("ari", "fit", "oracle"), np.mean(v, 0)):
                out[d][c] = float(x)
    except Exception as e:
        out = {"dataset": name, "error": f"{type(e).__name__}: {e}"[:300]}
    g.pfcm = base_pfcm
    return out


def t3(a):
    i, name, X, y, k, q, seeds, m = a; X = X[:, :q+m]; out = {"dataset": name, "m": m, "n": len(X), "dim": X.shape[1], "k_": k, "ari": {}, "fit": {}}
    try:
        for inf in (True, False):
            for kind in ("GA", "RS", "HC"):
                v = [answers(g.search(g.Problem(X, k, inf), fitness, kind, np.random.default_rng([13700, i, s]), BUDGETS[-1]), y, BUDGETS) for s in range(seeds)]
                for B, x in zip(BUDGETS, np.mean(v, 0)):
                    c = f"{kind}{'+' if inf else '-'}@{B}"; out["ari"][c], out["fit"][c] = map(float, x)
        for kind in ("GA", "RS"):
            v = [answers(g11.search(g11.Problem(X, k), fitness11, kind, np.random.default_rng([13700, i, s]), 300), y, (300,))[0] for s in range(seeds)]
            out["ari"][kind+"11@300"], out["fit"][kind+"11@300"] = map(float, np.mean(v, 0))
    except Exception as e:
        out = {"dataset": name, "m": m, "error": f"{type(e).__name__}: {e}"[:300]}
    return out


if __name__ == "__main__":
    mode, folder, path, workers, seeds, (lo, hi) = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), map(int, sys.argv[6].split(":"))
    if mode.startswith("t3"):
        M11 = pickle.load(open(sys.argv[7], "rb"))          # own file, sha256 in the declaration
    load_forest(FOREST); T = []
    for i in range(lo, hi):
        if mode.endswith("sim"):
            from vong12_sim import sim
            X, y, k = sim(9400+i); name, q = f"sim/{i}", max(1, X.shape[1]-30)
        else:
            from vong13_fresh import names
            L = names(mode)
            if i >= len(L):
                break
            name = L[i]; z = np.load(folder/(name.replace("/", "_")+".npz")); X, y, k, q = np.ascontiguousarray(z["X"]), z["y"], int(z["k"]), int(z["q"])
        T += [(i, name, X, y, k, seeds)] if mode[:2] == "t2" else [(i, name, X, y, k, q, seeds, m) for m in LEVELS]
    done = {(r["dataset"], r.get("m")) for r in map(json.loads, path.read_text().splitlines())} if path.exists() else set()
    T = [t for t in T if (t[1], t[7] if mode[:2] == "t3" else None) not in done]
    with Pool(workers) as p, path.open("a") as fh:
        for r in p.imap_unordered(t2 if mode[:2] == "t2" else t3, T, chunksize=1):
            fh.write(json.dumps(r)+"\n"); fh.flush()
