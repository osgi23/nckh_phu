# Xác nhận độc lập: khai báo trước khi chạy

Ngày: 2026-12-15. File này được commit **trước** khi chạy.

## Vì sao không dùng `04_datasets_mo_rong`

Thư mục này có 4 bộ: pima, rice, wifi và room_occupancy.
- Ba bộ đầu (pima, rice, wifi) **đã nằm trong tập dev** dùng để chọn C\*, nên không độc lập.
- room_occupancy có 20.560 mẫu, khoảng 78 giây mỗi lần chạy, và ARI baseline chỉ 0.017, nên gần như không mang tín hiệu.

## Bộ dữ liệu xác nhận

Nguồn: bộ benchmark clustering-data-v1 của Gagolewski (SoftwareX 20:101270, 2022), commit `1f18701`, battery `uci`.
- Lấy **toàn bộ** các bộ trong battery này, trừ những bộ đã có trong test của bài báo (ecoli, glass, wine).
- Dự án chưa từng dùng bất kỳ bộ nào trong đó.

| Bộ | n | D | k | Ghi chú |
|---|---:|---:|---:|---|
| ionosphere | 351 | 34 | 2 | |
| sonar | 208 | 60 | 2 | nhiều chiều |
| statlog (image segmentation) | 2310 | 19 | 7 | lớp cân bằng |
| wdbc | 569 | 30 | 2 | |
| yeast | 1484 | 8 | 10 | rất mất cân bằng, có lớp 5 điểm (giống Ecoli) |

Dữ liệu có giấy phép AGPL-3.0 nên **không** được chép vào repo. Muốn tái lập thì clone repo `gagolews/clustering-data-v1` ở commit trên.

## Cách chạy và kiểm định

- Mỗi feature được chuẩn hóa min-max như `common/data.py`.
- Cấu hình **giữ nguyên** như đã đóng băng: C\* = Lamarckian, quy tắc A là nhánh chính; A_sym và B là nhánh phụ; thêm M4 của main.
- 30 seed, sinh bằng `SeedSequence([2026, 500+i, run])`.
- Kiểm định: Wilcoxon ghép cặp theo seed trên từng bộ, Holm trên 5 bộ.
- Vì n = 5, Wilcoxon ở mức dataset **không thể** đạt p < 0.05 (sàn p của phép thử là 0.0625). Do đó kết luận chính dựa trên kiểm định theo từng bộ, cộng với hướng của trung bình.

## Tiêu chí, đặt trước

- **Mức tăng ở test (+0.022 ARI, chủ yếu từ Iris) được coi là "được xác nhận"** khi có đủ hai điều:
  1. Quy tắc A có ARI trung bình trên 5 bộ ≥ baseline.
  2. Số bộ tốt hơn có ý nghĩa (Holm) ≥ số bộ xấu hơn có ý nghĩa.
- **Mức giảm phương sai được coi là "được xác nhận"** khi SD trung bình giữa các seed của quy tắc A nhỏ hơn của baseline.
