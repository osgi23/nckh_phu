# Nghiệm thu lại vòng 3–5 sau khi sửa lỗi đồ thị kNN

Ngày: 2026-12-21.
- Bản sửa: commit c57b790.
- Script:
  - `scripts/audit_duplicates.py`: tìm các bộ bị ảnh hưởng.
  - `scripts/nghiem_thu_v2_prep.py`: tạo file v2.
- Dữ liệu trong `data/ablation/`:
  - `*_v2.jsonl`: kết quả sau khi chạy lại.
  - `*_v2.md`: bảng phân tích.
  - `nghiem_thu_v2_changed.json`: danh sách bộ bị ảnh hưởng.
- Bản ghi gốc giữ nguyên để đối chiếu.

## 1. Lỗi tìm thấy

**Triệu chứng.** Ở h2mg_2_30 (vòng 4), mọi phương pháp phổ cho ARI 0.00, trong khi P0 đạt 0.80. Vòng 4 chẩn đoán đây là "hai đảo ngoại lai 10 và 9 điểm" bị tách khỏi đồ thị 7-NN. Hướng D của vòng 5 được thiết kế dựa trên chẩn đoán đó.

**Nguyên nhân thật.** Hai "đảo" là **10 bản sao của một điểm và 9 bản sao của một điểm khác**, nằm giữa vùng dữ liệu, không phải ngoại lai.
- Hàm `knn_distances` đếm cả các bản sao (khoảng cách 0) là láng giềng.
- Một điểm có từ 7 bản sao khác trở lên nhận s_i = 0, sau đó bị chặn thành EPS.
- Ái lực tự điều chỉnh exp(−d²/(s_i s_j)) từ điểm đó tới mọi điểm khác vị trí khi ấy bằng 0. Kết quả là nhóm bản sao bị cắt thành một thành phần liên thông riêng.

**Bản sửa.** s_i là khoảng cách tới láng giềng thứ 7 **trong số các điểm khác vị trí**.
- Với dữ liệu không có điểm trùng, giá trị không đổi. Đã có test kiểm tra điều này.
- Đã thêm hai test hồi quy trong `tests/test_kernel_pfcm.py`. Toàn bộ 54 test đều qua.

**Phạm vi ảnh hưởng.** So trực tiếp đồ thị và σ trước và sau bản sửa thì có 27 bộ thay đổi:
- 1 bộ có nhóm bản sao lớn (h2mg_2_30, s_i = 0 ở 19 điểm).
- 26 bộ có nhóm bản sao nhỏ (dưới 8 điểm), nên s_i chỉ đổi nhẹ.

Theo từng vòng:

| Vòng | Bộ bị ảnh hưởng |
|---|---|
| 3 (chọn, held-out vòng 2) | pathbased, x3 |
| 3 (xác nhận) | iris5 |
| 4 (xác nhận) | cdc DS1, DS8, DS10, DS11, DS12, DS13, DS15, DS16; g2mg_2_30, g2mg_2_50; h2mg_2_30, h2mg_2_50, h2mg_8_30, h2mg_8_50, h2mg_32_30, h2mg_32_50 |
| 5 (xác nhận) | banana, ds2c2sc13, ds3c3sc6, ds4c2sc8; h2mg_4_30, h2mg_4_50, h2mg_16_30, h2mg_16_50 |

Giai đoạn chọn của vòng 4 và vòng 5 dùng lại các bộ trên nên cũng bị ảnh hưởng.

Đã chạy lại 145 tác vụ, cùng seed với lần đầu. Kiểm tra hợp lệ: P0 không dùng đồ thị, và giá trị P0 trùng tuyệt đối ở cả 1050 bản ghi của 6 file.

## 2. Kết luận trước và sau khi sửa

**Chọn biến thể:** không đổi ở cả ba vòng.
- Vòng 3: W = SPK_GA.
- Vòng 4: WA = A_KMGA, WB = B_KMGA, WC = C_MED.
- Vòng 5: WD = D_1.

**Kiểm định chính và kiểm tra an toàn (ARI):**

| Vòng | Kiểm định | Trước | Sau | Kết luận trước → sau |
|---|---|---|---|---|
| 3 | H1 không lồi | +0.471, p 0.005 | không đổi | tốt hơn → tốt hơn |
| 3 | H2 lồi | −0.105 | −0.105 | chưa kết luận → chưa kết luận |
| 3 | H3 tất cả | +0.130, p 0.29 | +0.129, p 0.29 | chưa kết luận → chưa kết luận |
| 4 | **HA** A_KMGA − P0 | +0.194, p Holm 0.071 | **+0.218, p Holm 0.036** | **chưa kết luận → tốt hơn** |
| 4 | **HB** B_KMGA − P0 | +0.190, p Holm 0.071 | **+0.214, p Holm 0.036** | **chưa kết luận → tốt hơn** |
| 4 | HC C_MED − P0 | +0.010 | không đổi | chưa kết luận |
| 4 | **SA** nhóm lồi | +0.031, cận dưới −0.077 | **+0.068, cận dưới +0.004** | **chưa kết luận → không gây hại** |
| 4 | **SB** nhóm lồi | +0.025, cận dưới −0.084 | **+0.061, cận dưới −0.004** | **chưa kết luận → không gây hại** |
| 5 | HD D_1 − P0 | +0.159, p Holm 0.0001 | +0.159, p Holm 0.0001 | tốt hơn → tốt hơn |
| 5 | HE E_DBCV − P0 | +0.166 | +0.166 | tốt hơn → tốt hơn |
| 5 | SD, SE | không gây hại | không gây hại | không đổi |

AMI cho cùng kết luận. Ở vòng 4, HA và HB theo AMI vốn đã đạt, nay p Holm còn nhỏ hơn (0.006 và 0.011).

Nguồn gốc thay đổi ở vòng 4 gần như chỉ là h2mg_2_30: A_KMGA từ 0.000 thành 0.787, B_KMGA từ 0.000 thành 0.787, P0 vẫn 0.796. Các bộ còn lại chỉ đổi ở chữ số thứ ba trở đi.

## 3. Cần đọc kết quả mới của vòng 4 thế nào

- Bản sửa đúng về nguyên tắc và áp dụng như nhau cho mọi bộ. Với dữ liệu không có điểm trùng, nó không đổi gì.
- Tuy vậy, lỗi được **phát hiện nhờ xem kết quả**: đi tìm nguyên nhân ca hỏng nặng nhất. Vì vậy kết luận mới của vòng 4 không còn thuần là kiểm định đặt trước. Nó là kiểm định đặt trước chạy lại trên code đã sửa sau khi xem dữ liệu.
- Nên trình bày như sau: theo giao thức gốc, vòng 4 chưa kết luận. Sau khi sửa một lỗi cài đặt độc lập với phương pháp, vòng 4 đạt. Bằng chứng chính vẫn là **vòng 5**: 97 bộ mới, gần như không bị ảnh hưởng bởi lỗi, và kết luận không đổi.

## 4. Hệ quả cho hướng D (vòng 5)

- Chẩn đoán "đảo ngoại lai" ở vòng 4 là **sai**. Đó là hiện tượng giả do lỗi.
- Sau khi sửa, trên 95 bộ đã xem, phần tách thành phần nhỏ chỉ còn kích hoạt ở ring_outliers (τ = 1%). Ở đó nó **làm hại** (1.00 → 0.41), vì ba nhóm 10 điểm ở bộ này là cụm thật.
- ARI trung bình trên dữ liệu đã xem: D_1 0.779 so với A_KMGA 0.786.
- Trên tập xác nhận vòng 5, D_1 không kích hoạt lần nào, nên trùng với A_KMGA.
- **Khuyến nghị:** bỏ phần tách thành phần nhỏ. Phương pháp đề xuất là A_KMGA. Kết quả HD của vòng 5 chính là kết quả của A_KMGA.

## 5. Các điểm khác đã rà soát, không phải lỗi

| Hạng mục | Kiểm tra | Kết quả |
|---|---|---|
| P0 rất thấp ở curves2 (oracle 1.00, ARI −0.001), cure-t0, cassini | so với k-means, FCM, PFCM và DP-PFCM chạy thẳng trên X | k-means trên X cũng đạt −0.001 (curves2) và 0.27 (cure-t0). Đây là hạn chế chung của các phương pháp dựa trên tâm, không phải lỗi cài đặt P0. |
| Trình đọc ARFF (vòng 5) | so số dòng dữ liệu với số dòng đọc được; vị trí cột lớp | không bỏ sót dòng nào, cột lớp luôn ở cuối, không có ARFF thưa |
| DPC với điểm trùng | đọc code | đã loại tâm trùng tọa độ |
| DBCV | so với `hdbscan.validity_index` | trùng đến 4 chữ số |
| Thống kê (Wilcoxon, bootstrap, Holm) | đọc code | đúng thủ tục đã khai báo |
| Tái lập | chạy lại cùng seed | lệch tối đa 8·10⁻⁶ ARI do dấu phẩy động khi chạy nhiều luồng; không đổi kết luận nào |
| Toàn bộ test | `python -m unittest discover -s tests` | 54 test qua (1 bỏ qua, có sẵn từ trước) |

Một lỗi nhỏ khác do chính tôi gây ra khi rà soát: một file `inspect.py` trong thư mục nháp đè lên module chuẩn của Python. Lỗi này không chạm tới repo hay kết quả, và tôi đã đổi tên file.
