"""Tree ensemble stored as plain arrays: no pickle, no scikit-learn at run time.

Pickled forests are tied to one scikit-learn version and can run code when
loaded. Here each node, in depth-first order (left child = next node), keeps
one byte: its split column, or 255 for a leaf. Split nodes add a float32
threshold, leaves a float32 value. Thresholds are rounded DOWN to float32, so
"x <= threshold" gives the same answer as before for every float32 x. Leaves
stay float32: with float16 (8 MB less) the search ended on another chromosome in
1 of 12 simulated tables.
"""
import json
from functools import lru_cache

import numpy as np

LEAF = 255


def pack(forest, path, trees=None, meta=None):
    """Write the first `trees` trees of a fitted scikit-learn forest regressor."""
    if forest.n_features_in_ >= LEAF:
        raise ValueError("At most 254 input columns.")
    F, T, V, S = [], [], [], []
    for estimator in forest.estimators_[:trees]:
        t = estimator.tree_
        leaf = t.children_left < 0
        if not np.array_equal(t.children_left[~leaf], np.flatnonzero(~leaf)+1):
            raise ValueError("Tree nodes are not in depth-first order.")
        low = t.threshold[~leaf].astype(np.float32)
        low = np.where(low > t.threshold[~leaf], np.nextafter(low, np.float32(-np.inf)), low)
        F.append(np.where(leaf, LEAF, t.feature).astype(np.uint8)); T.append(low.astype(np.float32))
        V.append(t.value.ravel()[leaf].astype(np.float32)); S.append(t.node_count)
    np.savez_compressed(path, feature=np.concatenate(F), threshold=np.concatenate(T), value=np.concatenate(V),
                        size=np.array(S), columns=forest.n_features_in_, meta=json.dumps(meta or {}))


class PackedForest:
    def __init__(self, path):
        with np.load(path, allow_pickle=False) as z:
            feature, size = z["feature"], z["size"]
            threshold, value = z["threshold"], z["value"]
            self.columns, self.meta = int(z["columns"]), json.loads(str(z["meta"]))
        leaf, n = feature == LEAF, len(feature)
        if size.sum() != n or len(value) != leaf.sum() or len(threshold) != n-len(value):
            raise ValueError(f"Damaged forest file: {path}")
        self.trees, self.roots = len(size), np.r_[0, np.cumsum(size)[:-1]]
        # Data column per node; leaves read column 0 and always stay where they are.
        self.feature = np.where(leaf, 0, feature).astype(np.intp)
        self.value = np.full(n, np.inf, np.float32)      # threshold of a split, output of a leaf
        self.value[~leaf], self.value[leaf] = threshold, value
        # Right child = node after the left subtree. With +1 per split and -1 per
        # leaf, the left subtree of i ends at the next node whose running sum is one lower.
        run = np.cumsum(np.where(leaf, -1, 1)); run -= run.min()-1
        key = run*n+np.arange(n); order = np.sort(key); split = np.flatnonzero(~leaf)
        end = order[np.searchsorted(order, (run[split]-1)*n+split)] % n
        self.left = np.arange(n); self.right = self.left.copy(); self.leaf = leaf
        self.left[split], self.right[split] = split+1, end+1

    def predict(self, X):
        X = np.asarray(X, np.float32)
        if X.ndim != 2 or X.shape[1] != self.columns or not np.isfinite(X).all():
            raise ValueError(f"Expected finite rows with {self.columns} columns.")
        node = np.repeat(self.roots[None], len(X), axis=0); row = np.arange(len(X))[:, None]
        while True:
            left = X[row, self.feature[node]] <= self.value[node]
            new = np.where(left, self.left[node], self.right[node])
            if np.array_equal(new, node):
                break
            node = new
        return self.value[node].mean(axis=1, dtype=np.float64)


@lru_cache(maxsize=2)
def load_forest(path):
    return PackedForest(path)
