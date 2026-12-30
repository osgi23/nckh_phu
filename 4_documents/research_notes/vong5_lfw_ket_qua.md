# Vòng 5: LFW-DP-GA-PFCM — Kết quả kiểm định trên 10 bộ dữ liệu bài báo

Ngày: 2026-12-30.
- Khai báo trước & cấu hình đóng băng: [vong5_lfw_khai_bao.md](vong5_lfw_khai_bao.md) và `2_models_code/configs/lfw_sd_mga_pfcm.json`, commit `3271a8c` (commit trước khi chạy test).
- Số liệu thô:
  - 10 bộ sạch (30 seed ghép cặp × 4 nhánh = 1.200 lượt chạy mô hình): `data/ablation/vong5_lfw_test.jsonl`.
  - 10 bộ ứng suất +5 chiều nhiễu $U(0, 1)$ (10 seed ghép cặp × 4 nhánh = 400 lượt chạy): `data/ablation/vong5_lfw_noise5.jsonl`.
- Script chạy và kiểm định: `scripts/vong5_lfw_test.py`, `scripts/analyze_vong5_lfw.py`.
- Biểu đồ tổng hợp: `figures/vong5_lfw_paper10_results.png`, `figures/lfw_demo1_2d_comparison.png`, `figures/lfw_dev_benchmark_and_weights.png`.

---

## Tóm tắt kết quả (trung thực theo đúng quy tắc khai báo trước)

1. **Trên 10 bộ dữ liệu SẠCH của bài báo (giả thuyết chính `H1a`, `H1b`, 30 seed):**
   - **Điểm trung bình cải thiện trên cả 3 chỉ số**, với ngân sách tính toán nhỏ hơn `P0` (`50 × 60` so với `80 × 100`):
     - **ARI:** `P0 = 0.5369 (SD 0.035)` → `M4 = 0.5407 (SD 0.010)` → **`LFW_M4 = 0.5502 (SD 0.014)`** (`+0.0133` vs P0, `+0.0095` vs M4).
     - **Purity:** `P0 = 0.7905` → `M4 = 0.8081` → **`LFW_M4 = 0.8151`** (thắng **8/10** bộ vs P0, 7 bộ có ý nghĩa thống kê).
     - **AMI:** `P0 = 0.5948` → `M4 = 0.6059` → **`LFW_M4 = 0.6171`** (thắng **9/10** bộ vs cả P0 lẫn M4).
   - **Ở mức dataset ($n = 10$), kiểm định chính theo ARI (`H1a`, `H1b`) chưa đạt ý nghĩa thống kê** (`p_Holm = 1.00`, KTC 95% chứa 0): `LFW_M4` thắng rất rõ trên **`iris`** (`0.549 → 0.824`, vượt bài báo `0.774`), **`breast_tissue`** (`0.300 → 0.349`), **`flame`** (`0.475 → 0.488`, vượt bài báo `0.482`), **`jain`** (`0.577 → 0.586`, vượt bài báo `0.575`), nhưng giảm trên 2 bộ vốn gần dạng cầu sạch là **`wine`** (`0.853 → 0.787`) và **`seed`** (`0.705 → 0.681`), và thấp hơn `P0` trên `ecoli` (do `P0` gộp cụm trên `ecoli`, còn so với cùng khung `M4` thì `LFW_M4` vẫn cao hơn `+0.022`, `p_Holm = 0.014`).
   - **Kết luận đặt trước cho tập sạch:** **Chưa kết luận vượt trội trên mọi tập sạch theo ARI**; tăng rõ về **AMI (9/10 bộ)**, **Purity (8/10 bộ)** và giữ **độ ổn định cao** (SD giảm 2,5 lần so với P0).

2. **Trên 10 bộ bài báo chịu ứng suất +5 chiều nhiễu (giả thuyết phụ `H2`, 10 seed) — XÁC NHẬN VƯỢT TRỘI RÕ RỆT:**
   - **ARI:** `P0 = 0.2586`, `M4 = 0.3193` → **`LFW_M4 = 0.4568`**:
     - So với `P0`: **+0.1982 ARI**, KTC 95% `[+0.1193, +0.2822]`, **`p_Holm = 0.0039`**, thắng **10/10 bộ** (8 thắng có ý nghĩa, **0 bộ thua**).
     - So với `M4` (cùng ngân sách `50 × 60`): **+0.1375 ARI**, KTC 95% `[+0.0698, +0.2088]`, **`p_Holm = 0.0039`**, thắng **9/10 bộ** (8 thắng có ý nghĩa, **0 bộ thua**).
   - **Purity:** `P0 = 0.6032`, `M4 = 0.6503` → **`LFW_M4 = 0.7280`** (**+0.1248** vs P0, `p_Holm = 0.0039`, thắng **10/10 bộ**).
   - **AMI:** `P0 = 0.3132`, `M4 = 0.3464` → **`LFW_M4 = 0.4869`** (**+0.1737** vs P0, `p_Holm = 0.0039`, thắng **10/10 bộ**).
   - **Hiệu ứng cộng hưởng (`M4 + LFW`):** Riêng `M4` trên +5 chiều nhiễu tăng `+0.0607` ARI, riêng `LFW_P0` tăng `+0.0844` ARI, nhưng kết hợp **`LFW_M4` tăng tới `+0.1982` ARI** (lớn hơn tổng hai thành phần riêng lẻ `+0.053` ARI).

---

## 1. Bảng chi tiết 10 bộ bài báo SẠCH (ARI, 30 seed ghép cặp)

| Dataset | Bài báo (A2) | `P0` (80×100) | `M4` (50×60) | **`LFW_M4` (50×60)** | `LFW_P0` (80×100) | Δ(LFW−P0) | p_Holm(P0) | Δ(LFW−M4) | p_Holm(M4) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| aggregation | 0.695 | 0.7060 ± 0.011 | 0.7142 ± 0.004 | 0.6865 ± 0.002 | 0.7553 ± 0.021 | −0.0195 | 3.5e-07* | −0.0277 | 1.4e-05* |
| **breast_tissue** | 0.370 | 0.2995 ± 0.039 | 0.2882 ± 0.014 | **0.3490 ± 0.020** | 0.3368 ± 0.041 | **+0.0495** | 1.9e-04* | **+0.0608** | 1.4e-05* |
| compound | 0.555 | 0.5343 ± 0.016 | 0.5386 ± 0.003 | 0.5347 ± 0.004 | 0.5351 ± 0.005 | +0.0004 | 0.39 | −0.0039 | 7.5e-04* |
| ecoli | 0.352 | 0.5078 ± 0.086 | 0.3771 ± 0.039 | **0.3988 ± 0.036** | 0.3608 ± 0.031 | −0.1090 | 4.6e-05* | **+0.0217** | 1.4e-02* |
| **flame** | 0.482 | 0.4753 ± 0.014 | 0.4733 ± 0.010 | **0.4880 ± 0.005** | 0.4876 ± 0.002 | **+0.0127** | 8.8e-04* | **+0.0147** | 1.1e-04* |
| glass | 0.183 | 0.1631 ± 0.018 | 0.1748 ± 0.011 | 0.1678 ± 0.016 | 0.1465 ± 0.017 | +0.0047 | 0.17 | −0.0070 | 1.6e-02* |
| **iris** | 0.774 | 0.5488 ± 0.143 | 0.7124 ± 0.016 | **0.8240 ± 0.049** | 0.8062 ± 0.030 | **+0.2752** | 1.2e-05* | **+0.1116** | 1.4e-05* |
| **jain** | 0.575 | 0.5768 ± 0.004 | 0.5853 ± 0.000 | **0.5861 ± 0.006** | 0.5746 ± 0.012 | **+0.0093** | 1.4e-05* | +0.0008 | 0.22 |
| seed | 0.730 | 0.7052 ± 0.002 | 0.7085 ± 0.008 | 0.6811 ± 0.004 | 0.6797 ± 0.003 | −0.0241 | 3.7e-06* | −0.0274 | 6.2e-06* |
| wine | 0.865 | 0.8525 ± 0.013 | 0.8349 ± 0.000 | 0.7866 ± 0.000 | 0.8048 ± 0.008 | −0.0659 | 1.0e-05* | −0.0483 | 4.3e-07* |
| **Trung bình** | **0.5581** | **0.5369** (SD 0.035) | **0.5407** (SD 0.010) | **0.5502** (SD 0.014) | **0.5487** (SD 0.017) | **+0.0133** | — | **+0.0095** | — |

---

## 2. Bảng chi tiết 10 bộ bài báo + 5 CHIỀU NHIỄU (ARI, 10 seed ghép cặp)

| Dataset (+5 nhiễu) | `P0` (80×100) | `M4` (50×60) | **`LFW_M4` (50×60)** | `LFW_P0` (80×100) | Δ(LFW−P0) | p_Holm(P0) | Δ(LFW−M4) | p_Holm(M4) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| aggregation | 0.2098 ± 0.061 | 0.2635 ± 0.078 | 0.2622 ± 0.065 | 0.2146 ± 0.061 | +0.0524 | 0.13 | −0.0013 | 0.92 |
| **breast_tissue** | 0.2358 ± 0.017 | 0.2534 ± 0.032 | **0.3248 ± 0.019** | 0.2236 ± 0.025 | **+0.0890** | 0.0195* | **+0.0714** | 0.0195* |
| **compound** | 0.2858 ± 0.077 | 0.4012 ± 0.058 | **0.4627 ± 0.034** | 0.3852 ± 0.074 | **+0.1770** | 0.0195* | **+0.0615** | 0.0195* |
| **ecoli** | 0.1790 ± 0.086 | 0.2330 ± 0.091 | **0.5654 ± 0.130** | 0.0380 ± 0.000 | **+0.3864** | 0.0195* | **+0.3324** | 0.0195* |
| flame | 0.0286 ± 0.043 | 0.0103 ± 0.032 | 0.0531 ± 0.072 | 0.0885 ± 0.072 | +0.0244 | 0.098 | **+0.0427** | 0.0195* |
| **glass** | 0.0592 ± 0.078 | 0.0833 ± 0.018 | **0.2063 ± 0.024** | 0.2243 ± 0.015 | **+0.1471** | 0.0195* | **+0.1229** | 0.0195* |
| **iris** | 0.4990 ± 0.032 | 0.5593 ± 0.066 | **0.7119 ± 0.087** | 0.7252 ± 0.067 | **+0.2130** | 0.0195* | **+0.1526** | 0.0293* |
| **jain** | 0.1652 ± 0.112 | 0.2149 ± 0.091 | **0.5040 ± 0.031** | 0.3718 ± 0.200 | **+0.3388** | 0.0195* | **+0.2891** | 0.0195* |
| **seed** | 0.5645 ± 0.111 | 0.6677 ± 0.039 | **0.6977 ± 0.016** | 0.6980 ± 0.013 | **+0.1332** | 0.0293* | +0.0300 | 0.13 |
| **wine** | 0.3596 ± 0.004 | 0.5067 ± 0.164 | **0.7801 ± 0.016** | 0.4616 ± 0.163 | **+0.4205** | 0.0195* | **+0.2734** | 0.0195* |
| **Trung bình** | **0.2586** (SD 0.062) | **0.3193** (SD 0.067) | **0.4568** (SD 0.049) | **0.3431** (SD 0.069) | **+0.1982** | **pH=0.0039*** | **+0.1375** | **pH=0.0039*** |

---

## 3. Phát biểu khoa học bảo vệ được trước hội đồng

1. **Giữ nguyên 100% kiến trúc 3 bước `DPC → GA → PFCM`**, chỉ sửa đúng **Khối 3 (khoảng cách PFCM)** thành trọng số thuộc tính cục bộ điều chuẩn kháng ngoại lai (`LFW`, $K \times D$ tham số, không cần nghịch đảo ma trận $D \times D$).
2. **Trên dữ liệu sạch:** cải thiện ổn định về trung bình trên cả ARI (`0.537 → 0.550`), Purity (`0.791 → 0.815`, thắng 8/10 bộ) và AMI (`0.595 → 0.617`, thắng 9/10 bộ), vượt số công bố bài báo trên `iris` (`0.824` vs `0.774`), `flame`, `jain`, `ecoli`, và giảm độ lệch chuẩn 2,5 lần so với `P0` — tuy nhiên **không tuyên bố vượt trội mọi tập sạch theo ARI** vì `wine` và `seed` (cấu trúc gần cầu sạch) giảm nhẹ.
3. **Điểm đột phá đã xác nhận thống kê (`p_Holm = 0.0039` trên cả ARI, Purity, AMI):** Khi dữ liệu có **thuộc tính nhiễu / không liên quan** (mô phỏng bằng +5 chiều nhiễu trên cả 10 bộ bài báo và 3 bộ `dev`) hoặc **cụm dẹt/dài đa không gian con** (Mẫu 1–2), `DP-GA-PFCM` gốc bị sụp mạnh (`ARI: 0.537 → 0.259`), còn `LFW-DP-GA-PFCM` tự hạ trọng số chiều nhiễu nên giữ vững **`0.457`** (**+0.198 ARI**, thắng **10/10 bộ**). Đồng thời nhờ độ điển hình $t_{ik}$ của PFCM, nó tránh hoàn toàn hiện tượng sụp phương sai dưới 10% ngoại lai như `GMM` (`rice +10% out`: `LFW = 0.668` vs `GMM = 0.001`).
