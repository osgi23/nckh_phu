# Vòng 9: kết quả trên dữ liệu thực

Khai báo trước: [vong9_khai_bao.md](vong9_khai_bao.md) (commit c6b4ca0). Bảng đầy đủ: [data/ablation/vong9_ket_qua_bang.md](data/ablation/vong9_ket_qua_bang.md).

**Kết luận: cả hai kiểm định chính KHÔNG đạt.** Không được viết rằng GATE tốt hơn SP hay k-means trên dữ liệu thực.

## Kiểm định chính, 21 bộ thực mới (ARI)

| | Δ | KTC 95% | p | p Holm | thắng/thua | kết luận |
|---|---:|---|---:|---:|---:|---|
| H1: GATE − SP | +0.027 | [−0.015, +0.072] | 0.055 | 0.055 | 16/5 | chưa kết luận |
| H2: GATE − k-means | +0.028 | [+0.003, +0.061] | 0.026 | 0.053 | 16/5 | chưa kết luận |

Hướng đúng dự đoán, độ lớn nhỏ hơn mức dự đoán (+0.03 đến +0.06). p Holm 0.053 là **trượt**, không phải "gần như đạt".

## ARI trung bình

| Tập | M4 | SP | k-means | GMM đầy đủ | GATE | SELECT vòng 8 | Oracle |
|---|---:|---:|---:|---:|---:|---:|---:|
| 21 bộ thực mới | 0.213 | 0.253 | 0.252 | **0.294** | 0.280 | 0.263 | 0.359 |
| 10 bộ của bài báo (đã xem) | 0.541 | 0.662 | 0.553 | 0.553 | 0.612 | **0.697** | 0.797 |
| 120 bộ vòng 8 (đã xem) | 0.621 | 0.793 | 0.616 | 0.735 | 0.769 | **0.821** | 0.878 |

## Điều rút ra

1. **Trên dữ liệu thực, SP ngang k-means** (0.253 so với 0.252). Lợi thế của nhúng phổ không chuyển sang bảng số liệu thực nói chung. Nó vẫn thắng rõ ở vài bộ có cấu trúc đa tạp (optdigits 0.90 so với 0.68, penbased 0.73 so với 0.50), và hỏng ở spambase, phoneme, saheart (ARI ≤ 0).
2. **GMM hiệp phương sai đầy đủ có trung bình cao nhất (0.294)**, hơn cả GATE. Phần lớn nhờ một bộ: crabs 0.50, các phương pháp khác gần 0. Bỏ bộ có lợi nhất thì GMM kém CONS 0.009.
3. **GATE không đáng dùng thay SELECT.** Trên 21 bộ nó trùng CONS ở mọi bộ, tức là bộ chọn không hoạt động; trên 120 bộ vòng 8 nó kém SELECT 0.051 (KTC [−0.081, −0.025]).
4. **Nhãn thực thường không phải là cụm.** Ở 10 trong 21 bộ, ứng viên tốt nhất *chọn bằng nhãn* cũng có ARI dưới 0.2. Không bộ nào có ứng viên đạt purity 99%.
5. **Mốc 99% trên dữ liệu thực không có cơ sở**: trần chọn bằng nhãn ở đây là ARI 0.359, purity 0.683.

## Tự phản biện

- **Đã sửa một lỗi phân tích sau khi chạy:** cột SELECT8 ban đầu dùng đặc trưng đồng thuận tính trên 18 ứng viên, không đúng bản đóng băng của vòng 8. Đã tính lại bằng đúng pool vòng 8 (`vong9_select8.py`); nay khớp 0.8206 và 0.6968. Lỗi chỉ ảnh hưởng so sánh phụ, không ảnh hưởng H1, H2.
- **Bỏ bộ có lợi nhất**, GATE − SP còn +0.011, GATE − k-means còn +0.017. Trung vị +0.018 và +0.004.
- **Lực kiểm định thấp:** 21 bộ, khoảng một nửa gần như không có tín hiệu. "Chưa kết luận" không có nghĩa là "bằng nhau".
- **Chọn bộ:** luật cố định trước, nhưng danh sách từ R do tôi chọn. Hầu hết là bảng KEEL/UCI quen thuộc.
- **Mức lợi co lại từ dev sang test:** so với SP từ +0.063 xuống +0.027; so với k-means từ +0.047 xuống +0.028. Đây là dấu hiệu lạc quan do chọn trên dev, đúng lý do phải có tập kiểm tra riêng.
- **21 bộ này nay đã xem.** Vòng sau không được dùng lại để xác nhận.
- Khi tìm nguồn, tôi đã đọc file thống kê công khai của PMLB nhưng không dùng dữ liệu nào từ đó.

## Tổng kết hai vòng 8–9

- Đóng góp có bằng chứng: SELECT trên dữ liệu có cấu trúc hình học hoặc xác suất rõ (120 bộ của bên thứ ba, ba kiểm định đạt).
- Không có bằng chứng: bất kỳ phương pháp nào ở đây hơn k-means hoặc GMM trên bảng số liệu thực nói chung.
