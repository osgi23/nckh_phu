# Vòng 11: kết quả, vai trò riêng của GA

Khai báo và khoá trước khi chạy: `vong11_khai_bao.md` (commit 5d67b48). Bảng đầy đủ:
`data/ablation/vong11_ket_qua_bang.md`. 160/160 bộ, không lỗi. Tiến trình nền chạm giới hạn 2
giờ ở bộ thứ 139 và được chạy tiếp; hạt giống gắn với số thứ tự bộ nên không ảnh hưởng kết quả.

## 1. Kết luận ngắn

- **Lần đầu có bằng chứng trên dữ liệu mới rằng phép tiến hoá có ích.** Cùng fitness, cùng 300
  lượt đánh giá, GA hơn tìm ngẫu nhiên và hơn leo đồi. Cả hai kiểm định đạt.
- **Chưa hơn phương pháp cổ điển mạnh nhất.** So với sparse k-means và GMM tied, GA cao hơn
  0.024 nhưng không đạt kiểm định.
- **Chỉ đúng khi có nhiều đặc trưng nhiễu.** Trên 10 bộ của bài báo và dữ liệu thực, bản này
  kém các bản trước.

## 2. Kiểm định chính (ARI, 160 bộ mới, 2 hạt giống)

GA = FW-GA-PFCM, trung bình 0.617.

| cặp | đối thủ | Δ, CI 95% | p Holm | thắng/hoà/thua | kết luận |
|---|---:|---|---:|---|---|
| H1 GA − tìm ngẫu nhiên | 0.579 | +0.038 [+0.023, +0.055] | 3.6e-06 | 65/68/27 | **tốt hơn** |
| H2 GA − leo đồi | 0.600 | +0.017 [+0.006, +0.028] | 0.0057 | 48/89/23 | **tốt hơn** |
| H3 GA − SP-DP-GA-PFCM | 0.502 | +0.115 [+0.086, +0.146] | 5.6e-14 | 104/34/22 | **tốt hơn** |
| H4 GA − sparse k-means | 0.592 | +0.025 [+0.003, +0.047] | 0.28 | 58/52/50 | không đạt |
| H5 GA − GMM tied | 0.592 | +0.024 [+0.006, +0.045] | 0.092 | 65/47/48 | không đạt |

Phụ, chỉ mô tả:

| cặp | Δ, CI 95% | p |
|---|---|---:|
| GA − GA bỏ trọng số đặc trưng | +0.080 [+0.055, +0.109] | 4.3e-10 |
| toán tử GA gốc của đề tài − tìm ngẫu nhiên | +0.026 [+0.013, +0.040] | 6.8e-07 |
| GA − toán tử GA gốc | +0.012 [+0.002, +0.023] | 0.035 |
| GA − GA bỏ lai ghép | +0.010 [+0.003, +0.018] | 0.014 |
| GA − M4 | +0.252 [+0.211, +0.295] | 4.3e-22 |

Theo bộ sinh: `rclust` GA 0.910, RS 0.841, sparse k-means 0.889, GMM tied 0.875. `madelon` GA
0.323, RS 0.317, **GMM full 0.392**.

## 3. Vì sao lần này GA có ích, vòng 10 thì không

1. **Không gian lớn hơn.** Thêm một gen cho mỗi đặc trưng. Bỏ trọng số thì mất 0.080 ARI.
2. **Fitness học lại trên lời giải GA tạo ra.** Trước khi học lại, GA đạt fitness cao hơn
   tìm ngẫu nhiên (0.457 so với 0.421) nhưng ARI không hơn (−0.003, 50 bảng dev): GA lừa
   được fitness. Sau 2 lượt học lại, lợi thế fitness mới thành lợi thế ARI (+0.034, 100 bảng).

Hai lượt đo dev dùng tập bảng không giống hệt nhau (50 và 100 bảng), nên điểm 2 là quan sát,
chưa phải phép tách riêng tác dụng của việc học lại.

## 4. Tự phản biện (phân tích thêm, sau khi thấy kết quả)

- **Lợi thế tập trung ở một phần số bộ.** Bỏ 10 bộ có lợi nhất: GA − RS còn +0.015; **GA − leo
  đồi chỉ còn +0.002**; GA − sparse k-means −0.004; GA − GMM tied 0.000. H1 khá vững, H2 mong
  manh.
- **Lợi thế gần như chỉ đến từ `rclust`.** Trên `madelon`, GA − RS = +0.006 [−0.004, +0.016].
  Ở d ≤ 10: +0.002. Tập kiểm tra vốn được chọn đúng tình huống phương pháp nhắm tới.
- **Có phải chỉ do ngân sách ít?** Trên 45 bộ `rclust` nhỏ (n ≤ 450):

  | | ARI | giây/lần |
  |---|---:|---:|
  | GA, 300 lượt | 0.909 | 5 |
  | tìm ngẫu nhiên, 1200 lượt | 0.887 | 18 |
  | leo đồi, 1200 lượt | 0.915 | 20 |
  | GA, 1200 lượt | 0.925 | 20 |

  Cho tìm ngẫu nhiên gấp 4 lần ngân sách vẫn không vượt GA (GA300 − RS1200 = +0.022 [+0.002,
  +0.044], p = 0.10, chưa kết luận). Leo đồi gấp 4 lần thì bắt kịp. Vậy lợi ích của GA so
  với leo đồi là **đạt cùng chất lượng với ít lượt hơn**.
- **Sparse k-means là bản tự cài đặt**, chưa đối chiếu với gói `sparcl`.
- **Kết quả tuyệt đối còn thấp**: 26/160 bộ đạt ARI ≥ 0.99. Nhiều bộ `madelon` chồng lấn mạnh.
- Khai báo ghi dữ liệu học nặng 28 MB, đúng ra là 23 MB; không ảnh hưởng gì.

## 5. Bộ của bài báo và dữ liệu thực (chỉ mô tả): kết quả xấu

Bản đã khoá, 2 hạt giống. 27 trong 40 bộ thực; bỏ 13 bộ có n > 1000 vì thời gian chạy.

| | bài báo (10) | thực (27) |
|---|---:|---:|
| **FW-GA-PFCM (vòng 11)** | **0.572** | **0.233** |
| LF-GA-PFCM (vòng 10) | 0.719 | 0.258 |
| SELECT10 (vòng 10) | 0.752 | 0.260 |
| SP-DP-GA-PFCM | 0.662 | 0.251 |
| k-means | 0.553 | 0.268 |
| GMM full | 0.553 | 0.289 |
| M4 | 0.539 | 0.245 |

Fitness vòng 11 chỉ học trên cụm gần Gauss lẫn cột nhiễu, không có vòng, xoắn, dải như ở
vòng 10. Đó là cách giải thích hợp lý cho mức giảm trên bộ hình học, nhưng tôi chưa kiểm
chứng. Trên dữ liệu thực, chưa phiên bản nào của đề tài hơn k-means hay GMM.

## 6. Ý nghĩa cho đề tài

Được viết: *"Khi không gian tìm gồm trọng số từng đặc trưng và fitness được học lại trên lời
giải do GA tạo ra, GA-PFCM hơn tìm ngẫu nhiên, hơn leo đồi cùng ngân sách và hơn SP-DP-GA-PFCM,
trên dữ liệu mô phỏng có đặc trưng nhiễu."*

Không được viết: hơn sparse k-means hay GMM; hiệu quả trên dữ liệu thực; tiến gần 99%.

Bước hợp lý tiếp theo: **một** fitness học trên cả hai loại bảng (cụm hình học của vòng 10 và
đặc trưng nhiễu của vòng 11), để cùng một GA không mất điểm trên bộ của bài báo. Cần tập
kiểm tra mới cho lần đó.
