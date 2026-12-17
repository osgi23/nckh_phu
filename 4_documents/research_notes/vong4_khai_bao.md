# Vòng 4: ba hướng tiếp theo sau vòng 3, khai báo trước

Ngày: 2026-12-17. File này được commit và push **trước** khi chạy bất kỳ phương pháp mới nào trên dữ liệu.

Đã chạy trước khi khai báo, chỉ để kiểm tra code:
- Một tác vụ trên mỗi bộ fcps/atom, hepta và lsun, seed 1, đều là dữ liệu đã xem. Trên atom, P0, SPK_GA, KM_K và KF cho đúng từng chữ số như vòng 3.
- Unit test, trên dữ liệu tổng hợp nhân tạo.

Chưa chạy phương pháp nào trên tập xác nhận mới. Với tập này, tôi mới chỉ đọc kích thước, số chiều, số cụm và oracle Voronoi (tính từ nhãn) để chọn bộ.

## 1. Bối cảnh

Từ `vong3_ket_qua.md`:
- SPK_GA (nhúng phổ trên đồ thị 7-NN rồi chạy P0) tốt hơn P0 trên nhóm không lồi (H1). Nhưng nó sụp trên s1, d31 và a2.
- Nguyên nhân: embedding NJW dồn mỗi cụm về gần một điểm, nên DPC chọn các mỏ neo trùng nhau.
- k-means trên cùng embedding đạt 0.718 ARI trên cả 27 bộ, cao hơn SPK_GA (0.630).
- Trọng tài Ncut chọn giữa P0 và SPK_GA bù được phần lớn thiệt hại.
- KF (kernel PFCM trong không gian đặc trưng) kém P0. KF rất nhạy với σ.

Vòng này thử cả ba hướng đã đề xuất.

## 2. Phương pháp

Tất cả dùng chung đồ thị: đồ thị 7-NN tự điều chỉnh, đối xứng hóa, như SPK ở vòng 3. Y là embedding NJW của đồ thị đó, chuẩn hóa min-max.

| Mã | Mô tả | Vai trò |
|---|---|---|
| P0 | DP-GA-PFCM gốc trên X (corrected_reference, 80 × 100) | tham chiếu |
| SPK_GA | P0 trên Y, mỏ neo DPC (W vòng 3) | tham chiếu |
| KM_K | k-means (n_init = 10, random_state = 0) trên Y | tham chiếu |
| KF | kernel PFCM trong không gian đặc trưng, σ = trung vị khoảng cách tới láng giềng thứ 7 | tham chiếu |
| **A_KM1** | một lần PFCM (a = b = 1, w = η = 2) trên Y, khởi tạo từ tâm k-means | hướng A |
| **A_KMGA** | P0 trên Y với `anchor_init = kmeans`: tâm k-means thay mỏ neo DPC làm cá thể gốc của quần thể GA | hướng A |
| **B_GA** | Ncut chọn P0 hoặc SPK_GA (NC_K_GA ở vòng 3) | hướng B |
| **B_KM1** | Ncut chọn P0 hoặc A_KM1 | hướng B |
| **B_KMGA** | Ncut chọn P0 hoặc A_KMGA | hướng B |
| **C_MED** | KF với σ = trung vị khoảng cách mọi cặp (median heuristic) | hướng C |
| **C_NC** | KF với σ chạy qua {1, 2, 3, 5, 10} × σ_7NN và σ_trung vị; giữ phân hoạch có Ncut nhỏ nhất trên đồ thị 7-NN | hướng C |

Ghi chú:
- Mọi KF đều khởi tạo từ U, T và tham số của P0.
- Không tham số nào được tinh chỉnh bằng nhãn. Nhãn chỉ dùng để tính metric.
- Code: `scripts/vong4_compare.py`. Thay đổi trong pipeline: `anchor_init` trong `2_models_code/common/meta_pfcm.py`, mặc định `dpc`, nên mọi kết quả cũ giữ nguyên. Test: `tests/test_anchor_init.py`.

Tài liệu nền:
- k-means trên embedding là bước chuẩn của [Ng, Jordan & Weiss (NIPS 2001)](https://papers.nips.cc/paper/2092-on-spectral-clustering-analysis-and-an-algorithm) và [von Luxburg (2007)](https://arxiv.org/abs/0711.0189).
- Median heuristic cho độ rộng kernel: [Garreau, Jitkrittum & Kanagawa (2017)](https://arxiv.org/abs/1707.07269).
- Dùng Ncut làm tiêu chí chọn: [Dhillon, Guan & Kulis (KDD 2004)](https://people.bu.edu/bkulis/pubs/spectral_kdd.pdf), xem `vong3_kernel_khai_bao.md`.

## 3. Chọn biến thể cho từng hướng (dữ liệu đã xem)

- **Dữ liệu:** 61 bộ đã dùng ở vòng 3 (34 bộ held-out vòng 2 và 27 bộ xác nhận vòng 3), cùng order, cùng cách lấy mẫu con. Chạy seed 1–2, nên P0, SPK_GA, KM_K và KF phải trùng với vòng 3.
- **Luật:** trong mỗi hướng, chọn biến thể có ARI trung bình theo bộ cao nhất. Nếu các biến thể cách nhau ≤ 0.005, chọn biến thể nhanh hơn. Kết quả là WA, WB, WC.
- WA, WB, WC được commit trước khi chạy tập xác nhận.

## 4. Tập xác nhận mới: 34 bộ, chưa dùng ở vòng nào

| Nhóm | Bộ | Ghi chú |
|---|---|---|
| cdc (12) | DS1, DS4, DS6, DS7, DS8, DS10, DS11, DS12, DS13, DS15, DS16, DS17 | toàn bộ battery cdc của clustering-data-v1; n > 2000 lấy mẫu con 2000 như vòng 3 |
| Gauss (12) | g2mg và h2mg với d ∈ {2, 8, 32}, s ∈ {30, 50} | 2 cụm, Gauss chồng lấn vừa phải |
| Tổng hợp mới (10) | moons, moons_noisy, circles, rings3, spirals2, spirals3, ring_blob, crescents_blob, moons_unbalanced, waves | sinh trong `vong4_compare.synth`, seed `SeedSequence([2026, 4000, i])`; rings3 và crescents_blob có thêm 5% nhiễu nền (nhãn 0, không tính điểm) |

- **Seed:** 5 mỗi bộ, order 1000 + i. Tổng 170 lần chạy.
- **Nhóm không lồi** (theo cấu tạo, khác vòng 3): 10 bộ tổng hợp, cộng các bộ cdc có oracle < 0.5 (DS10 và DS15).
  - Lý do đổi: ở g2mg/h2mg với s lớn, oracle thấp vì các Gauss chồng lấn, không phải vì cụm không lồi. Còn moons có oracle khoảng 0.55 dù cụm không lồi.
  - Nhóm lồi là các bộ còn lại.
- **Mặt hạn chế:** các bộ tổng hợp có hình dạng giống những bộ đã xem (vòng, xoắn ốc, trăng). Chúng mới về mặt điểm dữ liệu, không mới về kiểu hình.

## 5. Kiểm định (đặt trước), metric chính ARI

1. **HA, HB, HC (chính):** Wd so với P0 trên **cả 34 bộ**.
   - Wilcoxon hai phía trên trung bình theo bộ, kèm khoảng tin cậy bootstrap 95%.
   - Hiệu chỉnh Holm qua 3 hướng.
   - "Tốt hơn" khi p Holm < 0.05 **và** cận dưới > 0. "Kém hơn" khi p Holm < 0.05 và cận trên < 0. Còn lại là "chưa kết luận".
2. **SA, SB, SC (an toàn):** Wd so với P0 trên nhóm lồi.
   - "Không gây hại" khi cận dưới > −0.02.
   - "Gây hại" khi p < 0.05 và cận trên < 0.
3. **Phụ, không hiệu chỉnh:**
   - Wd so với P0 trên nhóm không lồi.
   - WA so với SPK_GA, trên cả 34 bộ và trên nhóm lồi: hướng A có sửa được lỗi của vòng 3 không.
   - WA so với KM_K: PFCM/GA có đóng góp gì hơn k-means không.
   - WC so với KF.
   - AMI cho mọi kiểm định.

**Dự đoán, ghi trước:**
- WA ≈ KM_K (khác biệt trong khoảng ±0.01).
- WA tốt hơn SPK_GA trên nhóm lồi.
- HA và HB nhiều khả năng "tốt hơn". Hướng B ít rủi ro hơn trên các bộ Gauss chồng lấn.
- HC nhiều khả năng chưa kết luận hoặc kém hơn, vì KF giữ tâm của P0 làm điểm xuất phát.
- Nếu P0 mạnh trên các bộ Gauss chồng lấn, hướng A có thể kém P0 trên nhóm lồi.

## 6. Báo cáo

- Kết quả ghi trong `vong4_ket_qua.md`, kể cả các giả thuyết không đạt.
- Mọi phân tích ngoài mục 5 được ghi là khám phá.
- Chỉ dùng chữ "tốt hơn" cho kiểm định đạt tiêu chí ở mục 5.
