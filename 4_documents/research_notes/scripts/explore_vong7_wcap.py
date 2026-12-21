"""Exploration before round 7: cap the fuzzifier w on letter and worms_2 (seed 1).
Usage: OMP_NUM_THREADS=1 python3 explore_vong7_wcap.py real/letter"""
import sys, copy, json, numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import explore_vong7 as e
from compare_methods import BASE, minmax
from common.kernel_pfcm import self_tuning_affinity, spectral_embedding
from common.registry import fit_method
from sklearn.metrics import adjusted_rand_score
it = dict(e.seen_items())
p = sys.argv[1]; o = it[p]
X, y, k = e.load(p, o); keep = y > 0
seed = int(np.random.SeedSequence([BASE["seed"], o, 0]).generate_state(1)[0])
Y = minmax(spectral_embedding(X, k, A=self_tuning_affinity(X, 7, "knn")))
cfg = dict(copy.deepcopy(BASE), anchor_init="kmeans")
r = fit_method("DP-GA-PFCM", Y, k, np.random.default_rng(seed), cfg)
print(p, "A params", {q: round(r.params[q], 2) for q in "a b w eta".split()}, len(np.unique(r.labels())))
for wmax in (2.0, 1.5):
    c = copy.deepcopy(cfg); c["parameter_bounds"]["w"] = [1.1, wmax]
    r2 = fit_method("DP-GA-PFCM", Y, k, np.random.default_rng(seed), c)
    z = r2.labels()
    print(p, "wmax", wmax, round(adjusted_rand_score(y[keep], z[keep]), 3), len(np.unique(z)), round(r2.params["w"], 2))
