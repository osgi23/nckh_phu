# Vòng 10: khai báo trước khi chạy (GA với fitness học được)

Viết và commit **trước** khi bất kỳ phương pháp nào chạy trên tập kiểm tra.

## 1. Câu hỏi

Đề tài xoay quanh GA, nhưng các vòng trước cho thấy GA với fitness cổ điển không tạo ra
mức tăng (SP-DP-GA-PFCM ngang k-means trên cùng phép nhúng). Vòng này hỏi: **lỗi nằm ở
thuật toán tìm, ở không gian tìm, hay ở hàm fitness?** Và một fitness học từ dữ liệu mô
phỏng có sửa được không?

## 2. Phương pháp đã chốt

- **LF-GA-PFCM** (`LFGA`): GA của đề tài (`purple_main_model/dp_ga_pfcm.py`, không sửa)
  tìm trên 11 gen mô tả cả quy trình PFCM: không gian gốc hay nhúng phổ, chuẩn hoá, số
  láng giềng, hình dạng cụm, thể tích, a, b, w, η, cách khởi tạo (có density peaks), số
  chiều nhúng. 100 cá thể ngẫu nhiên, giữ 10, chạy 10 thế hệ, tổng 200 lượt đánh giá.
- **Fitness học được**: ExtraTrees 300 cây dự đoán ARI tương đối từ đặc trưng không cần
  nhãn. Chỉ học trên 1200 bảng mô phỏng tự sinh (`vong10_sim.py`). Nhãn của tập kiểm tra
  chỉ dùng để chấm điểm.
- **SELECT10**: cùng mô hình đó, chọn trong 18 phân hoạch có sẵn, **gồm SP-DP-GA-PFCM và
  SD-MGA-PFCM**.
- Đối chứng: `RS` (200 cá thể ngẫu nhiên, cùng fitness), `GA_FCM` (cùng GA, cùng không
  gian, fitness là hàm mục tiêu FCM), `SELECT8` (vòng 8, giữ nguyên).

## 3. Tập kiểm tra

160 bộ từ hai bộ sinh đã công bố, chưa từng dùng trong đề tài: 80 bộ `hawks` 0.2.0 và 80
bộ `pyclugen` 1.1.4 (`vong10_fresh.py`). Tham số rút từ hạt giống cố định, không bỏ, không
rút lại bộ nào. Tôi đã sinh thử 8 bộ (hawks/00–03, clugen/00–03) để kiểm tra mã chạy được,
chỉ xem kích thước, không chạy phương pháp nào. Để `hawks` chạy với thư viện hiện nay, tôi
thay phần nhập `Orange` (chỉ dùng vẽ hình) và bổ sung `DataFrame.append`.

Một lần chạy cho mỗi bộ và mỗi phương pháp.

## 4. Kiểm định chính (Wilcoxon theo bộ, Holm trên 3)

- H1: LF-GA-PFCM − SP-DP-GA-PFCM
- H2: LF-GA-PFCM − GA_FCM
- H3: SELECT10 − SELECT8

"Tốt hơn" chỉ khi p Holm < 0.05 **và** cận dưới CI 95% > 0. Mọi so sánh khác là phụ, trong
đó LFGA − RS và LFGA − SELECT10 sẽ được báo cáo dù kết quả thế nào.

## 5. Điều đã biết từ dữ liệu dev (nói trước để khỏi tô hồng)

Trên 140 bộ đã dùng, với bản GA cũ hơn một bước chỉnh (20 cá thể × 9 thế hệ):

- LFGA − GA với fitness FCM: +0.241. LFGA − SP7: +0.054 [+0.034, +0.077]. SP7 là k-means
  trên phép nhúng của SP, dùng thay SP ở bước dev.
- **LFGA − RS: −0.006 [−0.016, +0.003]**: GA không hơn tìm ngẫu nhiên.
- **LFGA − SELECT: −0.028, p = 0.006**: GA kém việc chọn trong danh sách có sẵn.
- 48 bảng mô phỏng, chỉnh 4 cấu hình GA: bản chốt đạt fitness cao hơn RS (18 bộ hơn, 3 bộ
  kém), nhưng ARI không cao hơn (0.842 so với 0.845). Các bảng này không góp cá thể GA vào
  tập học, nhưng 17 phân hoạch của chúng thì có.

Dự đoán của tôi: H1 và H2 đạt; LFGA không hơn RS; LFGA kém SELECT10. H3 chưa chắc.

## 6. Giới hạn biết trước

- `hawks` tối ưu silhouette khi sinh dữ liệu và silhouette là một đặc trưng của mô hình,
  nên nhóm này có thể thuận cho SELECT. Kết quả sẽ báo riêng từng nhóm.
- Cả hai bộ sinh là mô phỏng. Kết quả không nói gì về dữ liệu thực, nơi vòng 9 âm tính.
- Số cụm K được cho trước.

## 7. SELECT10 trên dữ liệu đã dùng (chỉ kiểm tra tỉnh táo, không phải bằng chứng)

Mô hình không học trên các bộ này, nhưng tôi đã nhìn chúng nhiều vòng.

| nhóm (số bộ) | SELECT10 | SP | M4 | GMMF | CONS |
|---|---:|---:|---:|---:|---:|
| 254 cũ (trừ thực) (244) | 0.8572 | 0.776 | 0.5303 | 0.5513 | 0.5498 |
| bài báo (10) | 0.7479 | 0.6617 | 0.5407 | 0.5529 | 0.612 |
| dens (60) | 0.9915 | 0.9666 | 0.7223 | 0.8026 | 0.7582 |
| repli (60) | 0.6967 | 0.6198 | 0.5188 | 0.6682 | 0.6486 |
| thực (40) | 0.3093 | 0.2997 | 0.2715 | 0.3416 | 0.3437 |

Trên 40 bộ thực đã dùng, SELECT10 vẫn thấp hơn GMMF và CONS.

## 8. Khoá

- Dữ liệu học, làm tròn 4 chữ số trước khi học: `vong10_full_sim.jsonl` sha256 `420a442085f3d274…`,
  `vong10_ga_train.jsonl` `4de7067eac1a0c83…`. Mô hình dựng lại được bằng `vong10_final.py train`.
- `vong10_pool_sim.jsonl` (38 MB, chỉ dùng ở bước dev) không đưa vào repo; sinh lại bằng
  `vong10_pool.py sim OUT 4 3000`.
- Sau commit này không đổi phương pháp, tham số hay kiểm định.
