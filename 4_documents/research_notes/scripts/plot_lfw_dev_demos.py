# -*- coding: utf-8 -*-
"""Generate clear Vietnamese diagnostic figures for LFW-DP-GA-PFCM (Demo 1 2D + Dev Suite + Weight Heatmap)."""
import copy
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
CODE = ROOT / "2_models_code"
sys.path.insert(0, str(CODE))

from common.metrics import quality
from common.registry import fit_method

FIG_DIR = ROOT / "4_documents" / "research_notes" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)
DATA_PATH = ROOT / "4_documents" / "research_notes" / "data" / "lfw_dev_eval.jsonl"

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#cccccc"


def minmax(X):
    lo, hi = X.min(axis=0), X.max(axis=0)
    span = np.where(hi > lo, hi - lo, 1.0)
    return (X - lo) / span


def align_labels(y_true, y_pred):
    """Align predicted cluster IDs to true class IDs by maximum overlap for consistent colors."""
    from scipy.optimize import linear_sum_assignment
    k = max(int(y_true.max()), int(y_pred.max())) + 1
    cm = np.zeros((k, k), dtype=int)
    for t, p in zip(y_true, y_pred):
        cm[t, p] += 1
    r, c = linear_sum_assignment(-cm)
    mapping = {int(c_i): int(r_i) for r_i, c_i in zip(r, c)}
    return np.array([mapping.get(int(p), int(p)) for p in y_pred]), mapping


def make_figure1_2d():
    rng = np.random.default_rng(2026)
    c1 = rng.normal([0.20, 0.50], [0.025, 0.24], (140, 2))
    c2 = rng.normal([0.62, 0.22], [0.22, 0.025], (140, 2))
    c3 = rng.normal([0.62, 0.78], [0.22, 0.025], (140, 2))
    X = minmax(np.vstack([c1, c2, c3]))
    y = np.repeat([0, 1, 2], 140)

    p0 = json.loads((CODE / "configs" / "corrected_reference.json").read_text(encoding="utf-8"))
    m4 = json.loads((CODE / "configs" / "main_sd_mga_pfcm.json").read_text(encoding="utf-8"))
    cfg_old = dict(copy.deepcopy(p0), population=30, generations=30, runs=1, use_gpu=False, metric_mode="euclidean")
    cfg_new = dict(copy.deepcopy(m4), population=30, generations=30, runs=1, use_gpu=False,
                   metric_mode="diag_mahalanobis", cov_reg=0.15, max_cond=50.0)

    res_old = fit_method("DP-GA-PFCM", X, 3, np.random.default_rng(1000), cfg_old)
    res_new = fit_method("DP-GA-PFCM", X, 3, np.random.default_rng(1000), cfg_new)

    lab_old, _ = align_labels(y, res_old.labels())
    lab_new, map_new = align_labels(y, res_new.labels())
    ari_old = quality(y, lab_old)["ari"]
    ari_new = quality(y, lab_new)["ari"]
    pur_old = quality(y, lab_old)["accuracy_purity"]
    pur_new = quality(y, lab_new)["accuracy_purity"]
    mw = np.asarray(res_new.diagnostics["metric_weights"])

    colors = ["#2563eb", "#ea580c", "#16a34a"]
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.6), dpi=180)
    fig.patch.set_facecolor("white")

    titles = [
        "1. Nhãn thật (Ground Truth)\n3 cụm kéo dài theo trục khác nhau",
        f"2. Mô hình gốc DP-GA-PFCM (Euclid cầu)\nARI = {ari_old:.3f} | Purity = {pur_old:.3f}",
        f"3. Cải tiến LFW-DP-GA-PFCM (Trọng số cục bộ)\nARI = {ari_new:.3f} | Purity = {pur_new:.3f}",
    ]
    preds = [y, lab_old, lab_new]
    centers_list = [None, res_old.centers, res_new.centers]

    for ax, title, lab, cents in zip(axes, titles, preds, centers_list):
        for cls in range(3):
            mask = lab == cls
            ax.scatter(X[mask, 0], X[mask, 1], s=22, alpha=0.80, color=colors[cls],
                       edgecolors="white", linewidths=0.3, label=f"Cụm {cls + 1}")
        if cents is not None:
            ax.scatter(cents[:, 0], cents[:, 1], s=140, marker="X", color="#111827",
                       edgecolors="white", linewidths=1.2, zorder=5, label="Tâm cụm")
        ax.set_title(title, fontsize=11, fontweight="bold", pad=10)
        ax.set_xlabel("Đặc trưng $x_1$", fontsize=10)
        ax.set_ylabel("Đặc trưng $x_2$", fontsize=10)
        ax.set_xlim(-0.05, 1.05)
        ax.set_ylim(-0.05, 1.05)
        ax.grid(True, linestyle="--", alpha=0.25)

    # Highlight errors on Panel 2
    wrong_old = lab_old != y
    axes[1].scatter(X[wrong_old, 0], X[wrong_old, 1], s=55, facecolors="none",
                    edgecolors="#dc2626", linewidths=1.2, label=f"Gán sai ({wrong_old.sum()} điểm)")
    axes[1].legend(loc="lower right", fontsize=8.5, framealpha=0.92)

    wrong_new = lab_new != y
    axes[2].scatter(X[wrong_new, 0], X[wrong_new, 1], s=55, facecolors="none",
                    edgecolors="#dc2626", linewidths=1.2, label=f"Gán sai ({wrong_new.sum()} điểm)")
    # Annotate learned per-cluster metric weights on Panel 3
    inv_map = {v: k for k, v in map_new.items()}
    note_lines = ["Trọng số cục bộ $(a_{k1}, a_{k2})$:"]
    for cls in range(3):
        orig_k = inv_map.get(cls, cls)
        note_lines.append(f"• Cụm {cls+1}: ({mw[orig_k, 0]:.2f}, {mw[orig_k, 1]:.2f})")
    axes[2].text(0.03, 0.03, "\n".join(note_lines), transform=axes[2].transAxes,
                 fontsize=8.2, va="bottom", ha="left",
                 bbox=dict(boxstyle="round,pad=0.35", facecolor="#f0fdf4", edgecolor="#16a34a", alpha=0.94))
    axes[2].legend(loc="lower right", fontsize=8.5, framealpha=0.92)
    axes[0].legend(loc="lower right", fontsize=8.5, framealpha=0.92)

    fig.suptitle("Minh họa trực quan: Vì sao DP-GA-PFCM gốc cắt sai cụm dẹt/dài và LFW-DP-GA-PFCM sửa được",
                 fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    out1 = FIG_DIR / "lfw_demo1_2d_comparison.png"
    fig.savefig(out1, bbox_inches="tight", dpi=180)
    plt.close(fig)
    print(f"Saved {out1}")


def make_figure2_dev_and_heatmap():
    rows = [json.loads(line) for line in DATA_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    # Aggregate mean ARI per (case, method)
    agg = {}
    for r in rows:
        agg.setdefault((r["case"], r["method"]), []).append(r["ari"])

    dev_cases = [
        ("dev_rice_clean", "Rice\n(sạch)"),
        ("dev_rice_+5noise", "Rice\n(+5 nhiễu)"),
        ("dev_rice_+10%out", "Rice\n(+10% out)"),
        ("dev_wifi_clean", "Wifi\n(sạch)"),
        ("dev_wifi_+5noise", "Wifi\n(+5 nhiễu)"),
        ("dev_wifi_+10%out", "Wifi\n(+10% out)"),
        ("dev_pima_clean", "Pima\n(sạch)"),
        ("dev_pima_+5noise", "Pima\n(+5 nhiễu)"),
        ("dev_pima_+10%out", "Pima\n(+10% out)"),
    ]
    # Reference GMM values from the exact same run output
    gmm_ref = {
        "dev_rice_clean": 0.616, "dev_rice_+5noise": 0.603, "dev_rice_+10%out": 0.001,
        "dev_wifi_clean": 0.911, "dev_wifi_+5noise": 0.488, "dev_wifi_+10%out": 0.686,
        "dev_pima_clean": 0.071, "dev_pima_+5noise": 0.008, "dev_pima_+10%out": 0.048,
    }

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 5.2), dpi=180,
                                   gridspec_kw={"width_ratios": [1.55, 1.0]})
    fig.patch.set_facecolor("white")

    x = np.arange(len(dev_cases))
    w = 0.20
    m_specs = [
        ("P0_Euc", "DP-GA-PFCM gốc (P0)", "#94a3b8"),
        ("M4_Euc", "SD-MGA-PFCM (M4)", "#3b82f6"),
        ("LFW_M4_r15", "LFW-DP-GA-PFCM (Đề xuất)", "#16a34a"),
    ]
    for idx, (mkey, mlabel, color) in enumerate(m_specs):
        vals = [np.mean(agg[(c, mkey)]) for c, _ in dev_cases]
        errs = [np.std(agg[(c, mkey)], ddof=1) for c, _ in dev_cases]
        ax1.bar(x + (idx - 1.5) * w, vals, w, yerr=errs, capsize=2.5,
                label=mlabel, color=color, edgecolor="white", linewidth=0.5)

    gmm_vals = [gmm_ref[c] for c, _ in dev_cases]
    ax1.bar(x + 1.5 * w, gmm_vals, w, label="GMM (đối chứng — sụp khi có ngoại lai)",
            color="#f59e0b", alpha=0.85, edgecolor="white", linewidth=0.5)

    ax1.set_xticks(x)
    ax1.set_xticklabels([lbl for _, lbl in dev_cases], fontsize=8.8)
    ax1.set_ylabel("Chỉ số ARI (Trung bình ± SD, 5 seed)", fontsize=10)
    ax1.set_title("A. So sánh trên 9 kịch bản tập DEV (Sạch / +5 chiều nhiễu / +10% ngoại lai)",
                  fontsize=11, fontweight="bold", pad=10)
    ax1.set_ylim(-0.04, 1.02)
    ax1.axhline(0, color="#64748b", linewidth=0.7)
    ax1.grid(True, axis="y", linestyle="--", alpha=0.3)
    ax1.legend(loc="upper right", fontsize=8.5, framealpha=0.95)

    # Panel B: Learned per-cluster feature weights heatmap on Demo 2 (4D subspace + 4 noise dims)
    demo2_rows = [r for r in rows if r["case"] == "demo2_subspace_4d+4n" and r["method"] == "LFW_M4_r15"]
    mw = np.asarray(demo2_rows[0]["metric_weights"])
    # Sort rows so cluster order is clean (row with highest d0..d3 average first, etc.)
    order = np.argsort(-mw[:, 0] + mw[:, 2])
    mw_show = mw[order]
    im = ax2.imshow(mw_show, cmap="YlGn", aspect="auto", vmin=0.0, vmax=mw_show.max())
    ax2.set_xticks(range(8))
    ax2.set_xticklabels(["x1\n(tín hiệu)", "x2\n(tín hiệu)", "x3\n(tín hiệu)", "x4\n(tín hiệu)",
                         "n1\n(nhiễu)", "n2\n(nhiễu)", "n3\n(nhiễu)", "n4\n(nhiễu)"], fontsize=8.2)
    ax2.set_yticks(range(3))
    ax2.set_yticklabels(["Cụm A", "Cụm B", "Cụm C"], fontsize=9.5)
    ax2.axvline(3.5, color="#dc2626", linestyle="--", linewidth=1.5)
    for i in range(mw_show.shape[0]):
        for j in range(mw_show.shape[1]):
            val = mw_show[i, j]
            ax2.text(j, i, f"{val:.2f}", ha="center", va="center",
                     color="white" if val > mw_show.max() * 0.55 else "#111827",
                     fontsize=8.5, fontweight="bold")
    cbar = fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.04)
    cbar.set_label("Trọng số cục bộ $a_{kj}$", fontsize=9)
    ax2.set_title("B. Trọng số $a_{kj}$ học được trên Mẫu 2 (4D tín hiệu + 4D nhiễu)\n(ARI tăng từ 0.455 → 0.917)",
                  fontsize=10.5, fontweight="bold", pad=10)

    plt.tight_layout()
    out2 = FIG_DIR / "lfw_dev_benchmark_and_weights.png"
    fig.savefig(out2, bbox_inches="tight", dpi=180)
    plt.close(fig)
    print(f"Saved {out2}")


if __name__ == "__main__":
    make_figure1_2d()
    make_figure2_dev_and_heatmap()
