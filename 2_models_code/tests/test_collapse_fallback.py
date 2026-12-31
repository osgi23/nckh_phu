"""Round 7: label-free collapse fallback of fit_meta (collapse_fallback)."""
import copy
import json
import unittest
from pathlib import Path

import numpy as np

from common.meta_pfcm import collapse_fallback
from common.numerics import ClusterResult, final_state
from common.registry import fit_method

CODE = Path(__file__).resolve().parents[1]
BASE = json.loads((CODE/"configs"/"corrected_reference.json").read_text())
BASE.update(use_gpu=False, population=12, generations=5)
PARAMS = {"a": 1.0, "b": 1.0, "w": 2.0, "eta": 2.0, "gamma_scale": 1.0}


def blobs(k=4, per=50, seed=0):
    rng = np.random.default_rng(seed)
    C = np.array([[0, 0], [1, 0], [0, 1], [1, 1]], float)[:k]
    X = np.repeat(C, per, axis=0)+rng.normal(0, 0.05, (k*per, 2))
    return X, np.repeat(np.arange(k), per), C


def result_at(X, centers):
    u, t, obj, g = final_state(X, centers, PARAMS)
    return ClusterResult(centers, u, t, obj, 1, dict(PARAMS), [], {"gamma": g.tolist()})


class CollapseFallbackTests(unittest.TestCase):
    def test_collapsed_result_replaced_by_anchor_partition(self):
        X, y, C = blobs()
        collapsed = result_at(X, np.array([[0.5, 0.0], [0.5, 0.0], [0.5, 1.0], [0.5, 1.0]]))
        self.assertLess(len(np.unique(collapsed.labels())), 4)
        out, used = collapse_fallback(X, 4, collapsed, C, {"hard_labels": "membership"})
        self.assertTrue(used)
        nearest = ((X[:, None]-C[None])**2).sum(-1).argmin(1)
        self.assertTrue(np.array_equal(out.labels(), nearest))
        self.assertEqual(out.iterations, 0)

    def test_full_result_untouched(self):
        X, y, C = blobs()
        full = result_at(X, C+0.01)
        out, used = collapse_fallback(X, 4, full, C, {"hard_labels": "membership"})
        self.assertFalse(used)
        self.assertIs(out, full)

    def test_no_fallback_if_anchors_not_better(self):
        X, y, C = blobs()
        bad = np.array([[0.5, 0.5]]*4)+np.arange(4)[:, None]*1e-9
        collapsed = result_at(X, np.array([[0.5, 0.0], [0.5, 0.0], [0.5, 1.0], [0.5, 1.0]]))
        out, used = collapse_fallback(X, 4, collapsed, bad, {"hard_labels": "membership"})
        self.assertFalse(used)

    def test_option_off_by_default_and_noop_without_collapse(self):
        X, y, C = blobs()
        cfg = dict(copy.deepcopy(BASE), anchor_init="kmeans")
        a = fit_method("DP-GA-PFCM", X, 4, np.random.default_rng(3), cfg)
        b = fit_method("DP-GA-PFCM", X, 4, np.random.default_rng(3), dict(cfg, collapse_fallback=True))
        self.assertFalse(a.diagnostics["collapse_fallback"])
        self.assertTrue(np.array_equal(a.labels(), b.labels()))
        self.assertFalse(b.diagnostics["collapse_fallback_used"])


if __name__ == "__main__":
    unittest.main()
