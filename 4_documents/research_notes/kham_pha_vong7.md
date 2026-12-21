# Khám phá trước vòng 7: biến điểm yếu thành ưu điểm

Ngày: 2026-12-21. **Đây là khám phá trên dữ liệu đã xem**: toàn bộ 254 bộ của vòng 4–6, seed 1. Kết quả chỉ để định hướng, không phải bằng chứng.

**Script:**
- `scripts/explore_vong7.py`: phát hiện nhiễu, độ bất định, và chế độ `collapse` cho các biến thể chống mất cụm.
- `scripts/explore_vong7_graph.py`: các cách dựng đồ thị.
- `scripts/explore_vong7_wcap.py`: chặn hệ số mờ w trên letter và worms_2. Kết quả ghi tay trong bảng mục 2.

**Dữ liệu trong `data/ablation/`:**
- `kham_pha_vong7.jsonl`
- `kham_pha_vong7_collapse.jsonl`
- `kham_pha_vong7_graph.jsonl`

**Sự cố khi chạy.** Lượt đầu rất chậm, vì 4 worker mỗi cái mở nhiều luồng BLAS và tranh nhau 4 lõi CPU. Tôi đã dừng lượt chạy của chính mình, giới hạn mỗi worker 1 luồng (`OMP_NUM_THREADS=1`), rồi chạy tiếp từ chỗ dừng. Kết quả không đổi, chỉ nhanh hơn khoảng 10 lần.

## Tóm tắt

| Hướng | Ý tưởng | Kết quả khám phá | Có thành ưu điểm không? |
|---|---|---|---|
| 1a. Phát hiện nhiễu | Dùng độ điển hình của PFCM | Biến thể PFCM tốt nhất đạt AUROC 0.81; kNN đạt 0.91, LOF và GLOSH đạt 0.89 | **Không.** Kém các bộ dò đơn giản. |
| 1b. Độ bất định | Dùng độ thuộc mờ | AUROC 0.762; tỉ số khoảng cách của k-means đạt 0.759 | **Không.** Ngang k-means. |
| 2. Mất cụm | Sửa cụm rỗng, phạt thiếu cụm, chặn w | Các tùy chọn có sẵn không sửa được; chặn w chỉ sửa được letter | **Không**, trừ một lưới an toàn đơn giản |
| 3–4. Dựng đồ thị | k-NN 5/10/15, mutual reachability, mutual kNN | Tốt nhất là G10: +0.008 so với G7, nhỏ hơn ROPE 0.01 | **Không có đòn bẩy lớn** |

Kết luận: không điểm yếu nào được biến thành ưu điểm có ý nghĩa. Vì vậy tôi **không khai báo vòng xác nhận cho các ý tưởng này**.

## 1a. Phát hiện nhiễu: 39 bộ đã xem có nhãn nhiễu

Các bộ này gồm 20 bộ gen6 lẻ, cdc, graves, chameleon, hdbscan, 5 bộ clustering-benchmark và 2 bộ synth. Tỉ lệ nhiễu trung bình là 7.5%.

| Điểm nhiễu | Mô tả | AUROC TB | AUROC trung vị | AP TB |
|---|---|---:|---:|---:|
| TYP | 1 − độ điển hình cực đại của A_KMGA, tính trên embedding đã chuẩn hóa hàng | 0.614 | 0.561 | 0.230 |
| TYP_U | độ điển hình PFCM tại phân hoạch của A_KMGA, tính trên vector riêng chưa chuẩn hóa | 0.700 | 0.703 | 0.306 |
| TYP_D | như TYP_U, nhưng trên [embedding, log khoảng cách kNN] | 0.809 | 0.795 | 0.461 |
| TYP0 | độ điển hình của P0, tính trên X | 0.741 | 0.720 | 0.401 |
| LEV | 1 / chuẩn của hàng vector riêng chưa chuẩn hóa | 0.791 | 0.805 | 0.509 |
| **KNN** | khoảng cách tới láng giềng thứ 7 | **0.906** | **0.928** | **0.742** |
| LOF | 20 láng giềng | 0.890 | 0.908 | 0.695 |
| GLOSH | hdbscan | 0.891 | 0.904 | 0.704 |
| GMMLL | − log-likelihood của GMM | 0.773 | 0.767 | 0.515 |

**Đọc kết quả:**
- Chuẩn hóa hàng của NJW đưa mọi điểm lên mặt cầu đơn vị, nên điểm nhiễu không còn xa tâm cụm. Đó là lý do TYP chỉ đạt 0.61.
- Đưa mật độ vào (TYP_D) cải thiện lên 0.81, nhưng phần lớn tín hiệu khi đó đến từ khoảng cách kNN. Mà riêng khoảng cách kNN đã đạt 0.91.
- Ca duy nhất độ điển hình thắng là graves/zigzag_outliers: TYP đạt 1.00, KNN chỉ 0.03. Ở bộ này các điểm ngoại lai tụ thành cụm nhỏ dày. Tuy vậy LOF cũng đạt 0.99, nên đây không phải ưu điểm riêng của PFCM.

## 1b. Độ bất định: điểm bị phân sai, 161 bộ có lỗi phân cụm

| Điểm bất định | AUROC TB | AUROC trung vị |
|---|---:|---:|
| 1 − độ thuộc cực đại (A_KMGA) | 0.762 | 0.797 |
| tỉ số d1/d2 tới tâm A_KMGA | 0.765 | 0.798 |
| 1 − độ điển hình cực đại (A_KMGA) | 0.749 | 0.779 |
| tỉ số d1/d2 của KM_K | 0.759 | 0.785 |
| 1 − hậu nghiệm GMM trên X | 0.679 | 0.643 |

Độ thuộc FCM là hàm đơn điệu của tỉ số khoảng cách tới các tâm. Vì vậy nó không mang thông tin gì hơn biên của k-means, và số liệu xác nhận điều đó.

## 2. Mất cụm: 31 bộ đã xem có k ≥ 8

A_KMGA chỉ mất cụm ở 2 bộ:

| Bộ | k | A_KMGA (ARI / số cụm) | K_GUARD | K_PEN | K_REP | chặn w ≤ 2 | chặn w ≤ 1.5 | KM_K |
|---|---:|---|---|---|---|---|---|---:|
| real/letter | 26 | 0.010 / 4 | 0.008 / 13 | 0.007 / 5 | 0.030 / 26 | 0.168 / 26 | 0.173 / 26 | 0.166 |
| sipu/worms_2 | 35 | 0.259 / 28 | 0.052 / 23 | 0.052 / 23 | 0.052 / 23 | 0.175 / 22 | 0.227 / 19 | 0.327 |

Ghi chú:
- Ở 29 bộ còn lại, cả ba biến thể K_* đều trùng với A_KMGA, sai khác không quá 0.001.
- Ở letter, GA chọn w = 3.3, nên chặn w sửa được. Ở worms_2, cụm vẫn mất dù w nhỏ: các tâm trùng nhau trên embedding, không phải do hệ số mờ.
- Cách duy nhất cải thiện được ở cả hai bộ là **lưới an toàn**: nếu A_KMGA trả về ít hơn k cụm thì dùng KM_K. Điều kiện này không dùng nhãn. Nhưng nó chỉ sửa một ca hiếm, không tạo ra ưu điểm.

## 3–4. Dựng đồ thị, proxy k-means trên embedding

| Nhóm | số bộ | G5 | G7 (hiện tại) | G10 | G15 | MR7 | MUT7 |
|---|---:|---:|---:|---:|---:|---:|---:|
| tất cả | 254 | 0.714 | 0.761 | **0.769** | 0.759 | 0.756 | 0.578 |
| gen6 | 40 | 0.610 | 0.763 | **0.791** | 0.775 | 0.741 | 0.602 |
| clustering-benchmark | 89 | 0.762 | 0.769 | 0.769 | 0.759 | **0.770** | 0.701 |
| Gauss | 32 | 0.783 | 0.790 | 0.794 | **0.799** | 0.789 | 0.154 |
| thực | 10 | 0.368 | 0.350 | **0.386** | 0.380 | 0.346 | 0.254 |

So với G7 trên 254 bộ:

| Đồ thị | Δ | thắng/thua (ngưỡng 0.01) | p |
|---|---:|---:|---:|
| G10 | +0.008 | 57/29 | 0.008 |
| G15 | −0.002 | | |
| MR7 | −0.005 | | 0.59 |
| MUT7 | −0.183 | | |

- Oracle chọn đồ thị tốt nhất cho từng bộ đạt 0.811, tức +0.05 so với G7. Nhưng các vòng trước đã cho thấy chọn không dùng nhãn không lấy được phần đó.
- Mutual reachability không thu hẹp được khoảng cách với Genie trên gen6.

## Đề xuất

1. **Không chạy vòng xác nhận cho 1a, 1b, 3–4.** Khám phá không cho thấy hiệu ứng nào đáng xác nhận.
2. **Có thể thêm vào A_KMGA hai chi tiết kỹ thuật**, khai báo rõ là chi tiết chứ không phải đóng góp:
   - lưới an toàn KM_K khi mất cụm;
   - k-NN = 10 thay vì 7. Mức +0.008 nhỏ hơn ROPE, nên không bắt buộc.
3. **Với bài báo:** đóng góp vẫn là biểu diễn phổ cho họ PFCM. Các thuộc tính "riêng" của PFCM (độ điển hình, độ thuộc mờ) không cho lợi thế đo được so với công cụ đơn giản trên các bộ này. Kết quả âm này nên được báo cáo.

## Bổ sung (sau khi chốt): lưới an toàn đã được thêm

Theo quyết định sau khám phá, lưới an toàn được đưa vào phương pháp đề xuất.

**Code:**
- `2_models_code/common/meta_pfcm.py`: thêm `collapse_fallback`, tùy chọn `collapse_fallback`, mặc định tắt.
- `2_models_code/purple_main_model/sp_dp_ga_pfcm.py`: phương pháp đăng ký `SP-DP-GA-PFCM`. Đây là A_KMGA cộng lưới an toàn.

**Test:**
- `tests/test_collapse_fallback.py`: 4 test.
- `tests/test_sp_dp_ga_pfcm.py`: 2 test. Một test kiểm tra SP-DP-GA-PFCM trùng pipeline A_KMGA của các script.
- Toàn bộ 60 test đều qua (1 test bỏ qua là có sẵn từ trước).

**Kiểm tra trực tiếp, seed 1:**

| Bộ | A_KMGA | Có lưới an toàn | Ghi chú |
|---|---|---|---|
| letter | 0.010 (4 cụm) | 0.166 (26 cụm) | phân hoạch trùng tuyệt đối KM_K |
| worms_2 | 0.259 (28 cụm) | 0.327 (35 cụm) | phân hoạch trùng tuyệt đối KM_K |
| a1 | 0.946 | 0.946 | không kích hoạt |

**Ảnh hưởng hậu kiểm lên tập xác nhận vòng 4–6** (`data/ablation/vong7_fallback_hau_kiem.md`, script `scripts/analyze_vong7_fallback.py`):
- Lưới chỉ kích hoạt **2 trên 647 lần chạy**, cả hai ở real/letter (vòng 6).
- A_KMGA − P0 trên 62 bộ của vòng 6: +0.3693 → +0.3709. Nhóm lồi + thực: +0.0037 → +0.0083.
- Vòng 4 và vòng 5 không đổi.
- **Không kết luận nào của các vòng trước thay đổi.**
- Vì lưới an toàn được thêm sau khi xem kết quả, phần này chỉ là mô tả, không phải kiểm định mới.
