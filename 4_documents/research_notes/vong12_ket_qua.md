# Vòng 12: kết quả, một GA hợp nhất hai nhánh (UF-GA-PFCM)

Khai báo và khoá trước khi chạy: `vong12_khai_bao.md` (commit 59827a7). Bảng đầy đủ:
`data/ablation/vong12_ket_qua_bang.md`. 160/160 bộ, không lỗi, không bỏ bộ nào.

## 1. Kết luận ngắn

- **UF-GA-PFCM hơn rõ mọi phương pháp cố định đã thử** trên 160 bộ mô phỏng mới, gồm cả
  LFW-DP-GA-PFCM của `main` và SP-DP-GA-PFCM của `phuongtt`. 5/7 kiểm định đạt.
- **Điểm yếu của vòng 11 trên cụm hình học đã sửa** (0.542 lên 0.777).
- **GA không hơn tìm ngẫu nhiên và leo đồi trong không gian này.** H1 và H2 không đạt. Kết quả
  tích cực của vòng 11 về vai trò của GA không lặp lại khi điểm xuất phát đã tốt.
- **Dữ liệu thực vẫn chưa cải thiện.**

## 2. Kiểm định chính (ARI, 160 bộ)

GA = UF-GA-PFCM, trung bình **0.745**, purity 0.889.

| GA trừ | đối thủ | Δ, CI 95% | p Holm | thắng/hoà/thua | bỏ 10 bộ lợi nhất | kết luận |
|---|---:|---|---:|---|---:|---|
| H1 tìm ngẫu nhiên | 0.742 | +0.003 [−0.018, +0.024] | 0.31 | 26/116/18 | −0.017 | không đạt |
| H2 leo đồi | 0.736 | +0.009 [−0.006, +0.025] | 0.031 | 25/125/10 | −0.007 | không đạt (CI chứa 0) |
| H3 bản vòng 11 | 0.615 | +0.129 [+0.086, +0.175] | 2.2e-09 | 68/79/13 | +0.073 | **tốt hơn** |
| H4 LFW-DP-GA-PFCM | 0.395 | +0.349 [+0.295, +0.405] | 1.5e-19 | 113/33/14 | +0.306 | **tốt hơn** |
| H5 SP-DP-GA-PFCM | 0.552 | +0.193 [+0.129, +0.257] | 3.9e-08 | 80/55/25 | +0.140 | **tốt hơn** |
| H6 sparse k-means | 0.533 | +0.212 [+0.159, +0.266] | 7.6e-12 | 81/64/15 | +0.160 | **tốt hơn** |
| H7 GMM tied | 0.451 | +0.294 [+0.240, +0.350] | 2.0e-16 | 98/50/12 | +0.247 | **tốt hơn** |

| | hình học (60) | hình học + cột nhiễu (50) | cụm có biến nhiễu (50) |
|---|---:|---:|---:|
| **UF-GA-PFCM** | 0.777 | **0.558** | **0.893** |
| tìm ngẫu nhiên, cùng fitness | 0.771 | 0.566 | 0.883 |
| bản vòng 11 | 0.542 | 0.433 | 0.886 |
| SP-DP-GA-PFCM | **0.841** | 0.365 | 0.393 |
| LFW-DP-GA-PFCM | 0.469 | 0.264 | 0.439 |
| sparse k-means | 0.457 | 0.367 | 0.788 |
| GMM tied | 0.447 | 0.352 | 0.555 |

91/160 bộ đạt ARI ≥ 0.99 (SP: 50, sparse k-means: 48, LFW: 20).

## 3. Tự phản biện

**GA có vai trò gì ở đây?** Phân tích thêm, sau khi thấy kết quả:

| | ARI |
|---|---:|
| trung bình 16 công thức gợi ý | 0.433 |
| fitness chọn trong 16 công thức | 0.641 |
| fitness chọn trong 60 cá thể đầu, chưa tìm | 0.704 |
| GA, 300 lượt | 0.745 |
| tốt nhất trong mọi lời giải GA đã thăm (dùng nhãn) | 0.827 |

Phần lớn mức tăng đến từ **fitness học được và không gian tìm hợp nhất**. Tìm tiếp sau 60 cá thể
đầu vẫn có ích (+0.041 [+0.017, +0.066]), nhưng tìm kiểu gì cũng được: ngẫu nhiên và leo đồi
cho kết quả như GA. Bỏ 16 gợi ý cũng không đổi (−0.004), nên gợi ý không phải nguyên nhân.

**Mâu thuẫn với vòng 11.** Vòng 11 tìm thấy GA hơn tìm ngẫu nhiên +0.038 trên bộ có nhiều cột
nhiễu. Vòng này không thấy, kể cả trên nhóm `gen` có biến nhiễu (+0.010 [−0.007, +0.035]). Hai
lần khác nhau cả không gian tìm, fitness lẫn tập kiểm tra, nên tôi chưa biết yếu tố nào quyết
định. Kết luận trung thực: **lợi ích riêng của GA phụ thuộc bài toán và chưa vững**.

**SP vẫn hơn trên hình học sạch**: GA − SP = −0.064 [−0.150, +0.019], chưa kết luận, nhưng GA thua
rõ ở spirals (0.04 so với 0.49), circles2 (0.75 so với 1.00) và circles3 (0.50 so với 0.83). GA
tìm được lời giải tốt hơn mà fitness không nhận ra: oracle 0.837 so với 0.777 ở nhóm này.

**LFW có bị thiệt không?** Chạy 5 hạt giống thay vì 1 vẫn được 0.395. LFW giữ một tâm cho mỗi cụm nên
không tách được vòng tròn hay mặt trăng, và 110/160 bộ ở đây là hình học. Trên nhóm `gen`,
sát mục tiêu của LFW nhất, GA vẫn hơn +0.455, nhưng số cột nhiễu (1–20) có thể vượt mức 5 cột
mà LFW được chốt cấu hình. Đây không phải bằng chứng rằng LFW kém trên loại dữ liệu nó nhắm tới.

**Tập kiểm tra thuận cho phương pháp.** Bộ học có cung, vòng, xoắn và cột nhiễu do tôi tự viết,
cùng loại tình huống với tập kiểm tra dù bộ sinh khác. Nhiều bộ `geo` là các biến thể của cùng một
hình, nên 160 bộ không hoàn toàn độc lập và p có thể quá lạc quan.

## 4. Bộ của bài báo và dữ liệu thực (chỉ mô tả)

| | bài báo, sạch (10) | bài báo + 5 cột nhiễu (10) | thực, n ≤ 1000 (27) |
|---|---:|---:|---:|
| **UF-GA-PFCM** | **0.666** | **0.568** | 0.255 |
| tìm ngẫu nhiên, cùng fitness | 0.664 | 0.530 | 0.244 |
| bản vòng 11 | 0.591 | 0.493 | 0.244 |
| LFW-DP-GA-PFCM | 0.547 | 0.442 | 0.267 |
| SP-DP-GA-PFCM | 0.662 | 0.356 | 0.251 |
| M4 | 0.539 | 0.299 | 0.245 |
| GMM tied | 0.628 | 0.555 | 0.242 |
| GMM full | 0.553 | 0.402 | 0.289 |
| k-means | 0.553 | 0.346 | 0.268 |

- Hai cột bài báo đo ở bước dev, trước khi khoá. Cột nhiễu dùng đúng các cột U(0,1) của vòng 5 trên
  `main`, 3 lần rút đầu.
- UF-GA-PFCM là bản duy nhất trong bảng giữ điểm cao ở **cả hai** cột bài báo. LF-GA-PFCM (0.719)
  và SELECT10 (0.752) của vòng 10 vẫn cao hơn trên bộ sạch.
- Iris là điểm yếu: 0.45, trong khi LFW 0.82 và GMM 0.90.
- Dữ liệu thực: không hơn k-means, thấp hơn GMM full.

## 5. Ý nghĩa cho đề tài

Được viết: *"Hợp nhất khoảng cách cục bộ LFW, nhúng phổ và trọng số đặc trưng vào một nhiễm sắc
thể, với fitness học từ dữ liệu mô phỏng, cho kết quả tốt hơn từng thành phần riêng lẻ và hơn
sparse k-means, GMM trên 160 bộ mô phỏng mới."*

Không được viết: GA là phép tìm tốt hơn; hiệu quả trên dữ liệu thực; tiến gần 99%.

## 6. Đưa vào `2_models_code`

Phương pháp chạy được với tên `UF-GA-PFCM` (`purple_main_model/uf_ga_pfcm.py`, cấu hình
`configs/uf_ga_pfcm.json`, mô hình fitness `models/uf_fitness.npz`, 37.5 MB). Fitness giữ đủ 200 cây của
bản đã kiểm định, lưu bằng mảng thuần nên không phụ thuộc phiên bản scikit-learn.

**Kiểm tra tái lập** (`scripts/vong12_goi_lai.py`): chạy lại cả 160 bộ × 2 hạt giống bằng bản đóng
gói, **160/160 bộ trùng tuyệt đối** với số ở mục trên (0.7447). Đây là kiểm tra code, không phải bằng
chứng mới về chất lượng.

**Độ nhạy với sai số làm tròn.** Khi viết `fit()`, một dòng lọc cột làm dữ liệu đổi cách xếp trong bộ
nhớ (theo cột thay vì theo hàng). Giá trị không đổi, chỉ sai số làm tròn cỡ 1e-16 đổi, nhưng:

- 25/160 bộ cho ARI khác đi, 7 bộ lệch quá 0.05, lớn nhất 0.28 (`geon/13`);
- trung bình 160 bộ gần như không đổi: 0.7450 so với 0.7447.

Vậy kết luận trên trung bình vẫn vững, nhưng **không nên đọc điểm của từng bộ riêng lẻ như một con số
chắc chắn**. Bài báo nên báo cáo nhiều hạt giống cho mỗi bộ. `fit()` giờ luôn chuẩn hoá về một cách
xếp, và có test cho việc này. Số của lượt chạy lệch: `data/ablation/vong12_goi_lai_xep_cot.jsonl`.

**Lỗi có sẵn được sửa cùng lúc.** SP-DP-GA-PFCM trả tâm cụm trong không gian nhúng, làm hỏng bước vẽ
hình của `run_compare_all.py` khi số cụm khác số đặc trưng, và làm sai `center_rmse` trong
`run_gaussian_outliers.py` (script này còn dừng vì bảng màu thiếu SP). Hai phương pháp giờ trả tâm trong không
gian dữ liệu; nhãn và ARI không đổi.
