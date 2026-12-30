"""Round-12 comparison. GA, RS, HC share fitness, budget and the 60 starting
chromosomes. GA-I: no informed starting chromosomes. GA11: round-11 method,
frozen. LFW: LFW-DP-GA-PFCM of branch main, frozen configuration.
Usage: MODEL12 MODEL11 OUT WORKERS SEEDS sim A:B | paper RUNS | real | fresh DIR"""
import copy
import json
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import vong10_pool as v10
import vong11_ga as g11
import vong11_train as t11
import vong12_ga as g
import vong12_train as tr

KINDS = ["GA", "RS", "HC", "GA-I", "GA11"]
CODE = Path(__file__).resolve().parents[3]/"2_models_code"


def tasks(mode, arg):
    if mode == "sim":
        return [("sim", i) for i in range(*map(int, arg.split(":")))]
    if mode == "fresh":
        from vong12_fresh import names
        return [("file", n, str(Path(arg)/(n.replace("/", "_")+".npz"))) for n in names()]
    if mode == "paper":
        from common.data import dataset_names
        return [("paper", s, m, r) for m in (0, 5) for s in dataset_names("su_dung") for r in range(int(arg))]
    from vong10_select import group
    return [("real", t[1], t) for t in v10.items("old") if group({"suite": t[0], "dataset": t[1]}) == "thực"]


def load(t):
    if t[0] == "sim":
        from vong12_sim import sim
        return (*sim(t[1]), f"sim{t[1] % 4}/{t[1]}")
    if t[0] == "file":
        z = np.load(t[2]); return z["X"], z["y"], int(z["k"]), t[1]
    if t[0] == "paper":                                    # noise columns exactly as in round 5 of main
        from common.data import load_dataset
        X, y, meta = load_dataset(t[1])
        if t[2]:
            sd = int(np.random.SeedSequence([9999, meta["table1_order"], t[3]]).generate_state(1)[0])
            X = np.hstack([X, np.random.default_rng(sd).uniform(0, 1, (len(X), t[2]))])
        return X, np.unique(y, return_inverse=True)[1]+1, meta["paper_k"], f"paper+{t[2]}/{t[1]}/{t[3]}"
    X, y, k, keep = v10.load(t[2])
    return X, np.where(keep, np.unique(y, return_inverse=True)[1]+1, 0), k, "real/"+t[1]


def job(a):
    from sklearn.metrics import adjusted_mutual_info_score
    from common.metrics import quality
    from common.registry import fit_method
    from vong11_base import baselines
    t, i, seeds = a; X, y, k, name = load(t); keep = y > 0
    if len(X) > 1000:
        return {"dataset": name, "skip": len(X)}
    try:
        Z = baselines(X, k); cfg = json.loads((CODE/"configs/lfw_sd_mga_pfcm.json").read_text()); cfg["use_gpu"] = False
        Z["LFW"] = np.unique(fit_method("DP-GA-PFCM", X, k, np.random.default_rng(0), copy.deepcopy(cfg)).labels("membership"), return_inverse=True)[1]
        sc = lambda z: (g11.ari(y[keep]-1, z[keep]), adjusted_mutual_info_score(y[keep], z[keep]), quality(y[keep], z[keep])["accuracy_purity"])
        out = {"dataset": name, "n": len(X), "dim": X.shape[1], "k_": k, "fit": {}, "ari": {}, "ami": {}, "purity": {}}
        V = {c: [(None, *sc(z))] for c, z in Z.items()}
        for kind in KINDS:
            V[kind] = []
            for s in range(seeds):
                r = np.random.default_rng([12600, i, s])
                S = g11.search(g11.Problem(X, k), t11.predict, "GA", r, 300) if kind == "GA11" else g.search(g.Problem(X, k, kind != "GA-I"), tr.predict, "GA" if kind == "GA-I" else kind, r, 300)
                V[kind].append((2-S.best[0], *sc(S.best[1])))
        for c, v in V.items():
            if v[0][0] is not None:
                out["fit"][c] = float(np.mean([q[0] for q in v]))
            for j, m in enumerate(("ari", "ami", "purity")):
                out[m][c] = float(np.mean([q[j+1] for q in v]))
        return out
    except Exception as e:
        return {"dataset": name, "error": f"{type(e).__name__}: {e}"[:300]}


def report(path):
    import vong8_select as s
    from scipy.stats import wilcoxon
    from analyze_vong3 import boot_ci
    R = s.read(Path(path)); print(len(R), "lỗi", [r for r in R if "error" in r], "bỏ", [r["dataset"] for r in R if "skip" in r]); R = [r for r in R if "ari" in r]
    if R[0]["dataset"].startswith("paper"):               # average the noise draws of one data set
        by = {}
        for r in R:
            by.setdefault(r["dataset"].rsplit("/", 1)[0], []).append(r)
        R = [{"dataset": d, "ari": {c: np.mean([q["ari"][c] for q in L]) for c in L[0]["ari"]}, "fit": L[0]["fit"]} for d, L in by.items()]
    G = np.array([r["dataset"].split("/")[0] for r in R]); N = sorted(set(G)); C = list(R[0]["ari"]); v = {c: np.array([r["ari"][c] for r in R]) for c in C}
    print("| | tất cả | "+" | ".join(f"{n} ({(G == n).sum()})" for n in N)+" |\n|---|"+"---:|"*(len(N)+1))
    for c in C:
        print(f"| {c} | {v[c].mean():.4f} | "+" | ".join(f"{v[c][G == n].mean():.4f}" for n in N)+" |")
    for n in ["tất cả"]+(N if len(N) < 4 else []):
        i = np.ones(len(R), bool) if n == "tất cả" else G == n; print(n)
        for b in ("RS", "HC", "GA-I", "GA11", "LFW", "SP", "SPKM", "GMMT"):
            x = (v["GA"]-v[b])[i]; lo, hi = boot_ci(x)
            print(f"  GA − {b}: {x.mean():+.4f} [{lo:+.4f}, {hi:+.4f}] p={wilcoxon(x).pvalue if np.any(x) else 1:.2g} {(x > .01).sum()}/{(abs(x) <= .01).sum()}/{(x < -.01).sum()}")


if __name__ == "__main__":
    if sys.argv[1] == "report":
        report(sys.argv[2]); sys.exit()
    tr.M, t11.M = (pickle.load(open(f, "rb")) for f in sys.argv[1:3]); out = Path(sys.argv[3])
    T = [(t, i, int(sys.argv[5])) for i, t in enumerate(tasks(sys.argv[6], sys.argv[7] if len(sys.argv) > 7 else ""))]
    done = {json.loads(l)["dataset"] for l in out.read_text().splitlines()} if out.exists() else set()
    T = [a for a in T if not done or load(a[0])[3] not in done]
    with Pool(int(sys.argv[4])) as p, out.open("a") as fh:
        for r in p.imap_unordered(job, T, chunksize=1):
            fh.write(json.dumps(r)+"\n"); fh.flush()
