# 🟣 Mô hình chính DP-GA-PFCM

`dp_ga_pfcm.py`: DPC chọn tâm → GA tối ưu tâm và a, b, w, eta → PFCM cuối. GA dùng chọn roulette, lai số thực Eq.14–15 và đột biến Eq.16.

Từ thư mục dự án: `python code/purple_main_model/run.py --profile quick --color always`.

So sánh toàn bộ: `python code/run_compare_all.py --profile quick --color always`.

Ngân sách Table 5: bỏ `--profile quick` (30 lần, 80 cá thể, 100 thế hệ). Đây là tái tạo theo công thức và giả định đã ghi, chưa xác nhận khớp code gốc. Xem [ASSUMPTIONS.md](../ASSUMPTIONS.md).

## Phương pháp đề xuất: SP-DP-GA-PFCM

`sp_dp_ga_pfcm.py` (tên đăng ký `SP-DP-GA-PFCM`): chạy DP-GA-PFCM trên embedding phổ NJW của đồ thị 7-NN tự điều chỉnh. Neo khởi tạo lấy từ tâm k-means. Nếu kết quả thiếu cụm, phương pháp trả về PFCM tại tâm k-means (lưới an toàn, không dùng nhãn).

Đây là A_KMGA của các vòng 4–6, cộng thêm lưới an toàn của vòng 7. Bằng chứng nằm trong `4_documents/research_notes/tong_hop_vong_1_6.md` và `kham_pha_vong7.md`.

Tâm cụm trong kết quả nằm trong không gian dữ liệu gốc; tâm trong không gian nhúng nằm ở `diagnostics["search_space_centers"]`.

## Phương pháp đề xuất: UF-GA-PFCM (vòng 12)

`uf_ga_pfcm.py`: một nhiễm sắc thể gộp khoảng cách LFW theo từng cụm, không gian phổ của SP-DP-GA-PFCM và một trọng số cho mỗi đặc trưng. Fitness là mô hình cây học từ 2000 bảng mô phỏng (`models/uf_fitness.npz`), không dùng nhãn của bộ đang phân cụm.

```bash
python purple_main_model/run.py --config configs/uf_ga_pfcm.json --methods UF-GA-PFCM --datasets wine --runs 5
```

| Khóa cấu hình | Mặc định | Ý nghĩa |
|---|---|---|
| `uf_evaluations` | 300 | số nhiễm sắc thể được đánh giá: 80, 100, 120, ... |
| `uf_search` | `ga` | `random` = đối chứng tìm ngẫu nhiên, cùng fitness và ngân sách |
| `uf_fitness_model` | `models/uf_fitness.npz` | đường dẫn tính từ `2_models_code` |

`population`, `generations`, `fitness`, `parameter_bounds` và các tỷ lệ lai/đột biến không ảnh hưởng tới phương pháp này; `--profile quick` chỉ giảm số lần chạy.

- **Chỉ chạy khi gọi tên** bằng `--methods`, không nằm trong các lượt so sánh mặc định, vì dùng ma trận n×n. Từ chối trên 5000 dòng. Một lượt 300 đánh giá mất khoảng 2–8 giây với n ≤ 400, khoảng 20 giây với n = 788, hơn 3 phút với n = 2000 (một nhân).
- **Kết quả** (160 bộ mô phỏng mới, ARI): UF-GA-PFCM 0.745; SP-DP-GA-PFCM 0.552; sparse k-means 0.533; LFW-DP-GA-PFCM 0.395.
- **Giới hạn:** tìm ngẫu nhiên với cùng fitness đạt 0.742, nên chưa có bằng chứng phép tiến hoá là nguồn của mức tăng. Trên 27 bộ thực chưa hơn k-means (0.255 so với 0.268). Iris chỉ đạt 0.45.
- **Chạy nhiều hạt giống:** điểm của một bộ riêng lẻ có thể đổi mạnh chỉ vì sai số làm tròn (25/160 bộ, lớn nhất 0.28 ARI), dù trung bình gần như không đổi.
- **Dựng lại fitness:** `python tools/build_uf_fitness.py THU_MUC_TAM` (khoảng một giờ trên 4 nhân). Phiên bản thư viện khác có thể cho cây hơi khác.

Chi tiết: `4_documents/research_notes/vong12_ket_qua.md`.
