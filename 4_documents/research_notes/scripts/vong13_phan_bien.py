"""Post hoc checks of round 13 (T3); none of them was declared. Usage: vong13_phan_bien.py T3.jsonl"""
import json
import sys

import numpy as np

sys.argv = [sys.argv[0], "t3", *sys.argv[1:]]
from analyze_vong13 import H, row  # noqa: E402  (runs the declared T3 report first)

A = {(r["dataset"], r["m"]): r for r in map(json.loads, open(sys.argv[2]))}; D = sorted({d for d, _ in A})
x = lambda c, k="ari", M=(15, 30): np.mean([[A[d, m][k][c] for d in D] for m in M], 0)
top = np.array([max(A[d, 0]["ari"].values()) for d in D]); K = np.array([A[d, 0]["k_"] for d in D])
print("\n\n# KIỂM TRA THÊM\n\n**ARI, 15 và 30 cột nhiễu**\n\n"+H+"\n|---|---|---:|---|")
T = {"P1 bỏ 6 bộ lợi nhất": np.sort(x("GA-@300")-x("RS-@300"))[:-6], "P1, K ≤ 3": (x("GA-@300")-x("RS-@300"))[K <= 3], "P1, K ≥ 4": (x("GA-@300")-x("RS-@300"))[K >= 4],
     "GA không gợi ý − HC không gợi ý, 300": x("GA-@300")-x("HC-@300"),
     "GA không gợi ý, 300 − RS không gợi ý, 620": x("GA-@300")-x("RS-@620"),
     "GA không gợi ý − RS có gợi ý, 300": x("GA-@300")-x("RS+@300"),
     "GA không gợi ý, 620 − RS có gợi ý, 300": x("GA-@620")-x("RS+@300"), "gợi ý, GA 300": x("GA+@300")-x("GA-@300"),
     "gợi ý, RS 300": x("RS+@300")-x("RS-@300")}
for n, d in T.items():
    print(row(n, d))
hard = top-x("RS+@300") > .02
print(f"\nBộ còn chỗ để cải thiện khi có gợi ý (RS kém mức tốt nhất ở 0 cột hơn 0.02): {hard.sum()}/60 "
      "(chọn theo điểm của RS nên lạc quan cho GA)"); print(H+"\n|---|---|---:|---|\n"+row("P2 trên các bộ đó", (x("GA+@300")-x("RS+@300"))[hard]))
print("\n**Fitness đạt được, 300 lượt, 15 và 30 cột**\n\n"+H.replace("ARI", "fitness")+"\n|---|---|---:|---|")
for s, n in (("-", "không gợi ý"), ("+", "có gợi ý")):
    print(row("GA − RS, "+n, x(f"GA{s}@300", "fit")-x(f"RS{s}@300", "fit")))
