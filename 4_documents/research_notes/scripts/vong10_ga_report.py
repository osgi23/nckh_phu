"""Usage: vong10_ga_report.py FILE.jsonl"""
import sys
import numpy as np
from scipy.stats import wilcoxon
import vong8_select as s
from analyze_vong3 import boot_ci
from vong10_select import group
R = s.read(sys.argv[1]); G = np.array([group(r) for r in R]); A = list(R[0]["ari"]); names = sorted(set(G))
V = {a: np.array([r["ari"][a] for r in R]) for a in A}
print("| | "+" | ".join(f"{g} ({(G == g).sum()})" for g in names)+" | tất cả |\n|---|"+"---:|"*(len(names)+1))
for a in A:
    print(f"| {a} | "+" | ".join(f"{V[a][G == g].mean():.4f}" for g in names)+f" | {V[a].mean():.4f} |")
for a, b in (("GA", "FCM"), ("GA", "RS"), ("GA", "SELECT"), ("GA+", "SELECT"), ("GA+", "RS+")):
    d = V[a]-V[b]; lo, hi = boot_ci(d)
    print(f"{a} − {b}: {d.mean():+.4f} [{lo:+.4f}, {hi:+.4f}] p={wilcoxon(d).pvalue if np.any(d) else 1:.3g} +{(d > .01).sum()}/−{(d < -.01).sum()}")
P = {a: np.mean([r["pred"][a] for r in R]) for a in ("SELECT", "GA", "RS")}
print("fitness dự đoán TB", {k: round(float(v), 4) for k, v in P.items()}, "GA > RS ở", sum(r["pred"]["GA"] > r["pred"]["RS"] for r in R), "bộ")
