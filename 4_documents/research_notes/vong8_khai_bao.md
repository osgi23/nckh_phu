# Vòng 8: khai báo trước khi chạy tập kiểm tra

Viết và commit **trước khi** chạy bất kỳ phương pháp nào trên 120 bộ mới, và trước khi chạy bộ chọn trên 10 bộ của bài báo.

## Mục tiêu 99% có khả thi không?

Đo bằng cách **có dùng nhãn** (`scripts/ceiling_vong8.py`, `data/ablation/vong8_ceiling.json`), trung bình 10 bộ của bài báo:

| | Purity / độ chính xác | ARI |
|---|---:|---:|
| SP-DP-GA-PFCM | 0.855 | 0.662 |
| Chọn cấu hình phân cụm tốt nhất bằng nhãn | 0.901 | 0.809 |
| Bộ phân lớp có giám sát tốt nhất (kiểm định chéo) | 0.929 | 0.860 |

Glass (0.793), Breast Tissue (0.701) và Ecoli (0.881) không đạt 99% ngay cả khi được học từ nhãn.
Đây không phải chứng minh toán học, nhưng là bằng chứng mạnh rằng **trung bình 99% trên 10 bộ này không đạt được một cách trung thực**.
Mọi con số 99% trung bình trên 10 bộ này phải bị nghi là rò rỉ nhãn.

## Phương pháp đóng băng: SELECT

- 11 phân hoạch ứng viên, cùng k (`scripts/vong8_pool.py`): SP, M4, KMX, SP15, GMMF, GMMT, WARD, AVG, GEN1, GEN3, GEN7.
- Mỗi ứng viên có đặc trưng **không dùng nhãn**: silhouette, DBCV, normalized cut, likelihood Gauss, mức đồng thuận, kích thước cụm...
- ExtraTrees (500 cây, seed 0, `vong8_select.model`), không có tên phương pháp trong đặc trưng ("LEARN-11"), học hiệu ARI so với trung bình của bộ.
- Huấn luyện trên đúng `data/ablation/vong8_pool_seen.jsonl` (254 bộ đã xem). Không bộ nào trong 10 bộ của bài báo nằm trong tập này; có một biến thể Iris khác (`other/iris5`).
- Bộ mới: chọn ứng viên có điểm dự đoán cao nhất.

Dev (bỏ ra từng họ dữ liệu): 0.8393 so với SP 0.7594, GEN3 0.7586, DBCV 0.7268, oracle 0.8732.
Ba cách học đã được thử (LEARN-11, LEARN-11id, LEARN-3id), chênh nhau dưới 0.008. Chọn LEARN-11 vì không cho mô hình biết tên phương pháp.

## Điều đã tự phản biện trên dev (`scripts/vong8_attack.py`)

- Không có bộ trùng giữa các họ; một cặp trùng trong cùng họ bench (curves1, curves2).
- Xáo ARI trong từng bộ: 0.494 và 0.555, thấp hơn trung bình ứng viên (0.613). Không có rò rỉ.
- Seed 0/1/2: 0.8393, 0.8390, 0.8401.
- **Bỏ SP và M4 khỏi ứng viên: 0.8325, chỉ mất 0.007.** Đóng góp là bộ chọn, không phải PFCM.
- **Họ dữ liệu thực: −0.009 so với SP.** Bộ chọn không giúp gì trên dữ liệu thực.

## Tập kiểm tra

- **fresh8, 120 bộ** (`scripts/vong8_fresh.py`): 60 bộ repliclust 1.0.0 và 60 bộ densired 1.2.0. Hai bộ sinh do nhóm khác viết và công bố; tham số lấy ngẫu nhiên theo seed cố định. Không bỏ hay sinh lại bộ nào. Tham số do tôi đặt khoảng, đó là phần thiên lệch còn lại.
- **10 bộ của bài báo**, 30 seed. Kết quả của SP và M4 trên đó đã biết, nên phần này là phụ.

## Tiêu chí

Metric chính ARI, đơn vị là bộ dữ liệu, Wilcoxon hai phía, bootstrap 95%.

**Chính, trên fresh8, Holm qua 3:** H1 SELECT − SP; H2 SELECT − GEN3; H3 SELECT − chọn bằng DBCV.
"Tốt hơn" khi p Holm < 0.05 **và** cận dưới KTC > 0.

**Phụ (không hiệu chỉnh):** SELECT − M4 và − SP trên 10 bộ; từng bộ sinh; AMI; SELECT khi không có SP và M4; tỉ lệ bộ có purity ≥ 0.99.

**Dự đoán ghi trước:** H1 dương trên fresh8, nhỏ hơn mức dev (+0.08). Trên 10 bộ của bài báo: không chắc có lợi, vì họ dữ liệu thực ở dev không có lợi.
Kết quả nào cũng sẽ được báo cáo, kể cả khi âm. Không chỉnh bộ chọn sau khi thấy kết quả.
