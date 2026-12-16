"""Analysis for round 3 (vong3_kernel_khai_bao.md).
  analyze_vong3.py select OUT.md select.jsonl
  analyze_vong3.py confirm OUT.md WINNER fresh.jsonl [metric]
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

from analyze_vong2 import boot_ci

CANDIDATES = ["P0", "KI", "KF", "SPF_GA", "SPK_GA", "SPF_1", "SPK_1",
              "NC_F_GA", "NC_K_GA", "NC_F_1", "NC_K_1"]
REFERENCE = ["KM_K"]
ALL = CANDIDATES+REFERENCE


def load(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def table(recs, metric):
    by = defaultdict(lambda: defaultdict(list))
    oracle, ks = {}, {}
    for r in recs:
        oracle[r["dataset"]], ks[r["dataset"]] = r["oracle_ari"], r["k"]
        for m in ALL:
            by[r["dataset"]][m].append(r[f"{m}_{metric}"])
    means = {d: {m: float(np.mean(v)) for m, v in row.items()} for d, row in by.items()}
    return means, oracle, ks


def secs(recs, m):
    return float(np.mean([r[f"{m}_seconds"] for r in recs]))


def test(means, ds, a, b):
    d = np.array([means[x][a]-means[x][b] for x in ds])
    p = float(wilcoxon(d).pvalue) if len(d) > 0 and np.any(d != 0) else 1.0
    lo, hi = boot_ci(d) if len(d) > 1 else (float(d.mean()), float(d.mean()))
    return float(d.mean()), p, lo, hi, int((d > 0).sum()), int((d < 0).sum())


def select(out, path):
    recs = load(path)
    means, oracle, ks = table(recs, "ari")
    ds = sorted(means)
    avg = {m: float(np.mean([means[d][m] for d in ds])) for m in ALL}
    sec = {m: secs(recs, m) for m in ALL}
    best = max(avg[m] for m in CANDIDATES)
    tied = [m for m in CANDIDATES if best-avg[m] <= 0.005]
    winner = min(tied, key=lambda m: sec[m])
    nonconvex = [d for d in ds if oracle[d] < 0.5]
    lines = ["# Vòng 3: chọn trên held-out vòng 2 (đã xem)", "",
             f"{len(ds)} bộ, {len(recs)} lần chạy; nhóm không lồi (oracle < 0.5): {len(nonconvex)} bộ.", "",
             "| Phương pháp | ARI (34) | ARI không lồi | ARI lồi | thời gian (s) |", "|---|---:|---:|---:|---:|"]
    for m in sorted(ALL, key=lambda m: -avg[m]):
        nc = np.mean([means[d][m] for d in nonconvex]) if nonconvex else float("nan")
        cv = np.mean([means[d][m] for d in ds if d not in nonconvex])
        tag = " (tham chiếu)" if m in REFERENCE else ""
        lines.append(f"| {m}{tag} | {avg[m]:.4f} | {nc:.4f} | {cv:.4f} | {sec[m]:.1f} |")
    lines += ["", f"Nhóm hòa: {', '.join(tied)}. **W = {winner}**.", "",
              "| Bộ | oracle | k | "+" | ".join(ALL)+" |", "|---|---:|---:|"+"---:|"*len(ALL)]
    for d in sorted(ds, key=lambda d: oracle[d]):
        lines.append(f"| {d} | {oracle[d]:.2f} | {ks[d]} | "+" | ".join(f"{means[d][m]:.3f}" for m in ALL)+" |")
    Path(out).write_text("\n".join(lines)+"\n")
    print("\n".join(lines[:len(ALL)+8]))


def verdict(p, lo, hi):
    if p < 0.05 and lo > 0:
        return "tốt hơn"
    if p < 0.05 and hi < 0:
        return "kém hơn"
    return "chưa kết luận"


def confirm(out, winner, path, metric="ari"):
    recs = load(path)
    means, oracle, ks = table(recs, metric)
    ds = sorted(means)
    groups = {"không lồi": [d for d in ds if oracle[d] < 0.5],
              "lồi": [d for d in ds if oracle[d] >= 0.5], "tất cả": ds}
    lines = [f"# Vòng 3: xác nhận trên tập mới, metric {metric.upper()}", "",
             f"{len(ds)} bộ, {len(recs)} lần chạy. W = {winner}.",
             f"Nhóm không lồi ({len(groups['không lồi'])}): {', '.join(groups['không lồi'])}", "",
             "## Kiểm định đặt trước", "",
             "| Giả thuyết | Nhóm | Δ (W − P0) | KTC 95% | Wilcoxon p | +/− | kết luận |",
             "|---|---|---:|---|---:|---:|---|"]
    for h, g in (("H1", "không lồi"), ("H2", "lồi"), ("H3", "tất cả")):
        dlt, p, lo, hi, a, b = test(means, groups[g], winner, "P0")
        v = verdict(p, lo, hi)
        if h == "H2":
            v = "gây hại" if (p < 0.05 and hi < 0) else ("không gây hại" if lo > -0.02 else "chưa kết luận")
        lines.append(f"| {h} | {g} | {dlt:+.4f} | [{lo:+.4f}, {hi:+.4f}] | {p:.4f} | {a}/{b} | {v} |")
    lines += ["", "## Mọi phương pháp (khám phá)", "",
              "| Phương pháp | không lồi | lồi | tất cả | Δ vs P0 (tất cả) | p | thời gian (s) |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for m in ALL:
        cols = [np.mean([means[d][m] for d in groups[g]]) for g in ("không lồi", "lồi", "tất cả")]
        dlt, p, *_ = test(means, ds, m, "P0") if m != "P0" else (0.0, 1.0)
        lines.append(f"| {m} | {cols[0]:.4f} | {cols[1]:.4f} | {cols[2]:.4f} | {dlt:+.4f} | {p:.4f} | {secs(recs, m):.1f} |")
    picks = defaultdict(lambda: defaultdict(int))
    for r in recs:
        for key in ("NC_F_GA", "NC_K_GA", "NC_F_1", "NC_K_1"):
            picks[key][r[f"{key}_pick"]] += 1
    lines += ["", "## Tỉ lệ chọn của trọng tài Ncut", ""]
    for key, cnt in picks.items():
        lines.append(f"- {key}: "+", ".join(f"{k} {v/len(recs):.0%}" for k, v in sorted(cnt.items())))
    lines += ["", "## Theo bộ", "", "| Bộ | oracle | k | "+" | ".join(ALL)+" |",
              "|---|---:|---:|"+"---:|"*len(ALL)]
    for d in sorted(ds, key=lambda d: oracle[d]):
        lines.append(f"| {d} | {oracle[d]:.2f} | {ks[d]} | "+" | ".join(f"{means[d][m]:.3f}" for m in ALL)+" |")
    Path(out).write_text("\n".join(lines)+"\n")
    print("\n".join(lines[:22+len(ALL)]))


if __name__ == "__main__":
    if sys.argv[1] == "select":
        select(sys.argv[2], sys.argv[3])
    else:
        confirm(sys.argv[2], sys.argv[3], sys.argv[4], *(sys.argv[5:6]))
