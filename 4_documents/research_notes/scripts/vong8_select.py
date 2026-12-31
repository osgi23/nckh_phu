"""Round 8: learn, on labelled SEEN sets only, to pick a partition from
label-free features. Unit = (data set, candidate). Target = candidate ARI minus
the set's mean candidate ARI. Every feature enters raw and centred / ranked
within the set. At use time no label is read.

  dev      leave-one-battery-out evaluation on the seen sets (model choice here)
  fit      train the frozen selector on all seen sets
  apply    pick on a pool file, print / save the picks
"""
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor

HERE = Path(__file__).resolve().parent
DATA = HERE.parent/"data"/"ablation"


def read(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines()]


def battery(name):
    return name.split("/")[0]


def matrix(recs, cands, identity):
    F, T, S, C = [], [], [], []
    for i, r in enumerate(recs):
        cs = [c for c in cands if c in r["feats"]]
        keys = sorted(r["feats"][cs[0]])
        A = np.array([[r["feats"][c][f] for f in keys] for c in cs], float)
        rk = np.array([[np.mean(col < v)+0.5*np.mean(col == v) for v in col] for col in A.T]).T
        ds = np.tile([r["ds"][f] for f in sorted(r["ds"])], (len(cs), 1))
        parts = [A, A-A.mean(0), rk, ds]
        if identity:
            parts.append(np.array([[c == q for q in cands] for c in cs], float))
        a = np.array([r["ari"][c] for c in cs])
        F.append(np.hstack(parts)); T.append(a-a.mean()); S += [i]*len(cs); C += cs
    return np.vstack(F), np.concatenate(T), np.array(S), np.array(C)


def model(seed=0):
    return ExtraTreesRegressor(500, min_samples_leaf=3, max_features=0.33, random_state=seed, n_jobs=1)


def weights(recs, S):
    """Equal total weight per battery family is too harsh for 1-set batteries; use sqrt."""
    n = {}
    for r in recs:
        n[battery(r["dataset"])] = n.get(battery(r["dataset"]), 0)+1
    return np.array([1/np.sqrt(n[battery(recs[i]["dataset"])]) for i in S])


def pick(pred, S, C, m):
    return [C[S == i][int(np.argmax(pred[S == i]))] for i in range(m)]


def lobo(recs, cands, identity, seed=0):
    F, T, S, C = matrix(recs, cands, identity)
    B = np.array([battery(recs[i]["dataset"]) for i in S])
    W, P = weights(recs, S), np.zeros(len(T))
    for b in np.unique(B):
        P[B == b] = model(seed).fit(F[B != b], T[B != b], W[B != b]).predict(F[B == b])
    return pick(P, S, C, len(recs))


def report(recs, choices, cands):
    fam = sorted({battery(r["dataset"]) for r in recs})
    rows = {c: np.array([r["ari"].get(c, 0.0) for r in recs]) for c in cands}
    rows["DBCV"] = np.array([r["ari"][max((c for c in cands if c in r["feats"]), key=lambda c: r["feats"][c]["dbcv"])] for r in recs])
    rows["SIL"] = np.array([r["ari"][max((c for c in cands if c in r["feats"]), key=lambda c: r["feats"][c]["sil"])] for r in recs])
    rows["AGREE"] = np.array([r["ari"][max((c for c in cands if c in r["feats"]), key=lambda c: r["feats"][c]["agree_mean"])] for r in recs])
    for name, ch in choices.items():
        rows[name] = np.array([r["ari"][c] for r, c in zip(recs, ch)])
    rows["ORACLE"] = np.array([max(r["ari"].values()) for r in recs])
    B = np.array([battery(r["dataset"]) for r in recs])
    print("| chọn | tất cả | "+" | ".join(f"{b} ({(B == b).sum()})" for b in fam)+" |\n|---|"+"---:|"*(len(fam)+1))
    for n, v in rows.items():
        print(f"| {n} | {v.mean():.4f} | "+" | ".join(f"{v[B == b].mean():.3f}" for b in fam)+" |")
    return rows


if __name__ == "__main__":
    from vong8_pool import CANDS
    recs = read(sys.argv[2] if len(sys.argv) > 2 else DATA/"vong8_pool_seen.jsonl")
    recs.sort(key=lambda r: r["dataset"])
    small = ["SP", "GEN3", "GMMF"]
    ch = {"LEARN-11": lobo(recs, CANDS, False), "LEARN-11id": lobo(recs, CANDS, True),
          "LEARN-3id": lobo(recs, small, True)}
    rows = report(recs, ch, CANDS)
    from scipy.stats import wilcoxon
    for n in ch:
        for ref in ("SP", "GEN3", "DBCV"):
            d = rows[n]-rows[ref]
            print(n, "-", ref, f"{d.mean():+.4f} p={wilcoxon(d).pvalue if np.any(d) else 1:.4f} +{(d > .01).sum()}/-{(d < -.01).sum()} worst {d.min():+.2f}")
