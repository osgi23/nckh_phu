"""Round-9 selector, dev evaluation on the previously used sets only.
Real sets are scored leave-one-set-out (other real sets may train), synthetic
families leave-one-battery-out. pima/rice/... count as one family "real".
Usage: vong9_select.py"""
import sys
from multiprocessing import Pool

import numpy as np

import vong8_select as s
from vong8_pool import CANDS as C11
from vong9_pool import CANDS as C18

REAL = ("real", "uci", "ext")


def is_real(r):
    return r["dataset"].split("/")[0] in REAL


def sub(recs, cands, legacy=False):
    out = []
    for r in recs:
        F = {c: dict(f) for c, f in r["feats"].items() if c in cands}
        ds = dict(r["ds"])
        if legacy:
            for f in F.values():
                f.pop("sil_z"), f.pop("gauss_z")
            for q in ("uniq", "kurt", "effd"):
                ds.pop(q)
        out.append(dict(r, feats=F, ds=ds))
    return out


def weight(recs, S, wr):
    fam = ["REAL" if is_real(r) else s.battery(r["dataset"]) for r in recs]
    n = {f: fam.count(f) for f in fam}
    return np.array([(wr if fam[i] == "REAL" else 1.0)/np.sqrt(n[fam[i]]) for i in S])


def fold(a):
    recs, cands, hold, wr, only_real, seed = a
    F, T, S, C = s.matrix(recs, cands, False)
    te = np.isin(S, hold)
    tr = ~te
    if only_real:
        tr &= np.array([is_real(recs[i]) for i in S])
    m = s.model(seed).fit(F[tr], T[tr], weight(recs, S, wr)[tr])
    return S[te], C[te], m.predict(F[te])


def cv(pool, recs, cands, wr, only_real=False, no_real=False, seed=0):
    real = [i for i, r in enumerate(recs) if is_real(r)]
    if no_real:
        folds = [real]
    else:
        folds = [[i] for i in real]
    if not only_real:
        fam = np.array(["" if is_real(r) else s.battery(r["dataset"]) for r in recs])
        folds += [list(np.where(fam == f)[0]) for f in np.unique(fam) if f]
    ch = [None]*len(recs)
    for S, C, P in pool.imap_unordered(fold, [(recs, cands, h, wr, only_real, seed) for h in folds]):
        for i in np.unique(S):
            ch[i] = C[S == i][int(np.argmax(P[S == i]))]
    return ch


if __name__ == "__main__":
    recs = sorted(s.read(s.DATA/"vong9_pool_dev.jsonl"), key=lambda r: r["dataset"])
    R = np.array([is_real(r) for r in recs])
    rows = {c: np.array([r["ari"].get(c, 0.0) for r in recs]) for c in C18}
    ari = lambda ch: np.array([np.nan if c is None else r["ari"][c] for r, c in zip(recs, ch)])
    old, new = sub(recs, C11, True), recs
    with Pool(4) as p:
        rows["S8 (không học bộ thực)"] = ari(cv(p, old, C11, 1, no_real=True))
        rows["S8 + bộ thực"] = ari(cv(p, old, C11, 1))
        rows["S9 không học bộ thực"] = ari(cv(p, new, C18, 1, no_real=True))
        for w in (1, 3, 10):
            rows[f"S9 w={w}"] = ari(cv(p, new, C18, w))
        rows["S9 chỉ học bộ thực"] = ari(cv(p, new, C18, 1, only_real=True))
    rows["DBCV"] = np.array([r["ari"][max(r["feats"], key=lambda c: r["feats"][c]["dbcv"])] for r in recs])
    rows["ORACLE"] = np.array([max(r["ari"].values()) for r in recs])
    print("| | thực (%d) | tổng hợp (%d) |\n|---|---:|---:|" % (R.sum(), (~R).sum()))
    for n, v in rows.items():
        print(f"| {n} | {v[R].mean():.4f} | {v[~R].mean():.4f} |")
