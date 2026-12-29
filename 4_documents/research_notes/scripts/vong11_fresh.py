"""Round-11 test suite: 160 sets with irrelevant columns from two published
generators never used in this project.
  rclust/00..79  R package clusterGeneration 1.3.8, genRandomClust (Qiu & Joe,
                 J. Classification 2006), its own noisy variables and outliers
  madelon/00..79 sklearn make_classification (Guyon's Madelon design), one
                 cluster per class, redundant / repeated / useless columns
Parameters come from SeedSequence([2026, 11300|11400, i]); nothing is dropped.
Usage: vong11_fresh.py DIR   (writes DIR/NAME.npz with X, y (0 = outlier), k)"""
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
R = """a <- commandArgs(TRUE); suppressMessages(library(clusterGeneration)); set.seed(as.integer(a[1]))
o <- genRandomClust(numClust=as.integer(a[2]), sepVal=as.numeric(a[3]), numNonNoisy=as.integer(a[4]), numNoisy=as.integer(a[5]),
  numOutlier=as.numeric(a[6]), numReplicate=1, clustszind=2, rangeN=c(30,100), ratioLambda=as.numeric(a[7]),
  outputDatFlag=FALSE, outputLogFlag=FALSE, outputEmpirical=FALSE, outputInfo=FALSE)
write.table(cbind(o$memList[[1]], o$datList[[1]]), a[8], row.names=FALSE, col.names=FALSE)"""


def names():
    return [f"rclust/{i:02d}" for i in range(80)]+[f"madelon/{i:02d}" for i in range(80)]


def make(name, out):
    from compare_methods import minmax
    fam, i = name.split("/"); i = int(i)
    r = np.random.default_rng(np.random.SeedSequence([2026, 11300 if fam == "rclust" else 11400, i]))
    k = int(r.integers(2, 11)); m = int(r.integers(0, 31))
    if fam == "rclust":
        q = int(r.integers(2, 11)); f = out/f"tmp{i}.txt"
        a = [r.integers(2**31-1), k, r.uniform(0, .35), q, m, r.choice([0, 0, .05]), r.uniform(2, 20), f]
        subprocess.run(["Rscript", "--vanilla", "-e", R, *map(str, a)], check=True, capture_output=True, cwd=out)
        A = np.loadtxt(f); f.unlink(); y, X = A[:, 0].astype(int), A[:, 1:]
    else:
        from sklearn.datasets import make_classification
        q = int(r.integers(max(2, int(np.ceil(np.log2(k)))), 11)); red, rep = int(r.integers(0, 5)), int(r.integers(0, 3))
        X, y = make_classification(int(r.integers(35, 100))*k, q+red+rep+m, n_informative=q, n_redundant=red, n_repeated=rep, n_classes=k,
                                   n_clusters_per_class=1, weights=r.dirichlet(np.full(k, 10.)), flip_y=0, class_sep=float(r.uniform(.8, 2.5)),
                                   hypercube=bool(r.integers(0, 2)), random_state=int(r.integers(2**31))); y = y+1
    u = np.unique(y[y > 0]); y = np.where(y > 0, np.searchsorted(u, y)+1, 0)
    np.savez(out/(name.replace("/", "_")+".npz"), X=minmax(X), y=y, k=len(u))


if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for n in names():
        make(n, out)
