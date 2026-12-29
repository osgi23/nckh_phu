"""Round-9 gate, dev only: answer CONS unless the selector predicts that its
favourite beats CONS by more than tau. Usage: vong9_gate.py PRED.json"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import vong8_select as s
import vong9_select as v
from vong9_pool import CANDS


def gate(pred, tau, default="CONS"):
    best = max(pred, key=pred.get)
    return best if pred[best]-pred.get(default, -9) > tau else default


if __name__ == "__main__":
    recs = sorted(s.read(s.DATA/"vong9_pool_dev.jsonl"), key=lambda r: r["dataset"])
    f = Path(sys.argv[1])
    if not f.exists():
        fam = np.array(["" if v.is_real(r) else s.battery(r["dataset"]) for r in recs])
        folds = [[i] for i, r in enumerate(recs) if v.is_real(r)]+[[int(i) for i in np.where(fam == b)[0]] for b in np.unique(fam) if b]
        P = {}
        with Pool(4) as p:
            for S, C, q in p.imap_unordered(v.fold, [(recs, CANDS, h, 1, False, 0) for h in folds]):
                for i, c, x in zip(S, C, q):
                    P.setdefault(recs[i]["dataset"], {})[str(c)] = float(x)
        f.write_text(json.dumps(P))
    P = json.loads(f.read_text())
    R = np.array([v.is_real(r) for r in recs]); hd = np.array([r["dim"] > 3 for r in recs])
    print("| tau | thực | tổng hợp | tổng hợp d>3 (%d) | dùng CONS: thực / tổng hợp |\n|---|---:|---:|---:|---|" % (hd & ~R).sum())
    for t in (-1, 0, .05, .1, .15, .2, .25, .3, .35, .4, .5, 9):
        ch = [gate(P[r["dataset"]], t) for r in recs]
        a = np.array([r["ari"][c] for r, c in zip(recs, ch)]); c = np.array([x == "CONS" for x in ch])
        print(f"| {t} | {a[R].mean():.4f} | {a[~R].mean():.4f} | {a[hd & ~R].mean():.4f} | {c[R].mean():.2f} / {c[~R].mean():.2f} |")
    for i in np.where(R)[0]:
        r, p = recs[i], P[recs[i]["dataset"]]; b = max(p, key=p.get)
        print(r["dataset"], "CONS", round(r["ari"]["CONS"], 2), b, round(r["ari"][b], 2), "gain pred", round(p[b]-p["CONS"], 2), "oracle", round(max(r["ari"].values()), 2))
