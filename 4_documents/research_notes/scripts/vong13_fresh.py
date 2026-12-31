"""Round-13 test sets: NEW draws from the generators of rounds 11 and 12 (the fitness
never trained on any of them; only my own simulators are used for training).
 T2, 300 sets:  geo 60 shapes, geon 60 shapes + 1-10 columns U(0,1), gen 80 cluster.Gen,
                rcl 100 genRandomClust; gen and rcl have 0, 5 or 10 % outliers
 T3, 60 bases:  genRandomClust, every base with 30 of the generator's own noisy
                columns stored last, so that the first m of them give nested levels.
                At most 300 (T3) or 400 (rcl) rows, drawn at random
Parameters from SeedSequence([2026, code, i]); nothing is dropped.
Usage: DIR CLUSTERSIM_DIR [t2|t3] [A:B]"""
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

from compare_methods import minmax
from vong12_fresh import R as R12, SHAPES, shape_call

FAM = {"geo": (13100, 60), "geon": (13200, 60), "gen": (13300, 80), "rcl": (13400, 100), "base": (13500, 60)}
RC = """a <- commandArgs(TRUE); suppressMessages(library(clusterGeneration)); set.seed(as.integer(a[1]))
o <- genRandomClust(numClust=as.integer(a[2]), sepVal=as.numeric(a[3]), numNonNoisy=as.integer(a[4]), numNoisy=as.integer(a[5]),
  numOutlier=as.numeric(a[6]), numReplicate=1, clustszind=2, rangeN=c(30,as.integer(a[8])), ratioLambda=as.numeric(a[7]),
  outputDatFlag=FALSE, outputLogFlag=FALSE, outputEmpirical=FALSE, outputInfo=FALSE)
w <- o$noisyList[[1]]; X <- as.matrix(o$datList[[1]]); s <- if (as.integer(a[5]) > 0) c(setdiff(seq_len(ncol(X)), w), w) else seq_len(ncol(X))
write.table(cbind(o$memList[[1]], X[, s]), a[9], row.names=FALSE, col.names=FALSE)"""


def names(part):
    return [f"{f}/{i:03d}" for f, (_, m) in FAM.items() if (f == "base") == (part == "t3") for i in range(m)]


def run(code, args, f):
    subprocess.run(["Rscript", "--vanilla", "-e", code, *map(str, args), str(f)], check=True, capture_output=True, cwd=f.parent)
    A = np.loadtxt(f); f.unlink()
    return A[:, 0].astype(int), A[:, 1:]


def make(name, out, cs):
    fam, i = name.split("/"); i = int(i); r = np.random.default_rng(np.random.SeedSequence([2026, FAM[fam][0], i]))
    f = out/f"tmp_{fam}{i}.txt"; seed = r.integers(2**31-1); q = 0
    if fam in ("rcl", "base"):
        k, q = int(r.integers(2, 9 if fam == "rcl" else 7)), int(r.integers(2, 11)); base = fam == "base"
        m = 30 if base else int(r.integers(0, 31)); o = 0 if base else r.choice([0, .05, .1])
        call = [k, round(r.uniform(0, .35), 3), q, m, o, round(r.uniform(2, 20), 2), 60 if base else 80]; y, X = run(RC, [seed, *call], f)
        j = np.sort(r.permutation(len(X))[:300 if base else 400]); y, X = y[j], X[j]          # the package enlarges clusters
    elif fam == "gen":
        m = int(r.choice([3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15, 16])); k = {3: 2, 16: 2, 4: 3, 5: 3, 13: 3, 10: 4, 11: 4, 14: 4}.get(m, 5)
        call = f"cluster.Gen(c({','.join(map(str, r.integers(25, 111, k)))}), model={m}, numNoisyVar={int(r.integers(1, 21))}, numOutliers={r.choice([0, .05, .1])})"
        y, X = run(R12, [seed, cs, call], f)
    else:
        call = shape_call(r, SHAPES[i % len(SHAPES)]); y, X = run(R12, [seed, cs, call], f); X = minmax(X)
        if fam == "geon":
            X = np.c_[X, r.random((len(X), int(r.integers(1, 11))))]
    u = np.unique(y[y > 0]); y = np.where(y > 0, np.searchsorted(u, y)+1, 0)
    np.savez(out/(name.replace("/", "_")+".npz"), X=minmax(X), y=y, k=len(u), q=q, call=str(call), outliers=(y == 0).mean())


def family(name, call):
    """Unit of the sensitivity analysis: shape, cluster.Gen model, or the set itself."""
    fam, i = name.split("/")
    return fam+":"+(SHAPES[int(i) % len(SHAPES)] if fam in ("geo", "geon") else re.search(r"model=(\d+)", call).group(1) if fam == "gen" else i)


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve(); out.mkdir(parents=True, exist_ok=True); L = names(sys.argv[3])
    a, b = map(int, sys.argv[4].split(":")) if len(sys.argv) > 4 else (0, len(L))
    for n in L[a:b]:
        make(n, out, sys.argv[2])
