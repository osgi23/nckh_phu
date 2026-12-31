"""Round-10 selector. Dev groups are all sets used before round 10; none of
them is in the simulated training set. Usage: vong10_select.py sim|old"""
import sys
from multiprocessing import Pool

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor

import vong8_select as s
from vong10_pool import CANDS, LAB

TREES = 100


def group(r):
    f = r["dataset"].split("/")[0]
    if r["suite"] == "paper":
        return "bài báo"
    if f in ("real", "uci", "ext", "keel", "r", "o"):
        return "thực"
    return f if f in ("repli", "dens", "sim", "hawks", "clugen") else "254 cũ (trừ thực)"


def read(name):
    return sorted((r for r in s.read(s.DATA/f"{name}.jsonl") if "error" not in r), key=lambda r: (r["suite"], r["dataset"]))


def fit(train, seed=0, w=None, leaf=3, jobs=4):
    F, T, S, _ = s.matrix(train, CANDS, False)
    m = ExtraTreesRegressor(TREES, min_samples_leaf=leaf, max_features=0.33, random_state=seed, n_jobs=jobs)
    return m.fit(F, T, None if w is None else np.asarray(w)[S])


def predict(m, recs):
    F, _, S, C = s.matrix(recs, CANDS, False)
    p = m.predict(F)
    return [{str(c): float(x) for c, x in zip(C[S == i], p[S == i])} for i in range(len(recs))]


def labels(r):
    z = np.load(LAB/(r["suite"]+"_"+r["dataset"].replace("/", "_")+".npz"))
    return {c: z[c] for c in r["feats"]}, z["y"]


def wcons(L, p, k, T, top):
    """Average linkage on the co-association matrix, partitions weighted by exp(pred/T)."""
    from sklearn.cluster import AgglomerativeClustering
    cs = sorted(p, key=p.get)[::-1][:top]
    w = np.exp((np.array([p[c] for c in cs])-p[cs[0]])/T); w /= w.sum()
    n = len(L[cs[0]]); A = np.zeros((n, n), np.float32)
    for c, q in zip(cs, w):
        A += q*(L[c][:, None] == L[c][None, :])
    return AgglomerativeClustering(k, metric="precomputed", linkage="average").fit_predict(1-A)


def wc_job(a):
    from sklearn.metrics import adjusted_rand_score
    r, p, sets = a
    L, y = labels(r); keep = y > 0
    return [adjusted_rand_score(y[keep], wcons(L, p, r["k_"], T, top)[keep]) for T, top in sets]


def main(part):
    sim, old = read("vong10_pool_sim"), read("vong10_pool_old")
    G = np.array([group(r) for r in old]); names = ["254 cũ (trừ thực)", "repli", "dens", "thực", "bài báo"]

    def show(n, v):
        m = [v[G == g].mean() for g in names]
        print(f"| {n} | "+" | ".join(f"{x:.4f}" for x in m)+f" | {np.mean(m):.4f} |", flush=True)
    A = lambda P: np.array([r["ari"][max(p, key=p.get)] for r, p in zip(old, P)])
    if part == "sim":
        print("| | "+" | ".join(f"{g} ({(G == g).sum()})" for g in names)+" | TB nhóm |\n|---|"+"---:|"*6)
        for c in ("SP7", "KMX", "GMMF", "GEN3", "CONS"):
            show(c, np.array([r["ari"].get(c, 0.) for r in old]))
        show("ORACLE", np.array([max(r["ari"].values()) for r in old]))
        for n in (750, 1500, len(sim)):
            P = predict(fit(sim[:n], jobs=2), old); show(f"học {n} mô phỏng", A(P))
        sets = [(.02, 17), (.05, 17), (.05, 5)]
        with Pool(2) as p:
            W = np.array(p.map(wc_job, [(r, q, sets) for r, q in zip(old, P)], chunksize=4))
        for j, st in enumerate(sets):
            show(f"đồng thuận trọng số T,top={st}", W[:, j])
        return
    base = [i for i in range(len(old)) if G[i] == names[0]]
    fam = np.array([s.battery(r["dataset"]) for r in old])
    for label, extra in (("học 254 cũ", []), ("học cả hai", sim)):
        Pm = predict(fit(extra+[old[i] for i in base], jobs=2), old)
        for b in np.unique(fam[base]):            # own battery left out
            te = [i for i in base if fam[i] == b]
            for i, p in zip(te, predict(fit(extra+[old[i] for i in base if fam[i] != b], jobs=2), [old[i] for i in te])):
                Pm[i] = p
        show(label, A(Pm))


if __name__ == "__main__":
    main(sys.argv[1])
