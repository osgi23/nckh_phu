# Khám phá trước vòng 6: còn bao nhiêu dư địa?

Ngày: 2026-12-21. **Đây là khám phá trên dữ liệu đã dùng** (tập xác nhận vòng 5, seed 1). Kết quả ở đây chỉ để định hướng, không phải bằng chứng.

- Script: `scripts/explore_vong6_pool.py`.
- Dữ liệu:
  - `data/ablation/kham_pha_vong6_pool.jsonl`: 97 bộ.
  - `data/ablation/kham_pha_vong6_consensus_57bo.jsonl`: phần gộp đồng thuận. Lượt chạy này bị dừng do giới hạn thời gian sau 57/97 bộ.

## 1. Phần thiếu hụt của A_KMGA nằm ở đâu

Trên 97 bộ, tổng thiếu hụt so với ARI = 1 là 23.1 điểm. Hơn một nửa rơi vào những bộ mà hình vẽ cho thấy không phương pháp không dùng nhãn nào có cơ sở để giải:

| Họ | Thiếu hụt | Vì sao |
|---|---:|---|
| disk (7 bộ), dense-disk (2) | 9.1 | Đĩa dày đặc chồng lên đĩa thưa, không có khoảng trống. Hai cụm chỉ khác nhau về mật độ. |
| circle | 1.0 | Điểm phân bố đều, nhãn theo một hình tròn tưởng tượng. Không có cấu trúc nào trong dữ liệu. |
| threenorm | 0.9 | Hai Gauss chồng lấn nặng. |
| sizes (5 bộ) | 2.4 | Một cụm lớn dày cùng ba cụm nhỏ thưa. Có thể giải được. |
| rings, spiralsquare, elly, xor | khoảng 2.4 | Có thể giải được một phần. |

## 2. Danh mục lời giải: oracle và cách chọn không dùng nhãn

Ngoài P0 và A_KMGA, danh mục có thêm:
- GMM hiệp phương sai đầy đủ.
- Genie với g = 0.1, 0.3, 0.5, chạy trên khoảng cách thường và trên khoảng cách mutual reachability M = 5.
- k-means trên embedding 5-NN và 15-NN.
- k-means trên [X, log mật độ].

| Cách lấy lời giải | ARI trung bình (97 bộ) |
|---|---:|
| P0 | 0.595 |
| A_KMGA | 0.758 |
| Ứng viên đơn lẻ tốt nhất ngoài A_KMGA (KMK5) | 0.759 |
| Genie g = 0.3 | 0.715 |
| GMM | 0.648 |
| **Oracle**: lời giải tốt nhất trong danh mục cho từng bộ (cần nhãn) | **0.858** |
| DBCV chọn trong cả danh mục | 0.745 |
| DBCV chọn trong {A_KMGA, Genie 0.3, GMM} | 0.785 |
| DBCV chọn trong {P0, A_KMGA} | 0.760 |

Trên 57 bộ có đủ dữ liệu gộp đồng thuận:

| Cách | ARI |
|---|---:|
| A_KMGA | 0.747 |
| Gộp đồng thuận (co-association + average linkage, cả danh mục) | 0.765 |
| DBCV chọn trong {A_KMGA, Genie 0.3, GMM} | 0.776 |

## 3. Nhận định

- Dư địa thật nếu biết chọn đúng là khoảng +0.10 ARI so với A_KMGA (oracle 0.858).
- Các cách không dùng nhãn đã thử chỉ lấy lại được khoảng một phần tư dư địa đó (+0.02 đến +0.03).
- DBCV chọn trong danh mục lớn còn tệ hơn A_KMGA đứng một mình. Danh mục càng lớn, bộ chọn càng dễ sai.
- Hơn một nửa phần thiếu hụt còn lại nằm ở các bộ mà nhãn không gắn với cấu trúc tách được (họ disk, circle, threenorm). Nếu báo cáo trên cả bộ benchmark, những bộ này kéo trần ARI trung bình xuống, bất kể phương pháp nào.
- Vì vậy, một "bước tiến lớn" theo nghĩa ARI trung bình trên toàn bộ benchmark khó đạt được chỉ bằng cách thêm ứng viên. Bước tiến hiện có đã lớn khi nhìn đúng nhóm dữ liệu: trên nhóm không lồi, A_KMGA cao hơn P0 +0.34 ARI ở vòng 5 và +0.47 đến +0.49 ở vòng 3–4.
