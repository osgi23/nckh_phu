"""Minimal ARFF reader for the clustering-benchmark sets (text parsing only).

The class is the last attribute. A class value named "noise" becomes label 0
(not scored, as label 0 in clustering-data-v1); other values become 1..k in
sorted order. Rows with a missing feature value ("?") are dropped.
"""
from pathlib import Path

import numpy as np


def read_arff(path):
    attrs, rows, in_data = [], [], False
    for raw in Path(path).read_text(errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("%"):
            continue
        low = line.lower()
        if not in_data:
            if low.startswith("@attribute"):
                attrs.append(line.split()[1])
            elif low.startswith("@data"):
                in_data = True
            continue
        parts = [p.strip().strip("'\"") for p in line.split(",")]
        if len(parts) != len(attrs) or "?" in parts[:-1]:
            continue
        rows.append(parts)
    if len(attrs) < 2 or not rows:
        raise ValueError(f"{path}: no attributes or data")
    X = np.array([[float(v) for v in r[:-1]] for r in rows])
    cls = [r[-1] for r in rows]
    names = sorted({c for c in cls if c.lower() != "noise"},
                   key=lambda c: (0, float(c)) if _num(c) else (1, c))
    index = {c: i+1 for i, c in enumerate(names)}
    y = np.array([0 if c.lower() == "noise" else index[c] for c in cls], dtype=int)
    return X, y


def _num(s):
    try:
        float(s)
        return True
    except ValueError:
        return False
