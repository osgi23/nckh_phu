"""Post-hoc attacks on round 10 (not declared; descriptive only).
 run    same GA and space, stronger classical fitnesses: silhouette on X (SIL)
        and k-means SSE (SSE)
 report everything. Usage: run WORKERS | report"""
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
from scipy.stats import wilcoxon

import vong8_select as s
from analyze_vong3 import boot_ci
from vong10_select import read

OUT = s.DATA/"vong10_attack_fresh10.jsonl"


def job(a):
    import vong10_final as fi
    import vong10_ga as g10
    import vong10_run_ga as rg
    from sklearn.metrics import adjusted_rand_score, silhouette_score
    rec, i = a; P, y = g10.open_set(rec); r0 = {}

    class S(rg.Search):
        def loss(self, zs):
            if self.kind == "SIL":
                return np.array([1-silhouette_score(self.P.D, z, metric="precomputed") if z.max() else 2. for z in zs])
            return np.array([sum(((self.P.X[z == j]-self.P.X[z == j].mean(0))**2).sum() for j in range(z.max()+1)) for z in zs])
    for kind in ("SIL", "SSE"):
        r = np.random.default_rng(np.random.SeedSequence([2026, 10700, i])); q = S(P); q.kind = kind
        G = r.random((100, g10.NG)); _, L = q.evaluate(G)
        rg.genetic_algorithm(q, G[np.argsort(L, kind="stable")[:10]], r, fi.CFG)
        r0[kind] = float(adjusted_rand_score(y, q.best[1]))
    return {"dataset": rec["dataset"], "ari": r0}


def main():
    if sys.argv[1] == "run":
        R = read("vong10_full_fresh10"); done = {r["dataset"] for r in s.read(OUT)} if OUT.exists() else set()
        with Pool(int(sys.argv[2])) as p, OUT.open("a") as fh:
            for r in p.imap_unordered(job, [(r, i) for i, r in enumerate(R) if r["dataset"] not in done], chunksize=1):
                fh.write(json.dumps(r)+"\n"); fh.flush()
        return
    pool = {r["dataset"]: r for r in read("vong10_full_fresh10")}
    fin = {r["dataset"]: r for r in s.read(s.DATA/"vong10_final_fresh10.jsonl")}
    att = {r["dataset"]: r for r in s.read(OUT)}
    D = sorted(fin); fam = np.array([d[:5] for d in D]); dim = np.array([pool[d]["dim"] for d in D])
    v = {c: np.array([fin[d]["ari"][c] for d in D]) for c in fin[D[0]]["ari"]}
    v.update({c: np.array([pool[d]["ari"][c] for d in D]) for c in ("SP", "M4", "KMX", "GMMF", "CONS")})
    v.update({"GA_"+c: np.array([att[d]["ari"][c] for d in D]) for c in ("SIL", "SSE")})

    def cmp(a, b, i=slice(None)):
        x = v[a][i]-v[b][i]; lo, hi = boot_ci(x)
        return f"{x.mean():+.4f} [{lo:+.4f}, {hi:+.4f}] p={wilcoxon(x).pvalue if np.any(x) else 1:.2g} ({(x > .01).sum()}/{(abs(x) <= .01).sum()}/{(x < -.01).sum()})"
    print("TB:", {c: round(float(x.mean()), 4) for c, x in v.items()})
    for b in ("GA_FCM", "GA_SIL", "GA_SSE", "GMMF", "CONS", "KMX"):
        print(f"LFGA − {b}: {cmp('LFGA', b)}")
    print("\ntheo số chiều (LFGA, GA_FCM, GA_SIL, GA_SSE, KMX, SP, GMMF, SELECT10)")
    for lo, hi in ((2, 3), (4, 10), (11, 40)):
        i = (dim >= lo) & (dim <= hi); print(f"d {lo}-{hi} ({i.sum()})", [round(float(v[c][i].mean()), 3) for c in ("LFGA", "GA_FCM", "GA_SIL", "GA_SSE", "KMX", "SP", "GMMF", "SELECT10")])
    print("\nbỏ 10 bộ có lợi nhất")
    for a, b in (("LFGA", "SP"), ("LFGA", "GA_SIL"), ("SELECT10", "SP")):
        x = np.sort(v[a]-v[b])[:-10]; print(f"{a} − {b}: {x.mean():+.4f}, 5 bộ tệ nhất {np.sort(v[a]-v[b])[:5].round(3).tolist()}")
    import collections
    print("\nSELECT10 chọn:", collections.Counter(fin[d]["pick"] for d in D).most_common())
    print("oracle ≥ 0.99:", int(sum(max(pool[d]["ari"].values()) >= .99 for d in D)), "bộ; SP ≥ 0.99:", int((v["SP"] >= .99).sum()), "; SELECT10 ≥ 0.99:", int((v["SELECT10"] >= .99).sum()), "; LFGA ≥ 0.99:", int((v["LFGA"] >= .99).sum()))


if __name__ == "__main__":
    main()
