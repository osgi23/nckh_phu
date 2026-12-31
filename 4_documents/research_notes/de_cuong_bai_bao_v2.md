# Dàn ý bài báo (bản 2, cập nhật sau vòng 15)

Thay cho `de_cuong_bai_bao.md` (bản 1, viết trước vòng 1–12). Mỗi số dưới đây đều có tệp nguồn trong
repo. Chỗ nào là phân tích thêm sau khi thấy kết quả thì ghi rõ **(hậu nghiệm)**.

## 1. Luận điểm

**GA vẫn là trung tâm, nhưng câu hỏi đổi:** không phải *"làm GA mạnh hơn thế nào?"* mà là *"GA
nên tối ưu cái gì, trong không gian nào, và khi nào phép tiến hoá có ích?"* Vòng 13 và 15 đã trả lời vế cuối.

> Trong họ GA-PFCM, chất lượng phân cụm bị giới hạn bởi hàm fitness và không gian tìm, nhiều hơn là bởi
> phép tìm. Thay fitness cổ điển bằng fitness học từ dữ liệu mô phỏng, trong một nhiễm sắc thể gộp
> khoảng cách, không gian phổ và trọng số đặc trưng, cho kết quả tốt hơn rõ trên dữ liệu mô phỏng
> mới. Với cùng fitness đó, GA hơn tìm ngẫu nhiên khi có nhiều đặc trưng nhiễu và không có điểm xuất phát
> tốt, trên cả bốn tập đã thử (vòng 13 và ba nhóm vòng 15); không có nhiễu thì GA không hơn. Bước phân cụm PFCM tương đương với FCM và gán cứng.

**Tên đề xuất:** *When Does Genetic Search Help Clustering? A Learned Fitness and Controlled Experiments
Starting from GA-PFCM*

Bỏ "Possibilistic Fuzzy Clustering" khỏi vai trò chính trong tên, theo quy tắc đã khai báo ở vòng 13 (T2). PFCM còn
trong tên với tư cách điểm xuất phát của nghiên cứu. Vòng 15 giữ tên này theo bảng diễn giải khoá trước (Q1–Q3 đều đạt).

**Tạp chí:** giữ *Engineering Science and Technology, an International Journal* (JESTECH) như bản LaTeX
hiện có. DP-GA-PFCM gốc đăng ở đó, nên đây là nơi hợp lý cho một bài kiểm tra lại và cải tiến nó.

## 2. Hai điều phải xử lý trước khi viết

### 2.1. Bản LaTeX hiện có tuyên bố quá mức bằng chứng

`overleaf_paper/main.tex` viết SD-MGA-PFCM (M4) *"overwhelmingly outperforms"* DP-GA-PFCM với p < 0.001 trên
cả 8 bộ. Mốc so sánh M0 ở đó dùng fitness FCM với số mũ `w` thả tự do. GA hạ được hàm này bằng
cách chỉnh `w`, làm sụp cụm. So với cùng thuật toán khi cố định số mũ trong fitness (P0):

| purity | M0 trong bản LaTeX | P0 | M4 |
|---|---:|---:|---:|
| Wine | 0.638 | **0.950** | 0.944 |
| Seed | 0.719 | 0.891 | 0.892 |
| Breast Tissue | 0.365 | 0.565 | 0.560 |
| Glass | 0.388 | 0.538 | 0.548 |
| Iris | 0.763 | 0.760 | **0.885** |

Trên 10 bộ, 30 hạt giống, M4 − P0 = +0.018 purity (p = 0.32) và +0.004 ARI (p = 0.77). Nguồn:
`data/ablation/vong5_lfw_test.jsonl`, `so_sanh_main_va_phuongtt.md`. Người phản biện chạy lại sẽ thấy điều
này, nên **không nên gửi bản LaTeX đó như hiện nay**. Cũng cần bỏ các cụm *"true global extrema"* và
*"mathematically eliminate"*, vì không có chứng minh. Bản đó còn bỏ Aggregation và Compound mà không
nêu lý do.

Phần này không mất đi: việc sửa một chỗ trong fitness đem lại gần hết mức tăng là **bằng chứng đầu
tiên cho luận điểm mới** (mục 4, E1).

### 2.2. "Fitness học được" không phải ý tưởng mới

Tìm tài liệu ngày 2026-12-30. arXiv bị chặn trong phiên làm việc nên **tôi mới đọc tóm tắt và đoạn trích,
chưa đọc toàn văn**. Riêng PoAC và TPOT-Clustering đã đọc mã nguồn công khai (2026-12-31). Phải đọc toàn văn trước khi viết phần Related work.

| Công trình | Đã làm gì | Ta khác ở đâu |
|---|---|---|
| PoAC (Camilo da Silva và cs., *Machine Learning* 115:254, 2026) | mô hình đoán ARI từ siêu đặc trưng của bộ dữ liệu cộng silhouette và Davies–Bouldin, dùng làm fitness cho **lập trình di truyền** của TPOT-Clustering | **gần nhất với ta.** Khác: họ đoán ARI tuyệt đối từ 2 chỉ số, học trên nhãn bị làm nhiễu ngẫu nhiên; ta đoán ARI tương đối, học trên lời giải do chính phép tìm tạo ra |
| TPOT-Clustering (IJCNN 2025) | lập trình di truyền trên pipeline scikit-learn, fitness là silhouette, Davies–Bouldin hoặc Calinski–Harabasz | fitness cổ điển, không học |
| Garg & Kalai, NeurIPS 2018 | học ánh xạ từ chỉ số nội tại sang ARI qua nhiều bộ | chọn số cụm và thuật toán, không tiến hoá |
| ML2DAC (SIGMOD 2023) | học từ các lần phân cụm trước để chọn CVI và cấu hình | không học fitness cho GA |
| ClustRecNet (arXiv 2509.25289) | học trên 34.000 bộ mô phỏng, nhãn là ARI, để gợi ý thuật toán | không tìm trong không gian liên tục |
| eCVI (Oh và cs., 2008) | tiến hoá chính chỉ số từ dữ liệu có nhãn | chỉ đoán số cụm |

**Được nói:** lần đầu *(theo những gì tôi tìm được)* đưa fitness học được vào họ GA-PFCM; nhiễm sắc thể
gộp ba thành phần; đối chứng tìm ngẫu nhiên và leo đồi dùng chung fitness, ngân sách và điểm xuất
phát. **Không được nói:** "chúng tôi đề xuất ý tưởng fitness học được".

## 3. Đóng góp

1. **Chẩn đoán.** Trong GA-PFCM, sửa fitness thay đổi kết quả nhiều; tối ưu cùng fitness tốt hơn thì không.
2. **UF-GA-PFCM.** Một nhiễm sắc thể gộp khoảng cách theo từng cụm (LFW), không gian phổ (SP) và trọng số
   từng đặc trưng; fitness đoán ARI *tương đối so với các phân hoạch tham chiếu của cùng bộ dữ liệu* và
   được học lại trên lời giải do GA tạo ra.
3. **Điều kiện để GA có ích.** Đối chứng tìm ngẫu nhiên và leo đồi qua nhiều vòng, giả thuyết và mã khoá trước ở
   vòng 11–13 và 15: lợi thế tăng theo số đặc trưng nhiễu, gần như mất khi có công thức gợi ý. Báo cáo cả kết quả âm.
4. **Mã, dữ liệu và mô hình fitness công khai**, bản đóng gói tái lập trùng 160/160 bộ.

## 4. Bằng chứng cho từng đóng góp

| | Phát hiện | Số liệu | Loại | Nguồn |
|---|---|---|---|---|
| E1 | Sửa fitness, giữ nguyên GA | +0.138 [+0.069, +0.218] ARI ở ngân sách 50×60; +0.185 [+0.118, +0.261] ở 80×100 | mô tả | `data/ablation/fitness_x_ngan_sach.jsonl` |
| E1b | **Với fitness gốc, tìm nhiều hơn lại xấu đi**; với fitness đã sửa thì không đổi | −0.042 [−0.078, −0.013], kém ở 8/10 bộ; +0.004 [−0.001, +0.011]. Số lượt thiếu cụm: 66% lên 74%; 10% và 10% | mô tả, 10 bộ, 10 hạt giống | như trên |
| E2 | Tối ưu mạnh hơn không giúp | PSO hạ cùng fitness 10.3%, SCA 8.4%, GA 0.4%; ARI 0.551 / 0.541 / 0.541 | mô tả, 5 hạt giống | `data/diag_main10.jsonl` |
| E3 | Fitness học được hơn fitness FCM, cùng GA | 0.909 so với 0.768, p Holm 1.5e-14 | **khai báo trước** | vòng 10, H2 |
| E3b | ... và hơn silhouette, SSE | +0.044 và +0.031 | hậu nghiệm | vòng 10 |
| E4 | UF-GA-PFCM hơn LFW, SP, sparse k-means, GMM tied | 0.745 so với 0.395 / 0.552 / 0.533 / 0.451 | **khai báo trước** | vòng 12, H4–H7 |
| E4b | Vẫn đúng khi lấy 35 họ dữ liệu làm đơn vị | +0.21 đến +0.36, p Holm < 0.001 | hậu nghiệm | `data/ablation/vong12_theo_ho.md` |
| E5 | GA so với tìm ngẫu nhiên | vòng 10 +0.002; **vòng 11 +0.038 (đạt)**; vòng 12 +0.003 (không đạt) | vòng 11, 12 khai báo trước | vòng 10–12 |
| E5b | **GA hơn RS khi nhiều nhiễu, không gợi ý**; có gợi ý thì không đạt | +0.077 [+0.055, +0.102], p Holm 6e-8; +0.010 [−0.001, +0.023], p Holm 0.84 | **khai báo trước** | `vong13_ket_qua.md`, P1, P2 |
| E5c | Lợi thế của GA tăng theo số cột nhiễu; kết quả vòng 11 lặp lại được | +0.062 (30 cột trừ 0 cột); +0.065; p Holm < 1e-6 | **khai báo trước** | như trên, P4, P5 |
| E5d | **Lặp lại trên ba nhóm dữ liệu mới, khó hơn:** hình học, `repliclust`, cụm Gauss chồng lấn | +0.066 [+0.036, +0.099]; +0.076 [+0.045, +0.108]; +0.100 [+0.073, +0.128]; có gợi ý +0.009 [−0.005, +0.022], không đạt và chưa tương đương | **khai báo trước** | `vong15_ket_qua.md`, Q1–Q5 |
| E5e | Không phải do RS lấy mẫu dở: đổi sang lấy mẫu thưa thì RS kém đi, GA vẫn hơn | GA − RS, cùng lấy mẫu thưa: +0.066 [+0.045, +0.089] | hậu nghiệm, khoá cách đọc trước khi chạy | như trên, 4.1 |
| E5f | Lợi thế tập trung ở K ≥ 4 | vòng 13: +0.016 và +0.125; vòng 15: +0.009 và +0.137 (K ≤ 3 và K ≥ 4) | hậu nghiệm, hai lần | như trên, 4.2 |
| E7 | Bước PFCM tương đương FCM và gán cứng (±0.02) | −0.000 [−0.014, +0.012]; +0.006 [−0.009, +0.021]; 300 bộ | **khai báo trước** | như trên, T2 |
| E8 | Hơn PoAC và TPOT-Clustering **khi K cho trước** | +0.424 [+0.371, +0.475]; +0.458 [+0.400, +0.516]; 200 bộ | **khai báo trước** | `vong14_ket_qua.md`, H1, H2 |
| E8b | Lợi thế có phần từ fitness: thay fitness của ta bằng của PoAC trong cùng GA | +0.347 [+0.297, +0.398] | **khai báo trước** | như trên, H3 |
| E8c | **Cả hai đối thủ đó kém k-means** (0.391 và 0.356 so với 0.508), dù tối ưu đúng thước đo của họ | −0.117 và −0.152 | hậu nghiệm | như trên, mục 3 |
| E8d | Mốc mạnh nhất là GMM đường chéo: UF hơn trên toàn bộ, **không khác rõ trên `repliclust`** | vòng 14 +0.170 [+0.128, +0.214], riêng `repl` +0.011 [−0.037, +0.050]; vòng 12 +0.211 [+0.162, +0.263] | hậu nghiệm | như trên; `vong12_gmm_diag.md` |
| E8e | Hơn GMM đường chéo và sparse k-means **khi gộp ba nhóm** | GMM: +0.114 [+0.072, +0.161] ở 0 cột, +0.099 [+0.067, +0.131] nhiều nhiễu; sparse k-means +0.062 [+0.040, +0.084] | **khai báo trước** | `vong15_ket_qua.md`, Q6–Q8 |
| E8f | **Kém GMM trên cụm Gauss chồng lấn không có cột nhiễu**; nhiều nhiễu thì không khác rõ sparse k-means ở nhóm đó | −0.060 [−0.095, −0.029]; +0.016 [−0.009, +0.042] | phụ | như trên, mục 3 |
| E6 | Phần lớn mức tăng có ngay ở 60 cá thể đầu | 0.704, sau khi tìm 0.745, oracle 0.827 | hậu nghiệm | vòng 12, mục 3 |

E3b và E4b phải được ghi là hậu nghiệm trong bài. E4b trả lời phản biện chắc chắn sẽ gặp: *160 bộ
có nhiều biến thể của cùng một hình nên không độc lập*.

## 5. Bố cục

**1. Introduction.** Các bài kết hợp metaheuristic với PFCM thường đổi bộ tối ưu và giữ fitness.
Đặt ba câu hỏi: fitness có phải điểm nghẽn không; sửa nó được bao nhiêu; khi đó GA còn đóng góp gì.

**2. Background and related work.** PFCM; DP-GA-PFCM; CVI làm fitness; trọng số đặc trưng; phân cụm phổ;
AutoML cho phân cụm và fitness học được (bảng 2.2); phê bình metaheuristic (Sörensen 2015;
Camacho-Villalón và cs. 2022).

**3. Diagnosis: what limits GA-PFCM?** E1, E2. Giải thích vì sao fitness FCM với `w` tự do thưởng cho
nghiệm sụp cụm. Đưa M4 và LFW vào đây như hai cách sửa cục bộ, với số so với P0.

**4. UF-GA-PFCM.** 4.1 nhiễm sắc thể và giải mã; 4.2 fitness: đặc trưng, mục tiêu tương đối, dữ liệu mô
phỏng, học lại trên lời giải của GA; 4.3 toán tử GA; 4.4 độ phức tạp (ma trận n×n) và thời gian.

**5. Experimental protocol.** Bộ sinh kiểm tra khác bộ sinh huấn luyện; khoá trước bằng commit; Wilcoxon
theo bộ, Holm, KTC bootstrap; quy tắc "tốt hơn" cần cả p và KTC; K cho trước; ARI chính, purity phụ.

**6. Results.** 6.1 fitness (E3); 6.2 so với phương pháp cố định (E4), theo nhóm và theo họ; 6.3 GA có
đóng góp gì, khi nào (E5, E5b–E5f, E6) và bước phân cụm có cần không (E7); 6.4 bộ của bài báo gốc và dữ liệu thực, **để trong bài chính, không giấu ở phụ lục**.

**7. Discussion.** Khi nào GA có ích, gồm vai trò của số cụm, và việc fitness hết khả năng phân biệt trước khi GA hết khả năng tìm; công thức gợi ý vẫn mạnh hơn GA một mình; GA tìm ra điểm yếu của fitness; vì sao SP vẫn hơn ở hình xoắn ốc và
vòng tròn; độ nhạy từng bộ với sai số làm tròn (25/160 bộ đổi, trung bình không đổi).

**8. Limitations.** Mục 7 bên dưới.

**9. Conclusion.** Khuyến nghị: nghiên cứu metaheuristic cho phân cụm nên có đối chứng tìm ngẫu nhiên
dùng chung fitness, và báo cáo riêng đóng góp của fitness với đóng góp của phép tìm.

**Hình và bảng**

| | Nội dung | Tình trạng |
|---|---|---|
| Hình 1 | 2×2 fitness × ngân sách (E1), cạnh mức giảm fitness so với ARI của GA/PSO/SCA (E2) | đủ số |
| Hình 2 | Sơ đồ UF-GA-PFCM: nhiễm sắc thể → giải mã → mô tả → fitness | cần vẽ |
| Hình 3 | **Hình chính:** GA − RS theo số cột nhiễu, có và không có gợi ý, trên bốn tập dữ liệu (E5b–E5d) | đủ số |
| Hình 4 | Ví dụ thành công và thất bại (spirals) | cần vẽ |
| Bảng 1 | Vòng 12: phương pháp × ba nhóm | đủ số |
| Bảng 2 | Kiểm định chính, theo bộ và theo họ | đủ số |
| Bảng 3 | 10 bộ của bài báo và dữ liệu thực | đủ số |

## 6. Thí nghiệm còn thiếu

Xếp theo mức nguy hiểm nếu thiếu. **T2, T3 xong ở vòng 13, T1 ở vòng 14, T1b và T3b ở vòng 15.** Còn lại, T5 và T6 nên làm trước khi gửi.

| | Câu hỏi của người phản biện | Thí nghiệm |
|---|---|---|
| ~~T1~~ | *Khác gì TPOT-Clustering, PoAC? Có hơn không?* | **Xong:** hơn cả hai khi K cho trước, nhưng cả hai kém k-means (E8–E8d) |
| ~~T1b~~ | *Mốc mạnh nhất là GMM đường chéo; có khai báo trước không?* | **Xong:** hơn khi gộp, kém trên cụm Gauss chồng lấn không nhiễu (E8e, E8f) |
| ~~T2~~ | *Có cần PFCM không?* | **Xong:** tương đương FCM và gán cứng (E7) |
| ~~T3~~ | *Khi nào GA có ích?* | **Xong:** nhiều cột nhiễu, không có gợi ý (E5b, E5c) |
| ~~T3b~~ | *Điều kiện đó có đúng ngoài cụm gần Gauss của một bộ sinh?* | **Xong:** đúng trên cả ba nhóm mới (E5d, E5e) |
| T4 | *Học lại trên lời giải GA có tác dụng không?* | So fitness trước và sau khi học lại, trên cùng một tập bảng |
| T5 | *Kết quả từng bộ có ổn định không?* | Ít nhất 10 hạt giống mỗi bộ (hiện 2) |
| T6 | *Sparse k-means tự cài có đúng không?* | Đối chiếu với gói R `sparcl` |
| T8 | *GA có hơn bộ tối ưu mạnh hơn không?* | Tuỳ chọn: CMA-ES hoặc tối ưu Bayes, cùng fitness và ngân sách; nếu không làm thì chỉ nói hơn RS và leo đồi |
| T7 | *K thực tế không biết trước* | Tuỳ chọn; nếu không làm thì nêu ở Limitations |

## 7. Giới hạn phải viết trong bài

- **Điều kiện GA có ích mới thấy trên dữ liệu mô phỏng:** ba loại bộ sinh, cột nhiễu độc lập, n ≤ 300, lợi thế tập trung ở K ≥ 4.
- **Trong phương pháp cuối, chưa chứng minh được GA có ích.** Có gợi ý thì GA − RS không đạt ở vòng 12, 13 và 15; cũng chưa chứng minh được
  tương đương. Vòng 13 còn có thể đổ cho trần điểm, vòng 15 thì không.
- **Kém GMM trên cụm Gauss chồng lấn không có cột nhiễu** (E8f). Dữ liệu như vậy thì khuyên dùng GMM.
- **Điểm tuyệt đối thấp khi nhiễu nhiều:** 0.413 ở 30 cột (vòng 15).
- **Dữ liệu thực:** 27 bộ, UF-GA-PFCM 0.255, k-means 0.268, GMM full 0.289. Không có bằng chứng lợi ích.
- **Bộ sạch của bài báo:** 0.666, ngang SP (0.662); Iris chỉ 0.45, trong khi LFW 0.82.
- **PoAC và TPOT-Clustering được thiết kế cho K không biết trước.** Ta chỉ so được khi K cho trước; phải ghi điều kiện này mỗi lần nhắc.
- **Trên cụm không có cột nhiễu (`repliclust`), UF không khác rõ GMM và Ward.** Lợi ích tập trung ở cột nhiễu và cụm hình học.
- **LFW bị bất lợi về loại dữ liệu:** 110/160 bộ là cụm hình học. Không viết "LFW kém".
- **Dữ liệu huấn luyện mô phỏng** có cung, vòng và cột nhiễu, cùng loại tình huống với tập kiểm tra.
- **Cần dữ liệu có nhãn để học fitness** (mô phỏng). Phải nói "không dùng nhãn của bộ đang phân cụm", không
  nói "hoàn toàn không giám sát".
- K cho trước; n ≤ 1000 trong thí nghiệm; hai hạt giống mỗi bộ.
- Các vòng cùng một chuỗi nghiên cứu: phương pháp vòng 12 được thiết kế sau khi biết kết quả vòng 10, 11.

## 8. Tóm tắt nháp

Chỉ dùng số đã có (đến vòng 15).

> Genetic algorithms are widely combined with possibilistic fuzzy c-means (PFCM), usually by changing the
> optimiser while keeping a classical fitness. We ask what limits such methods. In a reproduction of
> DP-GA-PFCM, correcting the fitness changed clustering quality far more than optimising it better. We then
> present UF-GA-PFCM, in which one chromosome encodes a per-cluster metric, a spectral representation and
> feature weights, and the fitness is a tree ensemble trained on simulated tables to predict relative
> clustering quality without labels of the data being clustered. On 160 simulated data sets from generators
> not used in training, with hypotheses fixed in advance, UF-GA-PFCM reached a mean adjusted Rand index of
> 0.745, against 0.552 for its spectral predecessor, 0.533 for sparse k-means and 0.534 for a Gaussian
> mixture with diagonal covariance (a baseline added afterwards). On 200 further data sets with the number of clusters
> given, it reached 0.814, against 0.391 and 0.356 for two published genetic-programming systems (PoAC and
> TPOT-Clustering); both also fell below k-means (0.508), and the diagonal Gaussian mixture (0.644) was the strongest
> baseline. On compact clusters without irrelevant features the difference from that mixture was not clear. Whether the genetic search itself helped depended on the conditions. On 60 further
> base data sets with 15 to 30 irrelevant features, it beat random search with the same fitness and budget by 0.077
> (95% CI 0.055 to 0.102). The gain recurred on three further groups of 60 data sets (geometric shapes, 0.066; heterogeneous
> elongated clusters, 0.076; overlapping Gaussian clusters, 0.100). Without irrelevant features there was no clear difference, and with
> 16 informed starting solutions no clear gain was found (0.009, 95% CI -0.005 to 0.022). In a prespecified comparison on these 180
> data sets the method beat the diagonal mixture by 0.114 without and 0.099 with many irrelevant features, but it was worse than the mixture
> on overlapping Gaussian clusters without irrelevant features (-0.060). The PFCM step was equivalent to fuzzy
> c-means and to hard assignment within a margin of 0.02 fixed in advance. On 27 real data sets the method did not improve on k-means. The results suggest that
> work on evolutionary clustering should report a random-search control and separate the contributions of the fitness,
> the starting solutions and the search.

## 9. Tài liệu cần đọc toàn văn

- PoAC: https://link.springer.com/article/10.1007/s10994-026-07188-7 (mã: https://github.com/Mcamilo/poac)
- TPOT-Clustering: https://github.com/Mcamilo/tpot-clustering
- Garg & Kalai: https://papers.nips.cc/paper/7747-supervising-unsupervised-learning
- ML2DAC: https://doi.org/10.1145/3589289
- ClustRecNet: https://arxiv.org/abs/2509.25289
- eCVI: http://gpbib.cs.ucl.ac.uk/gp-html/Oh_2008_BICTA.html
- Tổng quan phân cụm mờ có trọng số đặc trưng (Oskouei và cs., *Neurocomputing* 2024)
- Phê bình metaheuristic: Sörensen (*ITOR*); Camacho-Villalón, Dorigo & Stützle (*ITOR* 2022)
