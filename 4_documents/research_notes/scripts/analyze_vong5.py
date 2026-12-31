"""Analysis for round 5 (vong5_khai_bao.md).
  analyze_vong5.py select OUT.md seen.jsonl
  analyze_vong5.py confirm OUT.md WD fresh.jsonl [metric]
E_DBCV / E_NC are derived per run: P0 or WD by higher DBCV / lower Ncut.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from analyze_vong2 import holm
from analyze_vong3 import test, verdict
from vong5_compare import TAUS, family

D_VARIANTS = list(TAUS)
BASE_METHODS = ["P0", "A_KMGA", "KM_K"]+D_VARIANTS


def load(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def derive(recs, wd):
    for r in recs:
        for e, key, sign in (("E_DBCV", "dbcv", 1.0), ("E_NC", "ncut", -1.0)):
            # strictly better score wins; a tie keeps P0
            pick = wd if sign*(r[f"{wd}_{key}"]-r[f"P0_{key}"]) > 0 else "P0"
            r[f"{e}_pick"] = pick
            for f in ("ari", "ami", "clusters"):
                r[f"{e}_{f}"] = r[f"{pick}_{f}"]
            extra = r[f"P0_dbcv_seconds"]+r[f"{wd}_dbcv_seconds"] if key == "dbcv" else 0.0
            r[f"{e}_seconds"] = r["P0_seconds"]+r[f"{wd}_seconds"]+extra
    return recs


def table(recs, metric, methods):
    by = defaultdict(lambda: defaultdict(list))
    oracle, ks = {}, {}
    for r in recs:
        oracle[r["dataset"]], ks[r["dataset"]] = r["oracle_ari"], r["k"]
        for m in methods:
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


def groups_of(ds, oracle):
    """Pre-declared: g2mg/h2mg are always 'lồi'; otherwise oracle < 0.5 is 'không lồi'."""
    nonconvex = [d for d in ds if not d.split("/")[0] in ("g2mg", "h2mg") and oracle[d] < 0.5]
    return {"không lồi": nonconvex, "lồi": [d for d in ds if d not in nonconvex], "tất cả": ds}


def select(out, path):
    recs = load(path)
    means, oracle, ks = table(recs, "ari", BASE_METHODS)
    ds = sorted(means)
    avg = {m: float(np.mean([means[d][m] for d in ds])) for m in BASE_METHODS}
    best = max(avg[m] for m in D_VARIANTS)
    tied = [m for m in D_VARIANTS if best-avg[m] <= 0.005]
    wd = min(tied, key=lambda m: TAUS[m])
    derive(recs, wd)
    cols = BASE_METHODS+["E_DBCV", "E_NC"]
    means, oracle, ks = table(recs, "ari", cols)
    avg = {m: float(np.mean([means[d][m] for d in ds])) for m in cols}
    g = groups_of(ds, oracle)
    lines = ["# Vòng 5: chọn τ cho hướng D (95 bộ đã xem, seed 1)", "",
             f"{len(ds)} bộ, {len(recs)} lần chạy; không lồi: {len(g['không lồi'])} bộ.", "",
             "| Phương pháp | ARI (tất cả) | không lồi | lồi | thời gian (s) |", "|---|---:|---:|---:|---:|"]
    for m in sorted(cols, key=lambda m: -avg[m]):
        nc = np.mean([means[d][m] for d in g["không lồi"]])
        cv = np.mean([means[d][m] for d in g["lồi"]])
        lines.append(f"| {m} | {avg[m]:.4f} | {nc:.4f} | {cv:.4f} | {secs(recs, m):.1f} |")
    changed = {m: sum(1 for r in recs if r[f"{m}_core"] < 1) for m in D_VARIANTS}
    lines += ["", "Số lần chạy có điểm bị tách khỏi lõi: "
              + ", ".join(f"{m} {c}" for m, c in changed.items()), "",
              f"Nhóm hòa: {', '.join(tied)}. **WD = {wd}** (hòa thì chọn τ nhỏ nhất).", "",
              "E_DBCV và E_NC ở bảng trên dùng WD vừa chọn, chỉ để tham khảo.", "",
              "## Theo bộ", ""]+per_dataset(means, oracle, ks, cols)
    Path(out).write_text("\n".join(lines)+"\n")
    print("\n".join(lines[:len(cols)+12]))


def row(code, g, a, b, res, extra):
    delta, p, lo, hi, plus, minus = res
    return f"| {code} | {a} − {b} | {g} | {delta:+.4f} | [{lo:+.4f}, {hi:+.4f}] | {p:.4f} | {plus}/{minus} |{extra}"


def family_test(means, ds, a, b):
    fam = defaultdict(list)
    for d in ds:
        fam[family(d)].append(d)
    fm = {f: {m: float(np.mean([means[d][m] for d in v])) for m in (a, b)} for f, v in fam.items()}
    return test(fm, sorted(fm), a, b), len(fm)


def confirm(out, wd, path, metric="ari"):
    recs = derive(load(path), wd)
    cols = BASE_METHODS+["E_DBCV", "E_NC"]
    means, oracle, ks = table(recs, metric, cols)
    ds = sorted(means)
    g = groups_of(ds, oracle)
    lines = [f"# Vòng 5: xác nhận trên tập mới, metric {metric.upper()}", "",
             f"{len(ds)} bộ, {len(recs)} lần chạy. WD = {wd}.",
             f"Nhóm không lồi ({len(g['không lồi'])}): {', '.join(g['không lồi'])}", "",
             "## Kiểm định chính (đặt trước): so với P0 trên tất cả, Holm qua 2 hướng", "",
             "| Mã | So sánh | Nhóm | Δ | KTC 95% | p | +/− | p Holm | kết luận |",
             "|---|---|---|---:|---|---:|---:|---:|---|"]
    main = {"HD": test(means, ds, wd, "P0"), "HE": test(means, ds, "E_DBCV", "P0")}
    adj = holm(np.array([main["HD"][1], main["HE"][1]]))
    for i, (code, a) in enumerate((("HD", wd), ("HE", "E_DBCV"))):
        res = main[code]
        lines.append(row(code, "tất cả", a, "P0", res, f" {adj[i]:.4f} | {verdict(adj[i], res[2], res[3])} |"))
    lines += ["", "## An toàn (đặt trước): nhóm lồi, \"không gây hại\" khi cận dưới > −0.02", "",
              "| Mã | So sánh | Nhóm | Δ | KTC 95% | p | +/− | kết luận |", "|---|---|---|---:|---|---:|---:|---|"]
    for code, a in (("SD", wd), ("SE", "E_DBCV")):
        res = test(means, g["lồi"], a, "P0")
        tag = "không gây hại" if res[2] > -0.02 else ("gây hại" if res[1] < 0.05 and res[3] < 0 else "chưa kết luận")
        lines.append(row(code, "lồi", a, "P0", res, f" {tag} |"))
    lines += ["", "## Phụ (đặt trước, không hiệu chỉnh)", "",
              "| Mã | So sánh | Nhóm | Δ | KTC 95% | p | +/− | kết luận |", "|---|---|---|---:|---|---:|---:|---|"]
    for code, grp, a, b in (("ND", "không lồi", wd, "P0"), ("NE", "không lồi", "E_DBCV", "P0"),
                            ("D-A", "tất cả", wd, "A_KMGA"), ("E-NC", "tất cả", "E_DBCV", "E_NC"),
                            ("E-D", "tất cả", "E_DBCV", wd), ("E-D lồi", "lồi", "E_DBCV", wd),
                            ("D-KM", "tất cả", wd, "KM_K")):
        res = test(means, g[grp], a, b)
        lines.append(row(code, grp, a, b, res, f" {verdict(res[1], res[2], res[3])} |"))
    lines += ["", "## Độ vững theo họ bộ dữ liệu (đặt trước): trung bình trong họ rồi mới kiểm định", "",
              "| Mã | So sánh | Số họ | Δ | KTC 95% | p | +/− | kết luận |", "|---|---|---:|---:|---|---:|---:|---|"]
    for code, a in (("HD-họ", wd), ("HE-họ", "E_DBCV")):
        res, nf = family_test(means, ds, a, "P0")
        delta, p, lo, hi, plus, minus = res
        lines.append(f"| {code} | {a} − P0 | {nf} | {delta:+.4f} | [{lo:+.4f}, {hi:+.4f}] | {p:.4f} | "
                     f"{plus}/{minus} | {verdict(p, lo, hi)} |")
    lines += ["", "## Mọi phương pháp (khám phá)", "",
              "| Phương pháp | không lồi | lồi | tất cả | thời gian (s) |", "|---|---:|---:|---:|---:|"]
    for m in cols:
        c = [np.mean([means[d][m] for d in g[x]]) for x in ("không lồi", "lồi", "tất cả")]
        lines.append(f"| {m} | "+" | ".join(f"{v:.4f}" for v in c)+f" | {secs(recs, m):.1f} |")
    lines += ["", "## Lựa chọn của trọng tài", ""]
    for e in ("E_DBCV", "E_NC"):
        n_wd = sum(r[f"{e}_pick"] == wd for r in recs)
        lines.append(f"- {e}: {wd} {100*n_wd/len(recs):.0f}%, P0 {100*(len(recs)-n_wd)/len(recs):.0f}%")
    changed = sorted({r["dataset"] for r in recs if r[f"{wd}_core"] < 1})
    lines += ["", f"Bộ có điểm bị tách khỏi lõi ở ít nhất một seed ({len(changed)}): {', '.join(changed)}",
              "", "## Theo bộ", ""]+per_dataset(means, oracle, ks, cols)
    Path(out).write_text("\n".join(lines)+"\n")
    print("\n".join(lines[:45]))


if __name__ == "__main__":
    if sys.argv[1] == "select":
        select(sys.argv[2], sys.argv[3])
    else:
        confirm(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else "ari")
