"""Declared analysis of round 13. Usage: analyze_vong13.py t2 FILE DIR | t3 FILE"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon


def boot(x, a=.05):
    B = x[np.random.default_rng(0).integers(0, len(x), (10000, len(x)))].mean(1)
    return np.quantile(B, [a/2, 1-a/2])


def pv(x):
    return wilcoxon(x).pvalue if np.any(x) else 1.


def holm(p):
    p = np.array(p); o = np.argsort(p); q = np.empty(len(p)); q[o] = np.minimum(1, np.maximum.accumulate(p[o]*(len(p)-np.arange(len(p)))))
    return q


def row(n, x, q=None):
    lo, hi = boot(x); w = f"{(x > .01).sum()}/{(abs(x) <= .01).sum()}/{(x < -.01).sum()}"
    t = f"| {n} | {x.mean():+.4f} [{lo:+.4f}, {hi:+.4f}] | {pv(x):.2g} | {w} |"
    return t if q is None else t[:-1]+f"| {q:.2g} | {'**ĐẠT**' if q < .05 and lo > 0 else 'không đạt'} |"


H = "| | Δ ARI, CI 95% | p | thắng/hoà/thua |"
R = [json.loads(l) for l in open(sys.argv[2])]; bad = [r for r in R if "error" in r]; R = [r for r in R if "ari" in r]
print(f"{len(R)} dòng, lỗi: {bad}\n")
if sys.argv[1] == "t2":
    from vong13_fresh import family
    R.sort(key=lambda r: r["dataset"]); C = ["PFCM", "FCM", "HARD", "NONE"]; G = np.array([r["dataset"].split("/")[0] for r in R]); N = ["geo", "geon", "gen", "rcl"]
    Z = [np.load(Path(sys.argv[3])/(r["dataset"].replace("/", "_")+".npz")) for r in R]; out = np.array([float(z["outliers"]) for z in Z])
    F = np.array([family(r["dataset"], str(z["call"])) for r, z in zip(R, Z)])
    v = {c: np.array([r["ari"][c] for r in R]) for c in C}
    print("| bước phân cụm | tất cả | "+" | ".join(N)+" | có ngoại lai | fitness | tốt nhất đã thăm |\n|---|"+"---:|"*8)
    for c in C:
        print(f"| {c} | {v[c].mean():.4f} | "+" | ".join(f"{v[c][G == n].mean():.4f}" for n in N)+f" | {v[c][out > 0].mean():.4f} | {np.mean([r['fit'][c] for r in R]):.4f} | {np.mean([r['oracle'][c] for r in R]):.4f} |")
    D = {c: v["PFCM"]-v[c] for c in C[1:]}; q = holm([pv(D[c]) for c in D])
    print("\n**Kiểm định chính**\n\n"+H+" p Holm | hơn? | CI 90% | tương đương (±0.02)? |\n|---|---|---:|---|---:|---|---|---|")
    for c, z in zip(D, q):
        lo, hi = boot(D[c], .1); print(row("PFCM − "+c, D[c], z)+f" [{lo:+.4f}, {hi:+.4f}] | {'**CÓ**' if lo > -.02 and hi < .02 else 'chưa'} |")
    print("\n**Phụ**\n\n"+H+"\n|---|---|---:|---|")
    for c in D:
        fam = np.array([D[c][F == f].mean() for f in sorted(set(F))]); print(row(f"PFCM − {c}, {len(fam)} họ", fam)); print(row(f"PFCM − {c}, {(out > 0).sum()} bộ có ngoại lai", D[c][out > 0]))
        for n in N:
            print(row(f"PFCM − {c}, {n}", D[c][G == n]))
else:
    D = sorted({r["dataset"] for r in R}); M = (0, 5, 15, 30); A = {(r["dataset"], r["m"]): r["ari"] for r in R}; D = [d for d in D if all((d, m) in A for m in M)]
    x = lambda c, m: np.array([A[d, m][c] for d in D]); hi = lambda f: (f(15)+f(30))/2
    gr = lambda s, B=300, b="RS": lambda m: x(f"GA{s}@{B}", m)-x(f"{b}{s}@{B}", m)
    P = {"P1 GA − RS, không gợi ý, nhiều nhiễu": hi(gr("-")), "P2 GA − RS, có gợi ý, nhiều nhiễu": hi(gr("+")), "P3 tương tác: P1 − P2": hi(gr("-"))-hi(gr("+")),
         "P4 tương tác: 30 cột − 0 cột": (gr("-")(30)+gr("+")(30)-gr("-")(0)-gr("+")(0))/2, "P5 vòng 11: GA − RS, nhiều nhiễu": hi(gr("11"))}
    print(f"{len(D)} bộ gốc\n\n**Kiểm định chính**\n\n"+H+" p Holm | kết luận |\n|---|---|---:|---|---:|---|"); [print(row(n, d, q)) for (n, d), q in zip(P.items(), holm([pv(d) for d in P.values()]))]
    print("\n**ARI trung bình**\n\n| cột nhiễu | "+" | ".join(c for c in R[0]["ari"])+" |\n|---:|"+"---:|"*len(R[0]["ari"])); [print(f"| {m} | "+" | ".join(f"{x(c, m).mean():.3f}" for c in R[0]["ari"])+" |") for m in M]
    for b in ("RS", "HC"):
        print(f"\n**GA − {b}** (phụ)\n\n| gợi ý | cột nhiễu | 100 lượt | 300 lượt | 620 lượt |\n|---|---:|---|---|---|")
        for s, n in (("-", "không"), ("+", "có")):
            for m in M:
                print(f"| {n} | {m} | "+" | ".join("{:+.3f} [{:+.3f}, {:+.3f}]".format(d.mean(), *boot(d)) for d in (gr(s, B, b)(m) for B in (100, 300, 620)))+" |")
