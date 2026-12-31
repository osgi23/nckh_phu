"""Declared analysis of round 15. Usage: analyze_vong15.py FILE"""
import json
import sys

import numpy as np
from scipy.stats import wilcoxon


def boot(x, a=.05):
    B = x[np.random.default_rng(0).integers(0, len(x), (10000, len(x)))].mean(1)
    return np.quantile(B, [a/2, 1-a/2])


pv = lambda x: wilcoxon(x).pvalue if np.any(x) else 1.


def holm(p):
    p = np.array(p); o = np.argsort(p); q = np.empty(len(p)); q[o] = np.minimum(1, np.maximum.accumulate(p[o]*(len(p)-np.arange(len(p)))))
    return q


def row(n, x, q=None):
    lo, hi = boot(x); t = f"| {n} | {x.mean():+.4f} [{lo:+.4f}, {hi:+.4f}] | {pv(x):.2g} | {(x > .01).sum()}/{(abs(x) <= .01).sum()}/{(x < -.01).sum()} |"
    return t if q is None else t+f" {q:.2g} | {'**ĐẠT**' if q < .05 and lo > 0 else '**NGƯỢC**' if q < .05 and hi < 0 else 'không đạt'} |"


H = "| | Δ ARI, CI 95% | p | thắng/hoà/thua |"; M = (0, 5, 15, 30); N = ("shp", "rep", "hrd")
R = [json.loads(l) for l in open(sys.argv[1])]; bad = [r for r in R if "error" in r]; A = {(r["dataset"], r["m"]): r["ari"] for r in R if "ari" in r}
D = sorted(d for d in {r["dataset"] for r in R} if all((d, m) in A for m in M)); G = np.array([d[:3] for d in D]); C = list(A[D[0], 0])
x = lambda c, m: np.array([A[d, m][c] for d in D]); hi = lambda f: (f(15)+f(30))/2; d = lambda a, b: lambda m: x(a, m)-x(b, m)
no, yes = d("GA-@300", "RS-@300"), d("GA+@300", "RS+@300"); UF = "GA+@300"
print(f"{len(D)} bộ gốc ({', '.join(f'{n} {(G == n).sum()}' for n in N)}), {len(R)} dòng, lỗi: {bad}\n")
Q = {**{f"Q{i} GA − RS, không gợi ý, nhiều nhiễu, {n}": hi(no)[G == n] for i, n in enumerate(N, 1)}, "Q4 GA − RS, có gợi ý, nhiều nhiễu, gộp": hi(yes),
     "Q5 (GA − RS không gợi ý): 30 cột − 0 cột, gộp": no(30)-no(0), "Q6 UF − GMM đường chéo, 0 cột nhiễu, gộp": d(UF, "GMMD")(0),
     "Q7 UF − GMM đường chéo, nhiều nhiễu, gộp": hi(d(UF, "GMMD")), "Q8 UF − sparse k-means, nhiều nhiễu, gộp": hi(d(UF, "SPKM"))}
print("**Kiểm định chính**\n\n"+H+" p Holm | |\n|---|---|---:|---|---:|---|"); [print(row(n, v, q)) for (n, v), q in zip(Q.items(), holm([pv(v) for v in Q.values()]))]
lo, up = boot(hi(yes), .1); print(f"\nQ4, CI 90%: [{lo:+.4f}, {up:+.4f}], GA và RS tương đương (±0.02) khi có gợi ý: {'CÓ' if lo > -.02 and up < .02 else 'chưa'}")
for n in ("gộp", *N):
    s = np.ones(len(D), bool) if n == "gộp" else G == n
    print(f"\n**ARI trung bình, {n}**\n\n| cột nhiễu | "+" | ".join(C)+" |\n|---:|"+"---:|"*len(C)); [print(f"| {m} | "+" | ".join(f"{x(c, m)[s].mean():.3f}" for c in C)+" |") for m in M]
print("\n**Phụ, 300 lượt**\n\n"+H+"\n|---|---|---:|---|")
for a, b in (("GA-@300", "RS-@300"), ("GA+@300", "RS+@300"), ("GA-@300", "HC-@300"), ("GA+@300", "HC+@300"), (UF, "GA-@300"), (UF, "GMMD"), (UF, "SPKM"), (UF, "KMZ")):
    f = d(a, b); print(row(f"{a} − {b}, nhiều nhiễu, gộp", hi(f)))
    for n in N:
        print(row(f"{a} − {b}, nhiều nhiễu, {n}", hi(f)[G == n])); print(row(f"{a} − {b}, 0 cột, {n}", f(0)[G == n]))
for n in N:
    print(row(f"Q5, {n}", (no(30)-no(0))[G == n]))
