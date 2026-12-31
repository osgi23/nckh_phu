"""Self-critique of round 15 (secondary; written before the results were read). Usage: vong15_phan_bien.py FILE"""
import json
import sys

import numpy as np

from analyze_vong15 import boot  # noqa: E402  (the declared analysis runs on import: same FILE argument)

print("\n\n# Tự phản biện (phụ)\n")
R = {(r["dataset"], r["m"]): r for r in map(json.loads, open(sys.argv[1])) if "ari" in r}
D = sorted({d for d, _ in R}); G = np.array([d[:3] for d in D]); T = G.copy()
v = lambda c, m, key="ari": np.array([R[d, m][key][c] for d in D]); hi = lambda c, key="ari": (v(c, 15, key)+v(c, 30, key))/2
f = lambda x: f"{x.mean():+.3f} [{boot(x)[0]:+.3f}, {boot(x)[1]:+.3f}]"
S = [("gộp", np.ones(len(D), bool)), *((g, G == g) for g in ("shp", "rep", "hrd"))]
print("| | "+" | ".join(n for n, _ in S)+" |\n|---|"+"---|"*4)
line = lambda n, x: print(f"| {n} | "+" | ".join(x(s) for _, s in S)+" |")
best = np.max([hi(c) for c in R[D[0], 0]["ari"]], 0)
line("tỉ lệ bộ mọi cách đều < 0.1 (sàn), nhiều nhiễu", lambda s: f"{(best[s] < .1).mean():.0%}")
line("tỉ lệ bộ RS không gợi ý > 0.9 (trần), nhiều nhiễu", lambda s: f"{(hi('RS-@300')[s] > .9).mean():.0%}")
for h in "-+":
    a, b = f"GA{h}@300", f"RS{h}@300"; e = hi(a)-hi(b); q = hi(a, "fit")-hi(b, "fit"); t = "không gợi ý" if h == "-" else "có gợi ý"
    line(f"GA − RS, {t}", lambda s: f(e[s])); line(f"... bỏ 10% bộ lợi nhất", lambda s: f(np.sort(e[s])[:-int(s.sum()*.1)]))
    line(f"... trung vị", lambda s: f"{np.median(e[s]):+.3f}"); line("... bỏ bộ ở sàn", lambda s: f(e[s & (best >= .1)]))
    line(f"fitness GA − RS, {t}", lambda s: f(q[s])); line(f"tương quan hiệu fitness và hiệu ARI, {t}", lambda s: f"{np.corrcoef(q[s], e[s])[0, 1]:+.2f}")
    line(f"GA − RS sau 100 lượt, {t}", lambda s: f((hi(f"GA{h}@100")-hi(f"RS{h}@100"))[s]))
for c in ("GMMD", "SPKM", "KMZ"):
    e = hi("GA+@300")-hi(c); line(f"UF − {c}, nhiều nhiễu, bỏ 10% bộ lợi nhất", lambda s: f(np.sort(e[s])[:-int(s.sum()*.1)]))
top = np.maximum.reduce([hi(c) for c in ("GMMD", "SPKM", "KMZ")]); top0 = np.maximum.reduce([v(c, 0) for c in ("GMMD", "SPKM", "KMZ")])
line("UF − mốc tốt nhất từng bộ (chọn theo nhãn thật), nhiều nhiễu", lambda s: f((hi("GA+@300")-top)[s])); line("... 0 cột", lambda s: f((v("GA+@300", 0)-top0)[s]))
line("RS có gợi ý − sparse k-means, nhiều nhiễu", lambda s: f((hi("RS+@300")-hi("SPKM"))[s]))
line("GA không gợi ý − RS có gợi ý, nhiều nhiễu", lambda s: f((hi("GA-@300")-hi("RS+@300"))[s]))
