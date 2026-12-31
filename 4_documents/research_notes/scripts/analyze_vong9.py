"""Confirmatory analysis of round 9, as declared in vong9_khai_bao.md.
Usage: analyze_vong9.py OUT.md"""
import sys
from pathlib import Path

import numpy as np

import vong8_select as s
import vong9_select as v
from analyze_vong3 import test, verdict
from analyze_vong8 import fit_apply
from vong8_pool import CANDS as C11
from vong9_gate import gate
from vong9_pool import CANDS

TAU = 0.25


def gate_choices(train, new):
    F, T, S, _ = s.matrix(train, CANDS, False)
    m = s.model(0).fit(F, T, v.weight(train, S, 1))
    F2, _, S2, C2 = s.matrix(new, CANDS, False)
    P = m.predict(F2)
    return [gate({str(c): float(x) for c, x in zip(C2[S2 == i], P[S2 == i])}, TAU) for i in range(len(new))]


def main(out):
    dev = sorted(s.read(s.DATA/"vong9_pool_dev.jsonl"), key=lambda r: r["dataset"])
    s8 = sorted(s.read(s.DATA/"vong8_pool_seen.jsonl"), key=lambda r: r["dataset"])   # exact round-8 selector
    P8 = {"fresh9": "vong9_select8_fresh9", "paper": "vong8_pool_paper", "fresh8": "vong8_pool_fresh"}
    L = ["# Vòng 9: kết quả", ""]
    cols = ["M4", "SP", "KMX", "KMZ", "GMMF", "GMMD", "CONS", "SELECT8", "GATE", "ORACLE"]
    for f, name in (("fresh9", "21 bộ thực mới"), ("paper", "10 bộ của bài báo (đã xem)"), ("fresh8", "120 bộ của vòng 8 (đã xem)")):
        if not (s.DATA/f"vong9_pool_{f}.jsonl").exists():
            continue
        recs = sorted(s.read(s.DATA/f"vong9_pool_{f}.jsonl"), key=lambda r: (r["dataset"], r["run"]))
        old = {(r["dataset"], r["run"]): r for r in s.read(s.DATA/f"{P8[f]}.jsonl")}
        old = [old[(r["dataset"], r["run"])] for r in recs]
        assert all(abs(a["ari"][c]-b["ari"][c]) < 1e-9 for a, b in zip(recs, old) for c in C11)
        g, e = gate_choices(dev, recs), fit_apply(s8, old, C11)
        L += [f"## {name}: {len(recs)} lần chạy", "", f"GATE chọn: { {c: g.count(c) for c in sorted(set(g))} }. "
              f"Ứng viên lỗi: { {(r['dataset'], c) for r in recs for c in r['failed']} or 'không có' }", ""]
        for metric in ("ari", "ami", "purity"):
            D = {}
            for r, a, b in zip(recs, g, e):
                x = {c: r[metric].get(c, 0.0) for c in CANDS}
                x.update(GATE=x[a], SELECT8=x[b], ORACLE=x[max(r["ari"], key=r["ari"].get)])
                D.setdefault(r["dataset"], []).append(x)
            mm = {d: {c: float(np.mean([x[c] for x in X])) for c in X[0]} for d, X in D.items()}
            ds = sorted(mm)
            L += [f"### {metric.upper()}", "", "| | "+" | ".join(cols)+" |", "|---|"+"---:|"*len(cols),
                  "| **trung bình** | "+" | ".join(f"**{np.mean([mm[d][c] for d in ds]):.4f}**" for c in cols)+" |"]
            if f != "fresh8" and metric != "ami":
                L += [f"| {d} | "+" | ".join(f"{mm[d][c]:.3f}" for c in cols)+" |" for d in ds]
            L += [""]
            if metric == "purity":
                continue
            refs = ["SP", "KMX", "SELECT8", "M4", "GMMF", "GMMD"]
            res = {r: test(mm, ds, "GATE", r) for r in refs}
            pr = sorted(refs[:2], key=lambda r: res[r][1])
            adj = {pr[0]: min(1, 2*res[pr[0]][1])}; adj[pr[1]] = max(adj[pr[0]], res[pr[1]][1])
            L += ["| So sánh | Δ | KTC 95% | p | p Holm | thắng/thua | kết luận |", "|---|---:|---|---:|---:|---:|---|"]
            for r in refs:
                dl, p, lo, hi, u, w = res[r]; prim = f == "fresh9" and metric == "ari" and r in adj
                L.append(f"| GATE − {r} | {dl:+.4f} | [{lo:+.4f}, {hi:+.4f}] | {p:.3g} | {f'{adj[r]:.3g}' if prim else '–'} | {u}/{w} | "
                         f"{verdict(adj[r] if prim else p, lo, hi)}{' (chính)' if prim else ''} |")
            L += [""]
    Path(out).write_text("\n".join(L)+"\n"); print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1])
