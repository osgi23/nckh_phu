# Tổng hợp toàn bộ thực nghiệm: vòng 1 đến vòng 6

Ngày: 2026-12-21. Nhánh `phuongtt`.

File này tóm tắt và dẫn tới các ghi chú chi tiết. Mọi con số lấy từ các file kết quả đã commit. Kết quả các vòng 3–5 là bản đã sửa lỗi (v2, xem `nghiem_thu_v2.md`).

## 0. Kết luận trong năm dòng

1. **Trong họ DP-GA-PFCM, sửa bộ tối ưu không nâng được ARI.** Vòng 1–2 thử Lamarckian, rào chặn, bộ phân xử, ICL/BIC và nhiều biến thể khác. Không biến thể nào tốt hơn baseline có ý nghĩa; lợi ích chắc chắn duy nhất là phương sai giữa các seed giảm.
2. **Thay biểu diễn thì nâng được.** Phương pháp đề xuất **A_KMGA** chạy GA-PFCM của bài báo trên embedding phổ của đồ thị 7-NN tự điều chỉnh, khởi tạo từ tâm k-means. Nó tốt hơn P0 trên toàn bộ tập mới ở vòng 5 (97 bộ, +0.159 ARI) và vòng 4 (sau khi sửa lỗi).
3. **Hiệu ứng lớn nhất nằm ở miền không lồi.**

   | Vòng | Bộ không lồi | ARI P0 | ARI A_KMGA | Δ |
   |---|---:|---:|---:|---:|
   | 4 | 12 | 0.23 | 0.72 | +0.49 |
   | 5 | 27 | 0.14 | 0.48 | +0.34 |
   | 6 | 40 | 0.20 | 0.77 | +0.57 |

   Cả ba đều đặt trước và đều đạt. Vòng 6 là kiểm định chính; vòng 4–5 là kiểm định phụ, không hiệu chỉnh. Gộp mô tả: 81 bộ, +0.45.
4. **Trên miền lồi, lợi ích nhỏ và không ổn định.**

   | Vòng | Nhóm | Δ | Kết luận |
   |---|---|---:|---|
   | 5 | lồi (70 bộ) | +0.088 | không gây hại |
   | 6 | Gauss + thực | +0.004 | không đạt ngưỡng an toàn −0.02 |
   | 6 | riêng Gauss | −0.010 | |
5. **Phần GA-PFCM không thêm gì so với k-means trên cùng embedding.** Chênh lệch nằm trong ±0.01 ở mọi vòng 3–6. Đóng góp thật là biểu diễn phổ, không phải bộ tối ưu.

**Phát biểu bảo vệ được cho bài báo:** "Nhúng phổ kNN tự điều chỉnh trước DP-GA-PFCM nâng ARI trên dữ liệu không lồi từ khoảng 0.15–0.2 lên khoảng 0.5–0.8. Kết quả được xác nhận trên ba tập mới độc lập. Trên dữ liệu lồi, phương pháp không kém có ý nghĩa ở tập lớn nhất (vòng 5)."

**Không được phát biểu:**
- "Vượt bài báo" trên 10 bộ gốc.
- "Tốt hơn k-means phổ".
- "Tốt hơn Genie".
- "Danh mục chọn bằng DBCV tốt hơn A_KMGA".

## 1. Dòng thời gian

| Vòng | Câu hỏi | Dữ liệu xác nhận (mới) | Kết quả chính (đặt trước) | Ghi chú chi tiết |
|---|---|---|---|---|
| 1a. Tái lập | Tái tạo DP-GA-PFCM có đạt số của bài báo (0.5581)? | 10 bộ của bài báo, 30 seed | Baseline 0.5368. Không khác bài báo có ý nghĩa (p = 0.16), nhưng thấp hơn về con số. | `ket_qua_vuot_bai_bao.md`, `thuc_nghiem_cai_tien.md` |
| 1b. Giai đoạn 2–4 | Thành phần nào của nhánh main giúp? | dev 10 bộ, ablation 2⁵ | Cả 5 yếu tố nằm trong ROPE ±0.01. Lamarckian giảm SD còn khoảng 58%. | `ket_qua_giai_doan_2_4.md` |
| 1c. Giai đoạn 5 | Cấu hình đóng băng trên test | 10 bộ của bài báo | Quy tắc A đạt 0.5586 (≈ bài báo). So với baseline +0.022, p = 0.49, chưa kết luận; phần lớn mức tăng đến từ Iris. | `ket_qua_giai_doan_5_test.md` |
| 1d. UCI | Xác nhận độc lập | 5 bộ UCI | Quy tắc A tăng cùng hướng ở 5/5 bộ (+0.009). Mức giảm SD không được xác nhận. M4 tốt nhất. | `xac_nhan_doc_lap.md` |
| 2 | 12 phương pháp trong họ PFCM (ICL, BIC, dip, M4, …) | held-out 34 bộ | Luật chọn trả về P0. M4 − P0 = +0.028, p = 0.63, 14/14, chưa kết luận. | `vong2_ket_qua.md` |
| 3 | Kernel PFCM và nhúng phổ | 27 bộ | H1 không lồi: SPK_GA +0.471, p = 0.005, **tốt hơn**. H2 lồi: −0.105, chưa kết luận (hỏng ở s1, d31, a2). H3: chưa kết luận. | `vong3_ket_qua.md` |
| 4 | Sửa khởi tạo (A), trọng tài Ncut (B), σ trung vị (C) | 34 bộ (cdc, Gauss, hình tổng hợp) | Lúc đầu chưa kết luận (p Holm 0.071). Sau khi sửa lỗi: HA +0.218 và HB +0.214, p Holm 0.036, **tốt hơn**. SA, SB không gây hại. HC chưa kết luận. | `vong4_ket_qua.md`, `nghiem_thu_v2.md` |
| 5 | Tách thành phần nhỏ (D), trọng tài DBCV (E) | 97 bộ (89 bộ clustering-benchmark + 8 bộ Gauss) | HD +0.159 và HE +0.166, **tốt hơn**. SD, SE không gây hại. Vẫn đạt khi tính theo họ (61 họ). D không kích hoạt lần nào, nên HD chính là A_KMGA. | `vong5_ket_qua.md` |
| Nghiệm thu | Rà lỗi | 27 bộ bị ảnh hưởng, chạy lại | Lỗi điểm trùng trong đồ thị 7-NN, đã sửa. Lựa chọn biến thể không đổi. Bỏ hướng D. | `nghiem_thu_v2.md` |
| Khám phá | Còn dư địa bao nhiêu? | dữ liệu vòng 5 (đã xem) | Oracle của danh mục 0.858 so với A_KMGA 0.758. Chọn hoặc gộp không dùng nhãn chỉ lấy được +0.02–0.03. | `kham_pha_vong6.md` |
| 6 | Không lồi riêng; danh mục PF_DBCV | 62 bộ (40 sinh + 12 Gauss + 10 thực) | H1 +0.570, **tốt hơn** (7/7 họ). H3 PF − P0 **tốt hơn**. H2 PF − A_KMGA chưa kết luận (cận dưới −0.005). An toàn không đạt. | `vong6_ket_qua.md` |

## 2. Phương pháp đề xuất: A_KMGA

1. Chuẩn hóa min-max X.
2. Dựng đồ thị 7-NN tự điều chỉnh (Zelnik-Manor & Perona):
   - Thang cục bộ s_i là khoảng cách tới láng giềng thứ 7 **trong số các điểm khác vị trí**.
   - Ái lực exp(−d²/(s_i s_j)), rồi đối xứng hóa.
3. Lấy embedding NJW gồm k vector riêng đầu, chuẩn hóa theo hàng, rồi chuẩn hóa min-max.
4. Chạy DP-GA-PFCM (`corrected_reference`, quần thể 80 × 100 thế hệ) trên embedding. Neo khởi tạo lấy từ tâm k-means (n_init = 10) thay cho DPC.

Code nằm trong `2_models_code/common/kernel_pfcm.py` và `meta_pfcm.py` (`anchor_init="kmeans"`). Thời gian khoảng 1.6–2 lần P0.

**Cập nhật vòng 7.** Phương pháp được đóng gói thành `SP-DP-GA-PFCM` (`2_models_code/purple_main_model/sp_dp_ga_pfcm.py`), có thêm lưới an toàn:
- Nếu kết quả thiếu cụm, phương pháp trả về PFCM tại tâm k-means. Điều kiện này không dùng nhãn.
- Trên tập xác nhận vòng 4–6, lưới chỉ kích hoạt 2 trên 647 lần chạy (letter) và không đổi kết luận nào. Chi tiết trong `kham_pha_vong7.md`.

## 3. Bằng chứng theo nhóm dữ liệu (ARI, Δ = A_KMGA − P0)

| Nhóm | Vòng 4 (v2) | Vòng 5 (v2) | Vòng 6 | Gộp mô tả 4–6 |
|---|---|---|---|---|
| Không lồi | +0.493, 10/2, p = 0.002 | +0.344, 20/7, p = 0.0002 | +0.570, 36/4, p < 0.0001 | 81 bộ: +0.449 [+0.359, +0.540] |
| Lồi | +0.068, không gây hại | +0.088, không gây hại | +0.004 [−0.046, +0.065], chưa kết luận | 112 bộ: +0.084 [+0.047, +0.122] |
| Tất cả | +0.218, p Holm 0.036 | +0.159, p Holm 0.0001 | +0.369, p < 0.0001 (phụ) | 193 bộ: +0.237 [+0.188, +0.289] |

Cách định nghĩa nhóm:
- Ở vòng 4–5, nhóm không lồi là các bộ có oracle Voronoi < 0.5. Vòng 5 coi g2mg/h2mg luôn là lồi.
- Ở vòng 6, nhóm không lồi là 40 bộ được sinh theo cấu tạo. Nhóm lồi là Gauss cộng dữ liệu thực.

**Mức độ độc lập của nguồn dữ liệu:**

| Vòng | Nguồn | Ghi chú |
|---|---|---|
| 5 | clustering-benchmark (Deric) | Do người khác tạo. Bằng chứng ít thiên lệch nhất. |
| 4 | cdc, Gauss, bộ `synth` | Bộ `synth` do tôi viết. |
| 6 | 40 bộ gen6 | Do tôi viết, sau khi đã biết A_KMGA mạnh ở đâu. |

Con số nên trích dẫn cho miền không lồi là **+0.34 (vòng 5)**. Các vòng 4 và 6 cho số lớn hơn nhưng có khả năng lạc quan.

## 4. Những gì đã thử và không giúp

| Ý tưởng | Vòng | Kết quả |
|---|---|---|
| Các thành phần phía tối ưu: Lamarckian, rào chặn H1, miền tìm kiếm, roulette, D-DPC | 1 | tương đương baseline (ROPE ±0.01) |
| Bộ phân xử gộp cụm bằng dip test (quy tắc A, B) | 1–2 | A: tăng cùng hướng nhưng nhỏ, chưa kết luận. B: hỏng. |
| Chọn mô hình bằng ICL, BIC, silhouette | 2 | chưa kết luận |
| Kernel FCM thuần (KI, KF) | 3 | kém P0 |
| σ theo trung vị (C_MED) | 4 | ngang P0 |
| Trọng tài Ncut (B) | 4 | ngang A, vì Ncut thường chọn lời giải phổ |
| Tách thành phần liên thông nhỏ (D) | 5 | vốn do lỗi; sau khi sửa thì có hại (ring_outliers) |
| Trọng tài DBCV giữa P0 và A (E) | 5 | +0.007 so với A, nhỏ hơn ROPE |
| Danh mục {A_KMGA, Genie, GMM} chọn bằng DBCV | 6 | chưa kết luận so với A; không an toàn trên lồi/thực; không hơn Genie đứng riêng |

## 5. Hạn chế và điểm yếu đã biết

1. **GA không đóng góp.** Trên embedding, A_KMGA − KM_K nằm trong ±0.01 ở mọi vòng: +0.005 (vòng 4), −0.004 (vòng 5), −0.003 (vòng 6). Một người phản biện sẽ hỏi vì sao không dùng thẳng spectral clustering. Câu trả lời trung thực: A_KMGA là cách đưa PFCM vào khung phổ, và cho ARI tương đương spectral clustering chuẩn.
2. **Mất cụm khi các cụm chồng lấn (không phải do k lớn).** Trên dữ liệu đã xem, A_KMGA giữ đủ k cụm ở mọi bộ k lớn tách rời (a1 k = 20, d31 k = 31, a2 k = 35, fourty k = 40). Nó chỉ mất cụm ở hai bộ có cụm chồng lấn:
   - letter (k = 26, vòng 6): còn khoảng 12 cụm, ARI 0.016 so với 0.166 của KM_K;
   - worms_2 (k = 35): còn 28–30 cụm.
   (Đính chính: bản đầu ghi "a1 (k = 20, vòng 3)" là ví dụ; ca hỏng đó thuộc SPK_GA khởi tạo DPC, không phải A_KMGA.)
3. **Gauss chồng lấn.** Nhúng phổ mất một ít thông tin: −0.01 ở vòng 6.
4. **Dữ liệu thực có oracle thấp.** Không phương pháp nào ổn định. heart-statlog: P0 0.33, A_KMGA −0.01.
5. **Genie là baseline mạnh ngoài họ PFCM.**
   - Trên hình tách sạch (gen6) Genie gần như hoàn hảo (0.967), hơn A_KMGA.
   - Trên clustering-benchmark (khám phá) và trên Gauss hoặc dữ liệu thực, Genie kém A_KMGA.
   - Bài báo cần báo cáo Genie.
6. **Bộ phân xử không nhãn.** DBCV, Ncut và dip test đều có ca chọn sai có hệ thống. Chưa có trọng tài nào thu được phần dư địa oracle (khoảng +0.10).
7. **Quy trình.** Lỗi điểm trùng được phát hiện nhờ xem kết quả, nên kết luận mới của vòng 4 không còn thuần đặt trước (`nghiem_thu_v2.md` mục 3). Vòng 5 gần như không bị ảnh hưởng.

## 6. Đính chính đã ghi trong các vòng

| Đính chính | Ghi ở đâu |
|---|---|
| Lỗi điểm trùng trong đồ thị 7-NN (commit c57b790). Chẩn đoán "đảo ngoại lai" ở vòng 4 là sai. | hộp đính chính ở `vong4_ket_qua.md` và `vong5_ket_qua.md` |
| Vòng 3: "k ≤ 15" sai (a1 có k = 20). | `vong3_ket_qua.md` |
| Vòng 6: số "+0.49" gán cho vòng 5 là sai. Số đúng là +0.344; +0.49 là của vòng 4. | `vong6_ket_qua.md` |
| Tổng hợp và vòng 6: "A_KMGA hỏng khi k lớn" sai. A_KMGA chỉ mất cụm khi cụm chồng lấn (letter, worms_2); ca a1 thuộc SPK_GA. | mục 5 ở trên, `vong6_ket_qua.md` |

## 7. Việc nên làm tiếp (chưa kiểm định)

1. **Chống mất cụm.** Dùng các tùy chọn không nhãn sẵn có của `fit_meta` (sửa cụm rỗng sau bước cuối, phạt thiếu cụm trong fitness). Cần khai báo trước và một tập mới có nhiều cụm chồng lấn.
2. **So với spectral clustering và Genie một cách chính thức** trên tập do người khác tạo, để định vị A_KMGA trung thực trong bài báo.
3. **Chọn k-NN (5, 7, 15) không dùng nhãn**, ví dụ bằng eigengap. Khám phá vòng 6 cho thấy KMK5 ngang A_KMGA, nên dư địa ở đây có lẽ nhỏ.
4. **Viết bài báo theo luận điểm ở mục 0**, với vòng 5 là bằng chứng chính, các vòng 4 và 6 là bằng chứng phụ.

## 8. Chỉ mục file

- **Khai báo trước:**
  - `khai_bao_truoc_giai_doan_2_4.md`
  - `vong2_tong_quan_va_khai_bao.md`
  - `vong3_kernel_khai_bao.md`
  - `vong4_khai_bao.md`, `vong5_khai_bao.md`, `vong6_khai_bao.md`
- **Kết quả:**
  - `ket_qua_giai_doan_2_4.md`, `ket_qua_giai_doan_5_test.md`, `xac_nhan_doc_lap.md`
  - `vong2_ket_qua.md` đến `vong6_ket_qua.md`
  - `nghiem_thu_v2.md`, `kham_pha_vong6.md`
- **Dữ liệu thô và bảng:** `data/ablation/` (`vong*_*.jsonl`, `*_ari.md`, `*_ami.md`, `*_v2.*`, `vong6_pool.md`).
- **Script:** `scripts/` (`vong{3,4,5,6}_compare.py`, `analyze_vong{3,4,5,6}.py`, `arff_load.py`, `audit_duplicates.py`).
- **Dữ liệu ngoài (không chép vào repo):**
  - clustering-data-v1 (Gagolewski, AGPL), commit 1f18701.
  - clustering-benchmark (Deric), commit fc7aba7.

## Cập nhật sau vòng 6

- So trực tiếp với main: [so_sanh_main_va_phuongtt.md](so_sanh_main_va_phuongtt.md).
- Vòng 8, bộ chọn học từ bộ dữ liệu khác và giới hạn của mốc 99%: [vong8_ket_qua.md](vong8_ket_qua.md).
- Vòng 9, 21 bộ dữ liệu thực mới, hai kiểm định chính không đạt: [vong9_ket_qua.md](vong9_ket_qua.md).
- Vòng 10, GA với fitness học được, 160 bộ mô phỏng mới, cả ba kiểm định chính đạt nhưng GA không hơn tìm ngẫu nhiên: [vong10_ket_qua.md](vong10_ket_qua.md).
- Vòng 11, vai trò riêng của GA, 160 bộ mới có đặc trưng nhiễu: GA hơn tìm ngẫu nhiên và leo đồi, chưa hơn sparse k-means và GMM, kém trên bộ của bài báo: [vong11_ket_qua.md](vong11_ket_qua.md).
- Vòng 12, một GA hợp nhất LFW (main), nhúng phổ (phuongtt) và trọng số đặc trưng, 160 bộ mới: hơn LFW, SP, sparse k-means, GMM; GA không hơn tìm ngẫu nhiên: [vong12_ket_qua.md](vong12_ket_qua.md).
- Vòng 13: GA hơn tìm ngẫu nhiên khi nhiều cột nhiễu và không có gợi ý; bước PFCM tương đương FCM và gán cứng: [vong13_ket_qua.md](vong13_ket_qua.md).
- Vòng 14: hơn PoAC và TPOT-Clustering khi K cho trước, nhưng hai mốc này kém k-means; mốc mạnh nhất là GMM đường chéo: [vong14_ket_qua.md](vong14_ket_qua.md).
- Vòng 15: điều kiện GA có ích lặp lại trên ba nhóm dữ liệu mới; hơn GMM đường chéo và sparse k-means khi gộp, kém GMM trên cụm Gauss chồng lấn không nhiễu: [vong15_ket_qua.md](vong15_ket_qua.md).
- Dàn ý bài báo, kèm các thí nghiệm còn thiếu: [de_cuong_bai_bao_v2.md](de_cuong_bai_bao_v2.md).
