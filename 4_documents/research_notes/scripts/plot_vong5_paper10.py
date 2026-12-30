# -*- coding: utf-8 -*-
"""Generate 2-panel summary chart for Round 5 LFW-DP-GA-PFCM on the 10 paper datasets (clean vs +5 noise)."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
CLEAN_PATH = ROOT / "4_documents" / "research_notes" / "data" / "ablation" / "vong5_lfw_test.jsonl"
NOISE_PATH = ROOT / "4_documents" / "research_notes" / "data" / "ablation" / "vong5_lfw_noise5.jsonl"
PAPER_CSV = ROOT / "2_models_code" / "reference" / "paper_metrics.csv"
OUT_FIG = ROOT / "4_documents" / "research_notes" / "figures" / "vong5_lfw_paper10_results.png"

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#cccccc"


def load_means(path):
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    by_ds = {}
    for r in rows:
        for a in ("p0", "m4", "lfw_m4"):
            by_ds.setdefault((r["dataset"], a), []).append(r[f"{a}_ari"])
    return by_ds


def load_paper_ari():
    ref = {}
    with open(PAPER_CSV, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["stage"] == "2" and row["method"] == "DP-GA-PFCM" and row["metric"] == "ari":
                ref[row["dataset"]] = float(row["mean"])
    return ref


def main():
    clean = load_means(CLEAN_PATH)
    noise = load_means(NOISE_PATH)
    paper = load_paper_ari()

    datasets = ["iris", "breast_tissue", "flame", "jain", "glass",
                "compound", "ecoli", "aggregation", "seed", "wine"]
    labels = ["Iris", "Breast\nTissue", "Flame", "Jain", "Glass",
              "Compound", "Ecoli", "Aggreg.", "Seed", "Wine"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16.0, 5.4), dpi=180)
    fig.patch.set_facecolor("white")

    x = np.arange(len(datasets))
    w = 0.24

    # Panel A: 10 Clean Paper Datasets (30 seeds)
    for idx, (arm, lbl, col) in enumerate([
        ("p0", "DP-GA-PFCM gốc (P0, 80×100)", "#94a3b8"),
        ("m4", "SD-MGA-PFCM (M4, 50×60)", "#3b82f6"),
        ("lfw_m4", "LFW-DP-GA-PFCM (Đề xuất, 50×60)", "#16a34a"),
    ]):
        means = [np.mean(clean[(d, arm)]) for d in datasets]
        sds = [np.std(clean[(d, arm)], ddof=1) for d in datasets]
        ax1.bar(x + (idx - 1) * w, means, w, yerr=sds, capsize=2,
                label=lbl, color=col, edgecolor="white", linewidth=0.5)

    p_vals = [paper[d] for d in datasets]
    ax1.scatter(x, p_vals, marker="D", s=34, color="#dc2626", zorder=5,
                label="Bài báo công bố (Kuo et al., 2023)")

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8.8)
    ax1.set_ylabel("Chỉ số ARI (Trung bình ± SD)", fontsize=10)
    ax1.set_ylim(0.0, 1.05)
    ax1.grid(True, axis="y", linestyle="--", alpha=0.3)
    ax1.set_title("A. 10 bộ dữ liệu SẠCH của bài báo (30 seed)\nTB ARI: P0 = 0.537 | M4 = 0.541 | LFW_M4 = 0.550 (AMI thắng 9/10)",
                  fontsize=10.5, fontweight="bold", pad=10)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.45, 0.99), fontsize=8.2, framealpha=0.95)

    # Panel B: 10 Paper Datasets + 5 Uniform Noise Features (10 seeds)
    for idx, (arm, lbl, col) in enumerate([
        ("p0", "DP-GA-PFCM gốc (P0, 80×100)", "#94a3b8"),
        ("m4", "SD-MGA-PFCM (M4, 50×60)", "#3b82f6"),
        ("lfw_m4", "LFW-DP-GA-PFCM (Đề xuất, 50×60)", "#16a34a"),
    ]):
        means = [np.mean(noise[(d, arm)]) for d in datasets]
        sds = [np.std(noise[(d, arm)], ddof=1) for d in datasets]
        ax2.bar(x + (idx - 1) * w, means, w, yerr=sds, capsize=2,
                label=lbl, color=col, edgecolor="white", linewidth=0.5)

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=8.8)
    ax2.set_ylabel("Chỉ số ARI (Trung bình ± SD)", fontsize=10)
    ax2.set_ylim(0.0, 1.05)
    ax2.grid(True, axis="y", linestyle="--", alpha=0.3)
    ax2.set_title("B. 10 bộ dữ liệu bài báo + 5 CHIỀU NHIỄU (10 seed)\nTB ARI: P0 = 0.259 | M4 = 0.319 | LFW_M4 = 0.457 (Thắng 10/10, p_Holm = 0.0039*)",
                  fontsize=10.5, fontweight="bold", pad=10)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.44, 0.99), fontsize=8.2, framealpha=0.95)

    fig.suptitle("Vòng 5 — Kiểm định đóng băng LFW-DP-GA-PFCM trên 10 bộ chuẩn của bài báo gốc",
                 fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(OUT_FIG, bbox_inches="tight", dpi=180)
    plt.close(fig)
    print(f"Saved {OUT_FIG}")


if __name__ == "__main__":
    main()
