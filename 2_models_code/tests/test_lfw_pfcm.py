"""Unit tests for Local Feature-Weighted (Regularized Diagonal-Mahalanobis) PFCM."""
import copy
import json
import sys
import types
import unittest
from pathlib import Path

import numpy as np

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from common.meta_pfcm import PFCMSearch
from common.numerics import (
    metric_squared_distance,
    solve_pfcm,
    squared_distance,
    update_diag_metric,
)
from common.registry import fit_method
from common.runner import validate_config

BASE = json.loads((CODE / "configs" / "corrected_reference.json").read_text(encoding="utf-8"))
BASE["use_gpu"] = False


def make_anisotropic_data(seed=0):
    rng = np.random.default_rng(seed)
    c1 = rng.normal([0.2, 0.2, 0.5, 0.5], [0.03, 0.03, 0.2, 0.2], (80, 4))
    c2 = rng.normal([0.5, 0.5, 0.8, 0.8], [0.2, 0.2, 0.03, 0.03], (80, 4))
    X = np.vstack([c1, c2])
    y = np.array([0] * 80 + [1] * 80)
    return X, y


class TestLFWMetric(unittest.TestCase):
    def test_cov_reg_one_matches_euclidean_exactly(self):
        X, _ = make_anisotropic_data(1)
        centers = X[[0, 80]].copy()
        r_euc = solve_pfcm(X, centers, dict(BASE, metric_mode="euclidean"))
        r_lfw = solve_pfcm(X, centers, dict(BASE, metric_mode="diag_mahalanobis", cov_reg=1.0))
        np.testing.assert_allclose(r_lfw.centers, r_euc.centers, rtol=1e-12, atol=1e-12)
        np.testing.assert_allclose(r_lfw.membership, r_euc.membership, rtol=1e-12, atol=1e-12)
        np.testing.assert_array_equal(r_lfw.labels(), r_euc.labels())
        np.testing.assert_allclose(r_lfw.diagnostics["metric_weights"], np.ones((2, 4)))

    def test_unit_volume_and_condition_cap(self):
        X, _ = make_anisotropic_data(2)
        centers = np.array([[0.2, 0.2, 0.5, 0.5], [0.5, 0.5, 0.8, 0.8]])
        # Strongly peaked weights on cluster 0 and cluster 1
        W = np.zeros((len(X), 2))
        W[:80, 0] = 1.0
        W[80:, 1] = 1.0
        A = update_diag_metric(X, centers, W, cov_reg=0.05, max_cond=25.0)
        # Unit determinant per cluster: prod_j A_kj == 1
        np.testing.assert_allclose(np.prod(A, axis=1), np.ones(2), rtol=1e-10)
        # Condition number bounded by max_cond
        cond = A.max(axis=1) / A.min(axis=1)
        self.assertTrue((cond <= 25.0 + 1e-9).all())
        # Cluster 0 is tight on dims 0,1 -> weights on dims 0,1 must exceed dims 2,3
        self.assertGreater(A[0, :2].mean(), 2.0 * A[0, 2:].mean())
        # Cluster 1 is tight on dims 2,3 -> weights on dims 2,3 must exceed dims 0,1
        self.assertGreater(A[1, 2:].mean(), 2.0 * A[1, :2].mean())

    def test_metric_squared_distance_matches_euclidean_for_ones(self):
        X, _ = make_anisotropic_data(3)
        C = X[[5, 90]]
        d_euc = squared_distance(X, C)
        d_one = metric_squared_distance(X, C, np.ones_like(C))
        np.testing.assert_allclose(d_one, d_euc, rtol=1e-12, atol=1e-12)

    def test_gpu_gating_forces_cpu_for_lfw(self):
        fake = types.ModuleType("common.gpu_evaluator")
        fake.is_gpu_supported = lambda: True
        fake.GPUBatchedPFCM = lambda X, k, cfg: object()
        saved = sys.modules.get("common.gpu_evaluator")
        sys.modules["common.gpu_evaluator"] = fake
        try:
            X, _ = make_anisotropic_data(4)
            cfg = dict(BASE, use_gpu=True, metric_mode="diag_mahalanobis")
            self.assertFalse(PFCMSearch(X, 2, cfg).use_gpu)
        finally:
            if saved is None:
                sys.modules.pop("common.gpu_evaluator", None)
            else:
                sys.modules["common.gpu_evaluator"] = saved

    def test_ga_pipeline_runs_and_records_weights(self):
        X, _ = make_anisotropic_data(5)
        cfg = dict(copy.deepcopy(BASE), population=12, generations=4, runs=1,
                   metric_mode="diag_mahalanobis", cov_reg=0.15, max_cond=50.0)
        validate_config(cfg)
        res = fit_method("DP-GA-PFCM", X, 2, np.random.default_rng(11), cfg)
        self.assertEqual(res.diagnostics["metric_mode"], "diag_mahalanobis")
        mw = np.asarray(res.diagnostics["metric_weights"])
        self.assertEqual(mw.shape, (2, 4))
        np.testing.assert_allclose(np.prod(mw, axis=1), np.ones(2), rtol=1e-9)

    def test_validator_rejects_bad_lfw_values(self):
        for bad in (
            {"metric_mode": "full_mahalanobis"},
            {"cov_reg": -0.1},
            {"cov_reg": 1.2},
            {"cov_reg": True},
            {"max_cond": 0.5},
            {"max_cond": False},
        ):
            with self.subTest(**{k: str(v) for k, v in bad.items()}):
                with self.assertRaises(ValueError):
                    validate_config(dict(BASE, **bad))


if __name__ == "__main__":
    unittest.main()
