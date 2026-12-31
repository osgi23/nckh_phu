"""Declared analysis of round 14. Usage: analyze_vong14.py OURS.jsonl THEIRS.jsonl[,MORE.jsonl] POAC_VARIANT TPOT_VARIANT"""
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
    return t if q is None else t+f" {q:.2g} | {'**hơn**' if q < .05 and lo > 0 else '**kém**' if q < .05 and hi < 0 else 'không khác rõ'} |"


H = "| | Δ ARI, CI 95% | p | thắng/hoà/thua |"
A = {r["dataset"]: r for r in map(json.loads, open(sys.argv[1]))}; P, T = sys.argv[3:5]; B = {}
for f in sys.argv[2].split(","):                          # several files of theirs, one per seed count
    for r in map(json.loads, open(f)):
        q = B.setdefault(r["dataset"], {"ari": {}, "fail": {}}); q["ari"].update(r["ari"]); q["fail"].update(r["fail"])
print(f"bộ: {len(A)} và {len(B)}; lỗi phía ta: {[r for r in A.values() if 'error' in r]}; lượt lỗi phía họ: "
      f"{ {v: sum(r['fail'][v] for r in B.values()) for v in next(iter(B.values()))['fail']} }\n")
D = sorted(d for d in A if "ari" in A[d] and d in B); G = np.array([d.split("/")[0] for d in D]); N = [n for n in ("geo", "geon", "gen", "rcl", "repl", "sim") if (G == n).any()]
v = {c: np.array([A[d]["ari"][c] for d in D]) for c in A[D[0]]["ari"]}; v.update({c: np.array([B[d]["ari"][c] for d in D]) for c in B[D[0]]["ari"]})
print(f"| | tất cả ({len(D)}) | "+" | ".join(f"{n} ({(G == n).sum()})" for n in N)+" |\n|---|"+"---:|"*(len(N)+1))
for c in v:
    print(f"| {c} | {v[c].mean():.4f} | "+" | ".join(f"{v[c][G == n].mean():.4f}" for n in N)+" |")
u = v["UF"]; M = {f"H1 UF − PoAC ({P})": u-v[P], f"H2 UF − TPOT-Clustering ({T})": u-v[T], "H3 UF − PFIT (cùng GA và không gian, fitness của PoAC)": u-v["PFIT"]}
if "repl" in N:
    M["H4 UF − PoAC, riêng nhóm repliclust"] = (u-v[P])[G == "repl"]
print("\n**Kiểm định chính**\n\n"+H+" p Holm | |\n|---|---|---:|---|---:|---|"); [print(row(n, x, q)) for (n, x), q in zip(M.items(), holm([pv(x) for x in M.values()]))]
if "repl" in N:
    lo, hi = boot((u-v[P])[G == "repl"], .1); print(f"\nrepliclust, CI 90%: [{lo:+.4f}, {hi:+.4f}], tương đương ±0.02: {'CÓ' if lo > -.02 and hi < .02 else 'chưa'}")
print("\n**Phụ**\n\n"+H+"\n|---|---|---:|---|")
for n, x in {"PFIT − PoAC (cùng fitness, khác không gian)": v["PFIT"]-v[P], "UF − RS": u-v["UF-RS"], "UF − UF không gợi ý": u-v["UF-"], "UF không gợi ý − PoAC": v["UF-"]-v[P], "PoAC − TPOT-Clustering": v[P]-v[T],
             "60 cá thể đầu − PoAC": v["START"]-v[P], **{f"UF − {c}": u-v[c] for c in B[D[0]]["ari"] if c not in (P, T)}}.items():
    print(row(n, x))
for n in N:
    print(row(f"H1, {n}", (u-v[P])[G == n])); print(row(f"H2, {n}", (u-v[T])[G == n])); print(row(f"H3, {n}", (u-v["PFIT"])[G == n]))
