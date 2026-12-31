"""Round-14 test sets, 200, new draws (seeds 14100-14500), nothing dropped.
 geo, geon, gen, rcl  40 each: the generators of rounds 11-13 (vong13_fresh.make); neither
                      our fitness nor PoAC's surrogate was trained on them
 repl                 40 from repliclust 0.0.3 with PoAC's own parameter grid, the source of
                      its surrogate's training data, limited to its smallest size range
                      (150-600 rows) and its first two ranges of dim (2-49) and K (2-16)
Usage: OUT CLUSTERSIM_DIR       (system python: the first four groups)
       OUT repl POAC_CLONE      (PoAC's environment: repliclust)"""
import sys
from pathlib import Path

import numpy as np

CODE = {"geo": 14100, "geon": 14200, "gen": 14300, "rcl": 14400, "repl": 14500}


def repl(out, clone):
    ns = {}; exec((Path(clone)/"poac/config/synth_combinations.py").read_text(), ns); G = ns["combinations_default_config"]
    from repliclust import Archetype, DataGenerator, set_seed
    for i in range(40):
        r = np.random.default_rng(np.random.SeedSequence([2026, CODE["repl"], i])); pick = lambda v: v[int(r.integers(len(v)))]
        c = {q: pick(G[q]) for q in ("aspect_ref", "aspect_maxmin", "radius_maxmin", "distributions")}
        c.update(dim=int(pick(pick(G["dim"][:2]))), n_clusters=int(pick(pick(G["n_clusters"][:2]))), n_samples=int(pick(G["n_samples"][0])),
                 imbalance_ratio=int(pick(G["imbalance_ratio"][0])), **G["overlap_settings"][0])
        set_seed(int(r.integers(2**31-1))); X, y, _ = DataGenerator(Archetype(**c)).synthesize(quiet=True)
        X = (X-X.min(0))/np.maximum(np.ptp(X, axis=0), 1e-12); u, z = np.unique(y, return_inverse=True)
        np.savez(out/f"repl_{i:03d}.npz", X=np.ascontiguousarray(X), y=z+1, k=len(u), call=str(c), outliers=0.)


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve(); out.mkdir(parents=True, exist_ok=True)
    if sys.argv[2] == "repl":
        repl(out, sys.argv[3])
    else:
        import vong13_fresh as f
        f.FAM = {n: (c, 40) for n, c in CODE.items() if n != "repl"}
        for n in f.names("t2"):
            f.make(n, out, sys.argv[2])
