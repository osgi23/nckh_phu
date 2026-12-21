# 🟣 Mô hình chính DP-GA-PFCM

`dp_ga_pfcm.py`: DPC chọn tâm → GA tối ưu tâm và a, b, w, eta → PFCM cuối. GA dùng chọn roulette, lai số thực Eq.14–15 và đột biến Eq.16.

Từ thư mục dự án: `python code/purple_main_model/run.py --profile quick --color always`.

So sánh toàn bộ: `python code/run_compare_all.py --profile quick --color always`.

Ngân sách Table 5: bỏ `--profile quick` (30 lần, 80 cá thể, 100 thế hệ). Đây là tái tạo theo công thức và giả định đã ghi, chưa xác nhận khớp code gốc. Xem [ASSUMPTIONS.md](../ASSUMPTIONS.md).

## Phương pháp đề xuất: SP-DP-GA-PFCM

`sp_dp_ga_pfcm.py` (tên đăng ký `SP-DP-GA-PFCM`): chạy DP-GA-PFCM trên embedding phổ NJW của đồ thị 7-NN tự điều chỉnh. Neo khởi tạo lấy từ tâm k-means. Nếu kết quả thiếu cụm, phương pháp trả về PFCM tại tâm k-means (lưới an toàn, không dùng nhãn).

Đây là A_KMGA của các vòng 4–6, cộng thêm lưới an toàn của vòng 7. Bằng chứng nằm trong `4_documents/research_notes/tong_hop_vong_1_6.md` và `kham_pha_vong7.md`.
