# Vòng 6: kết quả

Ngày: 2026-12-21. Khai báo trước: `vong6_khai_bao.md` (commit d217d61, push trước khi chạy).

Dữ liệu và bảng đầy đủ:
- `data/ablation/vong6_fresh.jsonl`: 62 bộ × 3 seed = 186 lần chạy, không lần nào lỗi.
- `data/ablation/vong6_fresh_ari.md` và `vong6_fresh_ami.md`.
- `data/ablation/vong6_pool.md`.

## Tóm tắt

| Giả thuyết | Kết quả |
|---|---|
| **H1** (A_KMGA − P0, 40 bộ không lồi mới) | **Tốt hơn.** ARI 0.195 → 0.765: +0.570, KTC [+0.457, +0.682], p Holm < 0.0001. Thắng 35, hòa 1, thua 4. r = +0.96. Thắng ở cả 7 họ sinh (p = 0.016). AMI cho cùng kết luận: 39 thắng, 0 thua. |
| **H3** (PF_DBCV − P0, 62 bộ) | **Tốt hơn.** +0.441, KTC [+0.322, +0.557]. |
| **H2** (PF_DBCV − A_KMGA, 62 bộ) | **Chưa kết luận.** Δ = +0.071 và p Holm = 0.013, nhưng cận dưới KTC là −0.005 < 0. Quy tắc đặt trước đòi cả hai điều kiện, nên không được gọi là "tốt hơn". AMI cũng vậy: KTC [−0.013, +0.120]. |
| **An toàn** (22 bộ lồi + thực) | **Không so sánh nào đạt "không gây hại".** Cận dưới của S1, S2, S3 lần lượt là −0.147, −0.046, −0.158. Không có so sánh nào bị kết luận "gây hại" (p > 0.5 cả ba). |
| **Ngoài dự kiến** | Genie (GEN) đứng riêng đạt ARI cao nhất trên suite này: 0.806 trên cả 62 bộ, 0.967 trên 40 bộ không lồi. Mức này hơn cả PF_DBCV (0.787) và A_KMGA (0.716). Xem mục 3. |

**Kết luận đề xuất.**
- A_KMGA vẫn là phương pháp chính thuộc họ PFCM.
- Khẳng định mạnh nhất có được là H1: trên miền không lồi, A_KMGA nâng ARI của DP-GA-PFCM từ khoảng 0.2 lên khoảng 0.77.
- **Không đề xuất danh mục PF_DBCV:** H2 không đạt, an toàn không đạt, và nó thua chính Genie đứng riêng.

## 1. Miền không lồi (mục tiêu 1)

### Kiểm định và cỡ hiệu ứng

| | ARI | AMI |
|---|---|---|
| P0 → A_KMGA | 0.195 → 0.765 (+293%) | 0.205 → 0.809 (+295%) |
| Δ, KTC 95% | +0.570 [+0.457, +0.682] | +0.604 [+0.504, +0.704] |
| trung vị Δ | +0.551 | +0.630 |
| thắng/hòa/thua (ROPE ±0.01) | 35/1/4 | 39/1/0 |
| rank-biserial r | +0.96 | +1.00 |
| theo họ (7 họ) | 7/0, p = 0.016 | 7/0, p = 0.016 |
| O1, oracle < 0.5 trên cả 62 bộ (35 bộ) | 0.071 → 0.653, 31/1/3 | 0.081 → 0.689 |

### Theo họ sinh, ARI

| Họ | P0 | A_KMGA | KM_K | GEN | GMM | PF_DBCV |
|---|---:|---:|---:|---:|---:|---:|
| arcs | 0.613 | 0.691 | 0.723 | 0.999 | 0.450 | 0.999 |
| bands | 0.136 | 0.740 | 0.748 | 1.000 | 0.137 | 0.834 |
| embedded | 0.094 | 0.781 | 0.791 | 1.000 | 0.109 | 0.532 |
| mixed | 0.377 | 0.739 | 0.684 | 0.916 | 0.363 | 0.952 |
| rings | 0.000 | 0.856 | 0.863 | 0.966 | 0.015 | 0.966 |
| shapes3d | 0.076 | 0.932 | 0.937 | 0.876 | 0.140 | 0.991 |
| spirals | 0.032 | 0.647 | 0.642 | 1.000 | 0.058 | 1.000 |

- A_KMGA hơn P0 ở cả 7 họ.
- **Chỗ yếu của A_KMGA:**
  - arcs: 2 thắng, 1 hòa, 3 thua. Phỏng đoán (hậu kiểm, chưa kiểm tra): các trăng lồng nhau đủ gần để đồ thị 7-NN nối sang trăng bên cạnh.
  - Một số xoắn ốc nhiều vòng: spirals_13 đạt 0.16, spirals_17 đạt 0.25.
  - Đây là các chỗ đồ thị 7-NN nối nhầm giữa hai lớp, hoặc embedding NJW với k vector riêng không tách được.
- Bốn bộ A_KMGA thua P0 đều thuộc họ arcs hoặc mixed (arcs_00, arcs_03, arcs_05, mixed_29), và đều thua nhẹ: từ −0.01 đến −0.17.

### Gộp mô tả qua các vòng 4–6 (không phải kiểm định mới)

Mỗi bộ ở đây đã được dùng để xác nhận trong vòng của nó, nên p chỉ để mô tả.

| Nhóm | số bộ | Δ ARI | KTC 95% | thắng/hòa/thua | tương đối | r |
|---|---:|---:|---|---:|---:|---:|
| không lồi (oracle < 0.5 hoặc gen6) | 81 | +0.449 | [+0.359, +0.540] | 60/10/11 | +287% | +0.85 |
| lồi | 112 | +0.084 | [+0.047, +0.122] | 39/46/27 | +11% | +0.30 |
| tất cả | 193 | +0.237 | [+0.188, +0.289] | 99/56/38 | +46% | +0.60 |

Qua ba tập xác nhận độc lập do ba nguồn khác nhau tạo, hiệu ứng trên miền không lồi luôn lớn và cùng chiều:
- vòng 4: cdc và các hình tổng hợp;
- vòng 5: clustering-benchmark của người khác;
- vòng 6: bộ sinh của tôi.

**Hạn chế đã khai báo.** Vòng 6 dùng bộ sinh do tôi viết, nên con số +0.57 của riêng vòng này có thể lạc quan. Con số dựa trên dữ liệu của người khác là vòng 5 (clustering-benchmark): +0.344 trên 27 bộ không lồi, KTC [+0.203, +0.493], 20/7 (bảng `vong5_fresh_ari_v2.md`, dòng ND). (Đính chính: bản đầu của file này ghi "khoảng +0.49"; đó là số của vòng 4, nơi phần lớn bộ không lồi cũng do tôi sinh.)

## 2. Danh mục PF_DBCV (mục tiêu 2)

### So sánh chính và an toàn, ARI

| | Δ | KTC 95% | kết luận |
|---|---:|---|---|
| H2: PF_DBCV − A_KMGA, tất cả | +0.071 | [−0.005, +0.147] | chưa kết luận |
| N2: PF_DBCV − A_KMGA, không lồi | +0.138 | [+0.031, +0.237] | tốt hơn (phụ, không hiệu chỉnh) |
| S1: PF_DBCV − A_KMGA, lồi + thực | −0.050 | [−0.147, +0.020] | chưa kết luận |
| P-GEN: PF_DBCV − GEN, tất cả | −0.018 | [−0.092, +0.055] | chưa kết luận |
| P-GMM: PF_DBCV − GMM, tất cả | +0.462 | [+0.355, +0.568] | tốt hơn |

### Tỉ lệ chọn

| Nhóm | A_KMGA | GEN | GMM |
|---|---:|---:|---:|
| không lồi | 37% | 56% | 8% |
| Gauss | 58% | 8% | 33% |
| thực | 43% | 20% | 37% |

- Trần của bộ chọn (thành viên tốt nhất trên mỗi bộ) là 0.876; PF_DBCV đạt 0.787.
- **DBCV chọn sai khá nhiều. Các ca nặng nhất đều là chọn GMM với ARI ≈ 0:**
  - embedded_37 và embedded_39: DBCV của GMM là 0.48–0.55, trong khi lời giải đúng (ARI 1.0) chỉ được 0.16.
  - bands_18.
  - h2mg_8_40 và h2mg_32_40.
  - Vậy DBCV không phải trọng tài đáng tin trên dữ liệu có chiều nhiễu, hoặc khi hai cụm Gauss chồng lấn.
- Trên Gauss và dữ liệu thực, danh mục thường kém A_KMGA. Đó là lý do S1 không đạt.

## 3. Ngoài dự kiến: Genie đứng riêng thắng trên suite này

| | không lồi (40) | Gauss (12) | thực (10) | tất cả (62) |
|---|---:|---:|---:|---:|
| GEN | **0.967** | 0.727 | 0.256 | **0.806** |
| A_KMGA | 0.765 | **0.870** | 0.335 | 0.716 |
| PF_DBCV | 0.903 | 0.759 | **0.359** | 0.787 |
| P0 | 0.195 | 0.880 | 0.314 | 0.347 |

- Trên 40 bộ gen6, Genie gần như hoàn hảo: 35 trên 40 bộ đạt ARI ≥ 0.995.
- **Giải thích (hậu kiểm, chưa kiểm định).** Bộ sinh dùng lấy mẫu loại bỏ: hai lớp phải cách nhau ít nhất 2 × độ lệch chuẩn nhiễu, và không có cầu nối giữa các lớp. Đó là điều kiện lý tưởng cho phương pháp liên kết dựa trên cây khung nhỏ nhất như Genie.
- Trên dữ liệu của người khác, Genie yếu hơn:
  - Vòng 5 (khám phá, seed 1): GEN 0.715, A_KMGA 0.758.
  - Gauss chồng lấn ở đây: 0.727, so với 0.870 của A_KMGA.
  - Dữ liệu thực ở đây: 0.256, so với 0.335.
- Vậy hạn chế đã khai báo ("suite thuận lợi") có thật, và nó có lợi cho Genie nhiều hơn cho A_KMGA.
- Hệ quả cho bài báo: Genie phải có mặt như một baseline mạnh ngoài họ PFCM, và cần báo cáo trung thực rằng nó thắng trên hình dạng tách sạch.

## 4. Các điểm khác

- **G1: Gauss.** A_KMGA kém P0 một chút có ý nghĩa: −0.010, KTC [−0.018, −0.003], p = 0.031, không hiệu chỉnh. Cỡ hiệu ứng nhỏ: 0 thắng, 8 hòa, 4 thua. Nó khớp với vòng 5 (D_1 − KM_K = −0.005): nhúng phổ làm mất một ít thông tin khi cụm đã là Gauss.
- **Dữ liệu thực (R1).** +0.020, chưa kết luận. Chênh lệch theo bộ lớn:
  - thy: +0.48.
  - zoo: +0.09.
  - heart-statlog: −0.34. P0 đạt 0.33, A_KMGA đạt −0.01.
  - balance-scale: −0.09.
  - Nhiều bộ thực có oracle thấp, tức là nhãn không ứng với cấu trúc hình học, nên chọn phương pháp nào cũng gần như ngẫu nhiên.
- **letter (k = 26).** A_KMGA đạt 0.016, KM_K trên cùng embedding đạt 0.166. A_KMGA chỉ giữ được khoảng 12/26 cụm. (Đính chính: bản đầu gán việc này cho "k lớn" như a1 ở vòng 3; thực ra A_KMGA giữ đủ cụm ở a1, d31, a2, fourty. Ca a1 của vòng 3 thuộc SPK_GA. Ở letter, nguyên nhân là các cụm chồng lấn.)
- **K1.** A_KMGA − KM_K = −0.003, chưa kết luận, 47 trong 62 bộ hòa. Như các vòng 4–5, phần GA-PFCM chạy trên embedding không thêm gì so với k-means trên embedding. Lợi ích đến từ biểu diễn phổ, không phải từ bộ tối ưu.
- **Thời gian trung bình mỗi lần chạy.**

  | Phương pháp | Thời gian (s) |
  |---|---:|
  | P0 | 11.0 |
  | A_KMGA | 19.5 |
  | KM_K | 7.4 |
  | GEN | 0.7 |
  | GMM | 3.2 |
  | PF_DBCV | 24.0 |

## 5. Ghi chú hậu kiểm

- Sau khi thấy kết quả, cột "chọn" trong bảng theo bộ được sửa từ chữ cái đầu sang A, N, M, vì GEN và GMM cùng bắt đầu bằng G. Đây chỉ là sửa hiển thị. Tỉ lệ chọn được tính trên tên đầy đủ nên không đổi.
- Mọi bộ đều được giữ, không đổi nhóm.
