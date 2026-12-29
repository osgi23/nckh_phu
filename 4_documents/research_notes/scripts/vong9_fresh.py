"""Round-9 test suite: REAL labelled tables never used in this project.
Sources (read as text only, not vendored): KEEL tables in keel-ds 0.2.5
($VONG9_LIBS/keel), R data sets in pydataset 0.2.0 ($VONG9_LIBS/pyd), the
penguins table in palmerpenguins 0.1.6, clustering-benchmark real-world (deric).

Rules, applied before any method is run and never revised afterwards:
 1. excluded because already used here, or a copy of such a set: the 10 paper
    sets; haberman heart ionosphere letter pima segment sonar tae vehicle wdbc
    wisconsin yeast balance dermatology thyroid zoo; german stays (unused);
    crx (same credit table as australian)
 2. excluded because artificial: banana led7digit monk-2 ring twonorm
    tic-tac-toe chess
 3. columns: keep numeric ones with >= 10 distinct values and < 5% missing;
    rows with a missing kept value are dropped; at least 3 such columns
 4. n >= 100 after that; classes with < 5 rows dropped; k = classes, 2..30;
    d <= 100; subsample to 2000 rows by a fixed seed; min-max scaling
 5. from the R tables only those whose label is a physical kind (species, sex,
    epoch, car class, playing position), not a survey answer: list R_SETS
"""
import csv
import os
from pathlib import Path

import numpy as np

LIBS = Path(os.environ.get("VONG9_LIBS", "/tmp/claude-0/s/338693907690/scratchpad/libs"))
KEEL = LIBS/"keel"/"keel_ds"/"data"/"balanced"/"raw"
DERIC = Path("/home/user/deric/clustering-benchmark/src/main/resources/datasets/real-world")
KEEL_SETS = ["australian", "bands", "breast", "bupa", "contraceptive", "german", "hayes-roth", "housevotes",
             "magic", "mammographic", "marketing", "movement_libras", "mushroom", "optdigits", "penbased", "phoneme",
             "saheart", "satimage", "spambase", "splice", "texture", "titanic", "vowel"]
# file: (label columns, columns to drop as identifiers or copies)
R_SETS = {"crabs": (["sp", "sex"], ["index"]), "skulls": (["epoch"], []), "Davis": (["sex"], []),
          "mpg": (["class"], ["year", "cyl"]), "Hitters": (["Positions"], []), "car90": (["Type"], [])}
OTHER = ["penguins", "water-treatment", "arrhythmia"]


def names():
    return [f"keel/{s}" for s in KEEL_SETS]+[f"r/{s}" for s in R_SETS]+[f"o/{s}" for s in OTHER]


def raw(path):
    src, name = path.split("/")
    if src == "keel":
        rows = [[v.strip() for v in l.split(",")] for l in open(KEEL/f"{name}.dat", encoding="latin-1") if l.strip()]
        first = 3 if name == "vowel" else 0   # train/test flag, speaker id, sex
        return [r[first:-1] for r in rows], [r[-1] for r in rows]
    if name in ("water-treatment", "arrhythmia"):
        rows = [[v.strip().strip("'\"") for v in l.split(",")] for l in open(DERIC/f"{name}.arff", encoding="latin-1")
                if l.strip() and l.strip()[0] not in "@%"]
        w = max(len(r) for r in rows)
        rows = [r for r in rows if len(r) == w]
        return [r[:-1] for r in rows], [r[-1] for r in rows]
    if name == "penguins":
        f, (lab, drop) = LIBS/"penguins"/"palmerpenguins"/"data"/"penguins.csv", (["species"], ["year"])
        rows = list(csv.reader(open(f, encoding="utf-8"))); head, rows = rows[0], rows[1:]
    else:
        f, (lab, drop) = sorted((LIBS/"pyd"/"res").rglob(f"{name}.csv"))[0], R_SETS[name]
        rows = list(csv.reader(open(f, encoding="latin-1"))); head, rows = rows[0], rows[1:]
        head[0] = "__row"; drop = drop+["__row"]
    li = [head.index(c) for c in lab]
    keep = [j for j, c in enumerate(head) if c not in lab+drop]
    return [[r[j] for j in keep] for r in rows], ["|".join(r[j] for j in li) for r in rows]


def build(path, order):
    F, l = raw(path)
    cols = []
    for col in zip(*F):
        v = np.full(len(col), np.nan)
        ok = True
        for i, s in enumerate(col):
            if s in ("", "NA", "?", "<null>", "nan"):
                continue
            try:
                v[i] = float(s)
            except ValueError:
                ok = False
                break
        if ok and np.isnan(v).mean() < .05 and len(np.unique(v[~np.isnan(v)])) >= 10:
            cols.append(v)
    if len(cols) < 3:
        return None, f"chỉ {len(cols)} cột số đạt chuẩn"
    X, l = np.array(cols).T, np.array(l)
    ok = ~np.isnan(X).any(1) & (l != "") & (l != "NA") & (l != "?")
    X, l = X[ok], l[ok]
    u, c = np.unique(l, return_counts=True)
    ok = np.isin(l, u[c >= 5]); X, l = X[ok], l[ok]
    y = np.unique(l, return_inverse=True)[1]+1 if len(l) else np.zeros(0, int)
    k = int(y.max()) if len(y) else 0
    if len(X) < 100 or not 2 <= k <= 30 or X.shape[1] > 100:
        return None, f"n={len(X)}, k={k}, d={X.shape[1]}"
    if len(X) > 2000:
        i = np.sort(np.random.default_rng(np.random.SeedSequence([2026, order, 12345])).choice(len(X), 2000, replace=False))
        X, y = X[i], y[i]
    X = X[:, np.ptp(X, axis=0) > 0]
    y = np.unique(y, return_inverse=True)[1]+1
    return ((X-X.min(0))/np.ptp(X, axis=0), y, int(y.max())), ""


def items():
    return [("fresh9", p, 9100+i) for i, p in enumerate(names()) if build(p, 9100+i)[0] is not None]


def load(path, order):
    return build(path, order)[0]


if __name__ == "__main__":
    for i, p in enumerate(names()):
        r, why = build(p, 9100+i)
        if r is None:
            print(f"loại {p}: {why}")
        else:
            X, y, k = r
            print(f"giữ {p}: n={len(X)} d={X.shape[1]} k={k} trùng dòng={len(X)-len(np.unique(X, axis=0))} lớp={np.bincount(y)[1:].tolist()[:12]}")
    print(len(items()), "bộ")
