# Giai đoạn 5: test một lần trên 10 bộ của bài báo (cấu hình đã đóng băng)

Ngày: 2026-12-15. Cấu hình được đóng băng trong [ket_qua_giai_doan_2_4.md](ket_qua_giai_doan_2_4.md) trước khi chạy.

- Thiết lập: 30 seed (seed của `final_test.py`) × 10 bộ, tổng 300 bản ghi.
- Baseline khớp `final_test.jsonl` từng chữ số ở cả 300/300 bản ghi.
- Bảng đầy đủ: `data/ablation/test_analysis_ari.md` và `test_analysis_ami.md`.

## Kết quả chính (ARI, mức dataset, n = 10)

| Nhánh | ARI | Δ so baseline | 90% CI | Wilcoxon p | SD trung bình | Bộ tốt hơn / xấu hơn (có ý nghĩa) |
|---|---:|---:|---|---:|---:|---:|
| Bài báo (Kuo et al. 2023, A2) | 0.5581 | | | | | |
| baseline `corrected_reference` | 0.5368 | — | | | 0.0342 | — |
| C\* = Lamarckian | 0.5502 | +0.0134 | [−0.017, +0.052] | 0.92 | 0.0177 | 4 / 3 |
| **Quy tắc A (khai báo trước)** | **0.5586** | **+0.0219** | [−0.002, +0.060] | 0.49 | 0.0192 | 4 / 2 |
| A_sym (thăm dò) | 0.5583 | +0.0215 | [−0.002, +0.060] | 0.49 | 0.0196 | 4 / 2 |
| Quy tắc B (đã loại trên dev) | 0.4295 | −0.1073 | | 0.63 | | 3 / 5 |
| M4 nguyên bản của main | 0.5407 | +0.0039 | [−0.028, +0.038] | 0.77 | **0.0104** | 4 / 2 |
| w-sweep (không GA) | 0.5443 | +0.0075 | [−0.037, +0.056] | 0.43 | 0.0111 | 2 / 7 |

Theo AMI, thứ tự gần như giữ nguyên: baseline 0.5948, quy tắc A 0.6051, M4 0.6059. M4 có AMI cao nhất và chỉ thua có ý nghĩa ở 1 bộ.

## Đọc kết quả cho trung thực

1. **Quy tắc A chạm đúng mức số của bài báo**: 0.5586 so với 0.5581. Đây là lần đầu một cấu hình không dùng nhãn của dự án đạt được mức này. Nhưng chênh lệch so với baseline **không có ý nghĩa ở mức dataset** (p = 0.49, CI chứa 0). Phát biểu bảo vệ được là: "ngang bài báo, không kém baseline". Không được viết là "vượt".
2. **Gần như toàn bộ mức tăng đến từ Iris.** Iris tăng từ 0.549 lên 0.747, đóng góp khoảng +0.020 vào trung bình 10 bộ. Lamarckian loại được các seed tệ của baseline trên Iris; SD ở Iris giảm từ 0.143 xuống 0.021.
3. **Bộ phân xử làm đúng việc của nó trên Ecoli.**
   - C\* trên Ecoli chỉ đạt 0.425.
   - Quy tắc A thấy baseline đã gộp các cặp cụm đơn mode, nên chọn baseline cho 21 trên khoảng 30 seed. Kết quả 0.512, ngang baseline 0.506.
   - Vậy cơ chế "ổn định của Lamarckian + giữ lại nghiệm gộp khi gộp là hợp lý" hoạt động trên đúng bộ đã thúc đẩy thiết kế.
4. **Nhưng dev không dự báo được kết quả này.** Trên bộ dev phân xử tổng hợp, quy tắc A (0.592) thua baseline (0.6005). Vì vậy mức tăng ở test phải được coi là chưa xác nhận, cần một bộ test độc lập khác.
5. **Hai bộ thua có ý nghĩa: Wine (−0.018) và Aggregation (−0.009).** Lamarckian kéo nghiệm về một điểm cố định hơi kém hơn. Cả M4 lẫn C\* đều cho Wine 0.835.
6. **Độ tin cậy là đóng góp chắc nhất.**
   - SD trung bình giữa các seed: quy tắc A 0.019, M4 0.010, baseline 0.034.
   - M4 của main có SD thấp thứ hai (sau w-sweep), mà không làm giảm ARI hay AMI trung bình.
7. **Quy tắc B và multistart thất bại**, đúng như trên dev. Riêng multistart chỉ được chạy ở dev (giai đoạn 3).

## Điều này nghĩa là gì cho bài báo

- **Luận điểm chính, có số liệu đỡ:**
  - Trong họ DP-GA-PFCM, các thành phần ở phía bộ tối ưu không nâng được ARI trung bình. Cả 5 yếu tố đều tương đương baseline trong ROPE ±0.01 trên dev.
  - Lamarckian và M4 làm SD giữa các seed giảm khoảng 2–3 lần.
  - Thêm một bộ phân xử không nhãn dựa trên dip test, giữ lại nghiệm gộp khi cặp cụm bị gộp là đơn mode, thì đạt mức số của bài báo (0.5586).
- **Không được tuyên bố:** "vượt bài báo", hay "vượt baseline có ý nghĩa".
- **Nên làm thêm trước khi nộp:**
  - Chạy trên một bộ test độc lập thứ hai, ví dụ các bộ trong `04_datasets_mo_rong`, với cấu hình đóng băng này.
  - So phương sai bằng bootstrap tỉ số SD trên seed ghép cặp.
  - Gửi email tác giả về fitness và miền tìm kiếm.
