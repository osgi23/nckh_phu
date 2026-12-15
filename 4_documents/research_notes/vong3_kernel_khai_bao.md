# Vòng 3: kernel PFCM cho cụm không lồi. Tổng quan và khai báo trước

Ngày: 2026-12-15. File này được commit **trước** khi chạy bước chọn và tập xác nhận.

## 1. Động cơ

Vòng 2 (`vong2_ket_qua.md`) cho thấy trên 6/34 bộ held-out, mọi phương pháp đều có ARI ≤ 0.1: graves line và ring, sipu spiral, fcps chainlink, wut mk2 và twosplashes. Họ DPC → GA → PFCM gán điểm theo khoảng cách Euclid tới tâm, nên mỗi cụm luôn là một miền "hình sao" quanh tâm. Thay GA hay fitness không giải quyết được.

## 2. Nghiên cứu liên quan

**Hai cách kernel hóa FCM.** [Graves & Pedrycz (Fuzzy Sets Syst. 161:522–543, 2010)](https://dblp.uni-trier.de/rec/journals/fss/GravesP10.html) so sánh:
- **KFCM-K:** tâm cụm ở không gian gốc, khoảng cách Euclid thay bằng khoảng cách sinh bởi kernel, 2(1 − K(x, v)).
- **KFCM-F:** tâm cụm ở không gian đặc trưng, là tổ hợp có trọng số của các φ(xᵢ). Chỉ cần ma trận kernel n × n.

Kết luận của họ: so với FCM, kernel **chỉ cải thiện nhỏ** trên phần lớn các bộ, và rất nhạy với tham số kernel. Battery `graves` trong clustering-data-v1 chính là bộ dữ liệu của nghiên cứu này.

Ghi chú lý thuyết (tự suy ra, có test `test_input_kernel_membership_labels_are_voronoi`): với kernel Gauss, 2(1 − K(x, v)) là hàm đơn điệu của ‖x − v‖. Vì vậy nhãn cứng theo membership của KFCM-K **vẫn là ô Voronoi** của các tâm, và KFCM-K không thể tách được hai vòng tròn đồng tâm. Biến thể này chỉ giữ lại để kiểm tra (KI).

**Họ kernel PFCM.** Có các biến thể KPCM, KFCM và KPFCM, ví dụ [Memon et al. (Int. J. Fuzzy Syst. 2019)](https://link.springer.com/10.1007/s40815-018-0537-9) và PCM trong không gian đặc trưng ([Filippone, Masulli & Rovetta](https://person.dibris.unige.it/masulli-francesco/papers/masulli-wilf07.pdf)). Các bài này chủ yếu dùng cho phân đoạn ảnh và nhắm tới độ bền với nhiễu, không nhắm tới cụm không lồi.

**Kernel k-means và phân cụm phổ.** [Dhillon, Guan & Kulis (KDD 2004)](https://people.bu.edu/bkulis/pubs/spectral_kdd.pdf) chứng minh weighted kernel k-means với một kernel đồ thị tương đương normalized cut. Vậy "PFCM trên phép nhúng phổ" là phiên bản fuzzy, dạng nới lỏng, của kernel k-means trên kernel đồ thị.

**Phân cụm phổ tự điều chỉnh.** [Zelnik-Manor & Perona (NIPS 2004)](https://papers.nips.cc/paper/2619-self-tuning-spectral-clustering) dùng thang đo cục bộ:
- σᵢ = khoảng cách từ điểm i tới láng giềng thứ 7.
- Aᵢⱼ = exp(−dᵢⱼ² / (σᵢσⱼ)).
- Giá trị 7 được các tác giả đề xuất cho nhiều loại dữ liệu. **Vòng này dùng nguyên giá trị 7, không tinh chỉnh.**

## 3. Đã thử trước khi khai báo (đều trên dữ liệu đã xem)

Đã chạy **seed 1** trên một số bộ của held-out vòng 2 (ring, spiral, hepta, mk2, chainlink, line, twosplashes) để gỡ lỗi:
- Phổ với đồ thị đầy đủ tách được ring, chainlink, line và twosplashes (k-means trên phép nhúng cho ARI = 1). Nó **không** tách được spiral (0.06) và mk2 (0.09).
- Đồ thị kNN đối xứng cải thiện spiral (0.36 với GA). Vì vậy đồ thị kNN được thêm làm biến thể.
- KF bắt đầu từ lời giải P0 chỉ đạt 0.18 trên ring: bị kẹt ở cực trị địa phương gần phép chia Voronoi.

Chưa có bộ nào trong tập xác nhận ở mục 5 được chạy.

## 4. Bước chọn (đặt trước), trên held-out vòng 2 (đã xem)

**Tập chọn:** 34 bộ held-out của vòng 2, 3 seed. Đây là các bộ đã xem nên chỉ dùng để chọn.

**Ứng viên** (mã nguồn `scripts/kernel_compare.py` và `2_models_code/common/kernel_pfcm.py`):

| Mã | Mô tả |
|---|---|
| P0 | baseline DP-GA-PFCM |
| KI | KFCM-K kiểu PFCM, khởi tạo từ tâm và tham số của P0; σ = trung vị khoảng cách tới láng giềng thứ 7 |
| KF | KFCM-F kiểu PFCM, khởi tạo từ U, T và tham số của P0; cùng σ |
| SPF_GA, SPK_GA | toàn bộ pipeline P0 chạy trên phép nhúng phổ, đồ thị đầy đủ (F) hoặc kNN-7 đối xứng (K) |
| SPF_1, SPK_1 | một lần PFCM (a = b = 1, w = η = 2) từ anchor DPC, trên phép nhúng đó |
| NC_{F,K}_{GA,1} | trọng tài Ncut: chọn P0 hoặc SP, cái nào có normalized cut nhỏ hơn trên cùng đồ thị |
| KM_K | k-means trên phép nhúng K. **Chỉ để tham chiếu**, không được chọn |

**Quy tắc chọn:**
- W = ứng viên có trung bình ARI cao nhất, lấy trung bình đều theo bộ.
- Nếu nhiều ứng viên cách nhau ≤ 0.005, chọn cái có thời gian trung bình thấp nhất.

## 5. Tập xác nhận mới (chưa từng chạy)

Nguồn: clustering-data-v1, commit `1f18701`.

**Tiêu chí (cơ học):**
- Mọi bộ của các battery fcps, sipu, wut, graves, other mà chưa dùng ở bất kỳ vòng nào.
- k ≤ 40. Tiêu chí này loại a3 (k = 50), birch1 và birch2 (k = 100).
- Bộ có n > 2000 được **lấy mẫu con ngẫu nhiên đều 2000 điểm**, seed `SeedSequence([2026, order, 12345])`.
- Điểm có nhãn 0 (nhiễu) vẫn được đưa vào thuật toán, nhưng không tính trong metric.

Tổng cộng 27 bộ:

| Battery | Bộ |
|---|---|
| fcps | engytime |
| sipu | a2, d31, s1, s2, s3, s4, unbalance, worms_2, worms_64 |
| wut | circles, isolation, labirynth, olympic, stripes, trajectories, trapped_lovers |
| graves | ring_noisy, zigzag_noisy, zigzag_outliers |
| other | chameleon_t4_8k, chameleon_t5_8k, chameleon_t7_10k, chameleon_t8_8k, hdbscan, iris5, square |

**Nhóm "không lồi" (định nghĩa trước, chỉ dùng nhãn để phân nhóm khi phân tích):**
- Oracle Voronoi = ARI khi gán mỗi điểm có nhãn về tâm lớp thật gần nhất.
- Bộ có oracle < 0.5 thuộc nhóm không lồi. Ở đó không có lời giải dựa trên tâm nào có thể đúng.
- Bộ có oracle ≥ 0.5 thuộc nhóm "lồi".

## 6. Kiểm định (đặt trước), 10 seed mỗi bộ

1. **H1 (chính):** W so với P0 trên **nhóm không lồi**.
   - Wilcoxon hai phía trên trung bình theo bộ, kèm khoảng tin cậy bootstrap 95%.
   - "Tốt hơn" khi p < 0.05 **và** cận dưới của khoảng tin cậy > 0.
2. **H2 (an toàn):** W so với P0 trên **nhóm lồi**.
   - "Không gây hại" khi cận dưới của khoảng tin cậy > −0.02.
   - "Gây hại" khi p < 0.05 và cận trên < 0.
3. **H3:** W so với P0 trên **cả 27 bộ**. Cùng thủ tục như H1.
4. **Phụ:**
   - KF và KI so với P0 (khám phá; dự đoán: KI ≈ P0).
   - AMI.
   - Thời gian chạy.
   - Kết quả trên 34 bộ của vòng 2 (đã xem).
