"""Attempts to break the round-8 dev result (seen sets, leave-one-battery-out).
Usage: vong8_attack.py   -> prints a report"""
import sys
from multiprocessing import Pool

import numpy as np

import vong8_select as s
from vong8_pool import CANDS

recs = sorted(s.read(s.DATA/"vong8_pool_seen.jsonl"), key=lambda r: r["dataset"])
ari = lambda ch: np.array([r["ari"][c] for r, c in zip(recs, ch)])


def sim(a, b):
    """same n, dim, k and the same data-only feature values = same point set"""
    return (a["n"], a["dim"], a["k_"]) == (b["n"], b["dim"], b["k_"]) and \
        abs(a["ds"]["evk"]-b["ds"]["evk"]) < 1e-6 and abs(a["ds"]["gap"]-b["ds"]["gap"]) < 1e-6


def job(t):
    kind, arg = t
    if kind == "seed":
        return t, ari(s.lobo(recs, CANDS, False, arg))
    if kind == "shuffle":       # permute targets within each set: no signal left
        rng = np.random.default_rng(arg)
        R = []
        for r in recs:
            cs = list(r["ari"]); v = rng.permutation([r["ari"][c] for c in cs])
            R.append(dict(r, ari=dict(zip(cs, map(float, v)))))
        return t, ari(s.lobo(R, CANDS, False))
    if kind == "drop":
        return t, ari(s.lobo([dict(r, feats={c: f for c, f in r["feats"].items() if c not in arg}) for r in recs],
                             [c for c in CANDS if c not in arg], False))
    if kind == "strip":         # remove one feature family
        return t, ari(s.lobo([dict(r, feats={c: {k: v for k, v in f.items() if not k.startswith(arg)}
                                             for c, f in r["feats"].items()}) for r in recs], CANDS, False))


if __name__ == "__main__":
    dup = [(a["dataset"], b["dataset"]) for i, a in enumerate(recs) for b in recs[i+1:] if sim(a, b)]
    print("duplicate pairs:", len(dup), dup[:20])
    base = np.array([r["ari"]["SP"] for r in recs])
    jobs = [("seed", 0), ("seed", 1), ("seed", 2), ("shuffle", 1), ("shuffle", 2), ("drop", ("SP",)), ("drop", ("M4",)),
            ("drop", ("SP", "M4")), ("drop", ("SP", "SP15")), ("drop", ("GEN1", "GEN3", "GEN7")),
            ("strip", ("agree",)), ("strip", ("dbcv", "db"))]
    print("SP", round(base.mean(), 4), "mean candidate", round(np.mean([np.mean(list(r["ari"].values())) for r in recs]), 4))
    with Pool(4) as p:
        for t, v in p.imap(job, jobs):
            print(t, f"{v.mean():.4f}  - SP {np.mean(v-base):+.4f}", flush=True)
    ch = s.lobo(recs, CANDS, False)
    print("picks", {c: ch.count(c) for c in CANDS})
    v, B = ari(ch), np.array([s.battery(r["dataset"]) for r in recs])
    fam = np.unique(B); rng = np.random.default_rng(0)
    d = np.array([(v-base)[B == b].mean() for b in fam])
    boot = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(20000)]
    print("battery as the unit:", round(d.mean(), 4), np.percentile(boot, [2.5, 97.5]).round(4), dict(zip(fam, d.round(3))))
