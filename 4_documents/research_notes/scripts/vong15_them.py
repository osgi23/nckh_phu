"""Round 15, extra post hoc checks (added after the results were read). Usage: vong15_them.py vong15.jsonl vong15_lay_mau.jsonl DATA_DIR"""
import json
import sys
from pathlib import Path

import numpy as np

A = {}
for f in sys.argv[1:3]:
    for r in map(json.loads, open(f)):
        A.setdefault((r["dataset"], r["m"]), {}).update(r["ari"])
D = sorted({d for d, _ in A}); G = np.array([d[:3] for d in D]); x = lambda c: np.array([(A[d, 15][c]+A[d, 30][c])/2 for d in D])
Z = [np.load(Path(sys.argv[3])/(d.replace("/", "_")+".npz")) for d in D]; K = np.array([int(z["k"]) for z in Z]); Q = np.array([int(z["q"]) for z in Z])
ci = lambda v: np.quantile(v[np.random.default_rng(0).integers(0, len(v), (10000, len(v)))].mean(1), [.025, .975]); f = lambda v: "{:+.3f} [{:+.3f}, {:+.3f}]".format(v.mean(), *ci(v))
print("Hậu nghiệm. Trung bình mức 15 và 30 cột nhiễu.\n"); e = x("GA-@300")-x("RS-@300"); m = x("GA-@300")-np.maximum(x("RS-@300"), x("RSs@300")); b = np.maximum(x("GA-@300"), x("GAs@300"))-np.maximum(x("RS-@300"), x("RSs@300"))
for n in ("gộp", "shp", "rep", "hrd"):
    s = G == n if n != "gộp" else G == G
    print(f"- {n}: GA − RS tốt hơn trong hai cách lấy mẫu (chọn theo nhãn thật từng bộ) {f(m[s])}; cả GA cũng được chọn như vậy {f(b[s])}")
for n, s in (("K ≤ 3", K <= 3), ("K ≥ 4", K >= 4), ("2–3 cột tín hiệu", Q <= 3), ("4–6 cột tín hiệu", (Q > 3) & (Q <= 6)), ("≥ 7 cột tín hiệu", Q > 6)):
    print(f"- GA − RS, không gợi ý, {n} ({s.sum()} bộ): {f(e[s])}")
from vong12_fresh import SHAPES  # noqa: E402
i = np.array([int(d.split("/")[1]) % len(SHAPES) for d in D]); s = G == "shp"; v = np.array([e[s & (i == j)].mean() for j in range(len(SHAPES))])
print(f"- shp, lấy {len(SHAPES)} loại hình làm đơn vị: {f(v)}, dương ở {(v > 0).sum()}/{len(v)}")
print("  "+", ".join(f"{a} {b:+.2f}" for a, b in zip(SHAPES, v)))
