"""Post-hoc checks of round 12 (not declared). Usage: MODEL DIR OUT WORKERS | report
LFW5 / SP5: mean ARI over 5 seeds. START60: best fitness among the 60 starting
chromosomes, no search. SEED16: best fitness among the 16 informed ones.
MEAN16: average ARI of the 16. ORACLE: best ARI of everything GA visited (labels)."""
import copy
import json
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import vong12_ga as g
import vong12_run as run
import vong12_train as tr
from vong11_ga import ari


def job(a):
    from common.registry import fit_method
    import vong8_pool as v8
    t, i = a; X, y, k, name = run.load(t); m = y > 0; sc = lambda z: ari(y[m]-1, z[m]); o = {}
    cfg = json.loads((run.CODE/"configs/lfw_sd_mga_pfcm.json").read_text()); cfg["use_gpu"] = False
    for c, meth, q in (("LFW5", "DP-GA-PFCM", cfg), ("SP5", "SP-DP-GA-PFCM", v8.BASE)):
        o[c] = float(np.mean([sc(np.unique(fit_method(meth, X, k, np.random.default_rng(s), copy.deepcopy(q)).labels("membership"), return_inverse=True)[1]) for s in range(5)]))
    S = g.search(g.Problem(X, k), tr.predict, "GA", np.random.default_rng([12600, i, 0]), 300)
    o["START60"], o["SEED16"] = sc(S.Z0[int(np.argmin(S.L0))]), sc(S.Z0[int(np.argmin(S.L0[:16]))])
    o["MEAN16"], o["ORACLE"], o["GA_s0"] = float(np.mean([sc(z) for z in S.Z0[:16]])), max(sc(l[2]) for l in S.log), sc(S.best[1])
    return {"dataset": name, "ari": {c: float(v) for c, v in o.items()}}


if __name__ == "__main__":
    D = Path(run.__file__).resolve().parents[1]/"data/ablation"
    if sys.argv[1] == "report":
        from scipy.stats import wilcoxon
        from analyze_vong3 import boot_ci
        A = {json.loads(l)["dataset"]: json.loads(l)["ari"] for l in (D/"vong12_attack.jsonl").read_text().splitlines()}
        B = {json.loads(l)["dataset"]: json.loads(l)["ari"] for l in (D/"vong12_fresh12.jsonl").read_text().splitlines()}
        N = sorted(A); f = np.array([n.split("/")[0] for n in N]); v = {c: np.array([A[n][c] for n in N]) for c in A[N[0]]}; v["GA"] = np.array([B[n]["GA"] for n in N])
        for c, x in v.items():
            print(c, x.mean().round(4), {q: x[f == q].mean().round(4) for q in ("geo", "geon", "gen")})
        for b in ("LFW5", "SP5", "START60", "SEED16"):
            x = v["GA"]-v[b]; print("GA −", b, x.mean().round(4), np.round(boot_ci(x), 4), "p", wilcoxon(x).pvalue)
        sys.exit()
    tr.M = pickle.load(open(sys.argv[1], "rb"))
    with Pool(int(sys.argv[4])) as p, Path(sys.argv[3]).open("w") as fh:
        for r in p.imap_unordered(job, [(t, i) for i, t in enumerate(run.tasks("fresh", sys.argv[2]))], chunksize=1):
            fh.write(json.dumps(r)+"\n"); fh.flush()
