# Kết quả giai đoạn 2–4 (dev) và cấu hình đóng băng cho test

Ngày: 2026-12-15. Quy tắc quyết định đã được khai báo trước trong [khai_bao_truoc_giai_doan_2_4.md](khai_bao_truoc_giai_doan_2_4.md) và commit trước khi chạy.

## Giai đoạn 2: ablation giai thừa 2^5 trên dev

1750 lần chạy (32 ô cộng 3 nhánh, × 10 bộ dev × 5 seed). Bảng đầy đủ ở `data/ablation/analysis_ari.md` và `analysis_ami_main_effects.md`.

| Yếu tố (thành phần của main) | Δ ARI | 90% CI | p Holm | ROPE ±0.01 | log tỉ số SD |
|---|---:|---|---:|---|---:|
| D: D-DPC có chặn | +0.0007 | [+0.0000, +0.0019] | 1.00 | tương đương | −0.03 |
| S: H1 phạt phân tách + rào chặn | **−0.0045** | [−0.0077, −0.0017] | 0.098 | tương đương | **+0.19** (tăng SD) |
| L: Lamarckian | +0.0024 | [−0.0004, +0.0059] | 1.00 | tương đương | **−0.54** (SD ×0.58) |
| B: miền tìm kiếm của main, b = 0.1 | −0.0011 | [−0.0047, +0.0018] | 1.00 | tương đương | −0.00 |
| G: roulette tuyến tính + k ∈ {4..20} | −0.0007 | [−0.0026, +0.0014] | 1.00 | tương đương | −0.11 |

- **Không yếu tố nào cải thiện ARI trung bình.** Cả năm đều nằm trong ROPE ±0.01, tức tương đương baseline.
- **H1 hơi có hại.** Theo ARI: p thô 0.02, p sau Holm 0.098. Theo AMI: Δ −0.0032, p sau Holm 0.049. H1 cũng làm SD tăng.
- **Lamarckian là thành phần duy nhất giảm phương sai rõ.** SD giữa các seed còn khoảng 58%; CI của log tỉ số là [−0.71, −0.37].
- **Không có tương tác hai yếu tố nào đáng kể.**

Các nhánh còn lại:

| Nhánh | ARI | Δ so baseline | SD trung bình | số lần chạy có < k cụm |
|---|---:|---:|---:|---:|
| baseline `00000` | 0.5463 | — | 0.0094 | 0/50 |
| `00100` (chỉ Lamarckian) | 0.5495 | +0.0032 | **0.0047** | 0/50 |
| `11111` (đủ 5 thành phần, D có chặn) | 0.5409 | −0.0053 | 0.0071 | 0/50 |
| `m4_faithful` (M4 của main, nguyên bản) | 0.5428 | −0.0035 | 0.0095 | 0/50 |
| w-sweep | 0.5403 | −0.0059 | 0.0031 | 0/50 |
| multistart PFCM, cùng ngân sách | 0.4413 | −0.1050 | 0.0008 | 10/50 |

Ghi chú:
- Multistart thực tế rẻ hơn ngân sách danh nghĩa, vì PFCM hội tụ sớm.
- Multistart chọn theo J₂ nên thiên về nghiệm sụp cụm. Vì vậy nó không phải đối chứng mạnh, nhưng cho thấy DPC + GA tốt hơn khởi tạo ngẫu nhiên.

**C\* = `00100`** (chỉ Lamarckian), chọn theo quy tắc đã khai báo: ô có SD nhỏ nhất trong các ô có Δ ≥ −0.01; khi hòa thì chọn ô ít yếu tố hơn.

## Giai đoạn 4: bộ phân xử

Bộ dev phân xử tổng hợp gồm 8 cấu hình × 5 seed. Trên dev gốc, baseline không bao giờ gộp cụm.

| | Z_u (baseline) | Z_k (C\*) | Quy tắc A | Quy tắc B | A_sym (thăm dò) | oracle |
|---|---:|---:|---:|---:|---:|---:|
| bộ phân xử | **0.6005** | 0.5780 | 0.5917 | 0.2769 | 0.5962 | 0.6111 |
| dev gốc | 0.5463 | 0.5495 | 0.5495 | 0.0856 | — | 0.5523 |

**Phát hiện ngoài dự kiến:** C\* (Lamarckian) **gộp cụm nhiều hơn** baseline trên dữ liệu có lớp tí hon nhiều chiều.

- Ở `tiny_sep4.0_D5`, C\* chỉ còn 3.6 cụm so với 7.8 của baseline, và ARI giảm từ 0.441 xuống 0.367.
- Như vậy, phần giảm phương sai của Lamarckian trên dev có kèm rủi ro gộp cụm trên dữ liệu mất cân bằng.
- Điều này cũng giải thích vì sao M4 của main giữ được k cụm: nhờ rào chặn S, không phải nhờ Lamarckian.

Hai quy tắc khai báo trước:
- **Quy tắc A** giả định Z_k luôn có đủ k cụm; giả định này sai với C\*.
- **Quy tắc B** (nhập cặp đơn mode) gộp gần như về 1 cụm, vì dip test trên các Gaussian chồng lấn thường cho kết quả đơn mode. **Loại.**

**A_sym** được thêm **sau khi** xem kết quả giai đoạn 4, nên chỉ là **thăm dò**. Nó là bản đối xứng của A: xét cặp bị nhập trong nghiệm có ít cụm hơn, bất kể nghiệm đó là Z_k hay Z_u.

**Kết luận dev:** không quy tắc nào vượt baseline trên bộ phân xử. Quy tắc tốt nhất (A_sym) đạt 0.5962, baseline 0.6005, oracle 0.6111.

## Cấu hình đóng băng cho giai đoạn 5 (test, chạy một lần)

- C\* = `{"lamarckian": true}` trên nền `corrected_reference`.
- Nhánh chính: baseline (Z_u), C\* (Z_k), quy tắc A (khai báo trước, tốt hơn B trên dev), và M4 nguyên bản của main.
- Nhánh phụ: quy tắc B (đã loại, chỉ ghi lại) và A_sym (thăm dò).
- w-sweep lấy từ `final_test.jsonl`, cùng seed.
- Script: `scripts/test_frozen.py`. Seed giống `final_test.py`, nên baseline phải khớp từng chữ số với `final_test.jsonl`.
