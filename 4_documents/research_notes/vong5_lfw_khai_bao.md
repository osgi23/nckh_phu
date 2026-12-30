# Vòng 5: LFW-DP-GA-PFCM (Trọng số thuộc tính cục bộ kháng ngoại lai) — Khai báo trước

Ngày: 2026-12-30. Tài liệu này và cấu hình đóng băng (`2_models_code/configs/lfw_sd_mga_pfcm.json`) được commit **trước** khi chạy bất kỳ lần thử nào trên 10 bộ dữ liệu kiểm tra (`10_datasets_bai_bao`) của bài báo Kuo et al. (2023).

## 1. Động lực và phạm vi thay đổi

Các vòng 1–4 cho thấy:
- Sửa Khối 1 (DPC) và Khối 2 (GA) trong không gian Euclid (`M4` / Lamarckian) giúp giảm mạnh phương sai (SD giảm 2–3 lần) nhưng chạm trần hình học cầu về ARI trung bình.
- Nhúng phổ (Vòng 3–4) cải thiện cụm không lồi (+0.49 ARI) nhưng thay đổi mạnh cấu trúc mô hình gốc (thêm đồ thị 7-NN, bỏ DPC) và phần GA+PFCM chỉ thêm +0.005 so với k-means.

**Hướng Vòng 5 (`LFW-DP-GA-PFCM`):** giữ nguyên 100% khung 3 bước `DPC → GA → PFCM`, chỉ thay đổi **duy nhất công thức khoảng cách ở Khối 3 (PFCM)** từ Euclid cầu sang khoảng cách đường chéo cục bộ có điều chuẩn co rút (Regularized Diagonal-Mahalanobis / Local Feature-Weighted):

$$\sigma_{kj}^2 = \frac{\sum_{i=1}^N W_{ik}(x_{ij} - v_{kj})^2}{\sum_{i=1}^N W_{ik}}, \quad \tilde{\sigma}_{kj}^2 = (1 - \gamma_{\text{cov}})\sigma_{kj}^2 + \gamma_{\text{cov}}\bar{\sigma}_k^2$$

$$a_{kj} = \frac{(\prod_{m=1}^D \tilde{\sigma}_{km}^2)^{1/D}}{\tilde{\sigma}_{kj}^2}, \quad D_{ik}^{(A)} = \sum_{j=1}^D a_{kj}(x_{ij} - v_{kj})^2$$

với $W_{ik} = a u_{ik}^w + b t_{ik}^\eta$ tận dụng chính độ điển hình $t_{ik}$ của PFCM để bảo vệ phương sai cụm khỏi điểm ngoại lai, và ràng buộc số điều kiện `max_cond = 50.0` tránh suy biến.

## 2. Chốt cấu hình trên tập `dev` (không rò rỉ nhãn tập `test`)

Sàng lọc trên 3 mẫu kiểm soát và 9 kịch bản tập `dev` (`rice`, `wifi`, `pima` × sạch / +5 chiều nhiễu / +10% ngoại lai; `data/lfw_dev_eval.jsonl`, 300 lượt chạy):
- `LFW_M4_r15` (`cov_reg = 0.15, max_cond = 50.0`) thắng cả `P0_Euc` lẫn `M4_Euc` trên **9/9 kịch bản `dev`**, thắng `GMM` trên 8/9 kịch bản, và giữ ổn định dưới cả nhiễu chiều lẫn ngoại lai.
- Do đó nhánh chính đóng băng là **`lfw_m4`** (`configs/lfw_sd_mga_pfcm.json`, ngân sách `50 × 60` khớp đúng `M4`).

## 3. Thiết kế kiểm định trên 10 bộ của bài báo

- **Tập dữ liệu:** toàn bộ 10 bộ chuẩn trong `1_datasets/10_datasets_bai_bao/` (`iris`, `flame`, `jain`, `wine`, `glass`, `ecoli`, `compound`, `seed`, `breast_tissue`, `aggregation`).
- **30 seed ghép cặp cố định:** `SeedSequence([2026, table1_order, run])`, `run = 0..29` — trùng khớp từng bit với `test_frozen.py` và `final_test.py`.
- **Các nhánh chạy song song trên cùng 30 seed:**
  1. `p0`: `corrected_reference.json` (`80 × 100`, Euclidean — baseline tái hiện bài báo).
  2. `m4`: `main_sd_mga_pfcm.json` (`50 × 60`, Euclidean — bản ổn định trên `main`).
  3. **`lfw_m4` (nhánh chính đóng băng):** `lfw_sd_mga_pfcm.json` (`50 × 60`, `diag_mahalanobis`, `cov_reg = 0.15`, `max_cond = 50.0`).
  4. `lfw_p0` (đối chứng tách riêng hiệu ứng LFW trên nền P0): `corrected_reference.json` + `diag_mahalanobis` (`80 × 100`, `cov_reg = 0.15`, `max_cond = 50.0`).

- **Kiểm định ứng suất kháng chiều nhiễu (phụ, tách bạch):** chạy cùng 4 nhánh trên 10 bộ bài báo cộng thêm **5 chiều nhiễu đồng đều $U(0, 1)$** (10 seed ghép cặp, `SeedSequence([2026, 9000 + table1_order, run])`), lưu riêng file `vong5_lfw_noise5.jsonl`.

## 4. Quy tắc kết luận đặt trước

- **Metric chính:** **ARI**. Metric phụ: **Purity**, **AMI**, **NMI**, **SD giữa 30 seed**.
- **Giả thuyết chính (trên 10 bộ sạch, 30 seed, hiệu chỉnh Holm qua 2 so sánh):**
  - `H1a`: `lfw_m4 − p0` (Wilcoxon ghép cặp 2 phía ở mức dataset, $n = 10$, kèm KTC bootstrap 95%).
  - `H1b`: `lfw_m4 − m4` (đóng góp riêng của LFW trên nền M4 ở cùng ngân sách `50 × 60`).
  - Kết luận "tốt hơn có ý nghĩa" khi `p_Holm < 0.05` và cận dưới KTC > 0; "kém hơn" khi `p_Holm < 0.05` và cận trên KTC < 0; còn lại ghi trung thực là "chưa kết luận ở mức dataset" kèm phân tích từng dataset (Wilcoxon 30 seed ghép cặp, hiệu chỉnh Holm qua 10 bộ).
- **Giả thuyết phụ `H2` (ứng suất +5 chiều nhiễu trên 10 bộ bài báo):** `lfw_m4 − p0` và `lfw_m4 − m4` (Wilcoxon 2 phía mức dataset, $n = 10$, hiệu chỉnh Holm qua 2 so sánh).
- **Mọi kết quả âm hoặc bộ giảm điểm đều được báo cáo đầy đủ**, không chỉnh sửa `cov_reg` sau khi đã nhìn kết quả test.
