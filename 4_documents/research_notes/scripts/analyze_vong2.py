"""Analysis for round 2 (vong2_tong_quan_va_khai_bao.md).
Usage:
  analyze_vong2.py select OUT.md dev.jsonl arb.jsonl
  analyze_vong2.py confirm OUT.md WINNER held.jsonl [metric]
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

METHODS = ["P0", "P1", "P2", "P3", "WS", "A_dip_P1", "A_dip_P2", "A_split_P1",
           "BIC_02", "ICL_02", "BIC_all", "ICL_all"]
REFERENCE = ["SIL_02"]
NEEDS = {"P0": ["P0"], "P1": ["P1"], "P2": ["P2"], "P3": ["P3"], "WS": ["WS"],
         "A_dip_P1": ["P0", "P1"], "A_dip_P2": ["P0", "P2"], "A_split_P1": ["P0", "P1"],
         "BIC_02": ["P0", "P2"], "ICL_02": ["P0", "P2"],
         "BIC_all": ["P0", "P1", "P2", "P3"], "ICL_all": ["P0", "P1", "P2", "P3"],
         "SIL_02": ["P0", "P2"]}


def load(*paths):
    return [json.loads(line) for p in paths for line in Path(p).read_text().splitlines()]


def per_dataset(recs, metric, methods):
    by = defaultdict(lambda: defaultdict(list))
    for r in recs:
        for m in methods:
            by[r["dataset"]][m].append(r[f"{m}_{metric}"])
    return by


def seconds(recs, m):
    return float(np.mean([sum(r[f"{x}_seconds"] for x in NEEDS[m]) for r in recs]))


def boot_ci(d, B=10000, seed=0):
    rng = np.random.default_rng(seed)
    means = rng.choice(d, (B, len(d))).mean(axis=1)
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def holm(ps):
    order = np.argsort(ps)
    adj, run = np.empty(len(ps)), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps)-rank)*ps[i]))
        adj[i] = run
    return adj


def select(out, dev, arb):
    recs = load(dev, arb)
    by = per_dataset(recs, "ari", METHODS+REFERENCE)
    ds = sorted(by)
    mean = {m: float(np.mean([np.mean(by[d][m]) for d in ds])) for m in METHODS+REFERENCE}
    secs = {m: seconds(recs, m) for m in METHODS+REFERENCE}
    best = max(mean[m] for m in METHODS)
    tied = [m for m in METHODS if best-mean[m] <= 0.005]
    winner = min(tied, key=lambda m: secs[m])
    lines = ["# Vòng 2: chọn phương pháp trên dev + bộ phân xử", "",
             f"{len(ds)} bộ, {len(recs)} lần chạy. ARI trung bình đều theo bộ.", "",
             "| Phương pháp | ARI | thời gian (s) |", "|---|---:|---:|"]
    for m in sorted(METHODS+REFERENCE, key=lambda m: -mean[m]):
        tag = " (tham chiếu)" if m in REFERENCE else ""
        lines.append(f"| {m}{tag} | {mean[m]:.4f} | {secs[m]:.1f} |")
    lines += ["", f"Nhóm hòa (≤ 0.005 so với tốt nhất {best:.4f}): {', '.join(tied)}",
              f"**W = {winner}** (nhanh nhất trong nhóm hòa).", "",
              "## Theo bộ", "", "| Bộ | "+" | ".join(METHODS)+" |",
              "|---|"+"---:|"*len(METHODS)]
    for d in ds:
        lines.append(f"| {d} | "+" | ".join(f"{np.mean(by[d][m]):.3f}" for m in METHODS)+" |")
    Path(out).write_text("\n".join(lines)+"\n")
    print("\n".join(lines[:len(METHODS)+10]))


def compare(by, ds, a, b):
    d = np.array([np.mean(by[x][a])-np.mean(by[x][b]) for x in ds])
    p = float(wilcoxon(d).pvalue) if np.any(d != 0) else 1.0
    lo, hi = boot_ci(d)
    return float(d.mean()), p, lo, hi, int((d > 0).sum()), int((d < 0).sum())


def verdict(delta, p, lo, hi):
    if p < 0.05 and lo > 0:
        return "tốt hơn"
    if p < 0.05 and hi < 0:
        return "kém hơn"
    if -0.01 <= lo and hi <= 0.01:
        return "tương đương (trong ROPE)"
    return "chưa kết luận"


def confirm(out, winner, path, metric="ari"):
    recs = load(path)
    by = per_dataset(recs, metric, METHODS+REFERENCE)
    ds = sorted(by)
    mean = {m: float(np.mean([np.mean(by[d][m]) for d in ds])) for m in METHODS+REFERENCE}
    sd = {m: float(np.mean([np.std(by[d][m], ddof=1) if len(by[d][m]) > 1 else 0.0 for d in ds]))
          for m in METHODS+REFERENCE}
    lines = [f"# Vòng 2: {Path(path).name}, metric {metric.upper()}", "",
             f"{len(ds)} bộ, {len(recs)} lần chạy. W = {winner}.", "",
             "## Kiểm định chính (đặt trước)", "",
             "| So sánh | Δ trung bình | KTC 95% bootstrap | Wilcoxon p | bộ +/− | kết luận |",
             "|---|---:|---|---:|---:|---|"]
    for other in ("P0", "P2"):
        if other == winner:
            continue
        dlt, p, lo, hi, plus, minus = compare(by, ds, winner, other)
        lines.append(f"| {winner} − {other} | {dlt:+.4f} | [{lo:+.4f}, {hi:+.4f}] | {p:.4f} | "
                     f"{plus}/{minus} | {verdict(dlt, p, lo, hi)} |")
    lines += ["", "## Mọi phương pháp so với P0 (khám phá, Holm)", "",
              f"| Phương pháp | {metric.upper()} | SD giữa seed | Δ vs P0 | p | p Holm | bộ +/− |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    others = [m for m in METHODS+REFERENCE if m != "P0"]
    stats = {m: compare(by, ds, m, "P0") for m in others}
    adj = dict(zip(others, holm(np.array([stats[m][1] for m in others]))))
    lines.append(f"| P0 | {mean['P0']:.4f} | {sd['P0']:.4f} | | | | |")
    for m in sorted(others, key=lambda m: -mean[m]):
        dlt, p, _, _, plus, minus = stats[m]
        tag = " (tham chiếu)" if m in REFERENCE else ""
        lines.append(f"| {m}{tag} | {mean[m]:.4f} | {sd[m]:.4f} | {dlt:+.4f} | {p:.4f} | "
                     f"{adj[m]:.4f} | {plus}/{minus} |")
    picks = defaultdict(lambda: defaultdict(int))
    for r in recs:
        for key in ("BIC_02", "ICL_02", "BIC_all", "ICL_all", "SIL_02"):
            picks[key][r[f"{key}_pick"]] += 1
    lines += ["", "## Tỉ lệ chọn của các trọng tài", ""]
    for key, cnt in picks.items():
        lines.append(f"- {key}: "+", ".join(f"{k} {v/len(recs):.0%}" for k, v in sorted(cnt.items())))
    for name, full in (("A_dip_P1", "P1"), ("A_split_P1", "P1"), ("A_dip_P2", "P2")):
        took_merged = sum(r[f"{name}_clusters"] == r["P0_clusters"] != r[f"{full}_clusters"] for r in recs)
        differ = sum(r["P0_clusters"] != r[f"{full}_clusters"] for r in recs)
        lines.append(f"- {name}: chọn lời giải ít cụm (P0) ở {took_merged}/{differ} lần chạy mà số cụm khác nhau")
    lines += ["", "## Theo bộ", "", "| Bộ | k | "+" | ".join(METHODS)+" |",
              "|---|---:|"+"---:|"*len(METHODS)]
    ks = {r["dataset"]: r["k"] for r in recs}
    for d in ds:
        lines.append(f"| {d} | {ks[d]} | "+" | ".join(f"{np.mean(by[d][m]):.3f}" for m in METHODS)+" |")
    Path(out).write_text("\n".join(lines)+"\n")
    print("\n".join(lines[:30+len(METHODS)]))


if __name__ == "__main__":
    if sys.argv[1] == "select":
        select(*sys.argv[2:5])
    else:
        confirm(sys.argv[2], sys.argv[3], sys.argv[4], *(sys.argv[5:6]))
