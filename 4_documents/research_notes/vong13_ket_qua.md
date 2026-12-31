# Vòng 13: có cần PFCM không, và khi nào GA có ích

Khai báo: [vong13_khai_bao.md](vong13_khai_bao.md) (commit `5155ed8`, trước khi sinh dữ liệu). Không bộ nào lỗi,
không bộ nào bị bỏ. Bảng đầy đủ: `data/ablation/vong13_t2.md`, `vong13_t3.md`, `vong13_phan_bien.md`.

## 1. Kết luận

1. **GA hơn tìm ngẫu nhiên khi có nhiều cột nhiễu và không có công thức gợi ý:** +0.077 ARI
   [+0.055, +0.102], p Holm 6e-8, thắng 39, hoà 20, thua 1 trong 60 bộ.
2. **Không có nhiễu thì GA không có ích** (−0.001), và lợi thế tăng theo số cột nhiễu.
3. **Có 16 công thức gợi ý thì lợi thế gần như mất:** +0.010 [−0.001, +0.023], p Holm 0.84.
4. **Kết quả vòng 11 lặp lại được** trên dữ liệu mới: +0.065 [+0.044, +0.088], p Holm 3e-8.
5. **Bước PFCM tương đương với FCM và với gán cứng** (±0.02 ARI). Phần điển hình không đóng góp.

Mâu thuẫn giữa vòng 11 và 12 có lời giải: hai vòng khác nhau ở điểm xuất phát. Vòng 12 có công thức gợi ý.

## 2. T3: kiểm định chính (60 bộ gốc, 300 lượt)

| | Δ ARI, CI 95% | p Holm | thắng/hoà/thua | |
|---|---|---:|---|---|
| P1 GA − RS, không gợi ý, nhiều nhiễu | +0.077 [+0.055, +0.102] | 6e-8 | 39/20/1 | **đạt** |
| P2 GA − RS, có gợi ý, nhiều nhiễu | +0.010 [−0.001, +0.023] | 0.84 | 12/42/6 | không đạt |
| P3 = P1 − P2 | +0.067 [+0.044, +0.093] | 8e-7 | 37/18/5 | **đạt** |
| P4: 30 cột − 0 cột | +0.062 [+0.041, +0.085] | 4e-7 | 38/19/3 | **đạt** |
| P5 phương pháp vòng 11, nhiều nhiễu | +0.065 [+0.044, +0.088] | 3e-8 | 41/17/2 | **đạt** |

GA − RS khi **không** có gợi ý (phụ):

| cột nhiễu | 100 lượt | 300 lượt | 620 lượt |
|---:|---:|---:|---:|
| 0 | −0.000 | −0.001 | −0.001 |
| 5 | +0.009 | +0.005 | +0.004 |
| 15 | +0.026 | +0.043 | +0.028 |
| 30 | +0.040 | **+0.112** | +0.103 |

GA cũng hơn leo đồi trong điều kiện này: +0.027 ở 15 cột, +0.069 ở 30 cột (300 lượt, phụ).

## 3. T2: bước phân cụm (300 bộ, 126 bộ có ngoại lai)

| | ARI | PFCM trừ nó, CI 95% | CI 90% | |
|---|---:|---|---|---|
| PFCM | 0.802 | | | |
| FCM | 0.802 | −0.000 [−0.014, +0.012] | [−0.011, +0.010] | **tương đương** |
| HARD | 0.795 | +0.006 [−0.009, +0.021] | [−0.007, +0.019] | **tương đương** |
| NONE | 0.781 | +0.020 [+0.000, +0.041] | [+0.003, +0.038] | chưa kết luận, p Holm 0.077 |

Trên 126 bộ có ngoại lai, PFCM − FCM = +0.005 [−0.011, +0.020] (phụ).

## 4. Tự phản biện (hậu nghiệm, không khai báo trước)

- **Có phải do vài bộ cá biệt?** Không. Bỏ 6 bộ lợi nhất, P1 còn +0.055 [+0.037, +0.074].
- **GA có thật sự tối ưu tốt hơn?** Có. Fitness đạt được cao hơn RS +0.065 khi không gợi ý, +0.015 khi có.
- **Có phải RS chỉ thiếu lượt?** Không trong phạm vi đã thử: GA 300 lượt vẫn hơn RS 620 lượt, +0.050.
- **Trần điểm: đây là điểm yếu chính.** Ở 0 cột nhiễu mọi cách đều đạt khoảng 0.955 nên không ai hơn ai được. Khi có
  gợi ý, RS đã đạt 0.935. Vì vậy P2 không đạt **không chứng minh** GA vô ích khi có gợi ý. Trong 13 bộ mà RS còn kém,
  GA hơn +0.053 [+0.006, +0.101], nhưng 13 bộ này được chọn theo điểm của RS nên số đó lạc quan.
- **Công thức gợi ý vẫn mạnh hơn GA.** RS có gợi ý hơn GA không gợi ý 0.017 ở 300 lượt. Cho GA 620 lượt thì
  trung bình gần bằng (−0.001) nhưng vẫn thua nhiều bộ hơn thắng (9 so với 26). Không viết "GA thay được gợi ý".
- **Phụ thuộc K:** +0.016 khi K ≤ 3, +0.125 khi K ≥ 4.

## 5. Giới hạn

- T3 chỉ có cụm gần Gauss từ **một** bộ sinh, có cột nhiễu độc lập, n ≤ 300. Chưa biết với cụm hình học.
- Bộ sinh này đã dùng ở vòng 11 và được chọn vì GA từng có lợi thế ở đó. Đây là lần lặp lại trên lần rút mới, không
  phải trên loại dữ liệu mới.
- Không có dữ liệu thực. Kết quả âm trên 27 bộ thực ở vòng 12 vẫn giữ nguyên.
- T2 không chấm điểm ngoại lai, nên chưa trả lời được PFCM có giúp **phát hiện** ngoại lai không.
- Hai hạt giống mỗi bộ. K cho trước.

## 6. Đối chiếu với dự đoán

Đúng: T2 tương đương FCM; P1 và P5 đạt; P2 không đạt. P3, P4 mạnh hơn dự đoán. Tương đương với gán cứng là điều tôi
đã không chắc.
