"""Analysis for round 4 (vong4_khai_bao.md).
  analyze_vong4.py select OUT.md seen.jsonl
  analyze_vong4.py confirm OUT.md WA WB WC fresh.jsonl [metric]
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from analyze_vong2 import holm
from analyze_vong3 import test, verdict

DIRECTIONS = {"A": ["A_KM1", "A_KMGA"], "B": ["B_GA", "B_KM1", "B_KMGA"], "C": ["C_MED", "C_NC"]}
REFERENCE = ["P0", "SPK_GA", "KM_K", "KF"]
ALL = REFERENCE+[m for ms in DIRECTIONS.values() for m in ms]


def load(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def table(recs, metric):
    by = defaultdict(lambda: defaultdict(list))
    oracle, ks = {}, {}
    for r in recs:
        oracle[r["dataset"]], ks[r["dataset"]] = r["oracle_ari"], r["k"]
        for m in ALL:
            by[r["dataset"]][m].append(r[f"{m}_{metric}"])
    return {d: {m: float(np.mean(v)) for m, v in row.items()} for d, row in by.items()}, oracle, ks


def secs(recs, m):
    return float(np.mean([r[f"{m}_seconds"] for r in recs]))


def per_dataset(means, oracle, ks, cols):
    lines = ["| Bộ | oracle | k | "+" | ".join(cols)+" |", "|---|---:|---:|"+"---:|"*len(cols)]
    for d in sorted(means, key=lambda d: (oracle[d], d)):
        lines.append(f"| {d} | {oracle[d]:.2f} | {ks[d]} | "
                     + " | ".join(f"{means[d][m]:.3f}" for m in cols)+" |")
    return lines


def select(out, path):
    recs = load(path)
    means, oracle, ks = table(recs, "ari")
    ds = sorted(means)
    avg = {m: float(np.mean([means[d][m] for d in ds])) for m in ALL}
    sec = {m: secs(recs, m) for m in ALL}
    nonconvex = [d for d in ds if oracle[d] < 0.5]
    lines = ["# Vòng 4: chọn biến thể cho từng hướng (61 bộ đã xem)", "",
             f"{len(ds)} bộ, {len(recs)} lần chạy; oracle < 0.5: {len(nonconvex)} bộ.", "",
             "| Phương pháp | Hướng | ARI (tất cả) | oracle < 0.5 | oracle ≥ 0.5 | thời gian (s) |",
             "|---|---|---:|---:|---:|---:|"]
    owner = {m: h for h, ms in DIRECTIONS.items() for m in ms}
    for m in sorted(ALL, key=lambda m: -avg[m]):
        nc = np.mean([means[d][m] for d in nonconvex])
        cv = np.mean([means[d][m] for d in ds if d not in nonconvex])
        lines.append(f"| {m} | {owner.get(m, 'tham chiếu')} | {avg[m]:.4f} | {nc:.4f} | {cv:.4f} | {sec[m]:.1f} |")
    lines.append("")
    for h, ms in DIRECTIONS.items():
        best = max(avg[m] for m in ms)
        tied = [m for m in ms if best-avg[m] <= 0.005]
        winner = min(tied, key=lambda m: sec[m])
        lines.append(f"- Hướng {h}: nhóm hòa {', '.join(tied)}. **W{h} = {winner}**.")
    lines += ["", "## Theo bộ", ""]+per_dataset(means, oracle, ks, ALL)
    Path(out).write_text("\n".join(lines)+"\n")
    print("\n".join(lines[:len(ALL)+12]))


def groups_of(ds, oracle):
    """Pre-declared groups: by construction, not by the oracle."""
    nonconvex = [d for d in ds if d.startswith("synth/") or (d.startswith("cdc/") and oracle[d] < 0.5)]
    return {"không lồi": nonconvex, "lồi": [d for d in ds if d not in nonconvex], "tất cả": ds}


def row(h, g, a, b, res, extra=""):
    delta, p, lo, hi, plus, minus = res
    return f"| {h} | {a} vs {b} | {g} | {delta:+.4f} | [{lo:+.4f}, {hi:+.4f}] | {p:.4f} | {plus}/{minus} |{extra}"


def confirm(out, winners, path, metric="ari"):
    recs = load(path)
    means, oracle, ks = table(recs, metric)
    ds = sorted(means)
    groups = groups_of(ds, oracle)
    W = dict(zip("ABC", winners))
    lines = [f"# Vòng 4: xác nhận trên tập mới, metric {metric.upper()}", "",
             f"{len(ds)} bộ, {len(recs)} lần chạy. WA = {W['A']}, WB = {W['B']}, WC = {W['C']}.",
             f"Nhóm không lồi ({len(groups['không lồi'])}): {', '.join(groups['không lồi'])}", "",
             "## Kiểm định chính (đặt trước): W so với P0 trên tất cả, Holm qua 3 hướng", "",
             "| Hướng | So sánh | Nhóm | Δ | KTC 95% | Wilcoxon p | +/− | p Holm | kết luận |",
             "|---|---|---|---:|---|---:|---:|---:|---|"]
    main = {h: test(means, ds, W[h], "P0") for h in "ABC"}
    adj = holm(np.array([main[h][1] for h in "ABC"]))
    for i, h in enumerate("ABC"):
        res = main[h]
        lines.append(row(f"H{h}", "tất cả", W[h], "P0", res,
                         f" {adj[i]:.4f} | {verdict(adj[i], res[2], res[3])} |"))
    lines += ["", "## An toàn (đặt trước): nhóm lồi, \"không gây hại\" khi cận dưới > −0.02", "",
              "| Hướng | So sánh | Nhóm | Δ | KTC 95% | Wilcoxon p | +/− | kết luận |",
              "|---|---|---|---:|---|---:|---:|---|"]
    for h in "ABC":
        res = test(means, groups["lồi"], W[h], "P0")
        tag = "không gây hại" if res[2] > -0.02 else ("gây hại" if res[1] < 0.05 and res[3] < 0 else "chưa kết luận")
        lines.append(row(f"S{h}", "lồi", W[h], "P0", res, f" {tag} |"))
    lines += ["", "## Phụ (đặt trước, không hiệu chỉnh)", "",
              "| Mã | So sánh | Nhóm | Δ | KTC 95% | Wilcoxon p | +/− | kết luận |",
              "|---|---|---|---:|---|---:|---:|---|"]
    extra = [(f"N{h}", "không lồi", W[h], "P0") for h in "ABC"]
    extra += [("A-SPK", "tất cả", W["A"], "SPK_GA"), ("A-SPK lồi", "lồi", W["A"], "SPK_GA"),
              ("A-KM", "tất cả", W["A"], "KM_K"), ("C-KF", "tất cả", W["C"], "KF")]
    for code, g, a, b in extra:
        res = test(means, groups[g], a, b)
        lines.append(row(code, g, a, b, res, f" {verdict(res[1], res[2], res[3])} |"))
    lines += ["", "## Mọi phương pháp (khám phá)", "",
              "| Phương pháp | không lồi | lồi | tất cả | thời gian (s) |", "|---|---:|---:|---:|---:|"]
    for m in ALL:
        cols = [np.mean([means[d][m] for d in groups[g]]) for g in ("không lồi", "lồi", "tất cả")]
        lines.append(f"| {m} | "+" | ".join(f"{c:.4f}" for c in cols)+f" | {secs(recs, m):.1f} |")
    picks = defaultdict(lambda: defaultdict(int))
    for r in recs:
        for b in ("B_GA", "B_KM1", "B_KMGA", "C_NC"):
            picks[b][r[f"{b}_pick"]] += 1
    lines += ["", "## Lựa chọn của trọng tài Ncut", ""]
    for b, c in picks.items():
        tot = sum(c.values())
        lines.append(f"- {b}: "+", ".join(f"{k} {100*v/tot:.0f}%" for k, v in sorted(c.items())))
    lines += ["", "## Theo bộ", ""]+per_dataset(means, oracle, ks, ALL)
    Path(out).write_text("\n".join(lines)+"\n")
    print("\n".join(lines[:40]))


if __name__ == "__main__":
    if sys.argv[1] == "select":
        select(sys.argv[2], sys.argv[3])
    else:
        confirm(sys.argv[2], sys.argv[3:6], sys.argv[6], sys.argv[7] if len(sys.argv) > 7 else "ari")
