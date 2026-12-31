# Vòng 15: khai báo trước khi chạy (T3b và T1b)

Viết và commit **trước** khi sinh tập kiểm tra. Phương pháp là UF-GA-PFCM khoá từ vòng 12, không học lại, không chỉnh.

## 1. Hai câu hỏi

- **T3b:** "GA hơn tìm ngẫu nhiên khi nhiều cột nhiễu và không có gợi ý" (vòng 13) mới thấy trên một bộ sinh, cụm gần Gauss,
  và gần trần điểm. Có lặp lại trên dữ liệu khác và khó hơn không?
- **T1b:** GMM đường chéo là mốc đơn giản mạnh nhất ở vòng 14, nhưng được thêm sau khi thấy kết quả. UF có hơn nó không khi khai báo trước?
  Thêm sparse k-means vì đó là đối thủ tự nhiên khi có cột nhiễu.

## 2. Dữ liệu: 180 bộ gốc mới (`scripts/vong15_fresh.py`)

| nhóm | 60 bộ mỗi nhóm | cột nhiễu |
|---|---|---|
| `shp` | 11 loại hình học (clusterSim, mlbench), 2–3 cột tín hiệu | U(0, 1) |
| `rep` | repliclust: cụm dài, lệch cỡ, chồng lấn 0.5–10%, có phân phối mũ và t | cột tín hiệu xáo trộn độc lập |
| `hrd` | bộ sinh vòng 13 nhưng cụm chồng lấn (sepVal −0.25 đến 0.05) | của chính bộ sinh |

Tối đa 300 điểm, không ngoại lai. Mỗi bộ ở 4 mức lồng nhau: 0, 5, 15, 30 cột nhiễu. "Nhiều nhiễu" = trung bình mức 15 và 30, như vòng 13.
Hai hạt giống, 300 lượt đánh giá, K cho trước. Đơn vị thống kê là bộ gốc.

**Cách chọn độ khó:** chỉ nhìn các phương pháp nền trên 22–24 bộ thử mỗi nhóm (hạt giống khác). Độ chồng lấn của `rep` đã giảm một lần, từ 5–30%
xuống 0.5–10%, vì GMM chỉ đạt 0.37 khi chưa có nhiễu. Không nhìn GA so với RS khi chọn. ARI trên bộ thử:

| | GMM, 0 cột | GMM, 30 cột | sparse k-means, 0 cột | sparse k-means, 30 cột |
|---|---:|---:|---:|---:|
| `shp` | 0.48 | 0.30 | 0.46 | 0.24 |
| `rep` | 0.57 | 0.26 | 0.48 | 0.41 |
| `hrd` | 0.65 | 0.29 | 0.58 | 0.50 |

## 3. Kiểm định chính (Wilcoxon theo bộ gốc, Holm trên 8)

| | |
|---|---|
| Q1, Q2, Q3 | GA − RS, không gợi ý, nhiều nhiễu, riêng `shp`, `rep`, `hrd` |
| Q4 | GA − RS, **có** gợi ý, nhiều nhiễu, gộp 180 bộ |
| Q5 | (GA − RS ở 30 cột) − (GA − RS ở 0 cột), không gợi ý, gộp |
| Q6 | UF − GMM đường chéo, 0 cột nhiễu, gộp |
| Q7 | UF − GMM đường chéo, nhiều nhiễu, gộp |
| Q8 | UF − sparse k-means, nhiều nhiễu, gộp |

"Đạt" khi p Holm < 0.05 và cận dưới KTC 95% > 0. "Ngược" khi p Holm < 0.05 và cận trên < 0. Q4 thêm: tương đương nếu KTC 90% nằm trong ±0.02.
Phụ: leo đồi, 100 lượt, từng nhóm, k-means.

## 4. Cách diễn giải, chốt trước

| Nếu | Thì viết |
|---|---|
| Q1, Q2, Q3 đều đạt | Điều kiện GA có ích đúng trên bốn nguồn dữ liệu; giữ tên bài |
| Chỉ một hoặc hai đạt | Nêu rõ loại dữ liệu nào đúng, loại nào không, ngay trong tóm tắt |
| Không cái nào đạt | Kết quả vòng 13 chỉ đúng cho bộ sinh đó; bỏ luận điểm "khi nào GA có ích", đổi tên bài |
| Q4 đạt | GA có ích ngay trong phương pháp cuối; vòng 13 thiếu độ nhạy |
| Q4 tương đương | Trong phương pháp cuối, thay GA bằng tìm ngẫu nhiên không mất gì; phải viết ra |
| Q6 không đạt hoặc ngược | Không có cột nhiễu thì khuyên dùng GMM |
| Q8 không đạt hoặc ngược | Có nhiễu thì sparse k-means đủ tốt; không tuyên bố UF hơn khi có nhiễu |

## 5. Dự đoán

Q2, Q3, Q5, Q7 đạt. Q1 không chắc: 2–3 cột tín hiệu giữa 15–30 cột nhiễu có thể khó đến mức mọi cách đều thất bại (**sàn điểm**). Q4, Q6, Q8 không chắc.

## 6. Giới hạn biết trước

- Bộ sinh hình học và `genRandomClust` đã dùng ở các vòng trước; đây là lần rút mới. Fitness chưa học trên bộ nào trong số này, nhưng dữ liệu
  học mô phỏng của ta có cung, vòng và cột nhiễu, nên cùng loại tình huống.
- Q6–Q8 gộp ba nhóm bằng trọng số ngang nhau; kết luận phụ thuộc tỉ lệ này, nên phải báo cáo cả từng nhóm.
- sparse k-means là bản tự cài (T6 chưa đối chiếu với `sparcl`).
- Đã chạy thử mã với 2 bộ thử của `hrd`, 1 hạt giống, để đo thời gian.

## 7. Khoá

Fitness `uf_fitness.npz` sha256 `4afcaa4fd12172a3…`. Mã: `vong15_fresh.py`, `vong15_run.py`, `analyze_vong15.py`. Sau commit này không đổi.
