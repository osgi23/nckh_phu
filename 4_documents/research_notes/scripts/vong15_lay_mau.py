"""Round 15, self-critique added AFTER the declared results were read, committed before it was run.
Objection: random search (RS) draws every gene from U(0,1), so each column stays active with probability 0.7.
With 15 or 30 irrelevant columns it almost never tries a sparse solution. Does GA only beat a badly sampled RS?
Sparse prior: the number of active columns is log-uniform on 1..d, active weights U(.3, 1), others 0; column weights on;
other genes U(0,1). No hints, 300 evaluations, same data, fitness and seeds as round 15, 15 and 30 columns.
  RSs  all 300 chromosomes from the sparse prior      GAs  60 starts from the sparse prior, then the same GA operators
Reading, fixed now (180 bases, mean of 15 and 30 columns, 95% CI):
  GAs - RSs  above 0: evolution helps also with a good prior; includes 0: the GA edge is mostly the sampling prior
  GA- - RSs  above 0: the GA as published beats even the well-sampled RS; below 0: a better prior beats evolution
Usage: DIR OUT WORKERS SEEDS    |    report OUT vong15.jsonl"""
import json
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import vong11_ga as g11
import vong12_ga as g
from vong13_run import FOREST, answers, fitness, load_forest


def draw(r, m, d):
    G = r.random((m, g.NP+d)); G[:, 10] = .3+.7*G[:, 10]
    s = np.clip(np.floor(np.exp(r.random(m)*np.log(d+1))), 1, d).astype(int); on = r.random((m, d)).argsort(1).argsort(1) < s[:, None]
    G[:, g.NP:] = np.where(on, .3+.7*np.maximum(G[:, g.NP:], 1e-3), 0); return G


class Prior:
    """Generator whose table-shaped start draws (REF or budget-REF rows) come from the sparse prior; everything else unchanged."""
    def __init__(self, r, d, rows): self.r, self.d, self.rows = r, d, rows
    def __getattr__(self, k): return getattr(self.r, k)
    def random(self, size=None): return draw(self.r, size[0], self.d) if size in [(m, g.NP+self.d) for m in self.rows] else self.r.random(size)


def job(a):
    warnings.filterwarnings("ignore"); i, path, m, seeds = a; z = np.load(path); q, k, y = int(z["q"]), int(z["k"]), z["y"]; X = np.ascontiguousarray(z["X"][:, :q+m])
    out = {"dataset": path.stem.replace("_", "/"), "m": m, "ari": {}, "fit": {}}
    for kind in ("GA", "RS"):
        rows = (g.REF, 300-g.REF) if kind == "RS" else (g.REF,)
        v = [answers(g.search(g.Problem(X, k, False), fitness, kind, Prior(np.random.default_rng([15600, i, s]), q+m, rows), 300), y, (100, 300)) for s in range(seeds)]
        for B, x in zip((100, 300), np.mean(v, 0)):
            out["ari"][f"{kind}s@{B}"], out["fit"][f"{kind}s@{B}"] = map(float, x)
    return out


def report(new, old):
    from scipy.stats import wilcoxon
    A = {}
    for f in (old, new):
        for r in map(json.loads, open(f)):
            if r["m"] >= 15:
                for t in ("ari", "fit"):
                    A.setdefault((r["dataset"], r["m"], t), {}).update(r[t])
    D = sorted({d for d, _, _ in A}); G = np.array([d[:3] for d in D]); x = lambda c, t="ari", M=(15, 30): np.mean([[A[d, m, t][c] for d in D] for m in M], 0)
    S = [("gộp", G == G), *((n, G == n) for n in ("shp", "rep", "hrd"))]; C = ["GA-@300", "RS-@300", "GAs@300", "RSs@300", "GA+@300", "RS+@300"]
    ci = lambda v: np.quantile(v[np.random.default_rng(0).integers(0, len(v), (10000, len(v)))].mean(1), [.025, .975])
    f = lambda v: "{:+.3f} [{:+.3f}, {:+.3f}], p {:.2g}".format(v.mean(), *ci(v), wilcoxon(v).pvalue)
    print(f"{len(D)} bộ gốc, trung bình mức 15 và 30 cột nhiễu. s = lấy mẫu thưa\n\n| | "+" | ".join(n for n, _ in S)+" |\n|---|"+"---|"*4)
    for c in C:
        print(f"| ARI {c} | "+" | ".join(f"{x(c)[s].mean():.3f}" for _, s in S)+" |")
    for a, b in (("GAs@300", "RSs@300"), ("GA-@300", "RSs@300"), ("RSs@300", "RS-@300"), ("GAs@300", "GA-@300"), ("GAs@100", "RSs@100"), ("GA+@300", "RSs@300"), ("GA+@300", "GAs@300")):
        print(f"| {a} − {b} | "+" | ".join(f((x(a)-x(b))[s]) for _, s in S)+" |")
    for m in (15, 30):
        print(f"| GAs − RSs, {m} cột | "+" | ".join(f((x('GAs@300', M=(m,))-x('RSs@300', M=(m,)))[s]) for _, s in S)+" |")
    print("| fitness GAs − RSs | "+" | ".join(f((x('GAs@300', 'fit')-x('RSs@300', 'fit'))[s]) for _, s in S)+" |")


if __name__ == "__main__":
    if sys.argv[1] == "report":
        report(*sys.argv[2:]); sys.exit()
    F = sorted(Path(sys.argv[1]).glob("*.npz")); path = Path(sys.argv[2]); load_forest(FOREST)
    done = {(r["dataset"], r["m"]) for r in map(json.loads, path.read_text().splitlines())} if path.exists() else set()
    T = [(i, p, m, int(sys.argv[4])) for i, p in enumerate(F) for m in (15, 30) if (p.stem.replace("_", "/"), m) not in done]
    with Pool(int(sys.argv[3])) as P, path.open("a") as h:
        for r in P.imap_unordered(job, T, chunksize=1):
            h.write(json.dumps(r)+"\n"); h.flush()
