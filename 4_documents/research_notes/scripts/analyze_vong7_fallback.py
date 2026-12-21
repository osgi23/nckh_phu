"""Post-hoc (descriptive) effect of the collapse fallback on rounds 4-6.

A run of A_KMGA with collapse_fallback differs from the recorded A_KMGA only
when the recorded partition has fewer than k clusters; then it equals the
recorded KM_K partition exactly (checked on letter and worms_2, seed 1: same
labels), so A_KMGA+FB is derived from the records without re-running.
Usage: analyze_vong7_fallback.py OUT.md
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from analyze_vong3 import test, verdict

D = Path(__file__).resolve().parent.parent/"data"/"ablation"
ROUNDS = {"vòng 4 (v2)": "vong4_fresh_v2.jsonl", "vòng 5 (v2)": "vong5_fresh_v2.jsonl",
          "vòng 6": "vong6_fresh.jsonl"}


def nonconvex(d, oracle, rnd):
    top = d.split("/")[0]
    if rnd == "vòng 6":
        return top == "gen6"
    if rnd == "vòng 4 (v2)":   # analyze_vong4.groups_of
        return top == "synth" or (top == "cdc" and oracle < 0.5)
    if top in ("g2mg", "h2mg"):   # analyze_vong5.groups_of
        return False
    return oracle < 0.5


def main(out):
    lines = ["# Lưới an toàn khi mất cụm: ảnh hưởng hậu kiểm lên vòng 4–6", "",
             "Hậu kiểm, chỉ để mô tả: lưới an toàn được thêm sau khi xem kết quả các vòng này.",
             "A_KMGA+FB = A_KMGA, trừ các lần chạy có ít hơn k cụm, khi đó bằng KM_K.", ""]
    for name, f in ROUNDS.items():
        recs = [json.loads(line) for line in (D/f).read_text().splitlines()]
        used = [(r["dataset"], r["run"], r["A_KMGA_clusters"], r["k"]) for r in recs if r["A_KMGA_clusters"] < r["k"]]
        by = defaultdict(lambda: defaultdict(list))
        oracle = {}
        for r in recs:
            oracle[r["dataset"]] = r["oracle_ari"]
            fb = r["A_KMGA_clusters"] < r["k"]
            for m, v in (("P0", r["P0_ari"]), ("A_KMGA", r["A_KMGA_ari"]),
                         ("A_FB", r["KM_K_ari"] if fb else r["A_KMGA_ari"]), ("KM_K", r["KM_K_ari"])):
                by[r["dataset"]][m].append(v)
        means = {d: {m: float(np.mean(v)) for m, v in row.items()} for d, row in by.items()}
        ds = sorted(means)
        groups = {"không lồi": [d for d in ds if nonconvex(d, oracle[d], name)],
                  "lồi": [d for d in ds if not nonconvex(d, oracle[d], name)], "tất cả": ds}
        lines += [f"## {name}: {len(ds)} bộ, {len(recs)} lần chạy", "",
                  f"Lưới an toàn được dùng ở {len(used)} lần chạy: "
                  + (", ".join(f"{d} seed {r} ({c}/{k} cụm)" for d, r, c, k in used) or "không lần nào"), "",
                  "| So sánh | Nhóm | Δ | KTC 95% | p | +/− | kết luận (không hiệu chỉnh) |",
                  "|---|---|---:|---|---:|---:|---|"]
        for a, b in (("A_KMGA", "P0"), ("A_FB", "P0"), ("A_FB", "A_KMGA"), ("A_FB", "KM_K")):
            for g, sel in groups.items():
                if a == "A_FB" and b == "A_KMGA" and g != "tất cả":
                    continue
                dlt, p, lo, hi, plus, minus = test(means, sel, a, b)
                lines.append(f"| {a} − {b} | {g} ({len(sel)}) | {dlt:+.4f} | [{lo:+.4f}, {hi:+.4f}] | "
                             f"{p:.4f} | {plus}/{minus} | {verdict(p, lo, hi)} |")
        lines.append("")
    Path(out).write_text("\n".join(lines)+"\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1])
