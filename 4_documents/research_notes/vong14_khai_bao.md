# Vòng 14: khai báo trước khi chạy (T1: so với PoAC và TPOT-Clustering)

Viết và commit **trước** khi sinh tập kiểm tra. Phương pháp của ta là UF-GA-PFCM khoá từ vòng 12, không học lại.

## 1. Đối thủ

Mã công khai, không sửa, chỉ đổi qua tham số (`scripts/vong14_poac.py`): PoAC `fdb85a0`, TPOT-Clustering `6f27206`,
scikit-learn 1.4.2 như họ yêu cầu.

- **TPOT-Clustering:** lập trình di truyền trên pipeline scikit-learn (chuẩn hoá, PCA, ICA; k-means, Ward, DBSCAN, phổ).
- **PoAC:** cùng phép tìm đó, fitness là mô hình đoán ARI từ siêu đặc trưng, silhouette và Davies–Bouldin.

Ba điều phát hiện khi đọc và chạy mã:
1. **Lỗi thứ tự đầu vào** ở mô hình nhẹ họ phát hành: 7/8 siêu đặc trưng vào sai cột. Trên 100 bộ của chính họ
   (`data.zip`), chọn nghiệm theo mô hình này cho ARI 0.529; đúng thứ tự 0.567; silhouette 0.531. Ta dùng bản **đã sửa**.
2. Mô hình 37 đặc trưng không có trong repo. Tôi dựng lại bằng quy trình của họ: 1.296 bộ, 32.400 lời giải,
   R² 0.891 trên bộ giữ lại.
3. Mặc định của họ chấm mỗi pipeline bằng 5-fold. Tôi đoán điều này có hại; **đoán sai với PoAC**.

**Chọn cấu hình có lợi nhất cho họ** trên 60 bảng phát triển (14 cấu hình, `data/ablation/vong14_dev.jsonl`), ARI:

| K cho trước | 5-fold | toàn bộ dữ liệu | toàn bộ, bỏ DBSCAN |
|---|---:|---:|---:|
| PoAC, mô hình nhẹ (đã sửa thứ tự) | **0.556** | 0.460 | 0.458 |
| PoAC, 37 đặc trưng | 0.523 | 0.470 | 0.490 |
| PoAC, 37 đặc trưng, bỏ cột nhãn | 0.521 | 0.466 | 0.500 |
| TPOT-Clustering, silhouette | 0.518 | **0.541** | 0.532 |

Nguyên gốc, không cho K: PoAC 0.363, TPOT-Clustering 0.437. Hai số in đậm là cấu hình dùng trong kiểm định chính.

## 2. Tập kiểm tra: 200 bộ mới (`scripts/vong14_fresh.py`)

`geo`, `geon`, `gen`, `rcl`: 40 bộ mỗi nhóm, các bộ sinh của vòng 11–13, lần rút mới. `repl`: 40 bộ từ `repliclust` với lưới tham
số của chính PoAC, tức loại dữ liệu mô hình của họ đã học (150–600 điểm, 2–49 chiều, K 2–16).

## 3. Kiểm định chính (Wilcoxon theo bộ, Holm trên 4)

| | |
|---|---|
| H1 | UF − PoAC, 200 bộ |
| H2 | UF − TPOT-Clustering, 200 bộ |
| H3 | UF − PFIT, 200 bộ. PFIT = đúng GA, không gian và 60 cá thể đầu của ta, với fitness của PoAC (37 đặc trưng) |
| H4 | UF − PoAC, riêng 40 bộ `repl` |

"Hơn" khi p Holm < 0.05 và cận dưới KTC 95% > 0; "kém" thì ngược lại. H4 thêm: tương đương nếu KTC 90% nằm trong ±0.02.
Ngân sách bằng nhau: 300 lượt đánh giá (của họ 50 × 6 thế hệ, tối đa 300). Hai hạt giống. Lượt lỗi tính là một cụm.
Phụ: cấu hình 37 đặc trưng, hai bản nguyên gốc không cho K (một hạt giống), từng nhóm, PFIT − PoAC.

## 4. Cách diễn giải, chốt trước

| Nếu | Thì viết |
|---|---|
| H1, H2 đạt; H3 đạt | Lợi thế có phần từ fitness, không chỉ từ không gian tìm |
| H1 đạt, H3 không | Lợi thế là do không gian tìm; bỏ tuyên bố fitness của ta tốt hơn |
| H4 kém | Trên loại dữ liệu của họ, PoAC tốt hơn; phải nêu trong tóm tắt |
| H1 không đạt | Không tuyên bố hơn PoAC |

## 5. Thiên lệch biết trước, đều có lợi cho ta

- **Dữ liệu:** `geon`, `gen` và phần lớn `rcl` có cột nhiễu. Phương pháp của ta có trọng số đặc trưng và học trên dữ liệu có
  cột nhiễu; của họ thì không. H1 đo cả hai điều đó, không phải riêng chất lượng phép tìm. Vì vậy có H3 và H4.
- Các bộ sinh `geo`–`rcl` đã dùng ở vòng trước, tuy không dùng để học.
- Họ thiết kế cho bài toán không biết K. Ta không thử được bài toán đó.
- PFIT chấm trên toàn bộ dữ liệu, trong khi PoAC chạy tốt nhất với 5-fold.
- Đã chạy thử mã của ta trên 12 bảng phát triển: UF 0.748, PFIT 0.488. **Dự đoán:** H1, H2, H3 đạt; H4 không rõ.

## 6. Khoá

Mô hình PoAC dựng lại: sha256 `8065f5d14b18ebb3…`. Mã: `vong14_fresh.py`, `vong14_poac.py`, `vong14_run.py`,
`vong14_pack.py`, `analyze_vong14.py`.
