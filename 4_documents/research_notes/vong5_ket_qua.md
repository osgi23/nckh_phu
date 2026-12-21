# Vòng 5: tách thành phần nhỏ (D) và trọng tài DBCV (E), kết quả

> **Đính chính (2026-12-21), xem `nghiem_thu_v2.md`.** Sau khi sửa lỗi đồ thị 7-NN với điểm trùng lặp và chạy lại, mọi kết luận ở đây giữ nguyên (HD, HE tốt hơn; SD, SE không gây hại). Các con số chỉ lệch ở chữ số thứ tư.
> - Lần "giúp" duy nhất của phần tách thành phần nhỏ (h2mg_2_30) là do chính lỗi đó tạo ra.
> - Sau khi sửa, trên dữ liệu đã xem, phần này chỉ còn kích hoạt ở ring_outliers, và ở đó nó làm hại.
> - **Khuyến nghị: bỏ hướng D. Phương pháp đề xuất là A_KMGA**, và kết quả HD chính là kết quả của A_KMGA.
> - Văn bản bên dưới giữ nguyên như khi viết, để đối chiếu.

Ngày: 2026-12-20.
- Khai báo trước: `vong5_khai_bao.md`, commit cc990dc, push trước khi chạy.
- WD = D_1 chốt ở commit 667bb2d, trước khi chạy tập xác nhận.

Số liệu thô nằm trong `data/ablation/`:
- `vong5_seen.jsonl` và bảng `vong5_select.md`: giai đoạn chọn, 95 bộ đã xem, seed 1.
- `vong5_fresh.jsonl`: xác nhận, 97 bộ mới × 3 seed = 291 lần chạy.
- Bảng `vong5_fresh_ari.md` (metric chính) và `vong5_fresh_ami.md`.

Tái lập: trong giai đoạn chọn, 284/285 giá trị P0, A_KMGA và KM_K trùng với vòng 4. Giá trị còn lại (A_KMGA trên chameleon_t7_10k) lệch 8·10⁻⁶ ARI do sai số dấu phẩy động. Số cụm vẫn như nhau, và chạy lại cho đúng giá trị mới.

## Tóm tắt

1. **Lần đầu tiên, cả hai kiểm định chính so với P0 trên toàn bộ tập mới đều đạt, theo metric chính ARI.**
   - HD: D_1 hơn P0 +0.159 ARI, khoảng tin cậy 95% [+0.102, +0.221], p Holm = 0.0001, thắng/thua 52/32 bộ.
   - HE: E_DBCV hơn P0 +0.166 ARI, [+0.110, +0.228], p Holm < 0.0001, 48/17.
   - AMI cho cùng kết luận.
2. **Cả hai qua kiểm tra an toàn trên nhóm lồi** (70 bộ).
   - D_1: +0.088, cận dưới +0.039.
   - E_DBCV: +0.099, cận dưới +0.053.
3. **Kết quả vẫn đứng khi tính theo họ bộ dữ liệu.** Lấy trung bình trong mỗi họ trước, còn 61 họ. HD: +0.142, p = 0.0004. HE: +0.146, p < 0.0001.
4. **Lưu ý quan trọng: phần "tách thành phần nhỏ" của hướng D không hề được kích hoạt trên tập mới.**
   - Với τ = 1%, không bộ nào trong 97 bộ có thành phần liên thông nhỏ hơn 1% số điểm. Vì vậy D_1 trùng hoàn toàn với A_KMGA (D-A: 0/0).
   - HD thực chất là **xác nhận A_KMGA (WA của vòng 4)** trên một tập mới lớn hơn: 97 bộ so với 34 bộ ở vòng 4. Nó không phải bằng chứng cho riêng phần tách thành phần nhỏ.
5. **Trọng tài DBCV thêm được một chút so với D_1 đứng một mình** (kiểm định phụ, không hiệu chỉnh).
   - +0.007 ARI (p = 0.010). Trên nhóm lồi: +0.012 (p = 0.002).
   - Theo AMI, chênh lệch trên toàn bộ không có ý nghĩa (+0.001, p = 0.81).
   - Mức chênh nhỏ hơn ngưỡng thực tế 0.01 đã dùng từ vòng 2.
6. **GA/PFCM vẫn không thêm gì so với k-means trên embedding.**
   - D_1 − KM_K = −0.005 ARI (p = 0.43).
   - Theo AMI, D_1 kém KM_K một chút (−0.005, p = 0.004).

## 1. Kiểm định chính (ARI, 97 bộ × 3 seed)

| Mã | So sánh | Δ | KTC 95% | p | p Holm | +/− | Kết luận |
|---|---|---:|---|---:|---:|---:|---|
| HD | D_1 − P0 | +0.1590 | [+0.1017, +0.2213] | 0.0001 | 0.0001 | 52/32 | **tốt hơn** |
| HE | E_DBCV − P0 | +0.1660 | [+0.1097, +0.2276] | < 0.0001 | < 0.0001 | 48/17 | **tốt hơn** |

| Mã | So sánh | Nhóm | Δ | KTC 95% | p | +/− | Kết luận |
|---|---|---|---:|---|---:|---:|---|
| SD | D_1 − P0 | lồi (70) | +0.0875 | [+0.0387, +0.1429] | 0.038 | 32/25 | không gây hại |
| SE | E_DBCV − P0 | lồi | +0.0990 | [+0.0526, +0.1530] | 0.0002 | 30/14 | không gây hại |
| HD-họ | D_1 − P0 | 61 họ | +0.1422 | [+0.0786, +0.2084] | 0.0004 | 36/16 | tốt hơn |
| HE-họ | E_DBCV − P0 | 61 họ | +0.1456 | [+0.0835, +0.2106] | < 0.0001 | 34/10 | tốt hơn |

Theo AMI:
- HD: +0.153, p Holm < 0.0001.
- HE: +0.154, p Holm < 0.0001.
- Cả SD và SE đều "không gây hại".

## 2. Kiểm định phụ (ARI, không hiệu chỉnh)

| Mã | So sánh | Nhóm | Δ | KTC 95% | p | +/− |
|---|---|---|---:|---|---:|---:|
| ND | D_1 − P0 | không lồi (27) | +0.344 | [+0.203, +0.493] | 0.0002 | 20/7 |
| NE | E_DBCV − P0 | không lồi | +0.340 | [+0.199, +0.490] | 0.0002 | 18/3 |
| D-A | D_1 − A_KMGA | tất cả | 0.000 | — | — | 0/0 |
| E-NC | E_DBCV − E_NC | tất cả | +0.0065 | [+0.0005, +0.0138] | 0.015 | 22/9 |
| E-D | E_DBCV − D_1 | tất cả | +0.0070 | [+0.0006, +0.0150] | 0.010 | 23/9 |
| E-D lồi | E_DBCV − D_1 | lồi | +0.0115 | [+0.0035, +0.0217] | 0.002 | 17/5 |
| D-KM | D_1 − KM_K | tất cả | −0.0046 | [−0.0104, −0.0001] | 0.43 | 25/26 |

Tỉ lệ trọng tài giữ lời giải phổ:
- DBCV giữ D_1 ở 63% số lần chạy. Ncut giữ D_1 ở 82%.
- DBCV "bảo thủ" hơn, quay về P0 nhiều hơn. Điều này giúp ở các bộ lồi ít cụm, ví dụ sizes2–5, st900, 2dnormals và spherical_5_2. Nhưng nó làm hỏng threenorm (0.115 → 0.021) và dartboard2 (0.666 → 0.577).

## 3. Đối chiếu với dự đoán đã ghi

| Dự đoán | Kết quả |
|---|---|
| WD ≈ A_KMGA trên phần lớn bộ | đúng, và còn trùng trên **mọi** bộ của tập mới |
| HD cùng chiều HA vòng 4, dễ đạt hơn với 97 bộ | đúng (+0.159, p Holm 0.0001) |
| E_DBCV giữ phần thắng ở nhóm không lồi và ít thua P0 hơn ở nhóm lồi | đúng (không lồi +0.340; lồi: thua P0 ở 14 bộ, so với 25 bộ của D_1) |
| E_DBCV ≥ E_NC | đúng theo ARI (+0.0065, p 0.015); theo AMI chưa kết luận |
| Không dự đoán SD | SD "không gây hại" |

## 4. Khám phá: chỗ thắng, chỗ thua, và giới hạn của hướng D

**Thắng lớn nhất so với P0**, ARI từ khoảng 0 lên khoảng 1.0: spiral, zelnik1, donut1, donut2, dartboard1, smile3, curves2 và cure-t0-2000n-2D. Đáng chú ý là P0 thua cả ở những bộ có oracle cao: curves2 (oracle 1.00, P0 −0.001) và cure-t0 (0.78, P0 0.197). Nghĩa là P0 không chỉ yếu ở cụm không lồi mà còn ở các cụm dài, mảnh hoặc chênh lệch kích thước.

**Thua lớn nhất so với P0:**

| Bộ | P0 | D_1 | E_DBCV | Ghi chú |
|---|---:|---:|---:|---|
| dpc | 0.951 | 0.683 | 0.683 | 15% nhiễu nền, DBCV vẫn chọn lời giải phổ |
| dpb | 0.824 | 0.669 | 0.669 | 16% nhiễu nền |
| sizes4 | 0.493 | 0.237 | 0.470 | DBCV cứu được phần lớn |
| sizes5 | 0.322 | 0.216 | 0.414 | DBCV còn cao hơn P0 |
| spherical_5_2 | 0.886 | 0.788 | 0.843 | |

Ở hai bộ dpc và dpb, nhiễu nền nối các cụm với nhau trong đồ thị 7-NN. Đây là kiểu hỏng mà cả hai hướng đều chưa xử lý được.

**Vẫn hỏng với mọi phương pháp** (ARI < 0.5 ở nhóm không lồi):
- Họ disk và dense-disk (9 bộ, ARI ≈ 0): cụm được xác định bằng mật độ khác nhau trên cùng một vùng không gian. Không phương pháp dựa trên tâm hay đồ thị kNN nào tách được.
- circle, xor (3 chiều), rings (0.44), elly-2d10c13s (0.38), spiralsquare (0.40).

**Giới hạn của phần tách thành phần nhỏ** (dữ liệu đã xem, giai đoạn chọn):
- Với τ = 1%, nó chỉ kích hoạt ở 2/95 bộ.
- Một lần giúp: h2mg_2_30 tăng từ 0.00 lên 0.785.
- Một lần làm hại: graves/ring_outliers giảm từ 1.00 xuống 0.41. Ở bộ này, ba nhóm 10 điểm là **cụm thật** (k = 5). D coi chúng là ngoại lai, nên phải chia phần lõi thành 5 cụm, và hai vòng tròn bị cắt.
- Với k cố định, "thành phần nhỏ là ngoại lai" và "thành phần nhỏ là cụm nhỏ" là hai giả định ngược nhau. Không có thông tin không dùng nhãn nào phân biệt được hai trường hợp. Vì vậy nên coi phần này là chưa được kiểm chứng, không phải là đã có ích.

## 5. Vì sao vòng này đạt mà vòng 4 không

Cùng một phương pháp (A_KMGA ≡ D_1), nhưng hai vòng cho kết quả khác nhau:
- Vòng 4: 34 bộ, +0.194, p Holm 0.071.
- Vòng 5: 97 bộ, +0.159, p Holm 0.0001.

Mức chênh tương tự nhau. Điều khác là số bộ lớn gấp ba và ít bộ Gauss chồng lấn hơn về tỉ lệ (8/97 so với 12/34). Khi gộp với vòng 3 (nhóm không lồi), kết quả nhất quán qua ba tập mới độc lập: nhúng phổ trên đồ thị 7-NN cộng khởi tạo k-means tốt hơn P0 rõ rệt. Phần thắng lớn nhất nằm ở cụm không lồi, dài hoặc mảnh, và trên tập lớn này nó không làm hại nhóm lồi.

## 6. Kết luận cho đề tài

**Có thể viết:**
- Phương pháp "nhúng phổ trên đồ thị 7-NN tự điều chỉnh, rồi DP-GA-PFCM với khởi tạo k-means" (A_KMGA) tốt hơn DP-GA-PFCM gốc trên 97 bộ benchmark mới.
  - ARI +0.16, p Holm = 0.0001, vẫn đứng khi tính theo họ bộ dữ liệu.
  - Không gây hại trên nhóm lồi (cận dưới +0.04).
- Trọng tài DBCV chọn giữa hai lời giải cũng đạt (+0.17) và ít thua P0 hơn trên nhóm lồi.

**Không nên viết:**
- Phần tách thành phần nhỏ có ích. Nó không được kích hoạt trên tập mới, và trên dữ liệu đã xem thì một lần giúp, một lần hại.
- GA/PFCM làm tăng độ chính xác so với k-means trên cùng embedding. Ở vòng 4 và vòng 5, chênh lệch nằm trong khoảng ±0.005. Ở vòng 3, GA với khởi tạo DPC còn kém k-means khoảng 0.09.
- Phương pháp giải được mọi loại cụm. Các cụm khác nhau chỉ về mật độ (họ disk) và dữ liệu nhiều nhiễu nền (dpc, dpb) vẫn hỏng.

**Gợi ý cách trình bày đóng góp:**
- Đóng góp về độ chính xác đến từ **biểu diễn** (embedding phổ) và **khởi tạo** (k-means thay DPC trên embedding).
- PFCM giữ vai trò cung cấp đầu ra mềm (bậc thành viên, độ điển hình).
- Nếu cần một phương pháp an toàn hơn trên dữ liệu lồi ít cụm, có thể thêm trọng tài DBCV, đổi lại thời gian chạy gần gấp ba P0 (38 s so với 12 s).

## Tài liệu

- Moulavi, Jaskowiak, Campello, Zimek & Sander, *Density-Based Clustering Validation*, SDM 2014. https://doi.org/10.1137/1.9781611973440.96
- von Luxburg, *A tutorial on spectral clustering*, 2007. https://arxiv.org/abs/0711.0189
- Ng, Jordan & Weiss, *On spectral clustering: analysis and an algorithm*, NIPS 2001. https://papers.nips.cc/paper/2092-on-spectral-clustering-analysis-and-an-algorithm
- Bộ dữ liệu: T. Barton, clustering-benchmark (github.com/deric/clustering-benchmark, commit fc7aba7); M. Gagolewski, clustering-data-v1.
