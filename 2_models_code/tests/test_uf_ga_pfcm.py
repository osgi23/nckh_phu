"""UF-GA-PFCM: packed fitness, same arithmetic as round 12, no use of labels."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

from common.packed_forest import PackedForest, load_forest, pack
from common.registry import METHODS, OPT_IN, STAGES, fit_method
from common.runner import validate_config
from purple_main_model import uf_ga_pfcm as uf

CODE = Path(__file__).resolve().parents[1]
SCRIPTS = CODE.parent/"4_documents"/"research_notes"/"scripts"
CFG = json.loads((CODE/"configs"/"uf_ga_pfcm.json").read_text(encoding="utf-8"))
FAST = dict(CFG, uf_evaluations=100)


def blobs(noise=0, seed=0):
    r = np.random.default_rng(seed); y = np.repeat([0, 1, 2], 40)
    X = np.array([[0, 0], [6, 0], [0, 6]])[y]+r.normal(size=(120, 2))
    X = np.c_[X, r.uniform(-3, 9, (120, noise))]
    return (X-X.min(0))/np.ptp(X, axis=0), y


class PackedForestTests(unittest.TestCase):
    def test_same_leaves_as_scikit_learn(self):
        from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
        r = np.random.default_rng(0); X = r.normal(size=(600, 7)).astype(np.float32); X[:, 3] = np.round(X[:, 3])
        y = X[:, 0]*X[:, 1]+X[:, 3]; new = r.normal(size=(200, 7)).astype(np.float32); new[:, 3] = np.round(new[:, 3])
        for cls in (ExtraTreesRegressor, RandomForestRegressor):
            m = cls(12, min_samples_leaf=3, random_state=0).fit(X, y)
            with tempfile.TemporaryDirectory() as folder:
                pack(m, Path(folder)/"f.npz"); f = PackedForest(Path(folder)/"f.npz")
                pack(m, Path(folder)/"g.npz", trees=5); g = PackedForest(Path(folder)/"g.npz")
            np.testing.assert_allclose(f.predict(new), m.predict(new), atol=1e-6)
            np.testing.assert_allclose(g.predict(new), np.mean([e.predict(new) for e in m.estimators_[:5]], 0), atol=1e-6)

    def test_rejects_bad_rows(self):
        f = load_forest(str(uf.MODEL)); self.assertEqual((f.trees, f.columns), (200, 144))
        with self.assertRaises(ValueError):
            f.predict(np.zeros((2, 3)))
        with self.assertRaises(ValueError):
            f.predict(np.full((2, 144), np.nan))


class UnifiedMethodTests(unittest.TestCase):
    def test_registered_and_config_valid(self):
        self.assertEqual(METHODS["UF-GA-PFCM"][0], "purple"); self.assertIn("UF-GA-PFCM", OPT_IN)
        self.assertNotIn("UF-GA-PFCM", STAGES["all"]); self.assertIn("SP-DP-GA-PFCM", STAGES["all"])
        validate_config(CFG)
        for bad in ({"uf_evaluations": 90}, {"uf_search": "pso"}, {"uf_fitness_model": None}):
            with self.assertRaises(ValueError):
                validate_config(dict(CFG, **bad))

    @unittest.skipUnless((SCRIPTS/"vong12_ga.py").exists(), "research scripts not present")
    def test_same_arithmetic_as_round_12(self):
        sys.path.insert(0, str(SCRIPTS))
        try:
            import vong12_ga as frozen
        finally:
            sys.path.remove(str(SCRIPTS))
        model = load_forest(str(uf.MODEL)); r = np.random.default_rng(3); X, _ = blobs(3)
        a, b = frozen.Problem(X, 3), uf.Problem(X, 3)
        np.testing.assert_array_equal(a.seeds(None), b.recipes())
        for g in r.random((24, a.L)):
            (z, w), (z2, w2) = a.decode(g), b.decode(g)
            np.testing.assert_array_equal(z, z2); np.testing.assert_array_equal(w, w2)
            np.testing.assert_array_equal(a.describe(z, w), b.describe(z, w))
        fitness = lambda P, Z, F: 2-model.predict(P.rows(Z, F))
        for kind, name in (("GA", "ga"), ("RS", "random")):
            old = frozen.search(frozen.Problem(X, 3), fitness, kind, np.random.default_rng(7), 160)
            new, _ = uf.genetic_search(uf.Problem(X, 3), model, np.random.default_rng(7), 160, name)
            np.testing.assert_array_equal(old.best[2], new.best); self.assertEqual(old.best[0], new.best_loss)

    def test_finds_clusters_among_noise_columns(self):
        X, y = blobs(8); r = fit_method("UF-GA-PFCM", X, 3, np.random.default_rng(1), FAST)
        self.assertGreater(uf.ari(y, r.labels()), .9); self.assertEqual(r.membership.shape, (120, 3))
        self.assertEqual(r.centers.shape, (3, X.shape[1]))
        near = [np.abs(r.centers-X[y == j].mean(0)).max(1).min() for j in range(3)]; self.assertLess(max(near), .1)
        d = r.diagnostics; self.assertEqual(d["fitness_evaluations"], 100); json.dumps(d)
        losses = [t["best_fitness"] for t in d["search_trace"]]
        self.assertTrue(np.all(np.diff(losses) <= 0)); self.assertEqual(losses[-1], d["best_fitness"])

    def test_constant_column_changes_nothing(self):
        X, _ = blobs(2); a, b = (fit_method("UF-GA-PFCM", Q, 3, np.random.default_rng(1), FAST) for Q in (X, np.c_[X, np.zeros(120)]))
        np.testing.assert_array_equal(a.membership, b.membership)

    def test_fit_equals_search_whatever_the_memory_layout(self):
        X, _ = blobs(3); X = np.ascontiguousarray(X); s, _ = uf.genetic_search(uf.Problem(X, 3), load_forest(str(uf.MODEL)), np.random.default_rng(2), 100)
        for Q in (X, np.asfortranarray(X), np.c_[X, np.ones(120)][:, :-1]):
            r = fit_method("UF-GA-PFCM", Q, 3, np.random.default_rng(2), FAST)
            self.assertEqual(r.diagnostics["best_chromosome"], s.best.tolist())

    def test_clear_errors(self):
        X, _ = blobs()
        for Q, k, c in ((X, 1, {}), (X[:9], 2, {}), (np.zeros((5001, 2)), 2, {}), (X, 3, {"uf_evaluations": 70}), (X, 3, {"uf_search": "x"})):
            with self.assertRaises(ValueError):
                fit_method("UF-GA-PFCM", Q, k, np.random.default_rng(0), dict(FAST, **c))


if __name__ == "__main__":
    unittest.main()
