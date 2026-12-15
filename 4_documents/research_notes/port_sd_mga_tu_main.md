# Giai đoạn 1: port các thành phần SD-MGA-PFCM của branch main sang phuongtt

Ngày: 2026-12-15. Kế hoạch gốc: `reports/Kết hợp SD MGA PFCM với phuongtt.md`, mục kế hoạch thực nghiệm.

## Cờ cấu hình mới (mặc định đều TẮT, baseline phuongtt không đổi)

| Cờ | Giá trị | Thành phần của main | Ghi chú |
|---|---|---|---|
| `center_selection` | `topk` (mặc định) / `dispersion` | H2, D-DPC | chọn tâm tham lam theo ρ·δ·φ |
| `dispersion_cap` | `true` (mặc định khi bật dispersion) / `false` | | `true` = min(1, d/dc) như tài liệu của main ghi; `false` = đúng code của main |
| `separation_regularizer` | λ ≥ 0, mặc định 0 | H1 | |
| `separation_mode` | `absolute` / `relative` | | `absolute` = λ/(min‖vj−vl‖²+ε) của main; `relative` = λ·\|J\|·XB, không phụ thuộc thang đo |
| `penalize_degenerate_centers`, `min_center_distance`, `degenerate_penalty` | false, 0.02, 1e5 | rào chặn tâm trùng | |
| `selection` | `inverse` / `linear` | roulette tuyến tính của main | |
| `mutation_precision_range` | false / true | k ∈ {4..20} theo Eq.(16) | trên main cờ này mặc định TRUE, kể cả cho M0 |

Lamarckian và `fcm_reference` đã có sẵn trên phuongtt. Các cờ H1/rào chặn không có trong GPU kernel nên tự động chạy CPU.

## Kiểm chứng

- **Port trung thực:** `configs/main_sd_mga_pfcm.json` chạy trên code phuongtt cho ARI **trùng từng chữ số** với code của main (worktree `origin/main`) trên iris/wine/glass × seed 1000, 1001. Iris seed 1000 cho 0.689756, khớp `ablation_30runs_raw.csv` của main.
- **Baseline không đổi:** `corrected_reference.json` cho kết quả trùng từng chữ số trước và sau thay đổi trên cùng 6 cặp.
- **Test:** `tests/test_ported_flags.py` kiểm tra:
  - mỗi cờ thực sự đổi hành vi;
  - các cờ chỉ có trên CPU không đi vào GPU kernel (giả lập GPU);
  - D-DPC có chặn chọn cụm thật thay vì cụm 3 điểm ở xa, trong khi bản không chặn chọn cụm ở xa;
  - chế độ `relative` không đổi khi phóng to dữ liệu 10 lần;
  - validator từ chối giá trị sai.

  Tổng cộng 38 test đạt.

## Việc tiếp theo (giai đoạn 2)

Ablation giai thừa trên tập **dev** với baseline `corrected_reference`, mỗi thành phần là một cờ. Chỉ số chính là ARI và AMI, kèm std/IQR giữa các seed và ngân sách khớp nhau. Các kết luận null cũ (B1) cần chạy lại nếu trước đây chạy trên máy có CUDA.
