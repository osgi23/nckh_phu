"""Tables for main_vs_phuongtt.py. Usage: analyze_main_vs_phuongtt.py OUT.md"""
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from analyze_vong3 import test, verdict
from analyze_vong7_fallback import nonconvex
from main_vs_phuongtt import FRESH, read

ROUND = {"r4": "vòng 4 (v2)", "r5": "vòng 5 (v2)", "r6": "vòng 6"}


def means(rows, metric):
    by = defaultdict(lambda: defaultdict(list))
    for d, m, r in rows:
        by[d][m].append(r[metric])
    return {d: {m: float(np.mean(v)) for m, v in x.items()} for d, x in by.items()}


def line(mm, ds, a, b, label):
    dlt, p, lo, hi, up, dn = test(mm, ds, a, b)
    return f"| {label} | {len(ds)} | {a} − {b} | {dlt:+.4f} | [{lo:+.4f}, {hi:+.4f}] | {p:.4f} | {up}/{dn} | {verdict(p, lo, hi)} |"


HEAD = ["| Tập | số bộ | So sánh | Δ | KTC 95% | p | thắng/thua | kết luận |", "|---|---:|---|---:|---|---:|---:|---|"]


def paper(metric):
    frozen = {(r["dataset"], r["run"]): r for r in read("test_frozen.jsonl")}
    new = read("main_vs_phuongtt_paper.jsonl")
    rows = []
    for r in new:
        f = frozen[(r["dataset"], r["run"])]
        assert f["seed"] == r["seed"]
        for name, src, key in (("M0", r, "M0"), ("P0", f, "zu"), ("M4", f, "m4"), ("SP", r, "SP"), ("KM_K", r, "KM_K")):
            rows.append((r["dataset"], name, {metric: src[f"{key}_{metric}"]}))
    return means(rows, metric), rows


def fresh(metric):
    m4 = {(r["suite"], r["dataset"], r["run"]): r for r in read("main_vs_phuongtt_fresh.jsonl")}
    rows, group = [], {}
    for rnd, f in FRESH.items():
        for r in read(f):
            q = m4[(rnd, r["dataset"], r["run"])]
            assert q["seed"] == r["seed"]
            d = (rnd, r["dataset"])
            group[d] = "không lồi" if nonconvex(r["dataset"], r["oracle_ari"], ROUND[rnd]) else "lồi"
            sp = "KM_K" if r["A_KMGA_clusters"] < r["k"] else "A_KMGA"   # collapse fallback
            for name, src, key in (("P0", r, "P0"), ("M4", q, "M4"), ("SP", r, sp), ("KM_K", r, "KM_K")):
                rows.append((d, name, {metric: src[f"{key}_{metric}"]}))
    return means(rows, metric), group


def main(out):
    L = ["# So trực tiếp main (M4) và phuongtt (SP), cùng dữ liệu, cùng seed", ""]
    for metric in ("ari", "ami", "purity", "nmi"):
        mm, rows = paper(metric)
        ds, cols = sorted(mm), ["M0", "P0", "M4", "SP", "KM_K"]
        L += [f"## 10 bộ của bài báo, {metric.upper()} (30 seed)", "",
              "| Bộ | "+" | ".join(cols)+" |", "|---|"+"---:|"*len(cols)]
        L += [f"| {d} | "+" | ".join(f"{mm[d][c]:.3f}" for c in cols)+" |" for d in ds]
        L.append("| **trung bình** | "+" | ".join(f"**{np.mean([mm[d][c] for d in ds]):.4f}**" for c in cols)+" |")
        if metric == "ari":
            sd = defaultdict(lambda: defaultdict(list))
            for d, m, r in rows:
                sd[m][d].append(r[metric])
            L.append("| SD giữa seed | "+" | ".join(f"{np.mean([np.std(v, ddof=1) for v in sd[c].values()]):.4f}" for c in cols)+" |")
        L += [""]+HEAD+[line(mm, ds, a, b, "bài báo") for a, b in (("SP", "M4"), ("SP", "P0"), ("M4", "P0"), ("M4", "M0"), ("P0", "M0"))]+[""]
    for metric in ("ari", "ami"):
        mm, group = fresh(metric)
        cols = ["P0", "M4", "SP", "KM_K"]
        tab = ["| Tập | nhóm | số bộ | "+" | ".join(cols)+" |", "|---|---|---:|"+"---:|"*len(cols)]
        cmp_ = list(HEAD)
        for rnd in ("r4", "r5", "r6", None):
            for g in ("không lồi", "lồi", None):
                ds = [d for d in mm if (rnd is None or d[0] == rnd) and (g is None or group[d] == g)]
                lab = (ROUND[rnd] if rnd else "gộp 4–6")
                tab.append(f"| {lab} | {g or 'tất cả'} | {len(ds)} | "+" | ".join(f"{np.mean([mm[d][c] for d in ds]):.3f}" for c in cols)+" |")
                cmp_.append(line(mm, ds, "SP", "M4", f"{lab}, {g or 'tất cả'}"))
                if g is None:
                    cmp_.append(line(mm, ds, "M4", "P0", f"{lab}, tất cả"))
        L += [f"## Tập xác nhận vòng 4–6, {metric.upper()}", ""]+tab+[""]+cmp_+[""]
        if metric == "ari":
            ds = sorted((d for d in mm), key=lambda d: mm[d]["SP"]-mm[d]["M4"])
            L += ["Mười bộ M4 hơn SP nhiều nhất: "+"; ".join(f"{d[1]} {mm[d]['M4']:.2f}/{mm[d]['SP']:.2f}" for d in ds[:10]), "",
                  "Mười bộ SP hơn M4 nhiều nhất: "+"; ".join(f"{d[1]} {mm[d]['M4']:.2f}/{mm[d]['SP']:.2f}" for d in ds[-10:]), ""]
    Path(out).write_text("\n".join(L)+"\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1])
