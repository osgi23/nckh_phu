# Vòng 14 (T1): so với PoAC và TPOT-Clustering

Khai báo: [vong14_khai_bao.md](vong14_khai_bao.md) (commit `81fadb0`, trước khi sinh dữ liệu). 200 bộ mới, không bộ nào lỗi,
không bộ nào bị bỏ. Bảng đầy đủ: `data/ablation/vong14.md`, `vong14_phan_bien.md`.

## 1. Kết luận

1. **Cả bốn kiểm định chính đều đạt.** UF-GA-PFCM 0.814 ARI, PoAC 0.391, TPOT-Clustering 0.356.
2. **Nhưng đây là hai mốc yếu khi K cho trước.** Một lần k-means (0.508) đã hơn cả hai. Vì vậy **không** dùng
   "+0.42 so với PoAC" làm thành tích chính của bài.
3. **Mốc đáng so hơn là GMM đường chéo trên dữ liệu chuẩn hoá (0.644).** UF hơn +0.170 [+0.128, +0.214] (hậu nghiệm).
4. **Trên `repliclust`, UF không hơn các mốc đơn giản mạnh nhất:** GMM 0.937, Ward 0.954, UF 0.947.
5. **Phép tiến hoá không đóng góp thêm ở vòng này:** UF − tìm ngẫu nhiên +0.004 [−0.014, +0.022]. Có công thức
   gợi ý nên điều này khớp với vòng 13.

## 2. Kiểm định chính

| | Δ ARI, CI 95% | p Holm | thắng/hoà/thua | |
|---|---|---:|---|---|
| H1 UF − PoAC | +0.424 [+0.371, +0.475] | 1.5e-28 | 158/34/8 | **đạt** |
| H2 UF − TPOT-Clustering | +0.458 [+0.400, +0.516] | 1.3e-26 | 145/45/10 | **đạt** |
| H3 UF − PFIT (GA của ta, fitness của PoAC) | +0.347 [+0.297, +0.398] | 1.5e-25 | 150/34/16 | **đạt** |
| H4 UF − PoAC, 40 bộ `repliclust` | +0.353 [+0.256, +0.455] | 2.2e-07 | 33/6/1 | **đạt** |

Theo bảng diễn giải đã chốt, H1, H2 và H3 cùng đạt nghĩa là **lợi thế có phần từ fitness, không chỉ từ không gian tìm**. PFIT − PoAC
(cùng loại fitness, khác không gian và phép tìm) là +0.076 [+0.039, +0.115] (phụ).

| ARI | tất cả | geo | geon | gen | rcl | repl |
|---|---:|---:|---:|---:|---:|---:|
| **UF-GA-PFCM** | **0.814** | 0.798 | 0.582 | 0.794 | 0.952 | 0.947 |
| tìm ngẫu nhiên, cùng fitness | 0.810 | 0.782 | 0.537 | 0.834 | 0.949 | 0.948 |
| 60 cá thể đầu | 0.777 | 0.725 | 0.497 | 0.770 | 0.937 | 0.956 |
| GMM đường chéo, chuẩn hoá * | 0.644 | 0.478 | 0.371 | 0.671 | 0.765 | 0.937 |
| k-means, chuẩn hoá * | 0.508 | 0.432 | 0.277 | 0.327 | 0.614 | 0.892 |
| PFIT | 0.467 | 0.389 | 0.208 | 0.227 | 0.672 | 0.840 |
| PoAC | 0.391 | 0.431 | 0.260 | 0.155 | 0.515 | 0.594 |
| TPOT-Clustering | 0.356 | 0.477 | 0.242 | 0.196 | 0.231 | 0.636 |

\* mốc thêm sau khi thấy kết quả.

## 3. Tự phản biện (hậu nghiệm)

Chênh lệch +0.42 quá lớn nên tôi nghi ngờ cách chạy của mình trước.

- **Có phải tôi chạy sai mã của họ?** Không thấy dấu hiệu. Không lượt nào lỗi. Trên 50 bộ, không bộ nào mà k-means
  hay Ward đạt điểm cao hơn nghiệm họ chọn, **tính theo thước đo của chính họ**: phép tìm của họ làm đúng việc. Ở 19 bộ
  (PoAC) và 21 bộ (TPOT-Clustering), k-means hoặc Ward có điểm thấp hơn nhưng ARI cao hơn. Lỗi nằm ở fitness: tìm càng kỹ càng chọn
  nghiệm được chấm quá cao. Đây cũng là hiện tượng E1b của GA-PFCM gốc.
- **Có phải do tôi chọn nhầm cấu hình cho họ?** Không. Lấy cấu hình tốt nhất trong ba **theo nhãn thật** ở từng bộ, UF vẫn hơn +0.317.
- **Có phải do vài bộ?** Không. Bỏ 20 bộ lợi nhất, H1 còn +0.360, UF − GMM còn +0.093.
- **Không gian tìm của họ có đủ không?** Lấy nghiệm tốt nhất **theo nhãn thật** trong 12 cách k-means, Ward, phổ × 4 kiểu chuẩn
  hoá: 0.637. UF hơn +0.177. Vậy UF lợi cả ở không gian (trọng số đặc trưng, khoảng cách theo cụm).
- **Vòng 12 có dùng mốc GMM yếu không?** **Có một phần.** Mốc đã khai báo là GMM tied (0.451); GMM đường chéo trên cùng 160 bộ đạt
  0.534, hơn cả sparse k-means (0.533). Kết luận vẫn giữ: UF hơn +0.211 [+0.162, +0.263]. Bài phải báo cáo mốc mạnh hơn
  này (`data/ablation/vong12_gmm_diag.md`).
- **Chọn GMM đường chéo làm mốc sau khi xem kết quả** có lợi cho mốc, không có lợi cho ta. Nhưng p của nó không phải kiểm định khai báo.

## 4. Giới hạn

- **Không so được ở bài toán họ thiết kế.** PoAC và TPOT-Clustering tự tìm số cụm; ta cần K. Không viết "tốt hơn PoAC" mà
  không kèm "khi K cho trước".
- **Dữ liệu đưa vào đã co về [0, 1]** cho mọi phương pháp. Đã kiểm tra trên 50 bộ (cứ 4 lấy 1): chuyển sang chuẩn hoá z **không**
  giúp họ. PoAC 0.378 thành 0.357 (−0.021 [−0.113, +0.064]), TPOT-Clustering 0.324 thành 0.307 (−0.017 [−0.092, +0.052]).
  Lấy cách tốt hơn trong hai theo nhãn thật ở từng bộ, UF vẫn hơn +0.317 và +0.410. Thang đo gốc của bộ sinh thì chưa thử.
- 120/200 bộ có thể có cột nhiễu, tình huống ta thiết kế để xử lý. Ở nhóm không có (`repl`) lợi thế so với GMM và Ward biến mất.
- **Bản nguyên gốc, tự tìm K** (phụ, một hạt giống): PoAC 0.247, TPOT-Clustering 0.233, tìm đúng K ở 14 và 22 trên 200 bộ. **Không** so
  số này với UF như một chiến thắng: UF được cho K, họ thì không. Nó chỉ cho thấy việc cho K đã giúp họ, không làm hại họ.
- Mô hình 37 đặc trưng là bản tôi dựng lại, không phải tệp của tác giả. Mô hình nhẹ là của tác giả, đã sửa thứ tự cột.
- Tất cả là dữ liệu mô phỏng. Trên 27 bộ thực, UF không hơn k-means (vòng 12).

## 5. Câu được phép viết trong bài

> *Với K cho trước và cùng 300 lượt đánh giá, UF-GA-PFCM hơn PoAC và TPOT-Clustering trên 200 bộ mô phỏng mới. Hai phương pháp này
> khi đó cũng kém k-means, nên mốc chính của chúng tôi là GMM đường chéo: hơn 0.170 ARI trên toàn bộ, nhưng không khác rõ trên các bộ
> `repliclust` không có cột nhiễu.*

**Không được viết:** "vượt trội state of the art", "hơn PoAC" không kèm điều kiện K, "GA giúp hơn PoAC".
