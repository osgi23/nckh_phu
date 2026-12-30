# Vòng 12: khai báo trước khi chạy (một GA hợp nhất hai nhánh)

Viết và commit **trước** khi bất kỳ phương pháp nào chạy trên tập kiểm tra.

## 1. Câu hỏi

Vòng 11: GA có ích khi có nhiều đặc trưng nhiễu, nhưng cùng bản đó kém trên cụm hình học.
Trong lúc đó nhánh `main` có LFW-DP-GA-PFCM (trọng số cục bộ trong khoảng cách). Vòng này hỏi:
**một** GA với **một** fitness có giữ được cả hai điểm mạnh không, và có hơn LFW không?

## 2. Phương pháp đã chốt (`scripts/vong12_ga.py`)

**UF-GA-PFCM** (`GA`): nhiễm sắc thể 12 + d gen, gồm khoảng cách PFCM kiểu LFW (đường chéo
theo cụm), cầu, đầy đủ hoặc gộp; không gian gốc hoặc phổ (SP); trọng số đặc trưng (vòng 11);
bốn cách khởi tạo. 60 cá thể đầu gồm 16 công thức gợi ý (PFCM, LFW, hiệp phương sai, phổ,
Ward; với mọi cột hoặc trọng số sparse k-means) và 44 ngẫu nhiên. Toán tử GA như vòng 11,
300 lượt đánh giá, trả về cá thể có fitness cao nhất.

Fitness: ExtraTrees 200 cây, chỉ học trên 2000 bảng của `vong12_sim.py` (một nửa nhiễu đặc
trưng, một phần tư kiểu vòng 10, một phần tư hình học lẫn nhiễu), học lại 2 lượt trên lời giải
của GA.

Đối chứng cùng fitness, ngân sách và **cùng 60 cá thể đầu**: `RS`, `HC`. `GA-I`: bỏ 16 gợi ý.
`GA11`: bản vòng 11 đã khoá. Phương pháp cố định: LFW-DP-GA-PFCM (cấu hình đóng băng của
`main`), SP-DP-GA-PFCM, M4, sparse k-means (tự cài đặt), GMM tied/full, k-means.

## 3. Tập kiểm tra (`scripts/vong12_fresh.py`)

160 bộ từ hai gói R chưa dùng trong đề tài, clusterSim 0.51-5 và mlbench 2.1-3.1:

- `geo` 60 bộ hình học 2-D/3-D: worms, two.moon, circles, bulls.eye, blocks3d, cassini, shapes,
  smiley, spirals, cuboids.
- `geon` 50 bộ: cùng các hình đó, lần rút mới, cộng 1–10 cột nhiễu U(0,1), theo công thức nhiễu của
  vòng 5 trên `main`.
- `gen` 50 bộ `cluster.Gen` với 1–20 biến nhiễu và ngoại lai do chính gói sinh ra.

Không bỏ bộ nào. Đã sinh thử 15 bộ để kiểm tra mã, chỉ xem kích thước. Điểm ngoại lai không
được chấm. Các phép tìm chạy 2 hạt giống, lấy trung bình; phương pháp cố định chạy 1 lần.

## 4. Kiểm định chính (Wilcoxon theo bộ, Holm trên 7)

GA trừ: H1 tìm ngẫu nhiên, H2 leo đồi, H3 GA11, H4 LFW, H5 SP, H6 sparse k-means, H7 GMM tied.
"Tốt hơn" chỉ khi p Holm < 0.05 **và** cận dưới CI 95% > 0. Báo riêng ba nhóm và mức chênh khi
bỏ 10 bộ có lợi nhất.

## 5. Đã biết từ dev

| | 80 bảng mô phỏng | 10 bộ bài báo, sạch | 10 bộ bài báo + 5 cột nhiễu (3 lần rút) |
|---|---:|---:|---:|
| GA | 0.686 | 0.666 | 0.568 |
| tìm ngẫu nhiên | 0.652 | 0.664 | 0.530 |
| leo đồi | 0.671 | 0.661 | 0.553 |
| GA11 | 0.655 | 0.591 | 0.493 |
| LFW | 0.477 | 0.547 | 0.442 |
| SP | 0.560 | 0.662 | 0.356 |
| GMM tied | 0.606 | 0.628 | 0.555 |

- LFW ở đây chạy hạt giống 0; số công bố trên `main` là 0.550 (sạch, 30 hạt giống) và 0.457
  (nhiễu, 10 hạt giống).
- GA − RS trên 80 bảng: +0.035 [+0.000, +0.071], p = 0.07. GA − HC: +0.015, p = 0.86.
- Đã thử trả về lời giải đại diện của nhóm đứng đầu thay cho lời giải cao nhất: 0.706 so với
  0.705 trên 120 bảng, không khác, nên giữ cách đơn giản.

Dự đoán: H3–H5 đạt; H6, H7 có thể đạt; **H1 và H2 không chắc**, vì 16 gợi ý làm điểm xuất phát
của mọi phép tìm đã tốt sẵn.

## 6. Giới hạn biết trước

- Bộ mô phỏng học có cung, vòng và xoắn do tôi tự viết, cùng loại hình với một phần nhóm
  `geo`, dù bộ sinh và tham số khác nhau. SP cũng được thiết kế cho loại hình này.
- 10 bộ của bài báo đã nhìn nhiều vòng: chỉ mô tả.
- K cho trước. Không có dữ liệu thực mới.

## 7. Khoá

Mô hình `n2.pkl` sha256 `af7fde982e4d55c6…`, học từ `v12_0.npz` `9489dda2e0ca7c4a…`, `v12_1.npz`
`7f54c08747696971…`, `v12_2.npz` `bb30b19868f4c8dd…`. Dựng lại bằng `vong12_train.py`: gen0 0:2000, fit n0,
gen1 0:1000 với n0, fit n1, gen2 1000:2000 với n1, fit n2.
Sau commit này không đổi phương pháp, tham số hay kiểm định.
