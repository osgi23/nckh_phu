# Khai báo trước — giai đoạn 2 đến 5

Ngày: 2026-12-15. File này được commit **trước khi** đọc bất kỳ kết quả nào của giai đoạn 2. Mục đích là khóa trước các quy tắc quyết định, để kết quả không thể tác động ngược lên cách chọn.

## Giai đoạn 2–3: ablation giai thừa trên dev

- Script: `scripts/ablation_dev.py`. Dữ liệu: 10 bộ dev của `screen.py` (pima, rice, wifi và 7 Gaussian tổng hợp). Mỗi ô chạy 5 seed, dùng đúng seed của `screen.py`.
- Năm yếu tố D, S, L, B, G, mỗi yếu tố bật/tắt, tạo thành 32 ô. Thêm 3 nhánh: `m4_faithful`, `wsweep`, `multistart`.
- Suy luận chính đặt ở **mức dataset** (n = 10):
  - Wilcoxon hai phía, hiệu chỉnh Holm trên 5 yếu tố.
  - Kết luận "tương đương" chỉ khi CI bootstrap 90% của Δ nằm trọn trong ROPE ±0.01 ARI.
  - Độ tin cậy đo bằng log tỉ số SD giữa các seed.
- **Quy tắc chọn cấu hình "đủ k cụm, phương sai thấp"** (gọi là C*) cho giai đoạn 4–5:
  1. Trong 32 ô, chỉ giữ các ô có Δ ARI trung bình so với `00000` không âm quá ROPE, tức Δ ≥ −0.01.
  2. Trong số đó, chọn ô có SD trung bình giữa các seed nhỏ nhất.
  3. Nếu hai ô chênh nhau dưới 10% SD, chọn ô có ít yếu tố bật hơn.
- Một yếu tố chỉ được gọi là "có tác dụng" khi p sau Holm < 0.05. Các trường hợp còn lại ghi là null hoặc tương đương theo ROPE.

## Giai đoạn 4: bộ phân xử không nhãn

Vấn đề: trên dev, baseline **không bao giờ** gộp cụm, nên dev hiện có không chứa tín hiệu để kiểm tra bộ phân xử. Vì vậy cần khai báo trước một **bộ dev phân xử** tổng hợp. Bộ này dựng từ cơ chế đã chẩn đoán, không dựng từ nhãn của Ecoli:

- **Nhóm "gộp có lợi"**, mô phỏng cơ chế: lớp rất mất cân bằng, có lớp tí hon nằm chồng lên lớp lớn.
  - k = 8, kích thước lớp [140, 80, 50, 35, 20, 6, 3, 3].
  - 5 lớp lớn đặt cách đều; 3 lớp tí hon đặt cách tâm một lớp lớn 1.5σ.
  - Hai mức khoảng cách tâm (3, 4) nhân hai số chiều (2, 5), thành 4 cấu hình.
- **Nhóm "gộp có hại"**: lớp cân bằng, k bằng số lớp thật.
  - 3 lớp × 50 điểm, D = 4: lớp 0 cách 6; lớp 1–2 cách 2.5 hoặc 3.0 (2 cấu hình).
  - 4 lớp × 50 điểm, D = 4, cách 3 hoặc 4 (2 cấu hình).
- Mỗi cấu hình 5 seed. Mọi điểm dữ liệu được chuẩn hóa min-max.

**Quy tắc A (khai báo trước, không tinh chỉnh):** đầu vào là nghiệm đủ k cụm Z_k (từ C*) và nghiệm không ràng buộc Z_u (baseline `00000`, cùng seed).

1. Nếu Z_u có đúng k cụm, chọn Z_k.
2. Nếu Z_u có ít cụm hơn, xét từng cặp cụm (i, j) của Z_k bị Z_u nhập lại, tức đa số điểm của cả hai cụm mang cùng một nhãn trong Z_u.
3. Với mỗi cặp, chiếu các điểm của i ∪ j lên đường thẳng nối hai tâm, rồi chạy Hartigan dip test.
4. Nếu **mọi** cặp bị nhập đều đơn mode (p > 0.05), chọn Z_u. Ngược lại chọn Z_k.

**Quy tắc B:** áp dụng trực tiếp lên Z_k. Lặp lại việc nhập cặp cụm gần nhất nếu cặp đó đơn mode theo dip (p > 0.05), cho tới khi không còn cặp nào. Ngưỡng α = 0.05 cố định, không quét.

**Đánh giá:**
- So ARI của quy tắc với Z_k, Z_u và oracle trên bộ dev phân xử, và trên dev gốc (ở đó baseline không gộp, nên quy tắc A trùng Z_k).
- Báo cáo số cấu hình quy tắc chọn đúng. Không chỉnh ngưỡng theo kết quả.

## Giai đoạn 5: test một lần

- Cấu hình bị đóng băng sau giai đoạn 4.
- Chạy 30 seed trên 10 bộ của bài báo, dùng seed của `final_test.py`. Các nhánh: baseline, C*, quy tắc được chọn, w-sweep.
- Chỉ số chính ARI, kèm AMI.
- Kiểm định: Wilcoxon theo từng dataset, Holm; ở mức dataset (n = 10) có ROPE.
- Báo cáo đủ, kể cả khi kết quả âm.
