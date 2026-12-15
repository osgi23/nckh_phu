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

---

# Kết quả (chạy sau khi khai báo)

150 bản ghi (5 bộ × 30 seed). Bảng đầy đủ: `data/ablation/independent_uci_ari.md` và `independent_uci_ami.md`.

| Nhánh | ARI TB | Δ | Bộ tốt hơn / xấu hơn (có ý nghĩa) | SD TB | AMI TB |
|---|---:|---:|---:|---:|---:|
| baseline | 0.2914 | — | — | 0.0094 | 0.2878 |
| C\* Lamarckian | 0.3009 | +0.0096 | 3 / 0 (hướng tăng ở 5/5 bộ) | 0.0098 | 0.2969 |
| **Quy tắc A** | **0.3005** | **+0.0091** | 3 / 0 (hướng tăng ở 5/5 bộ) | 0.0098 | 0.2961 |
| A_sym (thăm dò) | 0.3012 | +0.0099 | 3 / 0 | 0.0097 | 0.2970 |
| Quy tắc B | 0.1345 | −0.1569 | 1 / 3 | 0.0042 | 0.1480 |
| **M4 của main** | **0.3088** | **+0.0174** | 3 / 0 (4/5 bộ) | **0.0033** | **0.3187** |

## Đối chiếu với tiêu chí đặt trước

- **Mức tăng của quy tắc A: ĐƯỢC XÁC NHẬN VỀ HƯỚNG.** ARI cao hơn baseline ở cả 5/5 bộ. Ba bộ tốt hơn có ý nghĩa (ionosphere, statlog, wdbc), không bộ nào xấu hơn. Wilcoxon ở mức dataset cho p = 0.0625, đúng bằng sàn khi n = 5.
- **Độ lớn của mức tăng nhỏ hơn ở test:** +0.009 so với +0.022. Điều này khớp với nhận định rằng phần lớn mức tăng ở test đến từ riêng Iris.
- **Mức giảm phương sai của quy tắc A: KHÔNG được xác nhận.** SD của quy tắc A là 0.0098, baseline là 0.0094. Trên các bộ này baseline vốn đã ổn định; riêng yeast thì Lamarckian còn làm SD tăng.

## Phát hiện thêm

- **M4 của main tốt nhất trên bộ xác nhận độc lập**, cả về ARI (0.3088), AMI (0.3187) lẫn SD (0.0033, khoảng một phần ba baseline).
- **Yeast cho thấy chiều ngược lại của Ecoli.** Ở đây giữ đủ k = 10 cụm (M4: 9.9 cụm, ARI 0.126) **tốt hơn** gộp cụm (baseline 4.4 cụm, ARI 0.067). Quy tắc A chọn nghiệm gộp ở một phần các seed, nên chỉ đạt 0.077.
- **Bộ phân xử dip test vì thế chưa đủ.** Nó đúng trên Ecoli, nhưng sai trên Yeast, dù cả hai đều có lớp tí hon. Đây là giới hạn đã được nêu trong tài liệu: kiểm định có công suất thấp trên cụm nhỏ nên thiên về gộp.

## Kết luận tổng hợp: test và xác nhận

| | Test (10 bộ bài báo) | Xác nhận (5 bộ UCI) |
|---|---|---|
| Quy tắc A so với baseline | +0.022, p = 0.49 (chủ yếu Iris); 4 bộ tốt / 2 bộ xấu | +0.009, 5/5 bộ cùng hướng; 3 bộ tốt / 0 bộ xấu |
| M4 so với baseline | +0.004; SD thấp | +0.017; SD thấp nhất |
| Bộ tốt nhất | Quy tắc A (0.5586 ≈ bài báo) | M4 |

**Phát biểu bảo vệ được:**
1. Lamarckian cho mức tăng ARI **nhỏ nhưng nhất quán về hướng** trên dữ liệu độc lập.
2. M4 của main (Lamarckian cộng rào chặn tâm trùng, giữ đủ k cụm) là cấu hình **tin cậy nhất**: SD thấp nhất ở cả hai bộ.
3. Việc nên gộp cụm hay giữ đủ k cụm **phụ thuộc vào từng bộ dữ liệu**: gộp có lợi trên Ecoli, có hại trên Yeast. Chưa có bộ phân xử không nhãn nào giải quyết được cả hai trường hợp.

Không được tuyên bố bất kỳ cấu hình nào "vượt" có ý nghĩa ở mức dataset.
