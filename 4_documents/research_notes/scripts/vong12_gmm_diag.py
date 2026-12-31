"""Post hoc check of rounds 11 and 12: is GMM with diagonal covariance on standardised data a stronger
baseline than the tied GMM that was declared? Usage: NPZ_DIR ROUND_RESULTS.jsonl [COLUMN_OF_OUR_GA]"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from vong14_phan_bien import job, show

if __name__ == "__main__":
    with Pool(3) as P:
        C = {r["dataset"]: r["ari"] for r in P.map(job, sorted(Path(sys.argv[1]).glob("*.npz")), chunksize=2)}
    A = {r["dataset"]: r["ari"] for r in map(json.loads, open(sys.argv[2]))}; D = sorted(set(A) & set(C)); G = np.array([d.split("/")[0] for d in D]); u = sys.argv[3] if len(sys.argv) > 3 else "GA"
    v = {c: np.array([Q[d][c] for d in D]) for Q in (A, C) for c in Q[D[0]]}; N = sorted(set(G)); print(len(D), "bộ\n\n| | tất cả | "+" | ".join(N)+" |\n|---|"+"---:|"*(len(N)+1))
    for c in sorted(v, key=lambda c: -v[c].mean()):
        print(f"| {c} | {v[c].mean():.4f} | "+" | ".join(f"{v[c][G == n].mean():.4f}" for n in N)+" |")
    print("\n| | Δ ARI, CI 95% | p | thắng/hoà/thua |\n|---|---|---:|---|"); show(f"{u} − gmmdiag-z", v[u]-v["gmmdiag-z"])
    for n in N:
        show(f"{n}: {u} − gmmdiag-z", (v[u]-v["gmmdiag-z"])[G == n])
