"""Each config flag must actually change behaviour, and CPU-only flags must
keep the search off the GPU kernel (which does not implement them)."""
import copy
import json
import sys
import types
import unittest
from pathlib import Path

import numpy as np

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from common.density_peak import density_peak_centers
from common.meta_pfcm import PFCMSearch
from common.registry import fit_method
from common.runner import validate_config

BASE = json.loads((CODE/"configs"/"corrected_reference.json").read_text())
BASE["use_gpu"] = False

CPU_ONLY_FLAGS = [
    {"collapse_penalty": 0.5},
    {"collapse_repair": True},
    {"fitness_horizon": 3},
    {"separation_regularizer": 0.05},
    {"penalize_degenerate_centers": True},
    {"fitness": "silhouette"},
]


def blobs(seed=0):
    rng = np.random.default_rng(seed)
    big = rng.normal([0.2, 0.2], 0.03, (120, 2))
    small = rng.normal([0.6, 0.6], 0.03, (30, 2))
    outlier = np.array([[1.0, 0.0]])
    return np.vstack([big, small, outlier])


class GpuGating(unittest.TestCase):
    def setUp(self):
        fake = types.ModuleType("common.gpu_evaluator")
        fake.is_gpu_supported = lambda: True
        fake.GPUBatchedPFCM = lambda X, k, cfg: object()
        self._saved = sys.modules.get("common.gpu_evaluator")
        sys.modules["common.gpu_evaluator"] = fake

    def tearDown(self):
        if self._saved is None:
            sys.modules.pop("common.gpu_evaluator", None)
        else:
            sys.modules["common.gpu_evaluator"] = self._saved

    def test_plain_config_uses_gpu(self):
        cfg = dict(BASE, use_gpu=True)
        self.assertTrue(PFCMSearch(blobs(), 2, cfg).use_gpu)

    def test_cpu_only_flags_stay_on_cpu(self):
        for extra in CPU_ONLY_FLAGS:
            with self.subTest(**{k: str(v) for k, v in extra.items()}):
                cfg = dict(BASE, use_gpu=True, **extra)
                self.assertFalse(PFCMSearch(blobs(), 2, cfg).use_gpu)


class DispersionSelection(unittest.TestCase):
    def test_topk_is_default(self):
        X = blobs()
        a, _ = density_peak_centers(X, 2, BASE)
        b, _ = density_peak_centers(X, 2, dict(BASE, center_selection="topk"))
        np.testing.assert_array_equal(a, b)

    def test_capped_dispersion_prefers_real_cluster_over_far_speck(self):
        # 120-point cluster, 30-point cluster, and a 3-point speck far away.
        # The speck's rho*delta is lower than the 30-point cluster's peak, but
        # uncapped d/dc multiplies it by its larger distance and it wins.
        rng = np.random.default_rng(0)
        X = np.vstack([rng.normal([0.2, 0.2], 0.03, (120, 2)),
                       rng.normal([0.6, 0.6], 0.03, (30, 2)),
                       rng.normal([1.6, 0.0], 0.01, (3, 2))])
        uncapped, _ = density_peak_centers(
            X, 2, dict(BASE, center_selection="dispersion", dispersion_cap=False))
        capped, _ = density_peak_centers(
            X, 2, dict(BASE, center_selection="dispersion", dispersion_cap=True))
        self.assertLess(np.linalg.norm(uncapped[1]-[1.6, 0.0]), 0.1)
        self.assertLess(np.linalg.norm(capped[1]-[0.6, 0.6]), 0.15)
        legacy, _ = density_peak_centers(X, 2, dict(BASE, diversity_dpc=True))
        np.testing.assert_array_equal(legacy, uncapped)

    def test_capped_dispersion_is_topk_outside_exclusion_zone_on_separated_data(self):
        X = blobs()
        cfg = dict(BASE, center_selection="dispersion", dispersion_cap=True)
        centres, info = density_peak_centers(X, 2, cfg)
        score = np.array(info["rho"])*np.array(info["delta"])
        far = np.linalg.norm(X-centres[0], axis=1) >= info["dc"]
        np.testing.assert_array_equal(centres[1], X[np.flatnonzero(far)[score[far].argmax()]])


class SeparationPenalty(unittest.TestCase):
    def genes(self, X, k, cfg, rng):
        problem = PFCMSearch(X, k, cfg)
        anchors, _ = density_peak_centers(X, k, cfg)
        return problem, problem.initial(anchors, rng)

    def test_regularizer_raises_scores(self):
        X = blobs()
        p0, g = self.genes(X, 2, BASE, np.random.default_rng(1))
        _, s0 = p0.evaluate(g)
        for mode in ("absolute", "relative"):
            cfg = dict(BASE, separation_regularizer=0.05, separation_mode=mode)
            _, s1 = PFCMSearch(X, 2, cfg).evaluate(g)
            self.assertTrue((s1 > s0).all(), mode)

    def test_relative_mode_is_scale_free(self):
        X = blobs()
        cfg = dict(BASE, separation_regularizer=0.05, separation_mode="relative")
        ratios = []
        for scale in (1.0, 10.0):
            Xs = X*scale
            p0, g = self.genes(Xs, 2, dict(BASE, parameter_bounds=BASE["parameter_bounds"]),
                               np.random.default_rng(2))
            g[:, :4] = np.tile(Xs[[0, 130]].ravel(), (len(g), 1))
            _, s0 = p0.evaluate(g.copy())
            _, s1 = PFCMSearch(Xs, 2, cfg).evaluate(g.copy())
            ratios.append(s1/s0)
        np.testing.assert_allclose(ratios[0], ratios[1], rtol=1e-6)

    def test_degenerate_penalty_hits_coincident_centres(self):
        X = blobs()
        cfg = dict(BASE, penalize_degenerate_centers=True, min_center_distance=0.02)
        p0, g = self.genes(X, 2, BASE, np.random.default_rng(3))
        g[:, 2:4] = g[:, 0:2]  # both centres at the same place
        _, s0 = p0.evaluate(g.copy())
        _, s1 = PFCMSearch(X, 2, cfg).evaluate(g.copy())
        self.assertTrue((s1-s0 >= 1e5-1e-6).all())


class GaFlags(unittest.TestCase):
    def run_ga(self, **extra):
        cfg = dict(copy.deepcopy(BASE), population=12, generations=4, runs=1, **extra)
        validate_config(cfg)
        r = fit_method("DP-GA-PFCM", blobs(), 2, np.random.default_rng(7), cfg)
        return r.diagnostics["best_chromosome"]

    def test_flags_change_trajectory(self):
        base = self.run_ga()
        self.assertEqual(base, self.run_ga(selection="inverse", mutation_precision_range=False))
        for extra in ({"selection": "linear"}, {"mutation_precision_range": True}):
            with self.subTest(**{k: str(v) for k, v in extra.items()}):
                self.assertNotEqual(base, self.run_ga(**extra))

    def test_validator_rejects_bad_values(self):
        for extra in ({"center_selection": "x"}, {"separation_mode": "x"},
                      {"selection": "x"}, {"separation_regularizer": -1},
                      {"dispersion_cap": 1}):
            with self.subTest(**{k: str(v) for k, v in extra.items()}):
                with self.assertRaises(ValueError):
                    validate_config(dict(BASE, **extra))


if __name__ == "__main__":
    unittest.main()
