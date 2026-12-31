# Vòng 9: dữ liệu thực, khai báo trước khi chạy

Commit **trước khi** chạy bất kỳ phương pháp nào trên 21 bộ thực mới.

## Chẩn đoán trên 19 bộ thực đã dùng (dev)

Nguồn: `data/ablation/vong9_pool_dev.jsonl`, `scripts/vong9_select.py`. Đây là khám phá.

| | 19 bộ thực | 244 bộ tổng hợp |
|---|---:|---:|
| SP-DP-GA-PFCM | 0.351 | 0.776 |
| k-means thường | 0.367 | 0.536 |
| SELECT vòng 8 | 0.349 | 0.856 |
| SELECT mở rộng (18 ứng viên, học thêm bộ thực) | 0.360 | 0.847 |
| CONS (đồng thuận của 8 phân hoạch k-means/GMM) | **0.414** | 0.550 |
| Oracle | 0.523 | 0.892 |

- **Trên dữ liệu thực, SP kém cả k-means thường.** Lợi thế của SP ở các vòng trước nằm ở dữ liệu hình học.
- **Học cách chọn không giúp gì trên dữ liệu thực**, kể cả khi học thêm từ bộ thực và tăng trọng số cho chúng (0.360–0.363).
- Con số của SELECT vòng 8 ở cột tổng hợp là bỏ ra từng họ, nên so được giữa các dòng.

## Phương pháp đóng băng: GATE

1. 18 ứng viên (`scripts/vong9_pool.py`); trong đó CONS là liên kết trung bình trên ma trận đồng phân cụm của KMX, KMZ, GMMF, GMMT, GMMD, GMMDZ, GMMFZ, GMMP.
2. Bộ chọn ExtraTrees như vòng 8 (seed 0, w = 1), huấn luyện trên 263 bộ của `vong9_pool_dev.jsonl`.
3. **Trả về CONS, trừ khi ứng viên tốt nhất được dự đoán hơn CONS quá τ = 0.25.**

τ được chọn trên dev trong 12 mức (`scripts/vong9_gate.py`): mức nhỏ nhất giữ trọn kết quả của CONS trên bộ thực. Dev: thực 0.414, tổng hợp 0.817.
Ở mức này GATE **trùng CONS trên cả 19 bộ thực dev**, nên nếu có lợi trên bộ thực thì đó là công của đồng thuận, không phải của bộ chọn.

## Tập kiểm tra chính: 21 bộ thực

`scripts/vong9_fresh.py` ghi luật chọn; danh sách giữ/loại: `data/ablation/vong9_danh_sach_bo.txt`. Nguồn: KEEL (keel-ds 0.2.5), pydataset 0.2.0, palmerpenguins 0.1.6, clustering-benchmark.
Hai sửa đổi đã làm trước khi chạy phương pháp nào: bỏ `crx` (cùng bảng với `australian`), bỏ ba cột mã định danh của `vowel`.

## Tiêu chí

ARI, đơn vị là bộ, Wilcoxon hai phía, bootstrap 95%, Holm qua 2:
- **H1: GATE − SP** trên 21 bộ thực.
- **H2: GATE − KMX** (k-means thường) trên 21 bộ thực. Đây là đối chứng khó tránh: thua hoặc hòa k-means thì không có đóng góp thực tế.

"Tốt hơn" khi p Holm < 0.05 và cận dưới > 0.

**Phụ, không hiệu chỉnh:** GATE − SELECT vòng 8, − M4, − GMMF, − GMMD trên 21 bộ; AMI; 10 bộ của bài báo (30 seed, đã xem nhiều lần); 120 bộ fresh8 (đã xem ở vòng 8) để đo cái giá phải trả trên dữ liệu tổng hợp.

**Dự đoán:** H1 dương, khoảng +0.03 đến +0.06, có thể không đạt ý nghĩa vì chỉ có 21 bộ và nhiều bộ có ARI gần 0. H2 dương nhỏ, khả năng cao là chưa kết luận.
Kết quả âm cũng được báo cáo. Không chỉnh τ, ứng viên hay danh sách bộ sau khi chạy.
