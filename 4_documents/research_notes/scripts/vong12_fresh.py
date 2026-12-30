"""Round-12 test suite: 160 sets from two published R packages never used in
this project: clusterSim 0.51-5 (Walesiak & Dudek) and mlbench 2.1-3.1.
  geo/00..59    2-D / 3-D shapes: worms, two.moon, circles2, circles3, bulls.eye,
                blocks3d (clusterSim); cassini, shapes, smiley, spirals, cuboids (mlbench)
  geon/00..49   the same generators, new draws, plus 1-10 columns U(0,1) on the
                scaled data (the recipe of round 5 of branch main)
  gen/00..49    clusterSim cluster.Gen, models 3-11 and 13-16, 1-20 of its own
                noisy variables, 0 or 5 % of its own outliers
Parameters from SeedSequence([2026, 12300|12400|12500, i]); nothing is dropped.
Usage: vong12_fresh.py DIR CLUSTERSIM_DIR"""
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
R = """a <- commandArgs(TRUE); suppressMessages({library(MASS); library(mlbench)}); set.seed(as.integer(a[1]))
e <- new.env(parent=globalenv()); lazyLoad(file.path(a[2],"R","clusterSim"), envir=e)
for (q in ls(e, all.names=TRUE)) if (is.function(e[[q]])) environment(e[[q]]) <- e
o <- eval(parse(text=a[3]), e)
X <- if (!is.null(o$data)) as.matrix(o$data) else o$x; y <- if (!is.null(o$clusters)) o$clusters else as.integer(o$classes)
write.table(cbind(y, X), a[4], row.names=FALSE, col.names=FALSE)"""
FAM = {"geo": (12300, 60), "geon": (12400, 50), "gen": (12500, 50)}
SHAPES = ["worms", "two.moon", "circles2", "circles3", "bulls.eye", "blocks3d", "cassini", "shapes", "smiley", "spirals", "cuboids"]


def names():
    return [f"{f}/{i:02d}" for f, (_, m) in FAM.items() for i in range(m)]


def shape_call(r, s):
    n = int(r.integers(120, 501)); u = lambda a, b: round(float(r.uniform(a, b)), 3); f = r.uniform(.25, .75)
    two = f"c({int(n*f)},{n-int(n*f)})"; w3 = r.dirichlet([6, 6, 6]); three = "c("+",".join(str(max(15, int(n*v))) for v in w3)+")"
    if s == "worms": return f"shapes.worms({two}, tol={u(.05, .35)})"
    if s == "two.moon": return f"shapes.two.moon({two}, shape1a={u(-.5, -.1)}, shape1rFrom={u(.7, .85)}, shape1rTo={u(1.1, 1.3)}, shape2rFrom={u(.7, .85)}, shape2rTo={u(1.1, 1.3)})"
    if s == "circles2": return f"shapes.circles2({two}, shape1rFrom={u(.65, .8)}, shape1rTo={u(.85, 1)}, shape2rFrom={u(.2, .35)}, shape2rTo={u(.4, .55)})"
    if s == "circles3": return f"shapes.circles3({three}, shape1rTo={u(.25, .4)}, shape2rFrom={u(.5, .6)}, shape2rTo={u(.65, .8)}, shape3rFrom={u(1, 1.15)})"
    if s == "bulls.eye": return f"shapes.bulls.eye({two}, shape1rFrom={u(.65, .8)}, shape1rTo={u(.85, 1)}, shape2rTo={u(.3, .55)})"
    if s == "blocks3d": return f"shapes.blocks3d({two}, shape2coordinateX={u(1, 1.4)}, shape2coordinateY={u(1, 1.4)}, shape2coordinateZ={u(1, 1.4)})"
    if s == "cassini": return f"mlbench.cassini({n}, relsize=c({u(1, 3)},{u(1, 3)},{u(1, 2)}))"
    if s == "shapes": return f"mlbench.shapes({n})"
    if s == "smiley": return f"mlbench.smiley({n}, sd1={u(.05, .2)}, sd2={u(.03, .12)})"
    if s == "spirals": return f"mlbench.spirals({n}, cycles={u(.8, 1.6)}, sd={u(0, .06)})"
    return f"mlbench.cuboids({n}, relsize=c({u(1, 3)},{u(1, 3)},{u(1, 3)},{u(1, 3)}))"


def make(name, out, cs):
    from compare_methods import minmax
    fam, i = name.split("/"); i = int(i); r = np.random.default_rng(np.random.SeedSequence([2026, FAM[fam][0], i]))
    if fam == "gen":
        m = int(r.choice([3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15, 16])); k = {3: 2, 16: 2, 4: 3, 5: 3, 13: 3, 10: 4, 11: 4, 14: 4}.get(m, 5)
        call = f"cluster.Gen(c({','.join(map(str, r.integers(25, 111, k)))}), model={m}, numNoisyVar={int(r.integers(1, 21))}, numOutliers={r.choice([0, 0, .05])})"
    else:
        call = shape_call(r, SHAPES[i % len(SHAPES)])
    f = out/"tmp.txt"; subprocess.run(["Rscript", "--vanilla", "-e", R, str(r.integers(2**31-1)), cs, call, str(f)], check=True, capture_output=True, cwd=out)
    A = np.loadtxt(f); f.unlink(); y, X = A[:, 0].astype(int), minmax(A[:, 1:])
    if fam == "geon":
        X = np.c_[X, r.random((len(X), int(r.integers(1, 11))))]
    u = np.unique(y[y > 0]); y = np.where(y > 0, np.searchsorted(u, y)+1, 0)
    np.savez(out/(name.replace("/", "_")+".npz"), X=minmax(X), y=y, k=len(u), call=call)


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve(); out.mkdir(parents=True, exist_ok=True)
    for n in (sys.argv[3].split(",") if len(sys.argv) > 3 else names()):
        make(n, out, sys.argv[2])
