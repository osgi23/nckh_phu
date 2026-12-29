"""Declared analysis of round 11. Usage: analyze_vong11.py FILE.jsonl"""
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

import vong8_select as s
from analyze_vong3 import boot_ci

R = sorted(s.read(Path(sys.argv[1])), key=lambda r: r["dataset"]); bad = [r for r in R if "error" in r]
print(f"bộ: {len(R)}, lỗi: {bad}\n"); R = [r for r in R if "error" not in r]
fam, d = np.array([r["dataset"].split("/")[0] for r in R]), np.array([r["dim"] for r in R])
G = [("tất cả", d > 0)]+[(f, fam == f) for f in sorted(set(fam))]+[("d ≤ 10", d <= 10), ("d 11–25", (d > 10) & (d <= 25)), ("d > 25", d > 25)]
C = ["GA", "GA-X", "GA0", "RS", "HC", "GA-W", "SPKM", "GMMT", "GMMF", "SP", "KMZ", "KMX", "M4"]
for m in ("ari", "ami", "purity"):
    v = {c: np.array([r[m][c] for r in R]) for c in C}
    print(f"**{m}**\n\n| | "+" | ".join(f"{n} ({i.sum()})" for n, i in G)+(" | fitness |" if m == "ari" else " |")+"\n|---|"+"---:|"*(len(G)+(m == "ari")))
    for c in C:
        f = f" {np.mean([r['fit'][c] for r in R]):.4f} |" if m == "ari" and c in R[0]["fit"] else (" |" if m == "ari" else "")
        print(f"| {c} | "+" | ".join(f"{v[c][i].mean():.4f}" for _, i in G)+" |"+f)
    print()
v = {c: np.array([r["ari"][c] for r in R]) for c in C}


def cmp(b, i, q=None, a="GA"):
    x = v[a][i]-v[b][i]; lo, hi = boot_ci(x); p = wilcoxon(x).pvalue if np.any(x) else 1.
    ok = "" if q is None else (" **ĐẠT** |" if q < .05 and lo > 0 else " **không đạt** |")
    return p, f"| {a} − {b} | {x.mean():+.4f} | [{lo:+.4f}, {hi:+.4f}] | {p:.2g} | {'' if q is None else f'{q:.2g}'} | {(x > .01).sum()}/{(abs(x) <= .01).sum()}/{(x < -.01).sum()} |{ok}"


h = "| cặp | Δ ARI | CI 95% | p | p Holm | thắng/hoà/thua |"
P = ["RS", "HC", "SP", "SPKM", "GMMT"]; a = G[0][1]
p = np.array([cmp(b, a)[0] for b in P]); o = np.argsort(p); q = np.empty(5); q[o] = np.minimum(1, np.maximum.accumulate(p[o]*(5-np.arange(5))))
print("**Kiểm định chính**\n\n"+h+" kết luận |\n|---|---:|---|---:|---:|---|---|"); [print(cmp(b, a, z)[1]) for b, z in zip(P, q)]
print("\n**Phụ**\n\n"+h+"\n|---|---:|---|---:|---:|---|"); [print(cmp(b, a)[1]) for b in ("GA0", "GA-X", "GA-W", "GMMF", "KMX", "KMZ", "M4")]; print(cmp("RS", a, a="GA0")[1])
for n, i in G[1:]:
    print(f"\n**{n}**\n\n"+h+"\n|---|---:|---|---:|---:|---|"); [print(cmp(b, i)[1]) for b in P]
