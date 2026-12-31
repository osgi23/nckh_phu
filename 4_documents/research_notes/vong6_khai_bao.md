# Vòng 6: xác nhận riêng miền không lồi và danh mục chọn bằng DBCV, khai báo trước

Ngày: 2026-12-21. File này được commit và push **trước** khi chạy tập xác nhận.

Vòng này làm hai việc cùng lúc:
1. **Xác nhận riêng miền không lồi.** Phương pháp đề xuất A_KMGA được so với P0 trên một bộ 40 tập không lồi mới, kèm cỡ hiệu ứng.
2. **Danh mục PF_DBCV.** Mỗi lần chạy, DBCV chọn một lời giải trong {A_KMGA, GEN, GMM}. Danh mục này được chốt từ lần khám phá trong `kham_pha_vong6.md`.

## 0. Đã làm trước khi khai báo

- **Chọn danh mục.** Danh mục được chọn trong `kham_pha_vong6.md`, trên dữ liệu vòng 5, seed 1. Từ nay dữ liệu vòng 5 được coi là "đã xem". Đó là giai đoạn chọn; vòng 6 không chọn lại gì.
- **Chạy thử `vong6_compare.py`** trên 2 bộ mới, seed 1:

  | Bộ | P0 | A_KMGA | KM_K | GEN | GMM | DBCV chọn |
  |---|---:|---:|---:|---:|---:|---|
  | gen6/arcs_04 | 0.551 | 0.962 | 1.000 | 1.000 | 0.542 | GEN |
  | real/zoo | 0.571 | 0.687 | 0.684 | 0.839 | 0.788 | A_KMGA |

  Tôi đã thấy các số này trước khi khai báo.
- **Chạy thử `analyze_vong6.py`** trên dữ liệu giả ngẫu nhiên, để kiểm tra code. Không dùng kết quả thật.
- **Đọc thông tin chỉ dùng nhãn** của 62 bộ: n, d, k, số điểm nhiễu và oracle Voronoi (mục 3). Không phương pháp nào được chạy trên chúng, trừ 2 bộ ở trên.
- **Sửa bộ sinh một lần, trước khi chạy phương pháp nào.** Họ "arcs" ban đầu đặt các cung rời xa nhau, nên oracle Voronoi ≈ 1, tức là thực chất lồi. Tôi đổi thành chuỗi nửa vầng trăng lồng nhau (two-moons tổng quát cho k cụm). Quyết định này chỉ dựa vào oracle, là đại lượng chỉ dùng nhãn.

## 1. Phương pháp

| Mã | Mô tả | Vai trò |
|---|---|---|
| P0 | DP-GA-PFCM gốc trên X (`corrected_reference`, quần thể 80 × 100 thế hệ) | đối chứng |
| **A_KMGA** | Phương pháp đề xuất (vòng 4–5): GA của P0 chạy trên embedding NJW. Đồ thị là 7-NN tự điều chỉnh, đối xứng hóa, có sửa lỗi điểm trùng (c57b790). Neo khởi tạo từ tâm k-means. | đề xuất |
| KM_K | k-means (n_init = 10) trên cùng embedding | tham chiếu |
| GEN | Genie, gini_threshold = 0.3 (genieclust 1.3.0, M mặc định) | thành viên danh mục |
| GMM | Hỗn hợp Gauss, hiệp phương sai đầy đủ, n_init = 5, random_state = 0 | thành viên danh mục |
| **PF_DBCV** | Trong {A_KMGA, GEN, GMM}, chọn lời giải có DBCV cao nhất, tính trên X đã chuẩn hóa min-max. Hòa thì giữ thành viên đứng trước theo thứ tự đó. | đề xuất (danh mục) |

**Lưu ý minh bạch.** GEN và GMM không phải phương pháp họ PFCM. Nếu PF_DBCV thắng, đó là kết quả của **một hệ chọn mô hình có PFCM là một thành viên**, không phải của riêng PFCM. Kết luận về đóng góp của PFCM dựa trên H1 (A_KMGA − P0).

Ghi chú:
- Không tham số nào được tinh chỉnh bằng nhãn. Nhãn chỉ dùng để tính metric.
- Hạt giống mỗi lần chạy: `SeedSequence([2026, order, run])`, với order = 1300 + chỉ số bộ.
- Bộ có n > 2000 được lấy mẫu con 2000 điểm bằng `SeedSequence([2026, order, 12345])`, rồi chuẩn hóa min-max.
- Mỗi bộ chạy 3 seed.
- Code: `scripts/vong6_compare.py`, `scripts/analyze_vong6.py`.

## 2. Tập xác nhận mới `fresh6`: 62 bộ, chưa phương pháp nào chạy trên chúng

### 2a. 40 bộ không lồi sinh theo tham số (`gen6/*`)

- Bộ sinh nằm trong `vong6_compare.py::gen6`. Bộ thứ i dùng hạt giống `SeedSequence([2026, 6000, i])`.
- Có 7 họ:

  | Họ | Số bộ | Mô tả |
  |---|---:|---|
  | arcs | 6 | chuỗi nửa vầng trăng lồng nhau, k từ 2 đến 4 |
  | rings | 6 | các vòng đồng tâm, k từ 2 đến 4 |
  | spirals | 6 | xoắn ốc nhiều nhánh, k từ 2 đến 3 |
  | bands | 6 | các dải hình sin song song, k từ 2 đến 3 |
  | mixed | 6 | một họ ở trên cộng thêm 1–2 đốm Gauss |
  | shapes3d | 5 | xích các vòng móc nhau, các vỏ cầu lồng nhau, hoặc các tấm nửa trụ lồng nhau (3 chiều) |
  | embedded | 5 | một họ 2 chiều, thêm chiều nhiễu (sd 0.05) lên d ∈ {5, 10}, rồi xoay ngẫu nhiên |

- **Lấy mẫu loại bỏ.** Khoảng cách nhỏ nhất giữa hai lớp phải ≥ 2 × độ lệch chuẩn nhiễu lớn nhất. Điều kiện này chỉ dựa vào hình học, không dựa vào phương pháp nào.
- **Nhiễu nền.** Các bộ có i lẻ thêm 5% điểm nhiễu đều trong hộp bao. Điểm nhiễu có nhãn 0 và không được chấm điểm.
- **Nhóm "không lồi (cấu tạo)".** Đó là cả 40 bộ này, định nghĩa theo cách sinh chứ không theo kết quả.
- **Hạn chế.** Tôi tự thiết kế bộ sinh, sau khi đã biết A_KMGA mạnh ở hình dạng nào. Vì vậy đây là một suite thuận lợi cho phương pháp phổ. Kết luận của H1 chỉ áp dụng cho kiểu hình dạng này, và phải đọc kèm các vòng 4–5, nơi dữ liệu do người khác tạo.

### 2b. 12 bộ Gauss (`g2mg`, `h2mg` trong clustering-data-v1)

- d ∈ {2, 8, 32} × s ∈ {10, 40} × hai họ.
- Vòng 4 đã dùng s ∈ {30, 50} và vòng 5 đã dùng d ∈ {4, 16}, nên các bộ này đều mới.

### 2c. 10 bộ thực (real-world trong clustering-benchmark, commit fc7aba7)

- Gồm: balance-scale, dermatology, haberman, heart-statlog, letter (lấy mẫu con 2000), tae, thy, vehicle, wisc, zoo.
- **Tiêu chí cơ học**, cố định trước khi chạy: 2 ≤ k ≤ 40, n ≥ 100, d ≤ 50, đọc được bằng `arff_load.py`, và không trùng bộ đã dùng.
  - Loại vì trùng: ecoli, glass, iono, iris, segment, sonar.
  - Loại vì không đọc được: german, vowel, water-treatment, wdbc, yeast.
  - Loại vì k ngoài khoảng: cpu, wine. Loại vì d = 262: arrhythmia.

### 3. Oracle Voronoi (chỉ dùng nhãn)

- arcs: 0.53–0.75
- rings: ≈ 0
- spirals: 0.03–0.12
- bands: 0.25–0.92
- mixed: 0.10–0.68
- shapes3d: 0.00–0.28
- embedded: 0.00–0.45
- Gauss: 0.67–1.00
- Thực:

  | Bộ | Oracle |
  |---|---:|
  | balance-scale | 0.50 |
  | dermatology | 0.94 |
  | haberman | 0.14 |
  | heart-statlog | 0.39 |
  | letter | 0.34 |
  | tae | 0.11 |
  | thy | 0.78 |
  | vehicle | 0.10 |
  | wisc | 0.86 |
  | zoo | 0.98 |

## 4. Giả thuyết và quy tắc quyết định (metric chính: ARI trên trung bình 3 seed của mỗi bộ)

Kiểm định trên trung bình mỗi bộ, dùng Wilcoxon hai phía và KTC bootstrap 95%.

"Tốt hơn" chỉ khi đủ hai điều kiện: p (đã hiệu chỉnh Holm nếu có) < 0.05, **và** cận dưới KTC > 0.

### Chính: Holm qua 3 giả thuyết

| Mã | So sánh | Nhóm |
|---|---|---|
| H1 | A_KMGA − P0 | không lồi (cấu tạo), 40 bộ |
| H2 | PF_DBCV − A_KMGA | tất cả, 62 bộ |
| H3 | PF_DBCV − P0 | tất cả, 62 bộ |

### An toàn: nhóm "lồi + thực" (22 bộ = Gauss + thực)

Kết luận "không gây hại" khi cận dưới KTC > −0.02. Kết luận "gây hại" khi p < 0.05 và cận trên < 0.

| Mã | So sánh |
|---|---|
| S1 | PF_DBCV − A_KMGA |
| S2 | A_KMGA − P0 |
| S3 | PF_DBCV − P0 |

### Phụ (không hiệu chỉnh, chỉ để mô tả)

| Mã | So sánh | Nhóm |
|---|---|---|
| N2 | PF_DBCV − A_KMGA | không lồi |
| N3 | PF_DBCV − P0 | không lồi |
| O1 | A_KMGA − P0 | oracle < 0.5, trên cả 62 bộ |
| A1 | A_KMGA − P0 | tất cả |
| R1 | A_KMGA − P0 | thực |
| G1 | A_KMGA − P0 | Gauss |
| K1 | A_KMGA − KM_K | tất cả |
| P-GEN | PF_DBCV − GEN | tất cả |
| P-GMM | PF_DBCV − GMM | tất cả |

P-GEN và P-GMM kiểm tra xem bộ chọn có hơn từng thành viên đứng riêng hay không.

### Độ vững theo họ

H1-họ: lấy trung bình A_KMGA và P0 trong mỗi họ sinh (7 họ), rồi kiểm định Wilcoxon. Với n = 7, p nhỏ nhất có thể đạt là 0.016.

### Cỡ hiệu ứng (mô tả, báo cáo cho mọi so sánh ở trên)

- trung bình B → A;
- thay đổi tương đối (%);
- trung vị Δ;
- thắng/hòa/thua với ROPE ±0.01;
- rank-biserial cặp r.

Báo cáo thêm:
- trung bình theo họ sinh;
- tỉ lệ chọn của PF_DBCV theo nhóm;
- trần của bộ chọn: trung bình của thành viên tốt nhất trên mỗi bộ;
- thời gian chạy;
- AMI, làm metric phụ, với cùng các bảng.

### Gộp qua các vòng (mô tả, không phải kiểm định mới)

- So sánh A_KMGA − P0 trên tập mới của vòng 4 (v2), vòng 5 (v2) và vòng 6.
- Nhóm không lồi = oracle < 0.5 hoặc thuộc gen6.
- Mỗi bộ đã dùng để xác nhận trong vòng của nó, nên p của bảng gộp chỉ để mô tả.

## 5. Điều sẽ được nói, tùy kết quả

- **H1 đạt.** "Trên miền không lồi (kiểu hình dạng của gen6), A_KMGA tốt hơn P0", kèm cỡ hiệu ứng. Nếu H1-họ không đạt, phải nói rõ hiệu ứng không đồng đều giữa các họ.
- **H2 đạt.** "Danh mục chọn bằng DBCV tốt hơn A_KMGA đơn lẻ", kèm lưu ý minh bạch ở mục 1.
- **H2 không đạt.** Danh mục không được đề xuất. A_KMGA vẫn là phương pháp chính.
- **S1 hoặc S2 không đạt "không gây hại".** Báo cáo đúng như vậy. Không bỏ bộ nào, không đổi nhóm sau khi thấy kết quả.
- **Sự cố khi chạy** (lỗi code, bộ không chạy được). Ghi lại đầy đủ. Mọi thay đổi sau khi thấy kết quả được đánh dấu "hậu kiểm".
