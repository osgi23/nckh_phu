# Vòng 3: kernel PFCM cho các bộ không lồi, kết quả

Ngày: 2026-12-16. Khai báo trước: `vong3_kernel_khai_bao.md`, commit 3d83528, push trước khi chạy. Phương pháp W = SPK_GA được chốt ở commit 4362af9, trước khi chạy tập xác nhận.

Số liệu thô nằm trong `data/ablation/`:
- `vong3_select.jsonl` và bảng `vong3_select.md`: chọn phương pháp, 34 bộ của vòng 2 × 3 seed, dữ liệu đã xem.
- `vong3_fresh.jsonl`: xác nhận, 27 bộ mới × 10 seed = 270 lần chạy.
- Bảng `vong3_fresh_ari.md` (metric chính) và `vong3_fresh_ami.md`.

Tập xác nhận phải chạy thành 4 lượt vì mỗi tác vụ nền bị giới hạn 2 giờ. Script bỏ qua các cặp (bộ, seed) đã có. Seed của mỗi tác vụ cố định theo `SeedSequence([2026, order, run])`, nên chạy tiếp không làm đổi kết quả.

## Tóm tắt

1. **H1 (chính) đạt: trên nhóm không lồi, SPK_GA tốt hơn P0.**
   - ARI +0.471, khoảng tin cậy 95% [+0.247, +0.696], Wilcoxon p = 0.0049, thắng 10/11 bộ.
   - AMI cho cùng kết luận: +0.458, [+0.249, +0.671], p = 0.0029.
2. **H2 (an toàn) chưa kết luận, và có dấu hiệu gây hại rõ trên các bộ lồi nhiều cụm.**
   - ARI −0.105, [−0.281, +0.057], p = 0.17. Cận dưới thấp hơn −0.02, nên không được nói là "không gây hại". Cũng chưa đủ điều kiện để nói là "gây hại".
   - SPK_GA sụp trên s1 (0.152 so với 0.984), d31 (0.217 so với 0.940) và a2 (0.244 so với 0.929).
3. **H3 (cả 27 bộ) theo ARI chưa kết luận.**
   - ARI +0.130, [−0.044, +0.301], p = 0.29.
   - AMI là metric phụ. Theo AMI, kết quả qua ngưỡng: +0.159, [+0.019, +0.306], p = 0.049. Vì metric chính là ARI, tôi không tính đây là xác nhận.
4. **Kernel FCM thuần (KI, KF) kém P0.**
   - KI −0.200 ARI (p = 0.0005). KF −0.130 (p = 0.049).
   - Dự đoán khai báo "KI ≈ P0" không đúng.
5. **Phần GA không đóng góp gì trên embedding phổ.**
   - k-means đơn giản trên cùng embedding (KM_K, chỉ để tham chiếu) đạt 0.718 ARI trên cả 27 bộ, so với 0.630 của SPK_GA.
   - KM_K nhanh hơn khoảng 9 lần (13 s so với 121 s).

Kết luận ngắn: dùng phép nhúng phổ trước rồi mới phân cụm có giải quyết được phần lớn các bộ không lồi. Nhưng biến thể đã chốt (SPK_GA) không an toàn để dùng mặc định. Nó hỏng trên các bộ lồi có 15–35 cụm, mà nguyên nhân nằm ở bước khởi tạo DPC (mục 4).

## 1. Kiểm định đặt trước (ARI, 27 bộ × 10 seed)

Nhóm không lồi gồm các bộ có oracle Voronoi < 0.5, tổng 11 bộ: ring_noisy, zigzag_noisy, zigzag_outliers, chameleon_t7_10k, square, worms_2, isolation, labirynth, olympic, stripes, trapped_lovers.

| Giả thuyết | Nhóm | Δ (SPK_GA − P0) | KTC 95% | Wilcoxon p | +/− | Kết luận |
|---|---|---:|---|---:|---:|---|
| H1 | không lồi (11) | +0.4706 | [+0.2470, +0.6962] | 0.0049 | 10/1 | tốt hơn |
| H2 | lồi (16) | −0.1050 | [−0.2807, +0.0565] | 0.1728 | 5/10 | chưa kết luận |
| H3 | tất cả (27) | +0.1295 | [−0.0435, +0.3013] | 0.2919 | 15/11 | chưa kết luận |

## 2. Mọi phương pháp (khám phá, không hiệu chỉnh đa kiểm định)

| Phương pháp | Không lồi | Lồi | Tất cả | Thời gian (s) |
|---|---:|---:|---:|---:|
| P0 (DP-GA-PFCM gốc) | 0.191 | 0.713 | 0.500 | 70 |
| KI (kernel, tâm trong không gian gốc) | 0.139 | 0.411 | 0.300 | 0.2 sau P0 |
| KF (kernel, tâm trong không gian đặc trưng) | 0.344 | 0.388 | 0.370 | 0.2 sau P0 |
| SPF_GA (đồ thị đầy đủ + GA) | 0.543 | 0.737 | 0.658 | 119 |
| **SPK_GA** (đồ thị kNN + GA, W) | 0.662 | 0.608 | 0.630 | 121 |
| SPF_1 / SPK_1 (một lần PFCM) | 0.494 / 0.506 | 0.657 / 0.540 | 0.590 / 0.526 | 12 |
| NC_K_GA (trọng tài Ncut: P0 hoặc SPK_GA) | 0.667 | 0.725 | 0.701 | 191 |
| KM_K (k-means trên embedding kNN, tham chiếu) | 0.667 | 0.753 | **0.718** | 13 |

Một số nhận xét:
- **Trọng tài Ncut** (không dùng nhãn) chọn lại P0 ở 9/10 seed trên d31 và a2, và 6/10 seed trên s1. Nhờ vậy nó bù được phần lớn thiệt hại trên nhóm lồi (0.725 so với 0.713 của P0) mà vẫn giữ được phần thắng ở nhóm không lồi. Kiểm định khám phá so với P0 trên 27 bộ cho p = 0.048 (ARI) và 0.0087 (AMI). Nhưng NC_K_GA không phải phương pháp đã chốt, nên đây chỉ là gợi ý cho vòng sau.
- **Đồ thị kNN so với đồ thị đầy đủ.** Đồ thị kNN tốt hơn trên nhóm không lồi (0.66 so với 0.54), chủ yếu nhờ zigzag_outliers (0.84 so với 0.00) và stripes (1.00 so với 0.68). Đồ thị đầy đủ thì an toàn hơn trên các bộ lồi nhiều cụm.
- **Bộ đã giải được** (ARI ≥ 0.95): ring_noisy, square, trapped_lovers, stripes. Trên các bộ này P0 chỉ đạt 0.00–0.41.
- **Bộ vẫn hỏng với mọi phương pháp:** olympic (khoảng 0.17), worms_2 (khoảng 0.3, 35 cụm), zigzag_noisy (≤ 0.56) và chameleon_t7_10k (khoảng 0.39). Các bộ còn yếu ở vòng chọn (spiral 0.32, mk2 0.40, z1 0.17) cũng thuộc nhóm này.

## 3. Kernel FCM thuần: vì sao kém

KI và KF đều dùng σ bằng trung vị khoảng cách tới láng giềng thứ 7, đúng như đã khai báo, không tinh chỉnh.
- **KI** vẫn gán nhãn cứng theo Voronoi của các tâm trong không gian gốc. Vì vậy về cấu trúc, nó không thể tách được cụm không lồi. Nó chỉ làm xấu thêm phân hoạch của P0.
- **KF** có giúp ở nhóm không lồi (0.34 so với 0.19 của P0). Ví dụ trapped_lovers đạt 1.00. Nhưng nó phá hỏng nhóm lồi: s1 0.24, s3 0.02, s4 0.03.

Chẩn đoán trên dữ liệu đã xem (khám phá, seed 1): độ rộng kernel là nguyên nhân chính. Trên twodiamonds:

| σ | ARI của KF |
|---|---:|
| σ đã khai báo (0.04) | 0.41 |
| 3σ | 1.00 |
| trung vị khoảng cách mọi cặp | 1.00 |

Trên hepta, KF đúng ở mọi σ đã thử. Điều này khớp với nhận xét của Graves & Pedrycz (2010) rằng kernel FCM rất nhạy với tham số kernel. Muốn chọn σ mà không dùng nhãn thì cần một tiêu chí riêng. Vòng này chưa làm việc đó.

## 4. Vì sao SPK_GA sụp trên các bộ lồi nhiều cụm

Chẩn đoán khám phá (`scripts/diag_vong3_spk.py`), làm sau khi đã có kết quả xác nhận, trên seed 1 của s1 (k = 15) và d31 (k = 31):

| | s1 | d31 |
|---|---:|---:|
| Số thành phần liên thông của đồ thị kNN | 5 | 2 |
| k-means trên embedding | 0.978 | 0.937 |
| Nhãn theo mỏ neo DPC gần nhất | 0.098 | 0.083 |
| Số cụm k-means khác nhau mà k mỏ neo DPC rơi vào | 1 / 15 | 7 / 31 |
| Khoảng cách nhỏ nhất giữa hai mỏ neo DPC | 0.0 | 0.0 |
| PFCM khởi tạo từ DPC | 0.249 | 0.254 |
| PFCM khởi tạo từ tâm k-means | **0.980** | **0.938** |

Phép nhúng NJW (chuẩn hóa theo hàng) trên đồ thị kNN dồn mỗi cụm gần như vào đúng một điểm. Ở đó mật độ cực cao và rất nhiều điểm trùng nhau. Khi ấy DPC chọn ra các mỏ neo trùng nhau, chủ yếu nằm trong cùng một cụm, và PFCM không thoát ra được. GA trong SPK_GA còn làm gộp bớt cụm: trên s1 trung bình chỉ còn 3.7/15 cụm. Đồ thị đầy đủ cho embedding mượt hơn nên DPC vẫn hoạt động (SPF_GA đạt 0.98 trên s1). Vấn đề không nằm ở bản thân PFCM: cùng PFCM đó nhưng khởi tạo tốt thì đúng.

Ở vòng chọn đã có tín hiệu của lỗi này, nhưng tôi không nhận ra. Trên r15 (k = 15), SPK_1 chỉ đạt 0.34, còn SPK_GA đạt 0.85 với trung bình 13.3/15 cụm, trong khi P0 đạt 0.99. Bộ a1 (k = 20) thì không bị (SPK_GA 0.95). Trong vòng chọn, nhóm lồi chỉ có 2 bộ nhiều cụm trên tổng 19 bộ, nên trung bình của nhóm che mất lỗi. Tập xác nhận có 7 bộ lồi với k ≥ 15, và lỗi lộ ra ở 3 trong số đó. Đây là lý do cần một tập xác nhận độc lập với nhiều kiểu bộ hơn. Ở vòng sau, nên đọc bảng theo từng bộ của vòng chọn, đừng chỉ nhìn trung bình.

## 5. Ý nghĩa cho đề tài và hướng tiếp

- Trả lời câu hỏi "kernel PFCM có giúp các bộ không lồi không":
  - Kernel hóa trực tiếp FCM/PFCM (KI, KF) với σ cố định: **không**, nó kém baseline.
  - Nhúng phổ (tương đương kernel k-means với kernel đồ thị, theo Dhillon, Guan & Kulis 2004) rồi chạy PFCM: **có**, trên nhóm không lồi (H1). Nhưng nó chưa an toàn trên nhóm lồi.
- Khi viết, chỉ nên khẳng định H1. Không viết rằng phương pháp "tốt hơn trên mọi loại dữ liệu".
- Phần GA chưa đóng góp thêm gì so với k-means trên cùng embedding. Nếu giữ GA, cần chứng minh nó đem lại điều mà k-means không có, ví dụ bậc thành viên mờ và độ điển hình để phát hiện ngoại lai.
- Ứng viên cho vòng sau (phải khai báo trước và xác nhận trên tập mới):
  1. Khởi tạo PFCM trên embedding bằng k-means++ hoặc loại điểm trùng trước khi chạy DPC.
  2. Dùng trọng tài Ncut (NC_K_GA) làm phương pháp chính.
  3. Chọn σ cho KF bằng một tiêu chí không dùng nhãn.
- Dữ liệu: các bộ đã dùng trong vòng này (34 + 27) không còn là tập giữ lại cho vòng sau.

## Tài liệu

- Graves & Pedrycz, *Kernel-based fuzzy clustering and fuzzy clustering: a comparative experimental study*, Fuzzy Sets Syst. 161:522–543, 2010. https://dblp.uni-trier.de/rec/journals/fss/GravesP10.html
- Dhillon, Guan & Kulis, *Kernel k-means, spectral clustering and normalized cuts*, KDD 2004. https://people.bu.edu/bkulis/pubs/spectral_kdd.pdf
- Zelnik-Manor & Perona, *Self-tuning spectral clustering*, NIPS 2004. https://papers.nips.cc/paper/2619-self-tuning-spectral-clustering
- Memon et al., Int. J. Fuzzy Syst. 2019 (họ KPFCM). https://link.springer.com/10.1007/s40815-018-0537-9
- Filippone, Masulli & Rovetta, PCM trong không gian đặc trưng. https://person.dibris.unige.it/masulli-francesco/papers/masulli-wilf07.pdf
