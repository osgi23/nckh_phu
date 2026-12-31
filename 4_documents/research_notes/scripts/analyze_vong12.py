"""Declared analysis of round 12. Usage: analyze_vong12.py FILE.jsonl"""
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

import vong8_select as s
from analyze_vong3 import boot_ci

R = sorted(s.read(Path(sys.argv[1])), key=lambda r: r["dataset"])
print(f"bộ: {len(R)}, lỗi: {[r for r in R if 'error' in r]}, bỏ: {[r for r in R if 'skip' in r]}\n"); R = [r for r in R if "ari" in r]
G = np.array([r["dataset"].split("/")[0] for r in R]); N = ["geo", "geon", "gen"]
C = ["GA", "RS", "HC", "GA-I", "GA11", "LFW", "SP", "M4", "SPKM", "GMMT", "GMMF", "KMX", "KMZ"]; P = ["RS", "HC", "GA11", "LFW", "SP", "SPKM", "GMMT"]
for m in ("ari", "ami", "purity"):
    print(f"**{m}**\n\n| | tất cả ({len(R)}) | "+" | ".join(f"{n} ({(G == n).sum()})" for n in N)+(" | fitness | số bộ ARI ≥ 0.99 |" if m == "ari" else " |")+"\n|---|"+"---:|"*(4+2*(m == "ari")))
    for c in C:
        x = np.array([r[m][c] for r in R]); e = f" {np.mean([r['fit'][c] for r in R]) if c in R[0]['fit'] else np.nan:.4f} | {(x >= .99).sum()} |" if m == "ari" else ""
        print(f"| {c} | {x.mean():.4f} | "+" | ".join(f"{x[G == n].mean():.4f}" for n in N)+" |"+e)
    print()
v = {c: np.array([r["ari"][c] for r in R]) for c in C}


def cmp(b, i, q=None):
    x = v["GA"][i]-v[b][i]; lo, hi = boot_ci(x); p = wilcoxon(x).pvalue if np.any(x) else 1.
    ok = "" if q is None else (" **ĐẠT** |" if q < .05 and lo > 0 else " **không đạt** |")
    return p, f"| GA − {b} | {x.mean():+.4f} | [{lo:+.4f}, {hi:+.4f}] | {p:.2g} | {'' if q is None else f'{q:.2g}'} | {(x > .01).sum()}/{(abs(x) <= .01).sum()}/{(x < -.01).sum()} | {np.sort(x)[:-10].mean():+.4f} |{ok}"


h = "| cặp | Δ ARI | CI 95% | p | p Holm | thắng/hoà/thua | Δ khi bỏ 10 bộ lợi nhất |"; a = np.ones(len(R), bool)
p = np.array([cmp(b, a)[0] for b in P]); o = np.argsort(p); q = np.empty(len(P)); q[o] = np.minimum(1, np.maximum.accumulate(p[o]*(len(P)-np.arange(len(P)))))
print("**Kiểm định chính**\n\n"+h+" kết luận |\n|---|---:|---|---:|---:|---|---:|---|"); [print(cmp(b, a, z)[1]) for b, z in zip(P, q)]
print("\n**Phụ**\n\n"+h+"\n|---|---:|---|---:|---:|---|---:|"); [print(cmp(b, a)[1]) for b in ("GA-I", "M4", "GMMF", "KMX", "KMZ")]
for n in N:
    print(f"\n**{n}**\n\n"+h+"\n|---|---:|---|---:|---:|---|---:|"); [print(cmp(b, G == n)[1]) for b in P]
