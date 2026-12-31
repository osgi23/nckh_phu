"""Declared analysis of round 10. Usage: analyze_vong10.py > vong10_ket_qua_bang.md"""
import numpy as np
from scipy.stats import wilcoxon

import vong8_pool as v8
import vong8_select as s
from analyze_vong3 import boot_ci
from analyze_vong8 import fit_apply
from vong10_select import read

pool = {r["dataset"]: r for r in read("vong10_full_fresh10")}
R = sorted(s.read(s.DATA/"vong10_final_fresh10.jsonl"), key=lambda r: r["dataset"])
print(f"bộ: {len(pool)}/{len(R)}, lỗi: {[r['dataset'] for r in R if 'error' in r]}, ứng viên hỏng: {sum(len(r['failed']) for r in pool.values())}\n")
R = [r for r in R if "error" not in r]
new = [{"suite": "fresh10", "dataset": r["dataset"], "feats": r["feats8"], "ds": r["ds8"], "ari": {c: pool[r["dataset"]]["ari"][c] for c in r["feats8"]}} for r in R]
sel8 = fit_apply(s.read(s.DATA/"vong8_pool_seen.jsonl"), new, v8.CANDS)
fam = np.array([r["dataset"].split("/")[0] for r in R])
B = ["SP", "M4", "KMX", "GMMF", "GEN3", "CONS"]
V = {}
for m in ("ari", "ami", "purity"):
    v = {c: np.array([r[m][c] for r in R]) for c in ("LFGA", "RS", "GA_FCM", "SELECT10", "LFGA+")}
    v["SELECT8"] = np.array([pool[r["dataset"]][m][c] for r, c in zip(R, sel8)])
    v.update({c: np.array([pool[r["dataset"]][m].get(c, 0.) for r in R]) for c in B})
    v["ORACLE"] = np.array([pool[r["dataset"]][m][max(pool[r["dataset"]]["ari"], key=pool[r["dataset"]]["ari"].get)] for r in R])
    V[m] = v
    print(f"**{m}**\n\n| phương pháp | tất cả ({len(R)}) | hawks ({(fam == 'hawks').sum()}) | clugen ({(fam == 'clugen').sum()}) |\n|---|---:|---:|---:|")
    for c, x in v.items():
        print(f"| {c} | {x.mean():.4f} | {x[fam == 'hawks'].mean():.4f} | {x[fam == 'clugen'].mean():.4f} |")
    print()
v = V["ari"]


def row(a, b, i=None, p=None):
    i = np.ones(len(R), bool) if i is None else i
    d = v[a][i]-v[b][i]; lo, hi = boot_ci(d); q = wilcoxon(d).pvalue if np.any(d) else 1.
    return d, lo, hi, q, f"| {a} − {b} | {d.mean():+.4f} | [{lo:+.4f}, {hi:+.4f}] | {q:.2g} | {'' if p is None else f'{p:.2g}'} | {(d > .01).sum()}/{(abs(d) <= .01).sum()}/{(d < -.01).sum()} |"


print("| cặp | Δ ARI | CI 95% | p | p Holm | thắng/hoà/thua |\n|---|---:|---|---:|---:|---|")
H = [("LFGA", "SP"), ("LFGA", "GA_FCM"), ("SELECT10", "SELECT8")]
ps = np.array([row(*h)[3] for h in H]); o = np.argsort(ps); adj = np.empty(3); adj[o] = np.minimum(1, np.maximum.accumulate(ps[o]*(3-np.arange(3))))
for h, q in zip(H, adj):
    d, lo, hi, _, t = row(*h, p=q); print(t, "**ĐẠT**" if q < .05 and lo > 0 else "**không đạt**")
print("\nPhụ (chỉ mô tả)\n\n| cặp | Δ ARI | CI 95% | p | | thắng/hoà/thua |\n|---|---:|---|---:|---:|---|")
for h in (("LFGA", "RS"), ("LFGA", "M4"), ("LFGA", "SELECT10"), ("LFGA+", "SELECT10"), ("SELECT10", "SP"), ("SELECT10", "GMMF"), ("SELECT10", "CONS"), ("SELECT10", "KMX")):
    print(row(*h)[4])
for f in ("hawks", "clugen"):
    print(f"\nRiêng {f}\n"); [print(row(*h, i=fam == f)[4]) for h in H+[("LFGA", "RS"), ("SELECT10", "GMMF")]]
print("\nfitness TB:", {c: round(float(np.mean([r['pred'][c] for r in R])), 4) for c in ("LFGA", "RS", "SELECT10")}, "giây TB:", {c: round(float(np.mean([r['sec'][c] for r in R])), 1) for c in R[0]["sec"]})
