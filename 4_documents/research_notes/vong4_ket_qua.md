# Vòng 4: ba hướng sau vòng 3, kết quả

> **Đính chính (2026-12-21), xem `nghiem_thu_v2.md`.** Có một lỗi cài đặt trong đồ thị 7-NN: điểm có từ 7 bản sao trở lên bị cắt khỏi đồ thị.
> - Lỗi này gây ra ca hỏng ở h2mg_2_30. Chẩn đoán "hai đảo ngoại lai" ở mục 4 bên dưới là **sai**: đó là 10 và 9 bản sao của hai điểm.
> - Sau khi sửa lỗi và chạy lại (cùng giao thức, cùng seed), HA và HB thành **tốt hơn** (p Holm 0.036), SA và SB thành **không gây hại**. HC không đổi.
> - Lỗi được phát hiện sau khi xem kết quả, nên kết luận mới không còn thuần là kiểm định đặt trước.
> - Phần chẩn đoán waves (Ncut của lời giải sai thấp hơn nhãn thật) vẫn đúng.
> - Văn bản bên dưới giữ nguyên như khi viết, để đối chiếu.

Ngày: 2026-12-17.
- Khai báo trước: `vong4_khai_bao.md`, commit d35190c, push trước khi chạy.
- WA, WB, WC chốt ở commit 705eaa5, trước khi chạy tập xác nhận.

Số liệu thô nằm trong `data/ablation/`:
- `vong4_seen.jsonl` và bảng `vong4_select.md`: giai đoạn chọn, 61 bộ đã xem × 2 seed.
- `vong4_fresh.jsonl`: xác nhận, 34 bộ mới × 5 seed = 170 lần chạy.
- Bảng `vong4_fresh_ari.md` (metric chính) và `vong4_fresh_ami.md`.
- Chẩn đoán khám phá: `scripts/diag_vong4.py`.

Kiểm tra tái lập: trên 122 lần chạy của giai đoạn chọn, P0, SPK_GA, KM_K và KF đều trùng với vòng 3.

## Tóm tắt

1. **Chọn biến thể (dữ liệu đã xem):** WA = A_KMGA, WB = B_KMGA, WC = C_MED.
2. **Kiểm định chính theo ARI: cả ba hướng đều chưa kết luận.**
   - A_KMGA và B_KMGA cao hơn P0 khoảng +0.19 ARI. Khoảng tin cậy không chứa 0.
   - p chưa hiệu chỉnh là 0.024 và 0.026. Sau Holm qua 3 hướng, cả hai thành 0.071, vượt ngưỡng 0.05.
   - Theo AMI (metric phụ), HA và HB đạt "tốt hơn" sau Holm (0.016 và 0.025). Vì metric chính là ARI, tôi không tính đây là xác nhận.
3. **Không hướng nào qua được kiểm tra an toàn trên nhóm lồi.**
   - A và B: trung bình nhỉnh hơn P0 (+0.03 ARI). Nhưng cận dưới khoảng −0.08, nên không được viết "không gây hại".
   - C: khoảng tin cậy nằm hẳn dưới 0, [−0.066, −0.009]. Nhưng p = 0.23, nên theo luật đã khai báo chưa đủ để kết luận "gây hại".
4. **Trên nhóm không lồi, kết quả vòng 3 lặp lại trên dữ liệu mới.**
   - A_KMGA và B_KMGA hơn P0 +0.49 ARI, khoảng tin cậy [+0.27, +0.72], p = 0.0024, thắng 10/12 bộ.
   - Đây là kiểm định phụ, không hiệu chỉnh.
5. **Hướng A sửa được kiểu lỗi của vòng 3,** nhưng kiểm định phụ chưa đủ mạnh để khẳng định.
   - Trên cdc/DS1 (k = 10) và DS4 (k = 8), SPK_GA sụp còn 0.49 và 0.57. A_KMGA đạt 0.998 và 1.000.
   - A_KMGA so với SPK_GA trên nhóm lồi: +0.053, khoảng tin cậy [+0.006, +0.116], p = 0.12, chưa kết luận.
6. **PFCM/GA gần như không thêm gì so với k-means trên embedding.**
   - A_KMGA − KM_K = +0.005 ARI, khoảng tin cậy [+0.001, +0.009], p = 0.010. Có ý nghĩa thống kê nhưng nhỏ hơn ngưỡng thực tế 0.01 (ROPE đã dùng ở vòng 2).
   - Dự đoán "WA ≈ KM_K" đúng.
7. **Hướng C:** chọn σ theo trung vị nâng KF lên rất nhiều (+0.256 ARI so với KF cũ, p < 0.001). Nhưng nó chỉ ngang P0 (+0.010, p = 0.84). KF có σ tốt vẫn bám theo phân hoạch xuất phát của P0.

## 1. Kiểm định chính (ARI, 34 bộ × 5 seed, Holm qua 3 hướng)

| Hướng | So sánh | Δ | KTC 95% | p | p Holm | +/− | Kết luận |
|---|---|---:|---|---:|---:|---:|---|
| HA | A_KMGA − P0 | +0.1940 | [+0.0695, +0.3275] | 0.0238 | 0.0714 | 19/14 | chưa kết luận |
| HB | B_KMGA − P0 | +0.1902 | [+0.0658, +0.3245] | 0.0261 | 0.0714 | 19/14 | chưa kết luận |
| HC | C_MED − P0 | +0.0098 | [−0.0350, +0.0801] | 0.8446 | 0.8446 | 16/15 | chưa kết luận |

Theo AMI:
- HA: +0.206, p Holm 0.016, "tốt hơn".
- HB: +0.201, p Holm 0.025, "tốt hơn".
- HC: chưa kết luận.

Kết quả nhạy với lựa chọn metric. Đó là lý do metric chính được khai báo trước.

## 2. An toàn và các kiểm định phụ (ARI, không hiệu chỉnh)

| Mã | So sánh | Nhóm | Δ | KTC 95% | p | +/− | Kết luận |
|---|---|---|---:|---|---:|---:|---|
| SA | A_KMGA − P0 | lồi (22) | +0.031 | [−0.077, +0.132] | 0.88 | 9/12 | chưa kết luận |
| SB | B_KMGA − P0 | lồi | +0.025 | [−0.084, +0.127] | 0.90 | 9/12 | chưa kết luận |
| SC | C_MED − P0 | lồi | −0.035 | [−0.066, −0.009] | 0.23 | 9/10 | chưa kết luận |
| NA = NB | A_KMGA − P0 | không lồi (12) | +0.493 | [+0.266, +0.716] | 0.0024 | 10/2 | tốt hơn |
| NC | C_MED − P0 | không lồi | +0.091 | [−0.001, +0.261] | 0.18 | 7/5 | chưa kết luận |
| A-SPK | A_KMGA − SPK_GA | tất cả | +0.032 | [−0.000, +0.076] | 0.068 | 14/9 | chưa kết luận |
| A-SPK lồi | A_KMGA − SPK_GA | lồi | +0.053 | [+0.006, +0.116] | 0.12 | 10/7 | chưa kết luận |
| A-KM | A_KMGA − KM_K | tất cả | +0.005 | [+0.001, +0.009] | 0.010 | 14/5 | khác biệt nhỏ hơn 0.01 |
| C-KF | C_MED − KF | tất cả | +0.256 | [+0.168, +0.348] | < 0.001 | 27/6 | tốt hơn |

Ở nhóm lồi, A và B thắng rõ trên một số bộ cdc, ví dụ DS11 (0.38 → 1.00), DS7 (0.49 → 0.90) và DS16 (0.57 → 1.00). Nhưng chúng thua trên các bộ Gauss chồng lấn và thua rất nặng trên h2mg_2_30 (0.80 → 0.00). Vì thế khoảng tin cậy rất rộng.

## 3. Đối chiếu với dự đoán đã ghi

| Dự đoán | Kết quả |
|---|---|
| WA ≈ KM_K (±0.01) | đúng (+0.005) |
| WA tốt hơn SPK_GA trên nhóm lồi | đúng chiều, chưa có ý nghĩa thống kê (p = 0.12) |
| HA, HB nhiều khả năng "tốt hơn" | không đạt theo ARI sau Holm (0.071); đạt theo AMI |
| Hướng B ít rủi ro hơn trên Gauss chồng lấn | sai: trọng tài chọn lời giải phổ 93% số lần, kể cả trên h2mg_2_30 |
| HC chưa kết luận hoặc kém hơn | đúng (chưa kết luận) |
| A có thể kém P0 trên nhóm lồi | chưa kết luận; trung bình +0.03 nhưng khoảng tin cậy rộng |

## 4. Vì sao trọng tài Ncut không đỡ được (khám phá, sau xác nhận)

Trên tập mới, Ncut chọn lời giải phổ trong 93–95% số lần, nên B gần như trùng với A. Hai trường hợp phương pháp phổ hỏng cho thấy chính tiêu chí Ncut là chỗ yếu, chứ không chỉ bước tối ưu:

| Bộ | Hiện tượng | Ncut của lời giải phổ | Ncut của nhãn thật |
|---|---|---:|---:|
| h2mg/h2mg_2_30 | Đồ thị 7-NN có 3 thành phần liên thông: 1981 điểm cùng hai "đảo" 10 và 9 điểm. Với k = 2, lời giải tách hai đảo ra khỏi phần còn lại, ARI 0.00. | 0.0000 | 0.158 |
| synth/waves | Hai dải sóng có 46 cạnh kNN nối sang nhau. Lời giải cắt mỗi dải theo chiều ngang, ARI 0.00. | 0.0022 | 0.0045 |

Trong cả hai trường hợp, phân hoạch sai có Ncut thấp hơn nhãn thật. Không trọng tài nào dựa trên Ncut có thể chọn đúng ở đây. Đây là điểm yếu đã biết của phân cụm phổ với đồ thị kNN: thành phần nhỏ tách rời và các cấu trúc dài mảnh (von Luxburg 2007, mục 8).

## 5. Kết luận cho đề tài

- **Điều có thể khẳng định**, lặp lại ở hai tập dữ liệu mới độc lập (vòng 3 và vòng 4): nhúng phổ trên đồ thị 7-NN rồi phân cụm tốt hơn hẳn P0 trên dữ liệu có cụm không lồi, khoảng +0.47 đến +0.49 ARI.
  - Ở vòng 3 đây là kiểm định chính (H1).
  - Ở vòng 4 đây là kiểm định phụ, không hiệu chỉnh. Nhưng p = 0.0024, nếu nhân 3 cho phép hiệu chỉnh Holm vẫn dưới 0.05.
- **Điều chưa thể khẳng định:**
  - Phương pháp tốt hơn P0 trên mọi loại dữ liệu: HA và HB không qua Holm theo ARI.
  - Phương pháp an toàn trên dữ liệu lồi: cả ba hướng đều không qua kiểm tra an toàn.
- **Đóng góp của GA/PFCM:** trên embedding, A_KMGA chỉ hơn k-means 0.005 ARI. Nếu đề tài giữ PFCM, lý do nên là đầu ra mềm (bậc thành viên, độ điển hình), không phải độ chính xác phân cụm.
- **Kernel FCM (hướng C):** chọn σ đúng cách giúp KF rất nhiều, nhưng vẫn không vượt được P0. Không nên tiếp tục hướng này nếu mục tiêu là cụm không lồi.
- **Nếu làm vòng sau:**
  1. Xử lý các thành phần liên thông nhỏ trước khi nhúng phổ, ví dụ coi chúng là ngoại lai. PFCM có độ điển hình T, nên có thể làm việc này tự nhiên.
  2. Dùng một tiêu chí chọn giữa P0 và lời giải phổ khác Ncut, vì chính Ncut sai ở các bộ trên.

  Cả hai cần khai báo trước và một tập xác nhận mới. 95 bộ đã dùng (61 + 34) không còn là dữ liệu giữ lại.

## Tài liệu

- Ng, Jordan & Weiss, *On spectral clustering: analysis and an algorithm*, NIPS 2001. https://papers.nips.cc/paper/2092-on-spectral-clustering-analysis-and-an-algorithm
- von Luxburg, *A tutorial on spectral clustering*, Statistics and Computing 17, 2007. https://arxiv.org/abs/0711.0189
- Garreau, Jitkrittum & Kanagawa, *Large sample analysis of the median heuristic*, 2017. https://arxiv.org/abs/1707.07269
- Dhillon, Guan & Kulis, *Kernel k-means, spectral clustering and normalized cuts*, KDD 2004. https://people.bu.edu/bkulis/pubs/spectral_kdd.pdf
