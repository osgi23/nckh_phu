"""Round 5: DBCV (Moulavi et al. 2014). Reference values were checked against
hdbscan.validity.validity_index, which gives the same numbers to 4 decimals."""
import unittest

import numpy as np

from common.dbcv import dbcv


def moons(n=400, noise=0.06, seed=0):
    rng = np.random.default_rng(seed)
    t = rng.uniform(0, np.pi, n)
    half = n//2
    X = np.r_[np.c_[np.cos(t[:half]), np.sin(t[:half])],
              np.c_[1-np.cos(t[half:]), 0.5-np.sin(t[half:])]]
    return X+rng.normal(0, noise, X.shape), np.repeat([0, 1], [half, n-half])


class DBCVTests(unittest.TestCase):
    def test_true_moons_beat_vertical_split(self):
        X, y = moons()
        split = (X[:, 0] > 0.5).astype(int)
        self.assertGreater(dbcv(X, y), 0.3)
        self.assertLess(dbcv(X, split), 0.0)

    def test_single_cluster_is_minus_one(self):
        X, _ = moons()
        self.assertEqual(dbcv(X, np.zeros(len(X), int)), -1.0)

    def test_high_dimension_does_not_overflow(self):
        rng = np.random.default_rng(0)
        X = np.r_[rng.normal(0, 0.01, (50, 32)), rng.normal(1, 0.01, (50, 32))]
        score = dbcv(X, np.repeat([0, 1], 50))
        self.assertTrue(np.isfinite(score))
        self.assertGreater(score, 0.9)

    def test_tiny_cluster_penalised(self):
        X, y = moons()
        z = y.copy()
        z[0] = 2
        self.assertLess(dbcv(X, z), dbcv(X, y))


if __name__ == "__main__":
    unittest.main()
