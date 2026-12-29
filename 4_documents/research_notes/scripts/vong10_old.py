"""Frozen round-10 methods on the 10 paper sets and the 40 used real sets.
Descriptive only: these sets were seen in earlier rounds.
Usage: MODEL OUT.jsonl WORKERS (env VONG10_LABELS = lab10full)"""
import json
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import vong10_final as fi
import vong10_full as fu
import vong10_pool as v10
import vong10_run_ga as rg
from vong10_select import group


def one(a):
    t, i = a
    if not v10.load(t)[3].all():
        return {"dataset": t[1], "error": "unlabelled points"}
    r = fu.run(t)
    if "error" in r:
        return r
    o = fi.job((r, i))
    if "error" not in o:
        o.pop("feats8"); o.pop("ds8"); o["ari"].update({c: r["ari"].get(c, 0.) for c in ("SP", "M4", "KMX", "GMMF", "CONS")}); o["oracle"] = max(r["ari"].values())
    return o


if __name__ == "__main__":
    rg.MODEL = pickle.load(open(sys.argv[1], "rb"))
    T = [t for t in v10.items("old") if group({"suite": t[0], "dataset": t[1]}) in ("bài báo", "thực")]
    with Pool(int(sys.argv[3])) as p, Path(sys.argv[2]).open("w") as fh:
        for r in p.imap_unordered(one, [(t, i) for i, t in enumerate(T)], chunksize=1):
            fh.write(json.dumps(r)+"\n"); fh.flush()
