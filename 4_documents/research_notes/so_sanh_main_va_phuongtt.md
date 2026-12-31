# So sánh kết quả hiện tại: main và phuongtt

Main ở 0e76d06, phuongtt ở 325ddad. Main không bị sửa. Bảng đầy đủ:
[data/ablation/main_vs_phuongtt.md](data/ablation/main_vs_phuongtt.md).
Script: `scripts/main_vs_phuongtt.py`, `scripts/analyze_main_vs_phuongtt.py`.

## Phương pháp được so

- **M0**: baseline của main (`paper_table5.json`, pop 50 × gen 60, fitness gốc của bài báo).
- **M4**: SD-MGA-PFCM, phương pháp main đề xuất trong bản LaTeX.
- **P0**: baseline của phuongtt (`corrected_reference`: fitness có tham chiếu cố định, pop 80 × gen 100).
- **SP**: SP-DP-GA-PFCM, phương pháp của phuongtt.
- **KM_K**: k-means trên cùng phép nhúng phổ với SP.

M4 chạy trên code phuongtt cho ARI trùng 24/24 giá trị đối chiếu với `ablation_30runs_raw.csv` của main.
M0 thì không trùng hết (11/24 giá trị khớp); chưa tìm nguyên nhân;
vì vậy cột M0 ở đây là chạy lại, không phải số của main.

## Kết quả (ARI)

| Tập | số bộ | M0 | P0 | M4 (main) | SP (phuongtt) | KM_K | SP − M4 | p |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| 10 bộ của bài báo, 30 seed | 10 | 0.383 | 0.537 | 0.541 | 0.662 | 0.664 | +0.121 [+0.024, +0.228] | 0.084 |
| vòng 5, bộ do người khác tạo | 97 | – | 0.603 | 0.620 | 0.762 | 0.766 | +0.142 [+0.081, +0.205] | 0.0003 |
| gộp vòng 4–6 | 193 | – | 0.515 | 0.530 | 0.753 | 0.755 | +0.223 [+0.172, +0.275] | <0.0001 |
| gộp, không lồi | 79 | – | 0.181 | 0.188 | 0.663 | 0.661 | +0.475 [+0.389, +0.560] | <0.0001 |
| gộp, lồi | 114 | – | 0.747 | 0.767 | 0.815 | 0.819 | +0.048 [+0.011, +0.088] | 0.10 |

Trên 10 bộ của bài báo, theo ARI là "chưa kết luận" (8 thắng, 2 thua, p = 0.084). Theo AMI và NMI thì
SP tốt hơn M4 (p = 0.0098). ARI là metric chính đã đặt trước, nên kết luận theo ARI.

## Đọc kết quả

1. SP hơn M4 rõ trên dữ liệu không lồi. Trên dữ liệu lồi, hiệu dương nhưng chưa kết luận.
2. SP thua M4 trên Compound và Seed, và thua nhiều trên các bộ có cỡ cụm rất lệch (sizes3, sizes4, sizes5).
3. Điểm mạnh của SP đến từ phép nhúng phổ, không phải từ GA-PFCM: KM_K cho cùng kết quả (chênh dưới 0.003 ở trung bình).
4. M4 hơn M0 thật (+0.157, 10/10 bộ, p = 0.002). Nhưng P0 cũng hơn M0 +0.153, và P0 chỉ khác M0 ở hàm fitness
   và ngân sách tìm kiếm. So với P0, M4 chỉ hơn +0.004 trên 10 bộ (p = 0.77) và +0.015 trên 193 bộ (p = 0.003, nhỏ).
5. Trung bình SP trên 10 bộ (0.662) cao hơn số bài báo gốc công bố (0.5581), M4 (0.541) thì thấp hơn.
   Không có kiểm định theo từng bộ cho phép so này.

## Giới hạn

- Các kiểm định ở đây mang tính mô tả, không hiệu chỉnh đa so sánh. Các bản ghi P0/SP trên 193 bộ đã biết từ trước; chỉ M4 là mới chạy.
- Trên 193 bộ, SP được dựng từ bản ghi A_KMGA, thay bằng KM_K ở lần chạy bị sụp cụm (đúng quy tắc của lưới an toàn).
- 40 bộ không lồi của vòng 6 do phuongtt tự sinh, nên có lợi cho SP. Vòng 5 là bằng chứng ít thiên lệch nhất.
- SP chưa từng chạy trên 10 bộ này khi phát triển (chỉ thấy một biến thể của Iris); M4 được phát triển trên 8 trong 10 bộ.
- Thời gian mỗi lần chạy trên 10 bộ: SP khoảng 4.3 s, M4 khoảng 1.1 s, đo ở hai lần khác nhau nên chỉ để tham khảo.
- Nhóm không lồi ở đây (79 bộ) theo cách chia đặt trước của từng vòng. `vong6_pool.md` dùng một quy tắc chung (oracle < 0.5 hoặc gen6) nên ra 81 bộ.
