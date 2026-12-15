# Vòng 2: kết quả

Ngày: 2026-12-15. Khai báo trước: `vong2_tong_quan_va_khai_bao.md`, commit 92b7278, push trước khi chạy.

Số liệu thô nằm trong `data/ablation/`:
- `vong2_{dev,arb,heldout,uci,test}.jsonl`
- bảng `vong2_select.md`
- bảng `vong2_heldout_{ari,ami}.md`, `vong2_uci_ari.md`, `vong2_test_ari.md`

## Tóm tắt

1. **Quy tắc chọn đã khai báo trả về W = P0 (baseline).** Trên dev + bộ phân xử (18 bộ × 5 seed), không ứng viên nào hơn baseline quá 0.005 ARI.
   - ICL_02 đứng đầu về số thô (0.5722 so với 0.5704) nhưng nằm trong nhóm hòa, nên luật chọn phương pháp nhanh nhất.
2. **Trên held-out 34 bộ mới, kiểm định chính (W = P0 so với M4) chưa kết luận được.**
   - M4 cao hơn trung bình +0.028 ARI. Khoảng tin cậy bootstrap là [+0.002, +0.060], không chứa 0.
   - Nhưng Wilcoxon p = 0.63, và số bộ M4 hơn và kém đúng bằng nhau: 14/14.
   - Theo tiêu chí đặt trước (cần cả p < 0.05 lẫn cận dưới khoảng tin cậy > 0), **không được nói** M4 tốt hơn baseline.
3. **Mức tăng tập trung ở vài bộ, chứ không lan đều.** M4 tăng mạnh ở 5 bộ:
   - fcps/atom: +0.17
   - fcps/target: +0.25
   - graves/ring_outliers: +0.37
   - wut/z3: +0.21
   - sipu/pathbased: +0.05

   Ở phần lớn các bộ còn lại, M4 kém đi một chút (khoảng −0.01). Vì vậy trung bình tăng mà kiểm định dấu hạng không thấy.
4. **Gộp cả 67 bộ** (đã gồm các tập dùng để chọn, nên chỉ mang tính **khám phá**): ICL_02 có trung bình cao nhất, +0.015 so với P0, nhưng Wilcoxon p = 0.49 và 24/22 bộ.
   - Không phương pháp nào tốt hơn baseline một cách có ý nghĩa.
   - Trong số các phương pháp có số bộ hơn nhiều hơn số bộ kém, gần ngưỡng nhất là quy tắc A (35/22, p = 0.083).
5. **M4 nhanh hơn khoảng 2.6 lần** (2.9 s so với 7.5 s mỗi lần chạy trên held-out) và **SD giữa các seed bằng một nửa** (0.015 so với 0.028). Đây là ưu điểm ổn định duy nhất lặp lại được ở cả ba tập độc lập (test-10, UCI-5, held-out-34).

## Kiểm định chính trên held-out (đặt trước)

34 bộ, mỗi bộ 10 seed.

| So sánh | Δ ARI | KTC 95% | Wilcoxon p | bộ +/− | Kết luận |
|---|---:|---|---:|---:|---|
| P0 − P2 (M4) | −0.0280 | [−0.0600, −0.0021] | 0.633 | 14/14 | chưa kết luận |
| P0 − P2, AMI | −0.0240 | [−0.0510, −0.0030] | 0.601 | 14/14 | chưa kết luận |

## Bảng tổng hợp ARI theo tập

| Phương pháp | dev (10) | phân xử (8) | held-out (34) | UCI (5) | test (10) | gộp 67 bộ | Δ vs P0 [KTC 95%] | p | +/− |
|---|---:|---:|---:|---:|---:|---:|---|---:|---:|
| ICL_02 | 0.5447 | 0.6065 | 0.5190 | 0.3098 | 0.5443 | **0.5215** | +0.0146 [+0.0006, +0.0316] | 0.488 | 24/22 |
| ICL_all | 0.5423 | 0.6067 | 0.5167 | 0.3129 | 0.5449 | 0.5203 | +0.0134 [−0.0005, +0.0301] | 0.316 | 30/22 |
| A_dip_P2 | 0.5428 | 0.5695 | 0.5233 | 0.3097 | 0.5471 | 0.5193 | +0.0125 [−0.0036, +0.0313] | 0.659 | 30/30 |
| SIL_02 (tham chiếu) | 0.5457 | 0.5658 | **0.5252** | 0.3051 | 0.5393 | 0.5188 | +0.0120 [−0.0038, +0.0306] | 0.317 | 25/24 |
| P2 = M4 | 0.5428 | 0.5642 | 0.5233 | 0.3097 | 0.5440 | 0.5182 | +0.0114 [−0.0054, +0.0307] | 0.669 | 30/30 |
| BIC_02 | 0.5459 | 0.5919 | 0.5123 | 0.3035 | 0.5464 | 0.5163 | +0.0095 [−0.0017, +0.0237] | 0.956 | 24/25 |
| A_dip_P1 (quy tắc A) | 0.5495 | 0.5917 | 0.5057 | 0.3019 | **0.5636** | 0.5159 | +0.0091 [−0.0014, +0.0217] | 0.083 | 35/22 |
| A_split_P1 | 0.5495 | 0.5917 | 0.5055 | 0.3019 | 0.5636 | 0.5159 | +0.0090 [−0.0014, +0.0216] | 0.083 | 35/22 |
| P3 = M4, chặn D-DPC | 0.5388 | 0.5648 | 0.5180 | 0.3085 | 0.5435 | 0.5149 | +0.0080 [−0.0086, +0.0263] | 0.808 | 30/30 |
| BIC_all | 0.5453 | 0.5992 | 0.5061 | 0.3066 | 0.5456 | 0.5141 | +0.0072 [−0.0037, +0.0211] | 0.687 | 27/26 |
| P1 = Lamarckian | 0.5495 | 0.5780 | 0.5057 | 0.3034 | 0.5529 | 0.5128 | +0.0060 [−0.0055, +0.0192] | 0.275 | 33/24 |
| P0 = baseline | 0.5463 | 0.6005 | 0.4953 | 0.2880 | 0.5413 | 0.5068 | | | |
| WS = w-sweep | 0.5403 | 0.5580 | 0.4819 | 0.2673 | 0.5395 | 0.4923 | −0.0146 [−0.0345, +0.0047] | 0.098 | 23/36 |

Ghi chú:
- UCI và test chạy 5 seed. Baseline trên test cho 0.5413, khớp mức 0.5368 với 30 seed ở vòng 1.
- Trên UCI, ICL_all hơn baseline ở cả 5/5 bộ, nhưng p = 0.0625 là sàn của Wilcoxon với n = 5.

## Kiểm tra các dự đoán từ tài liệu

| Dự đoán (đặt trước) | Kết quả | Kết luận |
|---|---|---|
| BIC chọn lời giải nhiều cụm thường hơn ICL (Baudry et al. 2010) | 18/35 so với 17/35, chỉ tính các lần chạy mà các ứng viên có số cụm khác nhau | **Không thấy khác biệt.** Lý do: các ứng viên ở đây hầu như luôn có đủ k cụm. BIC và ICL khác nhau ở *vị trí tâm*, không ở *số cụm*. ICL thắng vì phạt các phân hoạch chồng lấn |
| A_split chọn lời giải gộp thường hơn A_dip (double dipping, Gao et al. 2024) | Trên dev và phân xử: quyết định giống hệt nhau ở mọi lần chạy. Trên held-out: 1/11 so với 0/11 | **Hướng đúng nhưng hầu như không có tác dụng.** Trên dữ liệu này, khi trục được ước lượng trên nửa kia thì p-value của dip test vẫn ở cùng phía ngưỡng |
| Silhouette nghiêng về lời giải gộp, nên chỉ để tham chiếu | Trên held-out, SIL_02 cao nhất (0.525). Trên dev và phân xử thì kém (0.555) | Loại silhouette khỏi tập chọn là đúng: nếu được chọn trên dev, nó sẽ không thắng. Kết quả cao trên held-out là may về phân bố dữ liệu, không được dùng để kết luận |

## Giới hạn chung: cụm không lồi

Trên 6/34 bộ held-out, mọi phương pháp đều có ARI ≤ 0.1:
- graves/line, graves/ring
- sipu/spiral
- fcps/chainlink
- wut/mk2, wut/twosplashes

wut/windows chỉ nhỉnh hơn một chút: tốt nhất là P1 với 0.12.

Đây là các cụm dạng vòng, xoắn ốc, chuỗi hoặc dải. Toàn bộ họ phương pháp trong dự án (DPC → GA → PFCM) đều gán điểm theo khoảng cách tới tâm, nên không biểu diễn được loại cụm này. Thay đổi GA, fitness hay trọng tài đều không sửa được. Muốn cải thiện ở đây cần đổi biểu diễn, ví dụ kernel PFCM hoặc bước nhúng phổ trước PFCM. Đây là việc ngoài phạm vi tái lập bài báo.

## Phương pháp tốt nhất

Câu trả lời trung thực có hai phần.

- **Theo giao thức đã khai báo, phương pháp thắng là baseline (P0).** Chưa có bằng chứng thống kê rằng phương pháp nào trong 12 ứng viên tốt hơn nó.
- **Nếu phải chọn một cấu hình để dùng tiếp, đề xuất ICL_02.** Cách làm: chạy cả P0 và M4, khởi tạo GMM chéo tại từng phân hoạch, chọn phân hoạch có ICL nhỏ hơn. Lý do:
  - ICL_02 có trung bình cao nhất trên 67 bộ, đứng đầu về số thô trên tập chọn, và không có tập nào nó kém baseline quá 0.002.
  - Giá: khoảng 1.4 lần thời gian của baseline (P0 + M4 = 10.4 s so với 7.5 s), chưa tính 2 lần chạy GMM. Trên held-out, ICL_02 hơn baseline ở 13 bộ và kém ở 10 bộ.
  - Đây là đề xuất **khám phá**. Nó cần một tập độc lập mới, khai báo trước, để xác nhận.
- **Nếu ưu tiên tốc độ và độ ổn định, dùng M4 một mình.**
  - Nhanh hơn 2.6 lần; SD giữa seed bằng khoảng một nửa baseline, nhỏ hơn baseline ở cả ba tập độc lập.
  - Trung bình ngang hoặc cao hơn baseline ở cả ba tập độc lập.
  - Đổi lại, kém nhẹ ở nhiều bộ dễ, và kém rõ trên hai bộ tổng hợp mất cân bằng 5 chiều (tiny_sep3.0_D5: −0.17, tiny_sep4.0_D5: −0.10).

So với bài báo, vòng 1 đã ghi nhận quy tắc A trên test-10 đạt 0.5586, ngang con số 0.5581 công bố. Vòng 2 không thay đổi kết luận đó: không phương pháp nào **vượt có ý nghĩa** bài báo hay baseline đã sửa.

## Các bước tiếp theo đáng làm

1. **Xác nhận ICL_02** trên một tập mới, khai báo trước, ví dụ battery `other` và các bộ n > 3000 đã loại ở vòng này (lấy mẫu con). Dùng 30 seed và kiểm định ở mức bộ.
2. **Kernel PFCM** (khoảng cách RBF trong PFCM) cho nhóm 6 bộ không lồi. Đây là nơi duy nhất còn khoảng cách lớn (ARI ≈ 0).
3. **Kiểm định chọn lọc đầy đủ** theo Gao et al. (p-value có điều kiện) thay cho dip test. A_split cho thấy cách sửa một phần không đổi được quyết định, nên nếu đi tiếp theo hướng này thì phải làm bản đầy đủ.
