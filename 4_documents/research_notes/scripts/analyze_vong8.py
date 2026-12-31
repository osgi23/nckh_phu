"""Confirmatory analysis of round 8, as declared in vong8_khai_bao.md.
Usage: analyze_vong8.py OUT.md"""
import json
import sys
from pathlib import Path

import numpy as np

import vong8_select as s
from analyze_vong3 import test, verdict
from vong8_pool import CANDS


def fit_apply(train, new, cands):
    keep = lambda R: [dict(r, feats={c: f for c, f in r["feats"].items() if c in cands}) for r in R]
    train, new = keep(train), keep(new)
    F, T, S, C = s.matrix(train, cands, False)
    m = s.model(0).fit(F, T, s.weights(train, S))
    F2, _, S2, C2 = s.matrix(new, cands, False)
    return s.pick(m.predict(F2), S2, C2, len(new))


def table(recs, sel, sel2, metric):
    out = {}
    for r, a, b in zip(recs, sel, sel2):
        v = r[metric]
        best = lambda f: max(r["feats"], key=lambda c: r["feats"][c][f])
        row = {c: v.get(c, 0.0) for c in CANDS}
        row.update(SELECT=v[a], SELECT_noPFCM=v[b], DBCV=v[best("dbcv")], ORACLE=v[max(r["ari"], key=r["ari"].get)])
        out.setdefault(r["dataset"], []).append(row)
    return {d: {k: float(np.mean([x[k] for x in L])) for k in L[0]} for d, L in out.items()}


def main(out):
    train = sorted(s.read(s.DATA/"vong8_pool_seen.jsonl"), key=lambda r: r["dataset"])
    L = ["# Vòng 8: kết quả", ""]
    nop = [c for c in CANDS if c not in ("SP", "M4")]
    cols = ["M4", "KMX", "GMMF", "GEN1", "GEN3", "SP", "DBCV", "SELECT_noPFCM", "SELECT", "ORACLE"]
    head = ["| So sánh | tập | số bộ | Δ | KTC 95% | p | p Holm | thắng/thua | kết luận |", "|---|---|---:|---:|---|---:|---:|---:|---|"]
    for f, name in (("vong8_pool_fresh.jsonl", "fresh8"), ("vong8_pool_paper.jsonl", "bài báo")):
        recs = sorted(s.read(s.DATA/f), key=lambda r: (r["dataset"], r["run"]))
        sel, sel2 = fit_apply(train, recs, CANDS), fit_apply(train, recs, nop)
        fails = {c: sum(c in r["failed"] for r in recs) for c in CANDS}
        L += [f"## {name}: {len(set(r['dataset'] for r in recs))} bộ, {len(recs)} lần chạy", "",
              f"Ứng viên lỗi: { {c: n for c, n in fails.items() if n} or 'không có' }. "
              f"Được chọn: { {c: sel.count(c) for c in CANDS if sel.count(c)} }", ""]
        for metric in ("ari", "ami", "purity"):
            mm = table(recs, sel, sel2, metric)
            ds = sorted(mm)
            groups = [("tất cả", ds)]
            if name == "fresh8":
                groups += [(g, [d for d in ds if d.startswith(g)]) for g in ("repli", "dens")]
            else:
                groups += [(d, [d]) for d in ds]
            L += [f"### {metric.upper()}", "", "| | "+" | ".join(cols)+" |", "|---|"+"---:|"*len(cols)]
            L += [f"| {g} | "+" | ".join(f"{np.mean([mm[d][c] for d in G]):.4f}" for c in cols)+" |" for g, G in groups]
            if metric == "purity":
                L.append("| số bộ ≥ 0.99 | "+" | ".join(str(sum(mm[d][c] >= .99 for d in ds)) for c in cols)+" |")
            L += [""]
            if metric == "purity":
                continue
            refs = ["SP", "GEN3", "DBCV"] if name == "fresh8" else ["SP", "M4"]
            res = {r: test(mm, ds, "SELECT", r) for r in refs}
            ps = sorted(refs, key=lambda r: res[r][1]); adj, cur = {}, 0
            for i, r in enumerate(ps):
                cur = max(cur, min(1, res[r][1]*(len(ps)-i))); adj[r] = cur
            L += head
            for r in refs:
                dl, p, lo, hi, u, w = res[r]
                main_ = name == "fresh8" and metric == "ari"
                L.append(f"| SELECT − {r} | {name} | {len(ds)} | {dl:+.4f} | [{lo:+.4f}, {hi:+.4f}] | {p:.2g} | {f'{adj[r]:.2g}' if main_ else '–'} | {u}/{w} | "
                         f"{verdict(adj[r] if main_ else p, lo, hi)}{' (chính)' if main_ else ''} |")
            extra = [("SELECT", "SELECT_noPFCM", ds), ("SELECT", "M4", ds)] if name == "fresh8" else [("SELECT", "SELECT_noPFCM", ds)]
            extra += [("SELECT", "SP", G) for g, G in groups[1:3]] if name == "fresh8" else []
            for a, b, G in extra:
                dl, p, lo, hi, u, w = test(mm, G, a, b)
                L.append(f"| {a} − {b} | {'tất cả' if G is ds else G[0].split('/')[0]} | {len(G)} | {dl:+.4f} | [{lo:+.4f}, {hi:+.4f}] | {p:.2g} | – | {u}/{w} | {verdict(p, lo, hi)} (phụ) |")
            L += [""]
    Path(out).write_text("\n".join(L)+"\n"); print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1])
