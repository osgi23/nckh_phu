# Vòng 8: kết quả của bộ chọn SELECT

Khai báo trước: [vong8_khai_bao.md](vong8_khai_bao.md) (commit 19fc55b). Bảng đầy đủ: [data/ablation/vong8_ket_qua_bang.md](data/ablation/vong8_ket_qua_bang.md).
Chạy lại: `vong8_pool.py`, rồi `analyze_vong8.py`. Bộ chọn không bị chỉnh sau khi thấy kết quả.

## Kiểm định chính: 120 bộ mới từ hai bộ sinh của bên thứ ba (ARI)

| | SELECT | đối chứng | Δ | KTC 95% | p Holm | kết luận |
|---|---:|---:|---:|---|---:|---|
| so với SP | 0.821 | 0.793 | +0.027 | [+0.008, +0.049] | 7.8e-06 | tốt hơn |
| so với Genie 0.3 | 0.821 | 0.689 | +0.132 | [+0.094, +0.173] | 1.4e-10 | tốt hơn |
| so với chọn bằng DBCV | 0.821 | 0.610 | +0.210 | [+0.159, +0.265] | 1.4e-10 | tốt hơn |

Cả ba đạt. Dự đoán ghi trước (dương nhưng nhỏ hơn +0.08) đúng.

## Phụ: 10 bộ của bài báo, 30 seed (ARI)

| M4 (main) | SP | chọn bằng DBCV | SELECT | oracle |
|---:|---:|---:|---:|---:|
| 0.541 | 0.662 | **0.705** | 0.697 | 0.786 |

- SELECT − M4: +0.156 [+0.055, +0.275], p = 0.02 (không hiệu chỉnh), 9 thắng 1 thua.
- SELECT − SP: +0.035 [−0.004, +0.079], p = 0.22: **chưa kết luận**.
- **Chọn đơn giản bằng DBCV cao hơn SELECT trên 10 bộ này** (chênh 0.008, p = 0.73, không phân biệt được).
- Purity trung bình 0.868. Ba bộ đạt từ 99%: Flame 100%, Jain 100%, Aggregation 99.5%.

## Về mốc 99%

- **Nhóm densired (60 bộ theo mật độ):** SELECT đạt purity 99.9%, ARI 0.996; 58/60 bộ có ARI ≥ 0.99. Nhưng nhóm này dễ: riêng SP đã đạt 52/60 bộ và purity 98.7%.
- **Nhóm repliclust (60 bộ chồng lấn):** purity 84.4%, ARI 0.646, không bộ nào đạt ARI ≥ 0.99. Các cụm được sinh ra chồng lên nhau, và oracle cũng chỉ đạt 0.737.
- **10 bộ của bài báo:** 86.8%. Bộ phân lớp có giám sát cũng chỉ đạt 92.9%.

Không được viết "đạt 99%" mà không nói rõ là trên nhóm densired hoặc ba bộ nêu trên.

## Tự phản biện

1. **Lợi thế so với SP không đều.** Ở ngưỡng 0.01: hơn 36 bộ, kém 7, ngang 77. Bỏ 10 bộ có lợi nhất thì trung bình chỉ còn +0.004; cắt đều 10 bộ mỗi đầu thì còn +0.013. Mô tả đúng là "thỉnh thoảng sửa được ca SP hỏng", không phải "tốt hơn đều khắp".
2. **PFCM không cần thiết.** Bỏ SP và M4 khỏi ứng viên, kết quả không khác (0.818 so với 0.821, p = 0.97). Đóng góp là bộ chọn học từ bộ khác. Không được viết rằng GA-PFCM tạo ra mức tăng này.
3. **Có ca hỏng nặng:** repli/17 từ 0.88 xuống 0.27.
4. **Trên repliclust riêng, so với SP là chưa kết luận** (KTC [−0.006, +0.057]).
5. **SELECT cần tập huấn luyện có nhãn** (254 bộ khác). Nó không dùng nhãn của bộ đang xét, nhưng không thể gọi là "không cần nhãn" nói chung. Phải khai báo khi so với phương pháp thuần không giám sát.
6. **Dữ liệu thực còn yếu.** Dev −0.009 trên 10 bộ thực. Chỉ có 10 bộ thực trong tập huấn luyện.
7. **Tham số của hai bộ sinh do tôi đặt khoảng**, dù trước khi chạy.
8. **Ổn định theo seed của bộ chọn:** Δ so với SP là +0.027, +0.026, +0.026, +0.024 với seed 0–3.
9. **k được cho trước** ở mọi phương pháp.
10. **Chi phí:** phải chạy 11 phương pháp cho mỗi bộ.
