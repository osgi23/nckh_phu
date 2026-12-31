"""Round 12 again with the shape or generator model as the unit (post hoc): the
160 sets are not independent. Family = group + mlbench/clusterSim shape or model.
Usage: DIR_TEST_SETS"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

from vong12_fresh import SHAPES

F = {}
for r in map(json.loads, open(Path(__file__).resolve().parent.parent/"data/ablation/vong12_fresh12.jsonl")):
    g, i = r["dataset"].split("/")
    if g == "gen":
        key = (g, re.search(r"model=(\d+)", str(np.load(Path(sys.argv[1])/f"gen_{i}.npz")["call"])).group(1))
    else:
        key = (g, SHAPES[int(i) % len(SHAPES)])
    F.setdefault(key, []).append(r["ari"])
C = [{m: np.mean([a[m] for a in v]) for m in v[0]} for v in F.values()]
P = ("RS", "HC", "GA11", "LFW", "SP", "SPKM", "GMMT"); p = {b: wilcoxon([c["GA"]-c[b] for c in C]).pvalue for b in P}
holm, top = {}, 0
for j, b in enumerate(sorted(P, key=p.get)):
    top = holm[b] = max(top, min(1, p[b]*(len(P)-j)))
print(f"{len(C)} họ, UF-GA-PFCM {np.mean([c['GA'] for c in C]):.3f}\n\n| đối thủ | ARI | Δ, CI 95% | p Holm | thắng/thua |\n|---|---:|---|---:|---|")
for b in P:
    d = np.array([c["GA"]-c[b] for c in C]); B = d[np.random.default_rng(0).integers(0, len(d), (10000, len(d)))].mean(1)
    print(f"| {b} | {np.mean([c[b] for c in C]):.3f} | {d.mean():+.3f} [{np.quantile(B, .025):+.3f}, {np.quantile(B, .975):+.3f}] | {holm[b]:.2g} | {(d > .01).sum()}/{(d < -.01).sum()} |")
