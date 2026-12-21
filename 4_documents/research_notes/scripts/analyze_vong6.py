"""Analysis for round 6 (vong6_khai_bao.md).
  analyze_vong6.py OUT.md fresh6.jsonl [metric]
  analyze_vong6.py pool OUT.md vong4_fresh_v2.jsonl vong5_fresh_v2.jsonl fresh6.jsonl
PF_DBCV is derived per run: the member of PORTFOLIO with the highest DBCV;
ties keep the earlier member.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from analyze_vong2 import holm
from analyze_vong3 import test, verdict

PORTFOLIO = ["A_KMGA", "GEN", "GMM"]
METHODS = ["P0", "A_KMGA", "KM_K", "GEN", "GMM", "PF_DBCV"]
ROPE = 0.01
TAG = {"A_KMGA": "A", "GEN": "N", "GMM": "M"}


def load(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def derive(recs):
    for r in recs:
        pick = PORTFOLIO[0]
        for m in PORTFOLIO[1:]:
            if r[f"{m}_dbcv"] > r[f"{pick}_dbcv"]:
                pick = m
        r["PF_DBCV_pick"] = pick
        for f in ("ari", "ami", "clusters"):
            r[f"PF_DBCV_{f}"] = r[f"{pick}_{f}"]
        r["PF_DBCV_seconds"] = sum(r[f"{m}_seconds"]+r[f"{m}_dbcv_seconds"] for m in PORTFOLIO)
    return recs


def table(recs, metric, methods):
    by = defaultdict(lambda: defaultdict(list))
    oracle, ks = {}, {}
    for r in recs:
        oracle[r["dataset"]], ks[r["dataset"]] = r["oracle_ari"], r["k"]
        for m in methods:
            by[r["dataset"]][m].append(r[f"{m}_{metric}"])
    return {d: {m: float(np.mean(v)) for m, v in row.items()} for d, row in by.items()}, oracle, ks


def kind(d):
    top = d.split("/")[0]
    return "gauss" if top in ("g2mg", "h2mg") else top


def gen_family(d):
    return d.split("/")[1].rsplit("_", 1)[0]


def groups_of(ds, oracle):
    nc = [d for d in ds if kind(d) == "gen6"]
    cv = [d for d in ds if kind(d) in ("gauss", "real")]
    return {"không lồi (cấu tạo)": nc, "lồi + thực": cv, "tất cả": ds,
            "Gauss": [d for d in ds if kind(d) == "gauss"], "thực": [d for d in ds if kind(d) == "real"],
            "oracle < 0.5": [d for d in ds if oracle[d] < 0.5]}


def effect(means, ds, a, b):
    """Descriptive effect sizes on dataset means (pre-declared for reporting)."""
    d = np.array([means[x][a]-means[x][b] for x in ds])
    ma, mb = np.mean([means[x][a] for x in ds]), np.mean([means[x][b] for x in ds])
    nz = d[d != 0]
    # matched-pairs rank-biserial: (R+ - R-) / (R+ + R-), average ranks for ties
    if len(nz):
        from scipy.stats import rankdata
        ranks = rankdata(np.abs(nz))
        rb = float((ranks[nz > 0].sum()-ranks[nz < 0].sum())/ranks.sum())
    else:
        rb = 0.0
    return {"ma": ma, "mb": mb, "rel": 100*(ma-mb)/mb if mb > 0 else float("nan"),
            "median": float(np.median(d)), "win": int((d > ROPE).sum()), "tie": int((np.abs(d) <= ROPE).sum()),
            "loss": int((d < -ROPE).sum()), "rb": rb}


def res_row(code, a, b, g, n, res, tail):
    delta, p, lo, hi, plus, minus = res
    return f"| {code} | {a} − {b} | {g} ({n}) | {delta:+.4f} | [{lo:+.4f}, {hi:+.4f}] | {p:.4f} | {plus}/{minus} |{tail}"


def eff_row(code, a, b, g, n, e):
    return (f"| {code} | {a} − {b} | {g} ({n}) | {e['mb']:.3f} → {e['ma']:.3f} | {e['rel']:+.1f}% | "
            f"{e['median']:+.3f} | {e['win']}/{e['tie']}/{e['loss']} | {e['rb']:+.2f} |")


def confirm(out, path, metric="ari"):
    recs = derive(load(path))
    means, oracle, ks = table(recs, metric, METHODS)
    ds = sorted(means)
    g = groups_of(ds, oracle)
    lines = [f"# Vòng 6: xác nhận trên tập mới, metric {metric.upper()}", "",
             f"{len(ds)} bộ, {len(recs)} lần chạy. Danh mục PF_DBCV = {{{', '.join(PORTFOLIO)}}}.", "",
             "## Kiểm định chính (đặt trước), Holm qua H1–H3", "",
             "| Mã | So sánh | Nhóm | Δ | KTC 95% | p | +/− | p Holm | kết luận |",
             "|---|---|---|---:|---|---:|---:|---:|---|"]
    spec = [("H1", "A_KMGA", "P0", "không lồi (cấu tạo)"), ("H2", "PF_DBCV", "A_KMGA", "tất cả"),
            ("H3", "PF_DBCV", "P0", "tất cả")]
    res = [test(means, g[grp], a, b) for _, a, b, grp in spec]
    adj = holm(np.array([r[1] for r in res]))
    for (code, a, b, grp), r, pa in zip(spec, res, adj):
        lines.append(res_row(code, a, b, grp, len(g[grp]), r, f" {pa:.4f} | {verdict(pa, r[2], r[3])} |"))
    lines += ["", "## An toàn (đặt trước): \"không gây hại\" khi cận dưới KTC > −0.02", "",
              "| Mã | So sánh | Nhóm | Δ | KTC 95% | p | +/− | kết luận |", "|---|---|---|---:|---|---:|---:|---|"]
    for code, a, b in (("S1", "PF_DBCV", "A_KMGA"), ("S2", "A_KMGA", "P0"), ("S3", "PF_DBCV", "P0")):
        grp = "lồi + thực"
        r = test(means, g[grp], a, b)
        tag = "không gây hại" if r[2] > -0.02 else ("gây hại" if r[1] < 0.05 and r[3] < 0 else "chưa kết luận")
        lines.append(res_row(code, a, b, grp, len(g[grp]), r, f" {tag} |"))
    lines += ["", "## Phụ (đặt trước, không hiệu chỉnh)", "",
              "| Mã | So sánh | Nhóm | Δ | KTC 95% | p | +/− | kết luận |", "|---|---|---|---:|---|---:|---:|---|"]
    sec = [("N2", "PF_DBCV", "A_KMGA", "không lồi (cấu tạo)"), ("N3", "PF_DBCV", "P0", "không lồi (cấu tạo)"),
           ("O1", "A_KMGA", "P0", "oracle < 0.5"), ("A1", "A_KMGA", "P0", "tất cả"),
           ("R1", "A_KMGA", "P0", "thực"), ("G1", "A_KMGA", "P0", "Gauss"),
           ("K1", "A_KMGA", "KM_K", "tất cả"), ("P-GEN", "PF_DBCV", "GEN", "tất cả"),
           ("P-GMM", "PF_DBCV", "GMM", "tất cả")]
    for code, a, b, grp in sec:
        r = test(means, g[grp], a, b)
        lines.append(res_row(code, a, b, grp, len(g[grp]), r, f" {verdict(r[1], r[2], r[3])} |"))
    fam = defaultdict(list)
    for d in g["không lồi (cấu tạo)"]:
        fam[gen_family(d)].append(d)
    fm = {f: {m: float(np.mean([means[d][m] for d in v])) for m in METHODS} for f, v in fam.items()}
    lines += ["", "## Độ vững theo họ (đặt trước): H1 trên trung bình mỗi họ sinh", "",
              "| Mã | So sánh | Nhóm | Δ | KTC 95% | p | +/− | kết luận |", "|---|---|---|---:|---|---:|---:|---|"]
    r = test(fm, sorted(fm), "A_KMGA", "P0")
    lines.append(res_row("H1-họ", "A_KMGA", "P0", "họ", len(fm), r, f" {verdict(r[1], r[2], r[3])} |"))
    lines += ["", "## Cỡ hiệu ứng (đặt trước, mô tả)", "",
              f"Thắng/hòa/thua dùng ROPE ±{ROPE}; r = rank-biserial cặp (−1..+1).", "",
              "| Mã | So sánh | Nhóm | trung bình B → A | tương đối | trung vị Δ | thắng/hòa/thua | r |",
              "|---|---|---|---|---:|---:|---:|---:|"]
    for code, a, b, grp in spec+sec:
        lines.append(eff_row(code, a, b, grp, len(g[grp]), effect(means, g[grp], a, b)))
    lines += ["", "## Theo họ sinh (mô tả)", "", "| Họ | số bộ | "+" | ".join(METHODS)+" |",
              "|---|---:|"+"---:|"*len(METHODS)]
    for f in sorted(fm):
        lines.append(f"| {f} | {len(fam[f])} | "+" | ".join(f"{fm[f][m]:.3f}" for m in METHODS)+" |")
    lines += ["", "## Mọi phương pháp", "", "| Phương pháp | "+" | ".join(g)+" | thời gian (s) |",
              "|---|"+"---:|"*(len(g)+1)]
    for m in METHODS:
        c = [np.mean([means[d][m] for d in g[x]]) if g[x] else float("nan") for x in g]
        lines.append(f"| {m} | "+" | ".join(f"{v:.4f}" for v in c)
                     + f" | {np.mean([r[f'{m}_seconds'] for r in recs]):.1f} |")
    best = np.mean([max(means[d][m] for m in PORTFOLIO) for d in ds])
    lines += ["", f"Oracle tốt nhất trong danh mục (trần của bộ chọn): {best:.4f}", "",
              "## Tỉ lệ chọn của PF_DBCV", "", "| Nhóm | "+" | ".join(PORTFOLIO)+" |", "|---|"+"---:|"*len(PORTFOLIO)]
    for grp in ("không lồi (cấu tạo)", "Gauss", "thực", "tất cả"):
        rs = [r for r in recs if r["dataset"] in set(g[grp])]
        lines.append(f"| {grp} | "+" | ".join(f"{100*sum(r['PF_DBCV_pick'] == m for r in rs)/len(rs):.0f}%"
                                               for m in PORTFOLIO)+" |")
    lines += ["", "## Theo bộ", "", "Cột chọn: lựa chọn của PF_DBCV ở 3 seed (A = A_KMGA, N = GEN, M = GMM).", "", "| Bộ | oracle | k | "+" | ".join(METHODS)+" | chọn |",
              "|---|---:|---:|"+"---:|"*len(METHODS)+"---|"]
    picks = defaultdict(list)
    for r in recs:
        picks[r["dataset"]].append(TAG[r["PF_DBCV_pick"]])
    for d in sorted(ds, key=lambda d: (kind(d), oracle[d], d)):
        lines.append(f"| {d} | {oracle[d]:.2f} | {ks[d]} | "+" | ".join(f"{means[d][m]:.3f}" for m in METHODS)
                     + f" | {''.join(picks[d])} |")
    Path(out).write_text("\n".join(lines)+"\n")
    print("\n".join(lines[:60]))


def pool(out, *paths):
    """Descriptive pooling of A_KMGA − P0 over the fresh sets of rounds 4-6
    (distinct datasets; non-convex = oracle < 0.5 or constructed non-convex)."""
    means = {}
    for i, path in enumerate(paths):
        m, oracle, _ = table(load(path), "ari", ["P0", "A_KMGA"])
        for d, v in m.items():
            nc = oracle[d] < 0.5 or kind(d) == "gen6"
            means[f"r{i}:{d}"] = dict(v, nc=nc, round=i)
    lines = ["# Gộp mô tả A_KMGA − P0 qua các tập mới của vòng 4–6", "",
             "Không phải kiểm định mới: mọi bộ đã được dùng để xác nhận trong vòng của nó.", "",
             "| Nhóm | số bộ | Δ | KTC 95% | p (mô tả) | thắng/hòa/thua | tương đối | r |",
             "|---|---:|---:|---|---:|---:|---:|---:|"]
    for name, sel in (("không lồi", lambda v: v["nc"]), ("lồi", lambda v: not v["nc"]), ("tất cả", lambda v: True)):
        ds = [d for d, v in means.items() if sel(v)]
        r, e = test(means, ds, "A_KMGA", "P0"), effect(means, ds, "A_KMGA", "P0")
        lines.append(f"| {name} | {len(ds)} | {r[0]:+.4f} | [{r[2]:+.4f}, {r[3]:+.4f}] | {r[1]:.2g} | "
                     f"{e['win']}/{e['tie']}/{e['loss']} | {e['rel']:+.1f}% | {e['rb']:+.2f} |")
    Path(out).write_text("\n".join(lines)+"\n")
    print("\n".join(lines))


if __name__ == "__main__":
    if sys.argv[1] == "pool":
        pool(sys.argv[2], *sys.argv[3:])
    else:
        confirm(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "ari")
