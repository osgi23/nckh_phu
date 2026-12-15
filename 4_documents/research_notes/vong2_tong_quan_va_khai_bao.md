# Vòng 2: tổng quan nghiên cứu liên quan và khai báo trước

Ngày: 2026-12-15. File này được commit **trước** khi chạy bất kỳ thử nghiệm nào của vòng 2.

## 1. Các phát hiện của vòng 1 cần giải thích

Các phát hiện dưới đây lấy từ `ket_qua_giai_doan_5_test.md` và `xac_nhan_doc_lap.md`.

1. **Lamarckian giữ đủ k cụm.** Lamarckian (C\*) và quy tắc A (phân xử bằng dip test) giúp khi baseline gộp hai lớp thật thành một, như ở Iris.
   - Mức tăng trên UCI nhỏ nhưng cùng hướng ở 5/5 bộ.
   - Trên test-10, quy tắc A chưa vượt baseline một cách có ý nghĩa (p = 0.49).
2. **M4 (SD-MGA-PFCM của nhánh main) ổn định nhất.**
   - SD giữa các seed: 0.003 so với 0.009 của baseline, trên UCI.
   - Trên UCI, M4 có ARI trung bình cao nhất (0.309).
   - Trên test-10, M4 không hơn baseline (0.541 so với 0.537).
3. **Dip test chọn sai ở yeast.** Ở đó giữ đủ k cụm thì tốt hơn, nhưng dip test lại chọn lời giải đã gộp.
4. **Không có một lời giải nào thắng ở mọi bộ dữ liệu.** Vì vậy câu hỏi chính của vòng này là: dùng tiêu chí không nhãn nào để chọn giữa các lời giải ứng viên?

## 2. Nghiên cứu liên quan

### 2.1 Kiểm định sau khi phân cụm ("double dipping")

[Gao, Bien & Witten (JASA 2024)](https://arxiv.org/abs/2012.02936) ([bản tạp chí](https://ideas.repec.org/a/taf/jnlasa/v119y2024i545p332-342.html)) chỉ ra vấn đề như sau.
- Nếu kiểm định khác biệt giữa hai cụm **trên chính dữ liệu đã dùng để tạo ra cụm**, sai lầm loại I tăng rất mạnh. Lý do là thuật toán phân cụm luôn tách dữ liệu ra, kể cả khi chỉ có một nhóm.
- Các tác giả đề xuất p-value chọn lọc, có điều kiện trên sự kiện "thuật toán đã tạo ra hai cụm này".

Các mở rộng của hướng này:
- [Chen & Gao](https://pdf.arxiv.org/pdf/2311.16375): kiểm định có chọn lọc cho từng feature.
- [Hivert et al.](https://arxiv.org/pdf/2210.13172v1.pdf): p-value đa biến sau phân cụm.
- [arXiv 2512.06522](https://arxiv.org/pdf/2512.06522): mở rộng hướng này cho k-means và các bài toán liên quan.

Hệ quả cho quy tắc A:
- Dip test trên trục nối hai tâm cụm là một dạng double dipping, vì trục và nhãn đều được ước lượng trên cùng các điểm. Kỳ vọng là test hay "thấy" hai đỉnh, tức nghiêng về giữ đủ k cụm.
- Quy tắc A dùng p-value như một **quy tắc quyết định**, không như một suy luận có kiểm soát lỗi, nên đây không phải lỗi logic. Tuy vậy nó gợi ý một biến thể **tách mẫu**: ước lượng trục trên một nửa, chạy dip test trên nửa còn lại (biến thể A_split ở dưới).
- A_split chỉ khắc phục một phần, vì nhãn vẫn được tạo trên toàn bộ dữ liệu.

### 2.2 Chọn số thành phần bằng tiêu chí mô hình hỗn hợp

[Baudry et al. (JCGS 2010)](https://sites.stat.washington.edu/raftery/Research/PDF/Baudry2010.pdf) ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC2953822)) phân biệt hai tiêu chí:
- **BIC** nhắm tới ước lượng **mật độ**, nên hay chọn nhiều thành phần. Một cụm không Gauss sẽ bị tách thành nhiều thành phần.
- **ICL** = BIC + 2·entropy của ma trận phân hoạch mềm. ICL phạt các thành phần chồng lấn, nên hay chọn ít cụm và tách bạch hơn.

Áp dụng vào bài toán chọn giữa các lời giải ứng viên:
- Khởi tạo một GMM đường chéo tại mỗi phân hoạch ứng viên, tinh chỉnh bằng EM, rồi so sánh BIC hoặc ICL.
- Ưu điểm so với dip test: dùng được cho mọi cặp ứng viên, kể cả khi số cụm bằng nhau (ví dụ P0 và M4 đều có k cụm nhưng đặt tâm khác nhau).
- Dự đoán đặt trước:
  - BIC sẽ hay chọn lời giải k cụm. Điều này tốt ở yeast, xấu ở các bộ có cụm không Gauss.
  - ICL sẽ hay chọn lời giải ít cụm hơn.

### 2.3 Độ ổn định cụm bằng bootstrap

Hàm [`clusterboot` (Hennig, gói fpc)](https://search.r-project.org/CRAN/refmans/fpc/html/clusterboot.html) đo độ ổn định của từng cụm bằng Jaccard trung bình qua các mẫu bootstrap.
- Jaccard ≤ 0.5: cụm "tan rã".
- Jaccard ≥ 0.75: cụm ổn định.

Dự án đã dùng một dạng ổn định để chọn fuzzifier (w-sweep, `common/consensus.py`). Vì vậy vòng này giữ w-sweep làm ứng viên WS, thay vì thêm một tiêu chí bootstrap mới. Bootstrap theo cụm cần gấp B lần thời gian chạy, nên để sau.

### 2.4 Đồng thuận và ma trận đồng xuất hiện

Có ba nguồn:
- [JIFS 2023](https://journals.sagepub.com/doi/10.3233/JIFS-223897): ensemble fuzzy dựa trên ma trận co-association.
- [Sci Rep 2023](https://www.nature.com/articles/s41598-023-49947-9.pdf): đồng thuận có trọng số theo độ tin cậy của cụm.
- [arXiv 2301.00717](https://arxiv.org/pdf/2301.00717): đồng thuận bền vững.

Cả ba gợi ý rằng gộp nhiều lời giải tốt hơn chọn một. Tuy nhiên vòng 1 đã thử multistart theo hướng đó trên dev và được 0.441, kém baseline (0.54), nên vòng này **không** đưa đồng thuận vào. Ở đây chỉ ghi lại như một hướng có tài liệu ủng hộ nhưng đã thất bại trong dự án.

## 3. Các phương pháp ứng viên

Mọi phương pháp chạy **không nhãn**; nhãn chỉ dùng để tính metric.

| Mã | Mô tả |
|---|---|
| P0 | baseline `corrected_reference`, pop 80 × gen 100 |
| P1 | C\* = P0 + Lamarckian |
| P2 | M4 = SD-MGA-PFCM của main, đúng như công bố (`main_sd_mga_pfcm.json`, D-DPC không chặn) |
| P3 | P2 nhưng `dispersion_cap=true` (sửa đề xuất ở `port_sd_mga_tu_main.md`) |
| WS | w-sweep: chọn fuzzifier không nhãn, rồi chạy PFCM một lần từ các anchor DPC, không có GA |
| A_dip_P1 | quy tắc A của vòng 1: chọn giữa P1 và P0 |
| A_dip_P2 | quy tắc A, nhưng dùng M4 làm ứng viên đủ k cụm |
| A_split_P1 | quy tắc A với dip test tách mẫu (mục 2.1) |
| BIC_02, ICL_02 | GMM chéo khởi tạo tại {P0, P2}; chọn lời giải có tiêu chí nhỏ nhất |
| BIC_all, ICL_all | như trên, trên {P0, P1, P2, P3} |
| SIL_02 | silhouette trên {P0, P2}. **Chỉ để tham chiếu**, không được chọn, vì silhouette đã biết là nghiêng về lời giải gộp |

Mã nguồn: `scripts/compare_methods.py`.
- Seed: `SeedSequence([2026, order, run])`. Cách này giống vòng 1, nên P0, P1 và P2 cho lại đúng các con số cũ. Đã kiểm tra trên Iris lần chạy 1: P0 = 0.429, P1 = 0.756, P2 = 0.728, khớp `test_frozen.jsonl`.

## 4. Quy tắc chọn (đặt trước)

- **Tập chọn:** dev (10 bộ) + bộ phân xử (8 bộ tổng hợp) = 18 bộ, mỗi bộ 5 seed. Đây là các tập đã dùng ở vòng 1, vẫn chỉ dùng để chọn.
- **Phương pháp thắng (W):** ứng viên có trung bình ARI cao nhất, lấy trung bình đều theo bộ. SIL_02 không tham gia.
- **Hòa:** nếu nhiều ứng viên cách nhau ≤ 0.005 ARI, chọn ứng viên có tổng thời gian chạy trung bình thấp nhất. Thời gian của phân xử bằng tổng thời gian các lời giải mà nó cần.
- Ghi lại thêm ứng viên tốt nhì để báo cáo, nhưng **chỉ W được kiểm định xác nhận**.

## 5. Tập held-out mới (chưa từng dùng)

Nguồn: clustering-data-v1 (Gagolewski 2022), commit `1f18701`. Dữ liệu có giấy phép AGPL-3.0, nên không chép vào repo.

**Tiêu chí lấy bộ** (áp dụng cơ học trên danh sách battery):
- Thuộc các battery fcps, sipu, wut hoặc graves.
- n ≤ 3000.
- Không có nhãn nhiễu (label 0).
- Chưa dùng ở bất kỳ đâu trong dự án.

Bị loại theo tiêu chí (đã kiểm tra bằng script trên toàn bộ 4 battery):
- Đã dùng: sipu aggregation, compound, flame, jain.
- n > 3000:
  - fcps engytime;
  - sipu a2, a3, birch1/2, d31, s1–s4, unbalance, worms_2/64;
  - wut circles, isolation, labirynth, olympic, stripes, trajectories, trapped_lovers.
- Có nhãn nhiễu: graves ring_noisy, zigzag_noisy, zigzag_outliers.

Trước khi khai báo, chỉ hepta và iris (để kiểm tra tái lập), cùng a1, windows và fuzzyx (để đo thời gian), được chạy thử, mỗi bộ **1 seed**. ARI của các lần chạy đó có được in ra, nhưng không dùng để chọn. Quy tắc chọn ở mục 4 chỉ dựa trên dev và bộ phân xử. Thời gian đo được: a1 khoảng 170 giây một lần chạy, cho cả 5 lời giải.

Danh sách: 34 bộ, tổng 29.134 điểm.

| Battery | Bộ |
|---|---|
| fcps | atom, chainlink, hepta, lsun, target, tetra, twodiamonds, wingnut |
| sipu | a1 (k = 20), pathbased, r15, spiral |
| wut | cross, graph, mk1, mk2, mk3, mk4, smile, twosplashes, windows, x1, x2, x3, z1, z2, z3 |
| graves | dense, fuzzyx, line, parabolic, ring, ring_outliers, zigzag |

## 6. Kiểm định xác nhận (đặt trước)

Chạy trên held-out với **10 seed** mỗi bộ (340 lần chạy cho mỗi phương pháp). Chọn 10 thay vì 30 vì máy có 4 CPU. Với 34 bộ, kiểm định ở mức bộ dữ liệu có đủ lực.

1. **H1:** W so với P0. Wilcoxon ghép cặp hai phía trên 34 trung bình theo bộ, α = 0.05.
   - Thêm khoảng tin cậy bootstrap 95% (theo bộ) cho chênh lệch trung bình.
   - **"W tốt hơn baseline"** chỉ khi p < 0.05 **và** cận dưới của khoảng tin cậy > 0.
   - **"Tương đương"** khi khoảng tin cậy nằm trọn trong ROPE ±0.01.
2. **H2:** W so với P2 (M4, tốt nhất ở UCI). Cùng thủ tục.
3. **Phụ (khám phá):**
   - Mọi ứng viên so với P0, hiệu chỉnh Holm.
   - Thêm AMI.
   - SD giữa các seed.
   - Báo cáo trên test-10 và UCI-5. Hai tập này đã xem ở vòng 1, nên kết quả trên đó **không** dùng để chọn, chỉ để đối chiếu.
4. **Dự đoán từ tài liệu** (kiểm tra sau, không ảnh hưởng chọn):
   - BIC chọn lời giải k cụm thường hơn ICL.
   - A_split chọn lời giải gộp thường hơn A_dip.
