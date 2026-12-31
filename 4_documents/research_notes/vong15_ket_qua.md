# Vòng 15 (T3b, T1b): điều kiện GA có ích trên dữ liệu khác, và mốc mạnh hơn

Khai báo: [vong15_khai_bao.md](vong15_khai_bao.md) (commit `7f0656e`, trước khi sinh dữ liệu). 180 bộ gốc mới, 4 mức cột nhiễu,
720 dòng, không lỗi, không bỏ bộ nào. Lượt chạy bị dừng một lần ở giới hạn 2 giờ (563 dòng) rồi chạy tiếp từ đó.
Bảng đầy đủ: `data/ablation/vong15.md`, `vong15_phan_bien.md`, `vong15_lay_mau.md`, `vong15_them.md`.

## 1. Kết luận

1. **GA hơn tìm ngẫu nhiên trên cả ba nhóm dữ liệu mới** khi nhiều cột nhiễu và không có gợi ý (Q1–Q3 đạt). Lần này không còn trần điểm.
2. **Trong phương pháp cuối (có 16 công thức gợi ý) thì chưa thấy GA có ích:** Q4 không đạt, và cũng **chưa** chứng minh được tương đương.
3. **UF-GA-PFCM hơn GMM đường chéo và sparse k-means khi gộp ba nhóm** (Q6–Q8 đạt), nhưng không phải ở mọi nhóm.
   Trên cụm gần Gauss chồng lấn, không có cột nhiễu, nó **kém** GMM 0.060.
4. **Điểm tuyệt đối vẫn thấp.** Có 30 cột nhiễu, UF-GA-PFCM chỉ đạt 0.413 ARI.

## 2. Kiểm định chính

| | Δ ARI, CI 95% | p Holm | thắng/hoà/thua | |
|---|---|---:|---|---|
| Q1 GA − RS, không gợi ý, nhiều nhiễu, `shp` | +0.066 [+0.036, +0.099] | 7e-4 | 29/23/8 | **đạt** |
| Q2 như trên, `rep` | +0.076 [+0.045, +0.108] | 2e-5 | 44/7/9 | **đạt** |
| Q3 như trên, `hrd` | +0.100 [+0.073, +0.128] | 6e-8 | 47/8/5 | **đạt** |
| Q4 GA − RS, **có** gợi ý, nhiều nhiễu, gộp | +0.009 [−0.005, +0.022] | 0.004 | 72/63/45 | **không đạt** |
| Q5 lợi thế ở 30 cột − ở 0 cột, không gợi ý | +0.082 [+0.057, +0.107] | 7e-9 | 110/27/43 | **đạt** |
| Q6 UF − GMM đường chéo, 0 cột | +0.114 [+0.072, +0.161] | 3e-4 | 96/21/63 | **đạt** |
| Q7 UF − GMM đường chéo, nhiều nhiễu | +0.099 [+0.067, +0.131] | 1e-8 | 108/29/43 | **đạt** |
| Q8 UF − sparse k-means, nhiều nhiễu | +0.062 [+0.040, +0.084] | 6e-6 | 94/37/49 | **đạt** |

- **Q4:** p nhỏ nhưng khoảng tin cậy chứa 0, nên theo quy tắc là không đạt: GA hơn một chút ở nhiều bộ, thua nặng ở vài bộ. CI 90%
  [−0.003, +0.0202] vượt mốc 0.02 một chút, nên cũng chưa được viết "tương đương".
- **Theo bảng đã chốt:** Q1, Q2, Q3 cùng đạt, nên giữ luận điểm và tên bài.

| ARI, 300 lượt, gộp | 0 cột | 5 | 15 | 30 |
|---|---:|---:|---:|---:|
| **UF-GA-PFCM** (GA, có gợi ý) | 0.676 | 0.572 | 0.477 | 0.413 |
| RS, có gợi ý | 0.674 | 0.579 | 0.471 | 0.402 |
| GA, không gợi ý | 0.674 | 0.551 | 0.427 | 0.314 |
| leo đồi, không gợi ý | 0.674 | 0.533 | 0.377 | 0.228 |
| RS, không gợi ý | 0.674 | 0.527 | 0.347 | 0.232 |
| sparse k-means | 0.485 | 0.451 | 0.408 | 0.358 |
| GMM đường chéo | 0.562 | 0.482 | 0.396 | 0.297 |
| k-means, chuẩn hoá | 0.494 | 0.331 | 0.222 | 0.139 |

## 3. Từng nhóm so với hai mốc (phụ, không chỉnh đa so sánh)

| UF trừ | `shp` | `rep` | `hrd` |
|---|---|---|---|
| GMM, 0 cột | +0.230 [+0.138, +0.326] | +0.174 [+0.110, +0.244] | **−0.060 [−0.095, −0.029]** |
| GMM, nhiều nhiễu | +0.015 [−0.024, +0.056] | +0.155 [+0.086, +0.222] | +0.127 [+0.076, +0.177] |
| sparse k-means, nhiều nhiễu | +0.055 [+0.014, +0.101], p 0.09 | +0.115 [+0.079, +0.151] | +0.016 [−0.009, +0.042] |

Q6–Q8 đạt khi gộp với tỉ lệ 1:1:1. Chỉ `rep` hơn rõ ở cả ba dòng. Nếu người dùng được chọn mốc tốt nhất trong ba **theo nhãn thật** ở
từng bộ, UF hoà khi nhiều nhiễu (+0.001 [−0.022, +0.024]).

## 4. Tự phản biện

**4.1. Mốc tìm ngẫu nhiên có quá yếu không?** Đây là phản biện nguy hiểm nhất, tôi nghĩ ra **sau** khi thấy Q1–Q3 đạt. RS lấy mỗi trọng số
đều trên [0, 1], nên trung bình giữ 70% số cột và gần như không thử nghiệm thưa. Tôi chạy lại cả RS và GA với cách lấy mẫu thưa (số
cột dùng phân phối log-đều), khoá cách đọc trước khi chạy (commit `2cd972f`):

| nhiều nhiễu, không gợi ý | gộp | `shp` | `rep` | `hrd` |
|---|---|---|---|---|
| RS thưa − RS gốc | **−0.091** [−0.118, −0.064] | +0.025 [−0.025, +0.076] | −0.161 | −0.138 |
| GA thưa − RS thưa | **+0.066** [+0.045, +0.089] | +0.083 [+0.039, +0.130] | +0.051 [+0.018, +0.087] | +0.064 [+0.034, +0.096] |
| GA gốc − RS thưa | +0.172 [+0.142, +0.202] | +0.041 [−0.006, +0.089] | +0.237 | +0.238 |
| GA gốc − RS tốt hơn trong hai cách, chọn theo nhãn thật từng bộ | +0.051 [+0.032, +0.070] | −0.007 [−0.043, +0.024] | +0.067 | +0.092 |

Phản biện không đứng: lấy mẫu thưa làm RS **kém hơn**, và GA hơn RS dưới cả hai cách. Riêng `shp` yếu nhất: ở đó GA không
hơn rõ RS thưa. Mới thử hai cách lấy mẫu, chưa loại trừ được cách thứ ba tốt hơn.

**4.2. Các kiểm tra khác**

- **Do vài bộ?** Không. Bỏ 10% bộ lợi nhất, GA − RS còn +0.033, +0.049, +0.077, CI đều trên 0. Nhưng trung vị ở `shp` chỉ +0.005.
- **`shp` tập trung ở vài hình:** shapes +0.32, smiley +0.19, cuboids +0.17; các hình còn lại từ −0.01 đến +0.05. Lấy 11 loại hình làm đơn
  vị vẫn được +0.071 [+0.017, +0.137].
- **Số cụm là điều kiện thứ ba:** K ≤ 3 được +0.009 [−0.008, +0.024], K ≥ 4 được +0.137 [+0.114, +0.161]. Vòng 13 cũng thấy vậy (+0.016 và
  +0.125). Cả hai lần đều hậu nghiệm, nhưng lần này là lặp lại trên dữ liệu mới.
- **Sàn điểm:** ở `shp` có 38% bộ mọi cách đều dưới 0.1 khi nhiều nhiễu. Sàn làm **giảm** chênh lệch: bỏ các bộ đó, `shp` được +0.107.
- **GA có tối ưu tốt hơn thật?** Có. Fitness cao hơn RS +0.078; hiệu fitness và hiệu ARI tương quan 0.64. Khi có gợi ý, GA vẫn tăng fitness thêm
  +0.041 nhưng ARI gần như không tăng: **fitness hết khả năng phân biệt trước khi GA hết khả năng tìm.**
- **Không chỉ hơn RS:** GA hơn leo đồi +0.068 [+0.054, +0.082] trong cùng điều kiện.
- **Gợi ý vẫn mạnh hơn tiến hoá:** GA không gợi ý kém RS có gợi ý 0.066 [0.041, 0.091]. Riêng `shp` thì ngang nhau (+0.011).

## 5. Giới hạn

- `hrd` dùng cùng bộ sinh với vòng 13, chỉ khó hơn; `shp` dùng bộ sinh đã gặp ở vòng 12. Loại bộ sinh thật sự khác là ba, không phải bốn.
- Toàn bộ là dữ liệu mô phỏng, cột nhiễu độc lập, n ≤ 300, K cho trước, hai hạt giống. Dữ liệu thực vẫn không có bằng chứng lợi ích (vòng 9, 12).
- sparse k-means tự cài, chưa đối chiếu với `sparcl` (T6). Nếu bản này yếu thì Q8 được lợi.
- Chưa so với bộ tối ưu mạnh hơn (CMA-ES, tối ưu Bayes). Chỉ được nói GA hơn RS và leo đồi.

## 6. Đối chiếu với dự đoán

Q2, Q3, Q5, Q7 đạt như dự đoán. Q1, Q6, Q8 tôi không chắc, đều đạt. Q4 không chắc, không đạt. Lo ngại sàn điểm ở `shp` có thật (38%).

## 7. Câu được phép viết trong bài

> *Khi có 15–30 cột nhiễu và không có nghiệm khởi đầu tốt, GA hơn tìm ngẫu nhiên cùng fitness và ngân sách trên cả ba nhóm dữ liệu mới
> (+0.066, +0.076, +0.100 ARI). Lợi thế tập trung ở các bộ có từ bốn cụm trở lên (hậu nghiệm). Khi có nghiệm khởi đầu tốt, chúng tôi không
> thấy lợi thế rõ.*

**Không được viết:** "GA giúp UF-GA-PFCM tốt hơn", "GA và RS tương đương khi có gợi ý", "hơn GMM trên mọi loại dữ liệu".
