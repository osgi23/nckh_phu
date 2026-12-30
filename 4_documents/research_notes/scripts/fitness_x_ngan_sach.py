"""2 x 2 control on the 10 data sets of the paper: raw or fixed-exponent FCM fitness x
search budget 50x60 or 80x100. Everything else is identical, seeds are paired.
Descriptive: these data sets have been seen in every round.
Usage: OUT WORKERS SEEDS | report OUT"""
import copy
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

CODE = Path(__file__).resolve().parents[3]/"2_models_code"
sys.path.insert(0, str(CODE))
ARMS = {"goc_nho": ("fcm", 50, 60), "goc_lon": ("fcm", 80, 100), "sua_nho": ("fcm_reference", 50, 60), "sua_lon": ("fcm_reference", 80, 100)}


def job(a):
    from common.data import load_dataset
    from common.metrics import quality
    from common.registry import fit_method
    slug, run = a; X, y, meta = load_dataset(slug); out = {"dataset": slug, "run": run}
    seed = int(np.random.SeedSequence([2026, meta["table1_order"], run]).generate_state(1)[0])
    base = json.loads((CODE/"configs/corrected_reference.json").read_text())
    for arm, (fitness, pop, gen) in ARMS.items():
        cfg = dict(copy.deepcopy(base), fitness=fitness, population=pop, generations=gen, use_gpu=False)
        z = fit_method("DP-GA-PFCM", X, meta["paper_k"], np.random.default_rng(seed), cfg).labels("membership"); q = quality(y, z)
        out[arm] = {"ari": q["ari"], "purity": q["accuracy_purity"], "clusters": len(np.unique(z))}
    return out


if __name__ == "__main__":
    if sys.argv[1] != "report":
        from common.data import dataset_names
        T = [(s, r) for r in range(int(sys.argv[3])) for s in dataset_names("su_dung")]
        with Pool(int(sys.argv[2])) as p, open(sys.argv[1], "w") as fh:
            for r in p.imap_unordered(job, T):
                fh.write(json.dumps(r)+"\n"); fh.flush()
    from scipy.stats import wilcoxon
    R = [json.loads(l) for l in open(sys.argv[-1] if sys.argv[1] == "report" else sys.argv[1])]; D = sorted({r["dataset"] for r in R})
    for m in ("ari", "purity"):
        v = {a: np.array([np.mean([r[a][m] for r in R if r["dataset"] == d]) for d in D]) for a in ARMS}
        print(m, len(R), "lượt", {a: round(x.mean(), 4) for a, x in v.items()})
        for a, b in (("sua_nho", "goc_nho"), ("sua_lon", "goc_lon"), ("goc_lon", "goc_nho"), ("sua_lon", "sua_nho")):
            x = v[a]-v[b]; B = x[np.random.default_rng(0).integers(0, len(x), (10000, len(x)))].mean(1)
            print(f"  {a} − {b}: {x.mean():+.4f} [{np.quantile(B, .025):+.4f}, {np.quantile(B, .975):+.4f}] p={wilcoxon(x).pvalue:.3g} thắng {(x > 0).sum()}/{len(x)}")
