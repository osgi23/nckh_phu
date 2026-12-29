# Vòng 10: kết quả GA với fitness học được

Khai báo và khoá trước khi chạy: `vong10_khai_bao.md` (commit e146a83). Bảng đầy đủ:
`data/ablation/vong10_ket_qua_bang.md`. 160/160 bộ chạy xong, không lỗi, không ứng viên hỏng.

## 1. Kết luận ngắn

- **Điểm yếu của GA-PFCM nằm ở hàm fitness.** Giữ nguyên GA và không gian tìm, chỉ thay
  fitness cổ điển bằng fitness học được, ARI tăng rõ. Cả 3 kiểm định chính đều đạt.
- **Bản thân phép tiến hoá không tạo ra mức tăng đó.** Tìm ngẫu nhiên với cùng fitness cho
  kết quả tương đương.
- Trên hai bộ sinh này, GMM thường đã ngang LF-GA-PFCM.

## 2. Kiểm định chính (ARI, 160 bộ mới)

| cặp | trung bình | Δ, CI 95% | p Holm | thắng/hoà/thua | kết luận |
|---|---|---|---:|---|---|
| H1 LF-GA-PFCM − SP-DP-GA-PFCM | 0.909 / 0.881 | +0.027 [+0.016, +0.040] | 3.4e-09 | 44/112/4 | **tốt hơn** |
| H2 LF-GA-PFCM − GA fitness FCM | 0.909 / 0.768 | +0.141 [+0.105, +0.179] | 1.5e-14 | 81/71/8 | **tốt hơn** |
| H3 SELECT10 − SELECT8 | 0.914 / 0.897 | +0.017 [+0.006, +0.028] | 2.6e-06 | 34/121/5 | **tốt hơn** |

Hoà = chênh không quá 0.01.

| | tất cả | hawks | clugen |
|---|---:|---:|---:|
| SELECT10 | 0.914 | 0.875 | 0.953 |
| GMM đầy đủ | 0.911 | 0.865 | 0.957 |
| LF-GA-PFCM | 0.909 | 0.864 | 0.953 |
| Tìm ngẫu nhiên, cùng fitness | 0.907 | 0.860 | 0.953 |
| SELECT8 | 0.897 | 0.843 | 0.952 |
| SP-DP-GA-PFCM | 0.881 | 0.813 | 0.949 |
| k-means | 0.874 | 0.797 | 0.951 |
| M4 (SD-MGA-PFCM) | 0.816 | 0.686 | 0.945 |
| oracle trong 18 ứng viên (dùng nhãn) | 0.934 | 0.905 | 0.963 |

## 3. Tự phản biện

**Đối chứng FCM có quá yếu không? Có.** Hàm FCM (w = 2) suy biến khi nhiều chiều: ở
d ≥ 11 nó chỉ đạt 0.677, thấp hơn cả k-means (0.960). Vì vậy tôi chạy thêm, **sau khi thấy
kết quả**, cùng GA với hai fitness cổ điển mạnh hơn:

| LF-GA-PFCM trừ | Δ, CI 95% | thắng/hoà/thua |
|---|---|---|
| GA fitness silhouette | +0.044 [+0.029, +0.061] | 54/98/8 |
| GA fitness SSE | +0.031 [+0.020, +0.043] | 51/102/7 |

Hướng kết luận của H2 giữ nguyên, nhưng độ lớn hợp lý là **+0.03 đến +0.04, không phải +0.14**.

**GA có ích không? Chưa có bằng chứng.** LFGA − RS = +0.002 [−0.003, +0.007], p = 0.065.
GA tìm được fitness cao hơn RS một chút (0.0495 so với 0.0475) nhưng ARI gần như không đổi. Khi
fitness chưa đủ chính xác, tối ưu nó kỹ hơn không giúp thêm.

**GA không hơn danh sách có sẵn.** LFGA − SELECT10 = −0.006 [−0.016, +0.005]. Ghép cả hai
cũng không hơn (−0.002).

**So với phương pháp đơn giản.** LFGA − GMM = −0.003 [−0.017, +0.012]; SELECT10 − GMM =
+0.003 [−0.008, +0.013]. Hai bộ sinh này tạo cụm gần Gauss nên hợp với GMM. Lợi thế của
cách học là không sụp khi cụm không Gauss, nhưng điều đó chỉ thấy trên dữ liệu đã dùng.

**Mức tăng có do vài bộ không?** Bỏ 10 bộ có lợi nhất: LFGA − SP còn +0.010, SELECT10 − SP
còn +0.016. Vẫn dương, nhưng nhỏ hơn nhiều.

**clugen gần như không phân biệt được gì.** Mọi phương pháp đều khoảng 0.94–0.96. Phần lớn
tín hiệu đến từ hawks, mà hawks dùng silhouette khi sinh dữ liệu.

**Vai trò của phương pháp đề tài trong SELECT10.** SP được chọn 28 lần (nhiều nhất), M4 12
lần trên 160 bộ. Tôi chưa chạy bản bỏ SP và M4 trên tập này; ở vòng 8 bỏ chúng không làm
đổi kết quả.

**Hạn chế khác.** Mỗi phương pháp chạy một lần mỗi bộ. K cho trước. Thời gian đo của GA và
RS không so được với nhau, vì GA chạy trước và để lại phần tính sẵn trong bộ nhớ đệm.

## 4. Bộ của bài báo và dữ liệu thực (chỉ mô tả, đã nhìn nhiều vòng)

Bản đã khoá, một lần chạy mỗi bộ, 10 bộ của bài báo và 40 bộ thực. Mô hình không học trên
các bộ này, nhưng tôi đã xem chúng khi thiết kế, nên **không dùng làm bằng chứng**.

| | bài báo (10) | thực (40) |
|---|---:|---:|
| SELECT10 | 0.752 | 0.308 |
| LF-GA-PFCM | 0.719 | 0.306 |
| Tìm ngẫu nhiên, cùng fitness | 0.720 | 0.314 |
| SP-DP-GA-PFCM | 0.662 | 0.299 |
| k-means | 0.553 | 0.307 |
| GMM đầy đủ | 0.553 | 0.342 |
| đồng thuận GMM/k-means (CONS) | 0.612 | 0.344 |
| M4 | 0.539 | 0.272 |
| oracle (dùng nhãn) | 0.797 | 0.437 |

- Trên 10 bộ của bài báo, purity trung bình của SELECT10 là 0.872. Glass (0.556) và Breast
  Tissue (0.566) kéo xuống mạnh nhất.
- **Trên dữ liệu thực, fitness học được vẫn không giúp:** LF-GA-PFCM ngang k-means và thấp
  hơn GMM. Điểm yếu tìm ra ở vòng 9 còn nguyên.

## 5. Ý nghĩa cho đề tài GA

Câu chuyện có bằng chứng: *"GA-PFCM bị giới hạn bởi fitness; thay bằng fitness học từ mô
phỏng thì tốt hơn SP-DP-GA-PFCM và hơn cùng GA với fitness cổ điển"*. Phạm vi: dữ liệu mô
phỏng. So với fitness FCM là kiểm định khai báo trước; so với silhouette và SSE là phân tích
thêm sau khi thấy kết quả.

Điều **không** được viết: GA vượt tìm ngẫu nhiên, LF-GA-PFCM vượt GMM, hay phương pháp tiến
gần 99%. Với bộ 18 ứng viên này, ngay cả oracle dùng nhãn cũng chỉ đạt 0.934 trên tập này.

Muốn chứng minh bản thân GA có ích thì cần bài toán mà tìm ngẫu nhiên thất bại, ví dụ không
gian nhiều gen hơn hẳn (trọng số từng đặc trưng) hoặc ngân sách đánh giá rất nhỏ.
