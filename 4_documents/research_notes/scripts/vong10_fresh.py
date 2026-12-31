"""Round-10 test suite: 160 sets from two published generators never used in
this project (not for training, not for tuning).
  hawks/00..79  hawks 0.2.0 (Shand et al., GECCO 2019): clusters evolved to a
                target silhouette width under overlap / eccentricity constraints
  clugen/00..79 pyclugen 1.1.4 (Fachada & de Andrade, KBS 2023): elongated
                clusters scattered around line segments
Parameters drawn below from SeedSequence([2026, 10100|10200, i]); nothing is
dropped or redrawn. k = number of generated clusters with at least 5 points."""
import contextlib
import io
import os
import sys
import types
import warnings
from pathlib import Path

import numpy as np

LIBS = Path(os.environ.get("VONG10_LIBS", "/tmp/claude-0/s/338693907690/scratchpad/libs"))


def items():
    return [("fresh10", f"hawks/{i:02d}", 10100+i) for i in range(80)]+[("fresh10", f"clugen/{i:02d}", 10200+i) for i in range(80)]


def load(path, order):
    from compare_methods import minmax
    fam, i = path.split("/"); i = int(i)
    r = np.random.default_rng(np.random.SeedSequence([2026, 10100 if fam == "hawks" else 10200, i]))
    if str(LIBS/("hawks" if fam == "hawks" else "pyclugen")) not in sys.path:
        sys.path.append(str(LIBS/("hawks" if fam == "hawks" else "pyclugen")))
    if fam == "hawks":
        k = int(r.integers(2, 13))
        cfg = {"hawks": {"seed_num": int(r.integers(2**31)), "num_runs": 1},
               "objectives": {"silhouette": {"target": float(r.uniform(.2, .8))}},
               "dataset": {"num_examples": int(r.integers(50, 150))*k, "num_clusters": k, "num_dims": int(r.choice([2, 2, 3, 5, 10, 20, 40])),
                           "equal_clusters": bool(r.integers(0, 2)), "min_clust_size": 10},
               "constraints": {"overlap": {"threshold": float(r.uniform(0, .25)), "limit": "upper"},
                               "eigenval_ratio": {"threshold": float(r.uniform(2, 60)), "limit": "upper"}}}
        with warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            warnings.simplefilter("ignore")
            for m in ("Orange", "Orange.evaluation"):   # used by hawks for one plot only
                sys.modules.setdefault(m, types.ModuleType(m)).__dict__.setdefault("__getattr__", lambda a: None)
            import pandas as pd
            if not hasattr(pd.DataFrame, "append"):     # removed in pandas 2; hawks uses it for its statistics table
                pd.DataFrame.append = lambda self, o, ignore_index=False, **kw: pd.concat(
                    [self, o if isinstance(o, pd.DataFrame) else pd.DataFrame([o])], ignore_index=ignore_index)
            import hawks
            g = hawks.create_generator(cfg); g.run()
            D, L = g.get_best_dataset()
            X, l = np.asarray(D[0] if isinstance(D, list) else D, float), np.asarray(L[0] if isinstance(L, list) else L).ravel()
    else:
        from pyclugen import clugen
        d, k = int(r.choice([2, 2, 3, 5, 10, 20])), int(r.integers(2, 13))
        v = r.normal(size=(k, d)) if r.random() < .5 else r.normal(size=d)   # one direction per cluster, or shared
        out = clugen(d, k, int(r.integers(50, 150))*k, v, float(r.uniform(0, np.pi/4)), np.full(d, r.uniform(6, 16)),
                     float(r.uniform(4, 25)), float(r.uniform(0, 5)), float(r.uniform(.6, 2.5)),
                     proj_dist_fn=str(r.choice(["norm", "unif"])), point_dist_fn=str(r.choice(["n-1", "n"])), rng=int(r.integers(2**31)))
        X, l = out.points, out.clusters
    u, c = np.unique(l, return_counts=True)
    ok = np.isin(l, u[c >= 5]); X, l = X[ok], l[ok]
    return minmax(X), np.unique(l, return_inverse=True)[1]+1, int(len(np.unique(l)))
