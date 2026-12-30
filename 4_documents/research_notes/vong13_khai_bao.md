# Vòng 13: khai báo trước khi chạy (có cần PFCM không, và khi nào GA có ích)

Viết và commit **trước** khi sinh và chạy tập kiểm tra. Hai thí nghiệm T2, T3 của `de_cuong_bai_bao_v2.md`.
Phương pháp là UF-GA-PFCM đã khoá từ vòng 12; **không học lại, không chỉnh gì**.

## 1. T2: có cần bước PFCM không?

Giữ nguyên GA, 60 cá thể đầu, 300 lượt, fitness, hạt giống. Chỉ thay bước phân cụm:

| | |
|---|---|
| `PFCM` | như vòng 12 |
| `FCM` | tắt phần điển hình (b = 0), giữ khoảng cách thích nghi |
| `HARD` | gán cứng (kiểu k-means), giữ khoảng cách thích nghi |
| `NONE` | trả thẳng phân hoạch khởi tạo (k-means, đỉnh mật độ, Ward, liên kết trung bình) |

**300 bộ mới**, 2 hạt giống: `geo` 60, `geon` 60, `gen` 80, `rcl` 100. `gen` và `rcl` có 0, 5 hoặc 10% ngoại lai,
vì chống ngoại lai là lý do tồn tại của PFCM. Ngoại lai không được chấm điểm.

Kiểm định chính (Wilcoxon theo bộ, Holm trên 3): PFCM trừ FCM, HARD, NONE.
- **PFCM hơn:** p Holm < 0.05 và cận dưới KTC 95% > 0.
- **Tương đương:** KTC 90% nằm trọn trong ±0.02 ARI.
- Còn lại: chưa kết luận.

**Thiên lệch biết trước:** fitness được học trên lời giải do PFCM tạo ra, nên có lợi cho PFCM. Vì vậy
"tương đương" hoặc "PFCM không hơn" là kết luận mạnh. "PFCM hơn" thì chưa đủ để nói cần PFCM; khi đó phải học
lại fitness riêng cho từng bước phân cụm.

## 2. T3: khi nào GA hơn tìm ngẫu nhiên?

Vòng 11 thấy GA hơn (+0.038), vòng 12 không (+0.003). Hai vòng khác nhau đồng thời về điểm xuất phát, dữ liệu,
không gian và fitness. Ở đây tách từng yếu tố trên cùng dữ liệu.

**60 bộ gốc** từ `genRandomClust` (bộ sinh tạo ra lợi thế ở vòng 11), mỗi bộ 2 đến 10 cột tín hiệu, tối đa 300
điểm, không ngoại lai. Mỗi bộ dùng ở 4 mức lồng nhau: 0, 5, 15, 30 cột nhiễu của chính bộ sinh.

- Phép tìm: GA, tìm ngẫu nhiên (RS), leo đồi (HC); **có** hoặc **không** 16 công thức gợi ý.
- Ngân sách: 100, 300, 620 lượt, lấy từ cùng một lần chạy (đã kiểm tra: trùng với chạy riêng).
- `GA11`, `RS11`: đúng phương pháp và fitness vòng 11, 300 lượt.
- 2 hạt giống. Đơn vị thống kê là bộ gốc. "Nhiều nhiễu" = trung bình mức 15 và 30.

Kiểm định chính, 300 lượt (Holm trên 5):

| | |
|---|---|
| P1 | GA − RS, không gợi ý, nhiều nhiễu |
| P2 | GA − RS, có gợi ý, nhiều nhiễu |
| P3 | P1 − P2 (gợi ý có làm mất lợi thế của GA không) |
| P4 | (GA − RS ở 30 cột) − (GA − RS ở 0 cột), trung bình hai kiểu xuất phát |
| P5 | GA11 − RS11, nhiều nhiễu (lặp lại vòng 11) |

Lưới ngân sách và so với leo đồi là phân tích phụ.

## 3. Cách diễn giải, chốt trước

| Nếu | Thì viết |
|---|---|
| T2 tương đương với FCM | Phần điển hình không đóng góp; bỏ "possibilistic" khỏi tên phương pháp và tên bài, hoặc nêu rõ |
| T2 tương đương với HARD hoặc NONE | Đóng góp là không gian và fitness, không phải phân cụm mờ |
| P1 và P3 đạt | GA có ích khi điểm xuất phát kém và nhiều cột nhiễu; gợi ý tốt thay thế được GA |
| P2 đạt | GA có ích ngay trong phương pháp cuối; kết quả vòng 12 là thiếu độ nhạy |
| P5 đạt, P1 không | Lợi thế vòng 11 gắn với fitness hoặc không gian của vòng 11 |
| P1, P2, P5 đều không đạt | Kết quả vòng 11 không lặp lại; bỏ mọi tuyên bố GA hơn tìm ngẫu nhiên |

## 4. Dự đoán

T2: tương đương với FCM; chưa chắc với HARD và NONE. T3: P1 và P5 đạt, P2 không, P3 và P4 dương nhưng chưa chắc đạt.

## 5. Đã biết trước, và giới hạn

- Các bộ sinh đã dùng ở vòng 11, 12; đây là **lần rút mới** (hạt giống 13100–13500). Fitness chưa từng học trên
  chúng. Kết luận chỉ áp dụng cho các loại dữ liệu này.
- Chạy thử mã trên 12 bảng mô phỏng kiểu tập học: PFCM 0.743, FCM 0.757, HARD 0.741, NONE 0.752.
- Đã sinh thử vài bộ mỗi nhóm, chỉ xem kích thước. Gói R tự tăng cỡ cụm nên phải lấy bớt điểm.
- K cho trước. T3 chỉ có cụm gần Gauss.

## 6. Khoá

- Fitness vòng 12: `2_models_code/models/uf_fitness.npz` sha256 `4afcaa4fd12172a3…`; vòng 11: `m2.pkl` sha256 `ed62c4b216f6a0b9…`.
- Mã: `vong13_fresh.py`, `vong13_run.py`, `analyze_vong13.py`. Sau commit này không đổi thiết kế hay kiểm định.
