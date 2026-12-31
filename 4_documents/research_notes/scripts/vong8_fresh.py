"""Round-8 fresh suite: 120 sets from TWO PUBLISHED THIRD-PARTY generators, so
that neither this branch's own generator nor any set seen before decides.
  repli/00..59  repliclust 1.0.0 (Zellinger & Buehlmann), MaxMinArchetype:
                convex-ish probabilistic clusters, varied overlap/aspect/size
  dens/00..59   densired 1.2.0 (Jahn et al., ECML PKDD 2024): density-based,
                arbitrary shapes; odd sets have 5% noise (label 0, not scored)
Parameters are drawn at random below from SeedSequence([2026, 8100|8200, i]);
no set is ever dropped or redrawn after looking at any method. The unpacked
packages are read from $VONG8_LIBS (pip download --no-deps; not vendored).
repliclust imports openai/torch/umap/dotenv at import time for features not
used here; empty stand-ins are registered instead of installing them.
"""
import contextlib
import io
import os
import sys
import types
from pathlib import Path

import numpy as np

LIBS = Path(os.environ.get("VONG8_LIBS", "/tmp/claude-0/s/338693907690/scratchpad/libs"))


def items():
    return [(f"repli/{i:02d}", 8100+i) for i in range(60)]+[(f"dens/{i:02d}", 8200+i) for i in range(60)]


class _Unused:
    pass


def _repliclust():
    if "repliclust" in sys.modules:
        return sys.modules["repliclust"]
    nn = types.ModuleType("torch.nn"); nn.Module = _Unused
    fake = {"openai": {"OpenAI": lambda *a, **k: None}, "dotenv": {"load_dotenv": lambda *a, **k: None},
            "umap": {"UMAP": None}, "torch": {"nn": nn, "Tensor": _Unused}}
    added = []
    for name, attrs in fake.items():
        if name not in sys.modules:
            m = types.ModuleType(name); m.__dict__.update(attrs)
            sys.modules[name] = m; added.append(name)
    if "torch" in added:
        sys.modules["torch.nn"] = nn; added.append("torch.nn")
    os.environ.setdefault("OPENAI_API_KEY", "unused")
    sys.path.append(str(LIBS/"src_repliclust"))
    import repliclust
    for name in added:       # scipy/sklearn look for torch in sys.modules
        del sys.modules[name]
    return repliclust


def params(path):
    fam, i = path.split("/"); i = int(i)
    r = np.random.default_rng(np.random.SeedSequence([2026, 8100 if fam == "repli" else 8200, i]))
    if fam == "repli":
        k = int(r.integers(2, 11))
        hi = float(r.uniform(0.01, 0.15))
        return {"n_clusters": k, "dim": int(r.choice([2, 2, 3, 5, 10, 20])), "n_samples": int(r.integers(60, 200))*k,
                "max_overlap": hi, "min_overlap": hi/5, "imbalance_ratio": float(r.uniform(1, 10)),
                "aspect_ref": float(r.uniform(1, 4)), "aspect_maxmin": float(r.uniform(1, 4)),
                "radius_maxmin": float(r.uniform(1, 5))}, int(r.integers(2**31))
    k = int(r.integers(2, 9))
    return {"dim": int(r.choice([2, 2, 3, 5, 10])), "clunum": k, "core_num": int(k*r.integers(8, 25)),
            "min_ratio": float(r.uniform(0.2, 0.8))/k, "ratio_noise": 0.05 if i % 2 else 0.0,
            "domain_size": 20, "step": float(r.uniform(0.8, 1.5)), "momentum": float(r.uniform(0.3, 0.95)),
            "branch": float(r.uniform(0, 0.2)), "star": float(r.uniform(0, 0.3)),
            "dens_factors": bool(r.integers(0, 2)), "min_dist": 1.5, "seed": int(r.integers(2**31)), "safety": False}, \
        int(r.integers(120, 300))*k


def load(path, order):
    from compare_methods import minmax
    p, extra = params(path)
    if path.startswith("repli"):
        rc = _repliclust()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc.set_seed(extra)
            X, y, _ = rc.DataGenerator(rc.Archetype(**p), n_datasets=1, quiet=True).synthesize(quiet=True) \
                if hasattr(rc.DataGenerator, "synthesize") else rc.Archetype(**p).synthesize(quiet=True)
        y = np.unique(np.asarray(y), return_inverse=True)[1]+1
    else:
        q = str(LIBS/"src_densired"/"densired-1.2.0")
        if q not in sys.path:
            sys.path.append(q)
        from densired import datagen
        with contextlib.redirect_stdout(io.StringIO()):
            D = datagen.densityDataGen(**p).generate_data(min(extra, 2000))
        X, l = D[:, :-1], D[:, -1].astype(int)
        y = np.zeros(len(l), int)
        for j, c in enumerate(sorted(set(l[l >= 0]))):
            y[l == c] = j+1
    return minmax(np.asarray(X, float)), y, int(y.max())
