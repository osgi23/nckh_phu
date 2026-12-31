"""PoAC environment. Repack its rebuilt forest and write its meta-features, so that
PoAC's fitness can be used inside our GA without its scikit-learn version.
Usage: CLONE_POAC MODELS NAME NPZ_DIR OUT_META.json"""
import json
import pickle
import sys
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
from pymfe.mfe import MFE  # noqa: E402
from sklearn.preprocessing import MinMaxScaler  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[3]/"2_models_code"))
from common.packed_forest import PackedForest, pack  # noqa: E402

ns = {}; exec((Path(sys.argv[1])/"poac/config/meta_features.py").read_text(), ns)
M = {}
for p in sorted(Path(sys.argv[4]).glob("*.npz")):
    e = MFE(groups="all", features=ns["features"]); e.fit(MinMaxScaler().fit_transform(np.load(p)["X"])); a = dict(zip(*e.extract()))
    M[p.stem] = [float(a[q]) for q in a if q in ns["meta_features"]]
json.dump(M, open(sys.argv[5], "w"))
m = pickle.load(open(Path(sys.argv[2])/f"{sys.argv[3]}.pkl", "rb")); f = str(Path(sys.argv[2])/f"{sys.argv[3]}.npz"); pack(m, f)      # own pickle
r = np.random.default_rng(0); X = np.array([[*v, r.uniform(-.2, .9), r.uniform(.2, 5)] for v in M.values() for _ in range(20)])
print(len(M), "non-finite", sum(not np.isfinite(v).all() for v in M.values()), "max |packed - sklearn|", abs(PackedForest(f).predict(X)-m.predict(X)).max())
