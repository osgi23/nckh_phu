# Vòng 5: tách thành phần nhỏ (D) và trọng tài DBCV (E), khai báo trước

Ngày: 2026-12-20. File này được commit và push **trước** khi chạy giai đoạn chọn và tập xác nhận.

## 0. Đã làm trước khi khai báo

Kiểm tra code:
- Unit test trên dữ liệu nhân tạo: `tests/test_dbcv.py`.
- So DBCV với `hdbscan.validity.validity_index` trên moons và blobs của sklearn: trùng đến 4 chữ số.
- Chạy thử trên 2 bộ đã xem, seed 1. P0, A_KMGA và KM_K trùng với vòng 4.
  - fcps/atom: không có thành phần nhỏ, nên D trùng với A_KMGA.
  - h2mg_2_30: D tách 0.95% điểm (hai "đảo"), ARI 0.785 so với 0.000 của A_KMGA. Ở đây DBCV của P0 (−0.717) cao hơn DBCV của D (−0.767). Tôi đã thấy các số này trước khi khai báo.
- Chạy thử script phân tích trên 3 bộ đã xem đầu tiên (atom, chainlink, hepta).

Với tập xác nhận mới, tôi chỉ đọc kích thước, số chiều, số cụm, tỉ lệ nhiễu và oracle Voronoi, và soát trùng (mục 4). Chưa chạy phương pháp nào trên đó.

## 1. Bối cảnh (từ `vong4_ket_qua.md`)

Hai chỗ hỏng còn lại của nhúng phổ:
- **Thành phần liên thông nhỏ.** Trên h2mg_2_30, đồ thị 7-NN có hai "đảo" 10 và 9 điểm. Với k = 2, phương pháp phổ tách hai đảo đó ra (ARI 0.00, trong khi P0 đạt 0.80).
- **Ncut tự nó sai.** Phân hoạch sai có Ncut thấp hơn nhãn thật (h2mg_2_30, waves). Vì vậy trọng tài Ncut chọn lời giải phổ 93% số lần, kể cả khi lời giải đó sai.

## 2. Phương pháp

A là đồ thị 7-NN tự điều chỉnh, đối xứng hóa, như vòng 3–4.

| Mã | Mô tả | Vai trò |
|---|---|---|
| P0 | DP-GA-PFCM gốc trên X | tham chiếu |
| A_KMGA | WA vòng 4: GA trên embedding NJW của A, khởi tạo từ tâm k-means | tham chiếu |
| KM_K | k-means trên embedding đó | tham chiếu |
| **D_1, D_2, D_5** | Thành phần liên thông của A có ít hơn τ·n điểm (τ = 1%, 2%, 5%) bị để riêng. Chạy A_KMGA trên embedding của phần lõi còn lại. Mỗi điểm bị để riêng nhận nhãn của điểm lõi gần nhất trong X. Nếu lõi chứa dưới 50% số điểm hoặc ít hơn k điểm thì không để riêng gì (D = A_KMGA). | hướng D |
| **E_DBCV** | Chọn P0 hoặc WD, bên nào có DBCV (Moulavi et al. 2014) cao hơn. DBCV tính trên X đã chuẩn hóa min-max. Hòa thì giữ P0. | hướng E |
| E_NC | Như E_DBCV nhưng dùng Ncut nhỏ hơn trên A (kiểu B vòng 4) | tham chiếu |

Ghi chú:
- Không tham số nào được tinh chỉnh bằng nhãn. Nhãn chỉ dùng để tính metric.
- Code:
  - `scripts/vong5_compare.py`, `scripts/analyze_vong5.py`, `scripts/arff_load.py`.
  - `2_models_code/common/dbcv.py`.
- DBCV và Ncut của mọi phương pháp được lưu trong từng bản ghi. E_DBCV và E_NC được ghép lại ở bước phân tích sau khi WD đã chốt.
- Ý nghĩa của hướng E: DBCV đo độ tách theo mật độ, nên không bị kéo về phía các cụm cầu như silhouette.

Tài liệu nền:
- Moulavi, Jaskowiak, Campello, Zimek & Sander, *Density-Based Clustering Validation*, SDM 2014. https://doi.org/10.1137/1.9781611973440.96
- Về thành phần liên thông và cách chọn đồ thị kNN: von Luxburg (2007), mục 8. https://arxiv.org/abs/0711.0189

## 3. Chọn τ cho hướng D (dữ liệu đã xem)

- **Dữ liệu:** 95 bộ của vòng 3 và vòng 4 (61 + 34), order và cách lấy mẫu con như cũ, chỉ seed 1. P0, A_KMGA và KM_K phải trùng với vòng 4.
- **Luật:** chọn D_τ có ARI trung bình theo bộ cao nhất. Nếu các biến thể cách nhau ≤ 0.005, chọn τ nhỏ nhất (can thiệp ít nhất).
- WD được commit trước khi chạy tập xác nhận.
- Hướng E chỉ có một biến thể nên không cần chọn.

## 4. Tập xác nhận mới: 97 bộ

**89 bộ của clustering-benchmark** (Tomas Barton, `deric/clustering-benchmark`, commit fc7aba7, thư mục `artificial`; tham chiếu tới bản clone, không chép vào repo). Tiêu chí cơ học:
- **Bỏ 23 bộ trùng với dữ liệu đã dùng ở vòng 1–4.** Trùng được xác định bằng cách so các cột đã sắp xếp sau chuẩn hóa min-max với mọi bộ của clustering-data-v1 và các bộ dữ liệu của bài báo (sai lệch < 10⁻³, cho mọi hoán vị cột). Các bộ bị bỏ: 3-spiral, D31, R15, aggregation, atom, chainlink, cluto-t4/t5/t7/t8, compound, engytime, flame, hepta, jain, lsun, pathbased, s-set1, s-set2, target, tetra, twodiamonds, wingnut.
- 2 ≤ k ≤ 40, n ≥ 200, 2 ≤ d ≤ 10. Tiêu chí này loại birch-rg*, mopsi-*, s-set3/4 (đọc ra 1 cột, k rất lớn), golfball (k = 1), insect và gaussians1 (n nhỏ).
- n > 2000 thì lấy mẫu con 2000 điểm như vòng 3, seed `SeedSequence([2026, order, 12345])`.
- Lớp tên "noise" được gán nhãn 0, không tính điểm.

**8 bộ Gauss:** g2mg và h2mg với d ∈ {4, 16}, s ∈ {30, 50}, chưa dùng ở vòng nào.

Thiết kế:
- **Seed:** 3 mỗi bộ, order 1100 + i. Tổng 291 lần chạy.
- **Nhóm:** g2mg/h2mg luôn thuộc nhóm "lồi". Với các bộ khác, oracle < 0.5 thì thuộc nhóm "không lồi", còn lại thuộc nhóm "lồi".
- **Mặt hạn chế:**
  - Nhiều bộ cùng họ (disk ×7, zelnik ×6, sizes ×5, square ×5). Vì vậy có thêm một kiểm định độ vững theo họ.
  - Một số bộ có thể giống về hình dạng với các bộ đã xem, dù không trùng điểm dữ liệu.

## 5. Kiểm định (đặt trước), metric chính ARI

1. **HD, HE (chính):** WD so với P0, và E_DBCV so với P0, trên **cả 97 bộ**.
   - Wilcoxon hai phía trên trung bình theo bộ, kèm khoảng tin cậy bootstrap 95%.
   - Hiệu chỉnh Holm qua 2 giả thuyết.
   - "Tốt hơn" khi p Holm < 0.05 và cận dưới > 0. "Kém hơn" khi p Holm < 0.05 và cận trên < 0.
2. **SD, SE (an toàn):** trên nhóm lồi.
   - "Không gây hại" khi cận dưới > −0.02.
   - "Gây hại" khi p < 0.05 và cận trên < 0.
3. **Độ vững theo họ:** lặp lại HD và HE sau khi lấy trung bình trong mỗi họ. Họ là tên bỏ số ở cuối, ví dụ disk-1000n → disk.
   - Nếu kiểm định chính đạt mà kiểm định theo họ không đạt, sẽ ghi rõ là kết quả phụ thuộc vào các họ lớn.
4. **Phụ, không hiệu chỉnh:**
   - WD và E_DBCV so với P0 trên nhóm không lồi.
   - WD so với A_KMGA: phần tách thành phần nhỏ có giúp gì không.
   - E_DBCV so với E_NC: DBCV có tốt hơn Ncut làm trọng tài không.
   - E_DBCV so với WD, trên cả 97 bộ và trên nhóm lồi: trọng tài có thêm gì so với chỉ dùng WD không.
   - WD so với KM_K.
   - AMI.

**Dự đoán, ghi trước:**
- WD ≈ A_KMGA trên phần lớn bộ, vì thành phần nhỏ hiếm.
- HD có cùng chiều với HA vòng 4 (+0.1 đến +0.2). Với 97 bộ, nó có khả năng đạt hơn.
- E_DBCV giữ được phần thắng ở nhóm không lồi, và ít thua P0 hơn WD ở nhóm lồi.
- E_DBCV ≥ E_NC.
- Không dự đoán được SD.

## 6. Báo cáo

- Kết quả ghi trong `vong5_ket_qua.md`, kể cả các giả thuyết không đạt.
- Phân tích ngoài mục 5 được ghi là khám phá.
- Chỉ dùng chữ "tốt hơn" cho kiểm định đạt tiêu chí.
