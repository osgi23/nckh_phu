"""Round 14, post hoc (not declared): is the opponents' low score real, or our harness? One call each of plain
clusterers with K given, silhouette choice among them, and the best of them by true ARI (ceiling of that space).
Usage: NPZ_DIR OURS.jsonl THEIRS.jsonl BASE_OUT.jsonl"""
import json
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np  # noqa: E402
from sklearn.cluster import AgglomerativeClustering, KMeans, SpectralClustering  # noqa: E402
from sklearn.metrics import adjusted_rand_score, silhouette_score  # noqa: E402
from sklearn.mixture import GaussianMixture  # noqa: E402
from sklearn.preprocessing import MinMaxScaler, RobustScaler, StandardScaler  # noqa: E402


def job(p):
    z = np.load(p); X, y, k = z["X"], z["y"], int(z["k"]); m = y > 0; A, sil = {}, {}
    for s, Z in (("raw", X), ("z", StandardScaler().fit_transform(X)), ("01", MinMaxScaler().fit_transform(X)), ("rob", RobustScaler().fit_transform(X))):
        for n, a in (("kmeans", KMeans(k, n_init=10, random_state=42)), ("ward", AgglomerativeClustering(k)), ("spec", SpectralClustering(k, random_state=42)),
                     *((f"gmm{c}", GaussianMixture(k, covariance_type=c, n_init=3, random_state=42, reg_covar=1e-5)) for c in ("diag", "full"))):
            try:
                L = a.fit_predict(Z); A[f"{n}-{s}"] = adjusted_rand_score(y[m], L[m]); sil[f"{n}-{s}"] = silhouette_score(Z, L) if len(set(L)) > 1 else -1.
            except Exception:
                A[f"{n}-{s}"] = 0.; sil[f"{n}-{s}"] = -1.
    q = [c for c in A if "gmm" not in c]                      # GMM is not in their search space
    A["chọn theo silhouette"] = A[max(q, key=sil.get)]; A["tốt nhất theo nhãn thật (trần)"] = max(A[c] for c in q)
    return {"dataset": p.stem.replace("_", "/", 1), "ari": A}


def show(n, x):
    b = x[np.random.default_rng(0).integers(0, len(x), (10000, len(x)))].mean(1); lo, hi = np.quantile(b, [.025, .975])
    from scipy.stats import wilcoxon
    print(f"| {n} | {x.mean():+.4f} [{lo:+.4f}, {hi:+.4f}] | {wilcoxon(x).pvalue if x.any() else 1:.2g} | {(x > .01).sum()}/{(abs(x) <= .01).sum()}/{(x < -.01).sum()} |")


if __name__ == "__main__":
    out = Path(sys.argv[4])
    if not out.exists():
        with Pool(3) as P:
            R = P.map(job, sorted(Path(sys.argv[1]).glob("*.npz")), chunksize=2)
        out.write_text("".join(json.dumps(r)+"\n" for r in R))
    rd = lambda f: {r["dataset"]: r["ari"] for r in map(json.loads, open(f))}
    A, B, C = rd(sys.argv[2]), rd(sys.argv[3]), rd(sys.argv[4]); D = sorted(A); G = np.array([d.split("/")[0] for d in D]); N = ["geo", "geon", "gen", "rcl", "repl"]
    v = {c: np.array([Q[d][c] for d in D]) for Q in (A, B, C) for c in Q[D[0]]}
    print("| | tất cả | "+" | ".join(N)+" |\n|---|"+"---:|"*6)
    for c in sorted(v, key=lambda c: -v[c].mean()):
        print(f"| {c} | {v[c].mean():.4f} | "+" | ".join(f"{v[c][G == n].mean():.4f}" for n in N)+" |")
    simple = max((c for c in C[D[0]] if "-" in c), key=lambda c: v[c].mean()); print(f"\nmốc đơn giản tốt nhất: {simple} (chọn sau khi xem kết quả, nên có lợi cho mốc)\n\n| | Δ ARI, CI 95% | p | thắng/hoà/thua |\n|---|---|---:|---|")
    P, T = "light-K-cv5", "sil-K-all"
    for a, b in ((P, "kmeans-z"), (T, "kmeans-z"), ("PFIT", "kmeans-z"), ("UF", "kmeans-z"), ("UF", simple), ("UF", "chọn theo silhouette"), ("UF", "tốt nhất theo nhãn thật (trần)")):
        show(f"{a} − {b}", v[a]-v[b])
    for n in N:
        show(f"{n}: UF − {simple}", (v["UF"]-v[simple])[G == n]); show(f"{n}: UF − kmeans-z", (v["UF"]-v["kmeans-z"])[G == n])
