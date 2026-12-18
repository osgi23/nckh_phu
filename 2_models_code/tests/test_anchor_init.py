"""Round 4: anchor_init = kmeans for the DP-GA-PFCM pipeline."""
import copy
import json
import unittest
from pathlib import Path

import numpy as np

from common.registry import fit_method

CODE = Path(__file__).resolve().parents[1]
BASE = json.loads((CODE/"configs"/"corrected_reference.json").read_text())
BASE.update(use_gpu=False, population=12, generations=5)


def collapsed(k=6, per=80, seed=0):
    """k clusters that each sit on (almost) one point, as after NJW
    row-normalisation of a kNN-graph embedding."""
    rng = np.random.default_rng(seed)
    centers = rng.uniform(0, 1, (k, 3))
    X = np.repeat(centers, per, axis=0)+rng.normal(0, 1e-6, (k*per, 3))
    return X, np.repeat(np.arange(k), per)


class AnchorInitTests(unittest.TestCase):
    def test_default_is_dpc(self):
        X, _ = collapsed()
        a = fit_method("DP-GA-PFCM", X, 6, np.random.default_rng(1), copy.deepcopy(BASE))
        b = fit_method("DP-GA-PFCM", X, 6, np.random.default_rng(1), dict(BASE, anchor_init="dpc"))
        self.assertTrue(np.array_equal(a.labels(BASE["hard_labels"]), b.labels(BASE["hard_labels"])))

    def test_kmeans_anchors_recover_collapsed_clusters(self):
        from sklearn.metrics import adjusted_rand_score
        X, y = collapsed()
        r = fit_method("DP-GA-PFCM", X, 6, np.random.default_rng(1), dict(BASE, anchor_init="kmeans"))
        self.assertGreater(adjusted_rand_score(y, r.labels(BASE["hard_labels"])), 0.99)

    def test_unknown_anchor_init_rejected(self):
        X, _ = collapsed()
        with self.assertRaises(ValueError):
            fit_method("DP-GA-PFCM", X, 6, np.random.default_rng(1), dict(BASE, anchor_init="x"))


if __name__ == "__main__":
    unittest.main()
