# Vòng 11: khai báo trước khi chạy (GA có thực sự cần không?)

Viết và commit **trước** khi bất kỳ phương pháp nào chạy trên tập kiểm tra.

## 1. Câu hỏi

Vòng 10: trên không gian 11 gen, GA ngang tìm ngẫu nhiên. Vòng này mở rộng không gian bằng
**một gen trọng số cho mỗi đặc trưng** (11 + d gen, tới hơn 50 gen) và hỏi: với cùng fitness
và cùng số lượt đánh giá, GA có hơn tìm ngẫu nhiên và leo đồi không?

## 2. Phương pháp đã chốt (`scripts/vong11_ga.py`, `vong11_run.py`)

- **FW-GA-PFCM** (`GA`): 60 nhiễm sắc thể ngẫu nhiên, giữ 20, rồi (20+20) với chọn lọc đấu
  loại, lai ghép đều, đột biến trung bình khoảng 2 gen. Tổng **300 lượt đánh giá**. Mỗi
  nhiễm sắc thể mô tả một quy trình PFCM cùng trọng số đặc trưng.
- **Fitness học được**, không cần danh sách ứng viên bên ngoài: ExtraTrees 200 cây, chỉ học
  trên 1200 bảng của `vong11_sim.py`. Sau lần học đầu, GA chạy với fitness đó, lời giải GA
  tìm được được chấm lại bằng nhãn thật của bảng mô phỏng rồi đưa vào tập học, lặp 2 lượt.
- Đối chứng cùng fitness, cùng 300 lượt, cùng 60 cá thể đầu: `RS` ngẫu nhiên, `HC` leo đồi
  (1+20), `GA0` toán tử GA gốc của đề tài (không sửa), `GA-X` bỏ lai ghép, `GA-W` bỏ trọng số.
- Phương pháp cố định: SP-DP-GA-PFCM, M4, k-means (thô, chuẩn hoá), GMM (full, tied), và
  `SPKM` = sparse k-means (Witten & Tibshirani 2010), phương pháp cổ điển dành riêng cho đặc
  trưng nhiễu. SPKM do tôi tự cài đặt, chưa đối chiếu với gói gốc `sparcl`.

## 3. Tập kiểm tra (`scripts/vong11_fresh.py`)

160 bộ, hai bộ sinh công bố chưa dùng trong đề tài, đều có **đặc trưng nhiễu do chính bộ
sinh tạo ra**: 80 bộ `genRandomClust` (R, clusterGeneration 1.3.8, Qiu & Joe 2006) và 80 bộ
`make_classification` (scikit-learn, thiết kế Madelon). 0–30 cột nhiễu, K = 2–10. Không bỏ
bộ nào. Đã sinh thử 8 bộ để kiểm tra mã, chỉ xem kích thước. Điểm ngoại lai không được
chấm. Mỗi phép tìm chạy 2 hạt giống, lấy trung bình theo bộ; phương pháp cố định chạy 1 lần.

## 4. Kiểm định chính (Wilcoxon theo bộ, Holm trên 5)

- H1: GA − RS. H2: GA − HC. (vai trò của phép tiến hoá)
- H3: GA − SP-DP-GA-PFCM. H4: GA − SPKM. H5: GA − GMM tied. (giá trị thực dụng)

"Tốt hơn" chỉ khi p Holm < 0.05 **và** cận dưới CI 95% > 0. GMM tied được chọn vì là phương
pháp cố định mạnh nhất trên dev, ngang SPKM.

## 5. Đã biết từ dev (cùng bộ sinh với tập học, nên lạc quan)

- Fitness hoàn hảo (dùng nhãn), 40 bảng: RS 0.800, HC 0.859, GA0 0.854, GA 0.875. Không gian
  này có chỗ cho tiến hoá.
- Trước khi học lại, 50 bảng: GA − RS = −0.003, dù fitness của GA cao hơn (0.457 so với
  0.421). GA khai thác lỗ hổng của fitness.
- Sau khi học lại, 100 bảng: GA 0.765, RS 0.731, HC 0.713, GA0 0.745, GMMT 0.593, SPKM 0.592,
  SP 0.530. GA − RS = +0.034 [−0.001, +0.070], p = 0.0015: p nhỏ nhưng CI còn chạm 0. Lợi thế
  nằm ở d > 25; ở d ≤ 25 không có.

Dự đoán: H3–H5 đạt. H1 và H2 không chắc, chuyển sang bộ sinh khác có thể làm mất lợi thế.

## 6. Giới hạn biết trước

- Tập kiểm tra được chọn vì có đặc trưng nhiễu, tức là đúng tình huống phương pháp nhắm tới.
  Kết quả không nói gì về dữ liệu ít nhiễu hay dữ liệu thực.
- GMM tied và SP không được thiết kế cho đặc trưng nhiễu; SPKM mới là đối thủ đúng loại.
- K cho trước.

## 7. Khoá

Mô hình `m2.pkl` sha256 `ed62c4b216f6a0b9…`; dữ liệu học `v11_0.npz` `0fe1d9db3a55a837…`,
`v11_1.npz` `4cef727cba73585b…`, `v11_2.npz` `a5993f7b55564ac9…` (28 MB, không đưa vào repo).
Dựng lại: `gen0 v11_0 4 0:1200`, `fit m0 v11_0`, `gen1 v11_1 4 0:600 m0`, `fit m1 v11_0 v11_1`,
`gen2 v11_2 4 600:1200 m1`, `fit m2 v11_0 v11_1 v11_2` (`scripts/vong11_train.py`).
Sau commit này không đổi phương pháp, tham số hay kiểm định.
