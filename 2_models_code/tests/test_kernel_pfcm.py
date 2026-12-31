import unittest

import numpy as np

from common.kernel_pfcm import (_feature_d2, gaussian_kernel, knn_bandwidth, kpfcm_feature,
                                kpfcm_input, normalized_cut, self_tuning_affinity,
                                spectral_embedding)
from common.numerics import solve_pfcm, squared_distance

PARAMS = {"a": 1.0, "b": 1.0, "w": 2.0, "eta": 2.0, "gamma_scale": 1.0}
CFG = dict(PARAMS, max_iter=200, tol=1e-9, gamma_refresh="each_step")


def rings(n=200, seed=0):
    rng = np.random.default_rng(seed)
    angle = rng.uniform(0, 2*np.pi, n)
    radius = np.r_[np.full(n//2, 1.0), np.full(n-n//2, 3.0)]+rng.normal(0, 0.05, n)
    X = np.c_[radius*np.cos(angle), radius*np.sin(angle)]
    return X, (np.arange(n) >= n//2).astype(int)


def blobs(seed=0):
    rng = np.random.default_rng(seed)
    X = np.r_[rng.normal(0, 0.3, (60, 2)), rng.normal(3, 0.3, (60, 2)), rng.normal([0, 3], 0.3, (60, 2))]
    return X, np.repeat(np.arange(3), 60)


def agree(a, b):
    from sklearn.metrics import adjusted_rand_score
    return adjusted_rand_score(a, b)


class KernelPFCMTests(unittest.TestCase):
    def test_linear_kernel_distance_is_euclidean(self):
        X, _ = blobs()
        W = np.random.default_rng(1).random((len(X), 3))
        centers = W.T @ X/W.sum(axis=0)[:, None]
        expected = squared_distance(X, centers)
        self.assertTrue(np.allclose(_feature_d2(X @ X.T, W), expected, atol=1e-9))

    def test_linear_kernel_keeps_pfcm_fixed_point(self):
        X, _ = blobs()
        res = solve_pfcm(X, X[[0, 60, 120]].copy(), CFG)
        out = kpfcm_feature(X @ X.T, res.membership, res.typicality, PARAMS, tol=1e-9)
        self.assertEqual(agree(out.labels(), res.labels()), 1.0)
        self.assertLess(np.max(np.abs(out.membership-res.membership)), 1e-5)

    def test_spectral_embedding_separates_rings(self):
        X, y = rings()
        Y = spectral_embedding(X, 2)
        from sklearn.cluster import KMeans
        z = KMeans(2, n_init=10, random_state=0).fit_predict(Y)
        self.assertEqual(agree(z, y), 1.0)

    def test_knn_graph_is_sparse_symmetric_and_embeds_rings(self):
        X, y = rings()
        A = self_tuning_affinity(X, 7, "knn")
        self.assertTrue(np.allclose(A, A.T))
        self.assertLess((A > 0).sum(axis=1).max(), 30)
        from sklearn.cluster import KMeans
        z = KMeans(2, n_init=10, random_state=0).fit_predict(spectral_embedding(X, 2, A=A))
        self.assertEqual(agree(z, y), 1.0)

    def test_normalized_cut_prefers_true_rings(self):
        X, y = rings()
        A = self_tuning_affinity(X, 7)
        halves = (X[:, 0] > 0).astype(int)
        self.assertLess(normalized_cut(A, y), normalized_cut(A, halves))

    def test_feature_kpfcm_improves_on_rings(self):
        X, y = rings()
        res = solve_pfcm(X, X[[0, 150]].copy(), CFG)
        K = gaussian_kernel(X, knn_bandwidth(X))
        out = kpfcm_feature(K, res.membership, res.typicality, PARAMS)
        self.assertTrue(np.all(np.isfinite(out.membership)))
        self.assertGreaterEqual(agree(out.labels(), y), agree(res.labels(), y))

    def test_input_kernel_membership_labels_are_voronoi(self):
        X, _ = rings()
        res = kpfcm_input(X, X[[0, 150]].copy(), PARAMS, sigma=1.0)
        voronoi = np.argmin(squared_distance(X, res.centers), axis=1)
        self.assertTrue(np.array_equal(res.labels(), voronoi))

    def test_duplicate_group_stays_connected(self):
        # 10 copies of one point inside a blob must not become an island
        from scipy.sparse.csgraph import connected_components
        rng = np.random.default_rng(3)
        X = np.r_[rng.normal(0, 1, (200, 2)), np.repeat([[0.1, -0.2]], 10, axis=0)]
        A = self_tuning_affinity(X, 7, "knn")
        self.assertEqual(connected_components(A > 0)[0], 1)

    def test_knn_scale_unchanged_without_duplicates(self):
        X, _ = blobs()
        from scipy.spatial.distance import cdist
        expected = np.partition(cdist(X, X), 7, axis=1)[:, 7]
        self.assertTrue(np.allclose(knn_bandwidth(X), np.median(expected)))
        from common.kernel_pfcm import knn_distances
        self.assertTrue(np.allclose(knn_distances(X)[0], expected))


if __name__ == "__main__":
    unittest.main()
