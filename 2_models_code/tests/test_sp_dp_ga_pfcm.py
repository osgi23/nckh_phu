"""Proposed method SP-DP-GA-PFCM: matches the round-4/7 pipeline of the scripts."""
import copy
import json
import unittest
from pathlib import Path

import numpy as np

from common.kernel_pfcm import self_tuning_affinity, spectral_embedding
from common.registry import fit_method

CODE = Path(__file__).resolve().parents[1]
BASE = json.loads((CODE/"configs"/"corrected_reference.json").read_text())
BASE.update(use_gpu=False, population=12, generations=5)


def rings(n=150, seed=0):
    rng = np.random.default_rng(seed)
    t = rng.uniform(0, 2*np.pi, 2*n)
    r = np.r_[np.full(n, 1.0), np.full(n, 3.0)]
    X = np.c_[r*np.cos(t), r*np.sin(t)]+rng.normal(0, 0.05, (2*n, 2))
    return X, np.repeat([0, 1], n)


class SpectralMethodTests(unittest.TestCase):
    def test_matches_script_pipeline(self):
        X, _ = rings()
        lo, hi = X.min(0), X.max(0)
        X = (X-lo)/(hi-lo)
        Y = spectral_embedding(X, 2, A=self_tuning_affinity(X, 7, "knn"))
        Y = (Y-Y.min(0))/(Y.max(0)-Y.min(0))
        a = fit_method("DP-GA-PFCM", Y, 2, np.random.default_rng(5),
                       dict(copy.deepcopy(BASE), anchor_init="kmeans"))
        b = fit_method("SP-DP-GA-PFCM", X, 2, np.random.default_rng(5), copy.deepcopy(BASE))
        self.assertTrue(np.array_equal(a.labels(), b.labels()))
        self.assertTrue(b.diagnostics["collapse_fallback"])

    def test_separates_concentric_rings(self):
        from sklearn.metrics import adjusted_rand_score
        X, y = rings()
        b = fit_method("SP-DP-GA-PFCM", X, 2, np.random.default_rng(5), copy.deepcopy(BASE))
        self.assertGreater(adjusted_rand_score(y, b.labels()), 0.99)
        self.assertEqual(b.membership.shape, (len(X), 2))

    def test_centres_are_in_data_space(self):
        rng = np.random.default_rng(0); y = np.repeat([0, 1, 2], 30)
        X = np.eye(3, 5)[y]+rng.normal(0, 0.05, (90, 5))      # k = 3 differs from d = 5
        b = fit_method("SP-DP-GA-PFCM", X, 3, np.random.default_rng(5), copy.deepcopy(BASE))
        means = np.array([X[b.labels() == j].mean(0) for j in range(3)])
        self.assertLess(np.abs(b.centers-means).max(), 0.1)
        self.assertEqual(np.shape(b.diagnostics["search_space_centers"]), (3, 3))


if __name__ == "__main__":
    unittest.main()
