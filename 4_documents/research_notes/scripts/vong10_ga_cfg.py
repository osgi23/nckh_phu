"""One label-free tuning step for the GA settings, judged on the learned
fitness reached with 200 evaluations. Tables: simulated, not in the training
of the fitness (index >= 1200 for chromosomes; the pool rows of these tables
were in it). ARI printed only as a check. Usage: MODEL [WORKERS]"""
import pickle
import sys
from multiprocessing import Pool

import numpy as np

import vong10_ga as g10
import vong10_run_ga as rg
from vong10_select import read

NEW = {"RS": None, "A 20x9": (20, 20, 9, {}), "B 20x9 đột biến .9, elite 4": (20, 20, 9, {"mutation_rate": .9, "elite_count": 4}),
       "D 100 ngẫu nhiên, giữ 20, 5 đời": (100, 20, 5, {"mutation_rate": .9, "elite_count": 4}),
       "E 100 ngẫu nhiên, giữ 10, 10 đời": (100, 10, 10, {"mutation_rate": .9, "elite_count": 3})}


def job(a):
    from sklearn.metrics import adjusted_rand_score
    rec, i = a
    P, y = g10.open_set(rec); keep = y > 0; out = {}
    for name, c in NEW.items():
        r = np.random.default_rng([2026, 10600, i]); S = rg.Search(P)
        if c is None:
            S.evaluate(r.random((200, g10.NG)))
        else:
            G = r.random((c[0], g10.NG))
            if c[0] > c[1]:
                _, L = S.evaluate(G); G = G[np.argsort(L, kind="stable")[:c[1]]]; S.evaluations -= c[1]  # known values
            rg.genetic_algorithm(S, G, r, {**rg.CFG, "generations": c[2], **c[3]})
        out[name] = (2-S.best[0], adjusted_rand_score(y[keep], S.best[1][keep]), S.evaluations)
    return out


if __name__ == "__main__":
    rg.MODEL = pickle.load(open(sys.argv[1], "rb"))
    R = [r for r in read("vong10_pool_sim")[1200:] if r["n"] <= 450][:48]
    with Pool(int(sys.argv[2])) as p:
        O = p.map(job, [(r, i) for i, r in enumerate(R)], chunksize=1)
    for n in NEW:
        v = np.array([o[n] for o in O]); b = np.array([o["RS"] for o in O])
        print(f"{n}: fitness {v[:, 0].mean():.4f} (hơn RS ở {(v[:, 0] > b[:, 0]+1e-9).sum()}, kém {(v[:, 0] < b[:, 0]-1e-9).sum()}), ARI {v[:, 1].mean():.4f}, lượt {v[:, 2].mean():.0f}")
