# Label-free arbitration between an exactly-k clustering and a merged (fewer effective clusters) clustering

Context: DP-GA-PFCM (Kuo et al. 2023). Variant A ("k-constrained") forces k non-empty clusters; variant B ("unconstrained") lets clusters merge through a large fuzzifier. The goal is a per-dataset, label-free rule that picks A or B. Facts already established in our own experiments (not from the literature): CH, DB, silhouette and plain resampling stability favour merged solutions; A is more seed-stable everywhere; an oracle picking per dataset gets ARI 0.5735 vs the paper's 0.5581.

Research method note: WebFetch could not reach arxiv.org, ar5iv.labs.arxiv.org, jmlr.org, cs.uwaterloo.ca, sites.stat.washington.edu or tml.cs.uni-tuebingen.de (network allowlist). All findings below come from search-engine summaries of abstracts, package documentation and secondary citations, not from reading full texts. Claims marked "background knowledge" in Inferences were not re-verified in this session.

## Q1. Stability-based model selection: normalization for k, bias direction, fair comparison across different effective k

### Takeaway
Raw stability depends on k and is not comparable across solutions with different numbers of clusters. The literature normalizes it, either against random labelings (Lange et al. 2004) or against a cluster-free null dataset (von Luxburg 2010). Even normalized, stability is a weak k-selector: Ben-David et al. (2006) show it mostly reflects whether the objective has a unique optimum and how symmetric the data are. Smaller k tends to look more stable, which is the same bias we see (merged solutions look good). Our A-vs-B case has the reverse problem: A is more stable because its fuzzifier was chosen for stability among exactly-k settings. So a plain stability comparison between A and B is confounded both ways.

### Cited Findings
- Lange, Roth, Braun and Buhmann, "Stability-Based Validation of Clustering Solutions", *Neural Computation* 16:1299–1323 (2004), define stability as how well a clustering reproduces on a second sample, read as the classification risk of predicting the clustering's labels. Their 2002 NIPS paper "Stability-Based Model Selection" (same authors) introduced the idea — [NeurIPS 2002 metadata](https://proceedings.neurips.cc/paper_files/paper/2002/file/37d097caf1299d9aa79c2c2b843d2d78-Metadata.json); [library record](https://bvbvf1.bib-bvb.de/vufind/PrimoRecord/cdi_proquest_miscellaneous_71914260)
- Raw instability grows with k, so Lange et al. divide it by the stability of random labelings, estimated by sampling. The reval Python package implements this "normalized stability" and picks k by minimizing it under repeated cross-validation — [reval paper (arXiv 2009.01077)](https://arxiv.org/pdf/2009.01077); [von Luxburg overview](https://arxiv.org/pdf/1007.1075)
- von Luxburg, "Clustering Stability: An Overview", *Foundations and Trends in ML* 2(3):235–274 (2009/2010). It lists a second normalization: draw data from a cluster-free distribution on the same domain (often uniform), compute instability there, and use the ratio of data instability to null instability — [Tübingen PDF](http://tml.cs.uni-tuebingen.de/team/luxburg/publications/Luxburg_Stability_2010.pdf); [MPG record](https://is.mpg.de/publications/6333)
- The same survey says that when the chosen k is below the true number, stability or instability "can depend on subtle differences in the underlying distribution", so a too-small k is not reliably flagged as unstable — [Tübingen PDF](http://tml.cs.uni-tuebingen.de/team/luxburg/publications/Luxburg_Stability_2010.pdf) (from search summary)
- Ben-David, von Luxburg and Pál, "A Sober Look at Clustering Stability", COLT 2006 (LNCS 4005:5–19). For center-based and spectral clustering they prove that at large sample sizes stability depends on whether the objective has a unique minimizer and on data symmetries, which may have nothing to do with the number of clusters. They also give examples where stability behaves counterintuitively — [MPG abstract](https://is.mpg.de/publications/4109); [mlanthology](https://mlanthology.org/colt/2006/bendavid2006colt-sober)
- Ben-Hur, Elisseeff and Guyon (PSB 2002) cluster repeated subsamples and compare them with a Jaccard-type similarity. Tibshirani and Walther say Ben-Hur et al. themselves noted that a trial k below the true number can easily give high stability — [Ben-Hur PDF](https://pages.cs.wisc.edu/~nathanae/cdistrefs/benhur__subsampling_and_jaccard.pdf); [Tibshirani & Walther 2005](https://sites.stat.washington.edu/wxs/Stat592-w2011/Literature/tibshirani-walther-prediction-strength-2005.pdf); implementation in Bioconductor [clusterStab](https://bioconductor.statistik.tu-dortmund.de/packages/2.6/bioc/manuals/clusterStab/man/clusterStab.pdf)
- Per-cluster stability (Hennig's `clusterboot`, R fpc) bootstraps the data and records, for each original cluster, the Jaccard similarity to the most similar cluster in each resample. A cluster with Jaccard ≤ 0.5 counts as "dissolved". Mean Jaccard ≥ 0.75 indicates a valid, stable cluster and ≥ 0.85 a highly stable one; 0.6–0.75 "may be considered as indicating patterns". The documentation warns that a stable cluster from an inflexible method may still not be valid — [fpc clusterboot docs](https://search.r-project.org/CRAN/refmans/fpc/html/clusterboot.html); [fpc 2.2-11](https://rdocumentation.org/packages/fpc/versions/2.2-11/topics/clusterboot)
- A 2022 commentary argues that a valid null model for clustering is hard to define because there is no universal definition of "cluster", which limits null-normalized stability — [Mol. Psychiatry response, PMC9708580](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9708580/)

### Inferences
- Bias direction: unnormalized stability, and stability computed on hard partitions, favours fewer clusters. Random-label normalization corrects only the chance baseline for k labels; it does not remove the small-k advantage when true clusters are merged consistently. A merge that happens identically in every resample is perfectly stable.
- Fair comparison of A (k clusters) and B (k_eff < k): compare at the level of individual clusters, not one global score. Two candidate rules:
  - (a) clusterboot-style per-cluster Jaccard for every cluster of A. If the clusters that B merges are each stable in A (Jaccard ≥ 0.75) and not dissolved, the split is supported and A wins. If the clusters A keeps but B merges are dissolved or below 0.6, B wins.
  - (b) Lange-style normalized stability at each solution's own effective k (k for A, k_eff for B), each against its own random-label baseline.
- Our variant A had its fuzzifier tuned for resampling stability, so any stability-based arbiter is biased toward A by construction (selection on the same statistic). The stability measure used for arbitration must therefore be computed with a different perturbation (for example bootstrap instead of subsampling, or feature noise) or on held-out data, or a per-cluster stability measure must be used. This is a design inference, not a published finding.
- Cost: clusterboot-style evaluation needs B resamples × re-running the full pipeline. With GA-PFCM that is expensive. A cheaper approximation keeps the GA-optimised parameters fixed and re-runs only PFCM from the found centers on each bootstrap sample (minutes for N ≤ 3000). No sklearn function exists; the code is about 50 lines of numpy plus the Hungarian matching in `scipy.optimize.linear_sum_assignment`.

### Gaps
- Could not read von Luxburg (2010) or Ben-David et al. (2006) in full, so exact theorem statements (for example the convergence of stability to 1 when the objective has a unique minimizer, regardless of k) are from abstract-level summaries.
- No source found that evaluates stability-based k selection specifically on strongly imbalanced clusters.

## Q2. Prediction strength and gap statistic, and their behaviour with imbalanced clusters

### Takeaway
Prediction strength (PS) takes a minimum over clusters, so one small or poorly reproduced cluster pulls the score down. High PS is easier at small k, which is why the authors recommend the largest k above a threshold (0.8–0.9). The gap statistic is reported to fail when one cluster is much larger than the others (more than about six times), but sources disagree on whether it then over- or underestimates k. Neither was designed for "k given, maybe fewer".

### Cited Findings
- Tibshirani and Walther, "Cluster validation by prediction strength", *JCGS* 14:511–528 (2005). PS splits the data into halves, clusters both, and measures how well co-membership in the test half is predicted by the training-half clustering. PS for a clustering is the minimum over clusters of the proportion of correctly predicted pairs in that cluster. The recommended k is the largest whose PS exceeds 0.8 or 0.9 — [fpc prediction.strength docs](https://search.r-project.org/CRAN/refmans/fpc/html/prediction.strength.html); [paper PDF](https://sites.stat.washington.edu/wxs/Stat592-w2011/Literature/tibshirani-walther-prediction-strength-2005.pdf)
- Akhanli and Hennig note that high PS values are easier to reach with fewer clusters, which is why the "largest k above cutoff" rule exists. They argue no cutoff is needed when PS is one component of a composite index — [Akhanli & Hennig, arXiv 2002.01822](https://arxiv.org/pdf/2002.01822)
- Gap statistic (Tibshirani, Walther and Hastie 2001): a comparison paper cites Dudoit and Fridlyand that Gap tends to overestimate k, and that it cannot estimate k accurately when one cluster has more than six times as many observations as the others — [arXiv 1103.4767](https://arxiv.org/pdf/1103.4767)
- A different study on unbalanced data found that Gap, along with the other compared methods, substantially underestimated k when cluster sizes differed strongly (standard maxSE rule) — [PMC5373427 (F1000Research 2016)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5373427/). This conflicts in direction with the Dudoit–Fridlyand claim above.
- A 2026 paper reports that the gap statistic loses robustness with outliers between clusters and can mislead on near-box-shaped clusters — [Discover AI 2026, Springer](https://link.springer.com/article/10.1007/s44163-026-01195-2)

### Inferences
- On Ecoli-like data (k = 8, several classes with fewer than 10 points), PS with the min-over-clusters rule will almost certainly fall below 0.8 for the 8-cluster solution, because tiny clusters do not reproduce on half-samples. PS will therefore favour B regardless of whether merging is "right". On Iris it would also favour k = 2 (setosa vs the rest), which is exactly the failure we want to avoid. Using PS as a hard threshold is therefore not advisable. A per-cluster PS profile can still be informative: which clusters of A fail to reproduce?
- The gap statistic compares within-cluster dispersion to a uniform reference. It is cheap to compute (B reference datasets × one PFCM run, defuzzified) and could be applied at k and at k_eff. Because of the conflicting evidence on imbalance, it should be tested on our dev set rather than trusted. Python: `gap-statistic` on PyPI (background knowledge, unverified); otherwise about 30 lines of numpy.
- Half-sample methods at N = 150–336 (Iris, Ecoli) leave only 75–168 points per half, which makes 8-cluster solutions noisy. This is another small-k bias.

### Gaps
- Could not verify what Tibshirani and Walther (2005) say about unequal cluster sizes, or the original Dudoit and Fridlyand (2002) imbalance result.

## Q3. Fuzzy cluster validity indices (XB, PBM, PC/PE, FS, Kwon, PCAES, possibilistic indices): handling of merged clusters and imbalance

### Takeaway
Classical fuzzy indices have known monotonic trends in c. PC and PE favour small c, and FS and XB become monotone as c approaches n. Comparative studies (Wang & Zhang 2007; Arbelaitz et al. 2013; Zhou et al. 2014) find that no index wins across datasets. No index found here was validated specifically for "merged vs exactly-k" on imbalanced data; a few were designed for different cluster sizes and densities (Žalik's COr) or for FPCM/PFCM outputs (arXiv 2005.09162).

### Cited Findings
- Wang and Zhang, "On fuzzy cluster validity indices", *Fuzzy Sets and Systems* 158(19):2095–2117 (2007) — [DBLP](https://dblp.uni-trier.de/rec/journals/fss/WangZ07.html). A later review credits it with showing that FS, like PC and CE, decreases monotonically when c is large, and that XB decreases monotonically when c is very large and close to n — [SciTePress 2010 review](https://www.scitepress.org/Papers/2010/31102/31102.pdf)
- Kwon (1998) changed the XB index by adding a penalty that counteracts its monotone decrease as c approaches n (the "VK" index) — [Scientia Iranica, exponential CVI paper](https://scientiairanica.sharif.edu/article_3359_05096886dbe7a956b1c4ad9b2de6ab0a.pdf)
- PCAES (Wu & Yang, *Pattern Recognition Letters* 26(9):1275–1291, 2005) combines a normalized partition coefficient with an exponential separation measure per cluster. It was tested against nine indices and reported robust to noise by its authors — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0167865504003629). A later study reports PCAES is very sensitive to noise through its compactness term and FCM's sensitivity — [Scientia Iranica](https://scientiairanica.sharif.edu/article_3359_05096886dbe7a956b1c4ad9b2de6ab0a.pdf) (conflicting evidence)
- Žalik proposed a validity index (COr) aimed at fuzzy clusters that differ widely in size and density — [ResearchGate record](https://www.researchgate.net/publication/220600304_Cluster_validity_index_for_estimation_of_fuzzy_clusters_of_different_sizes_and_densities)
- A validity index tailored to fuzzy-possibilistic c-means (FPCM/PFCM) outputs exists — [arXiv 2005.09162](https://arxiv.org/pdf/2005.09162). A 2023 correlation-based fuzzy CVI includes a "secondary options detector" that reports alternative plausible c values, not just one optimum — [arXiv 2308.14785](https://arxiv.org/pdf/2308.14785)
- Zhou et al. (IJCCC 2014) compared ten fuzzy CVIs and found no CVI best on all datasets — [SciTePress / search summary](https://www.scitepress.org/Papers/2010/31102/31102.pdf)
- Arbelaitz et al., "An extensive comparative study of cluster validity indices", *Pattern Recognition* 46(1):243–256 (2013), compared 30 crisp CVIs across many synthetic and real settings, as a successor to Milligan and Cooper (1985) — [BibBase](https://bibbase.org/network/publication/arbelaitz-gurrutxaga-muguerza-prez-perona-anextensivecomparativestudyofclustervalidityindices-2013); [EHU record](https://addi.ehu.es/handle/10810/71526?show=full)
- A 2025 revisit of CVI benchmarking exists ("Benchmarking of Clustering Validity Measures Revisited") — [arXiv 2511.05983](https://arxiv.org/html/2511.05983). Gagolewski et al. ask "Are Cluster Validity Measures (In)valid?" — [arXiv 2208.01261](https://arxiv.org/pdf/2208.01261) (contents not verified)

### Inferences
- Expected bias direction when comparing A (c = k) and B (c_eff < k):
  - PC and PE favour B (they are monotone in c).
  - XB, PBM, CH, DB and silhouette usually favour B when small clusters sit close to large ones; this matches our observation.
  - FS and Kwon are less predictable.
  - PCAES has a normalized PC term plus a separation term that rewards well-separated small clusters, so it may be the least biased toward merging among classical fuzzy indices. It should be tested.
- A practical issue specific to B: when PFCM clusters merge, two prototypes coincide. Indices with min-distance-between-centres terms (XB, PBM, Kwon) become very large or undefined. Indices must be computed on the deduplicated set of k_eff prototypes; otherwise B is unfairly penalized and the comparison favours A by artifact.
- None of these indices has an "exactly k" notion. Our observation that every global index favours merged solutions suggests that no single fuzzy CVI will fix the Ecoli/Iris split. They might work better as features in an ensemble or vote (see Q5 and Akhanli & Hennig's calibrated aggregation).
- All of these are cheap (O(N·c·D)) and easy to write in numpy. sklearn provides only crisp CH, DB and silhouette; scikit-fuzzy provides FPC (partition coefficient) only (background knowledge).

### Gaps
- No full-text access to Wang & Zhang (2007) or Arbelaitz et al. (2013). I could not extract their findings on unequal cluster sizes or overlapping clusters.
- No source found evaluating fuzzy CVIs on Ecoli-like imbalanced UCI data with fixed k.

## Q4. Detecting coincident or redundant clusters in PCM/PFCM and principled label-free merging

### Takeaway
Coincident clusters are a well-known PCM pathology. Remedies include PFCM itself (Pal, Pal, Keller & Bezdek 2005), repulsion terms (Timm et al.), automatic merging possibilistic clustering, and competitive agglomeration (Frigui & Krishnapuram 1997), which starts with too many clusters and lets them compete until redundant ones vanish. The closest principled analogue to "should two of the k clusters be merged?" comes from Gaussian-mixture merging: Hennig (2010) uses ridgeline, dip test, Bhattacharyya, misclassification and prediction-strength criteria, and Baudry et al. (2010) use entropy. Hennig stresses that the merging decision depends on which cluster concept one adopts.

### Cited Findings
- PCM (Krishnapuram & Keller) drops FCM's sum-to-one constraint for noise robustness but "has the undesirable propensity to generate coincident clusters". PFCM combines FCM and PCM and is described as overcoming PCM's coincident-cluster problem — [arXiv 1412.3613 (adaptive possibilistic clustering)](https://arxiv.org/pdf/1412.3613); [PFCM paper record](https://www.researchgate.net/publication/3336300_A_Possibilistic_Fuzzy_C-Means_Clustering_Algorithm)
- Timm et al. add a repulsion term between possibilistic clusters to keep them apart and avoid coincident clusters — [arXiv 1412.3613](https://arxiv.org/pdf/1412.3613) (secondary summary)
- Krishnapuram and Keller, "The possibilistic C-means algorithm: insights and recommendations" (IEEE TFS 1996), is reported to discuss using a possibilistic Rand index and VAT (visual assessment of cluster tendency) to find the number of actual clusters and identify coincident ones — [Semantic Scholar](https://www.semanticscholar.org/paper/The-possibilistic-C-means-algorithm:-insights-and-Krishnapuram-Keller/aa6f2b00511908030d56ea5d30385ef3fb0dafcd)
- "A Robust Automatic Merging Possibilistic Clustering Method" proposes automatic merging of PCM clusters (authors not confirmed) — [ResearchGate](https://www.researchgate.net/publication/220467094_A_Robust_Automatic_Merging_Possibilistic_Clustering_Method)
- Frigui and Krishnapuram, "Clustering by Competitive Agglomeration" (Pattern Recognition 1997), start with an over-specified number of clusters. Clusters compete for points, which combines the strengths of hierarchical and partitional clustering, and spurious clusters are eliminated. The paper also gives a Compatible Cluster Merging algorithm for linear clusters — [PDF](https://www.ms.sapientia.ro/~lalo/concurs/references/t%F6bbi/1997%20Frigui%20Krishnapuram%20-%20Clustering%20by%20Competitive%20Agglomeration.pdf)
- Hennig, "Methods for merging Gaussian mixture components", *ADAC* 4(1):3–34 (2010). He argues that whether to merge cannot be decided on statistical grounds alone: merging methods must be based on a chosen cluster concept. The methods are based on ridgeline unimodality of a component pair, the dip test on a 1-D projection, Bhattacharyya dissimilarity, a direct estimate of misclassification probability, and prediction strength. They are implemented in R `fpc::mergenormals` (methods "ridge.uni", "ridge.ratio", "bhat", "demp", "dipuni", "predictive") — [DOI](https://doi.org/10.1007/s11634-010-0058-3); [fpc mergenormals docs](https://search.r-project.org/CRAN/refmans/fpc/html/mergenormals.html)
- Baudry, Raftery, Celeux, Lo and Gottardo, "Combining Mixture Components for Clustering", *JCGS* 19(2):332–353 (2010). They first pick the number of Gaussian components by BIC, then merge components hierarchically, at each step joining the pair whose merge reduces classification entropy the most. The rationale is that the number of mixture components is not necessarily the number of clusters (cf. ICL, Biernacki, Celeux & Govaert). Implemented in R `mclust::clustCombi` / `clustCombiOptim` — [PMC2953822](https://pmc.ncbi.nlm.nih.gov/articles/PMC2953822); [mclust docs](https://search.r-project.org/CRAN/refmans/mclust/html/clustCombi.html)

### Inferences
- This is the most directly applicable family for our problem. Treat A's k clusters as "components" and ask, pairwise, whether two neighbouring components should be merged. Concrete label-free rules:
  - (i) Bhattacharyya distance between the two clusters' Gaussian fits (using PFCM memberships as weights). Merge if below a threshold.
  - (ii) Dip test on the 1-D projection of the two clusters' points onto the line joining their centres. Merge if unimodal (p > 0.05). Python: the `diptest` PyPI package (background knowledge).
  - (iii) Misclassification estimate ("demp"): the expected rate at which points would be reassigned between the two clusters, computable from fuzzy memberships.
  - (iv) Entropy change (Baudry): the decrease in membership entropy when two clusters are merged, i.e. the sum of their membership columns.
  
  Apply the rule to A. If no pair passes, keep A (exactly k). If some pairs pass, prefer B, or better, construct the merged partition directly from A.
- Hennig's warning matters for us. Ecoli's ground-truth classes are biological localisation sites, not necessarily well-separated modes. Merging some of them helps ARI only because the tiny classes (om, omL, imL, imS with 2–5 points) are nearly unrecoverable. A unimodality-based rule (dip, ridgeline) is likely to merge exactly those, consistent with the "accidental" ARI gain we see. But it might also merge versicolor/virginica on Iris, which would hurt. Ridgeline/Bhattacharyya thresholds must be tuned on the dev set.
- PFCM-specific signal: in B, merged clusters show up as nearly coincident prototypes (‖v_i − v_j‖ small relative to cluster spread) and nearly identical typicality columns. A cheap label-free diagnostic is pairwise correlation of typicality vectors, or the possibilistic Rand between clusters. This tells us *how many* effective clusters B has, but not whether merging is correct.
- Competitive agglomeration is an alternative pipeline (start at k, let clusters die) rather than an arbiter. Its cardinality-based pruning removes small clusters, so it would systematically behave like B on imbalanced data.

### Gaps
- Could not access full text of the "automatic merging possibilistic clustering" paper or of Krishnapuram & Keller (1996) to extract their exact merging criteria.
- No evidence found on how Hennig's merging criteria perform on imbalanced UCI benchmarks.

## Q5. Consensus / ensemble-based arbitration between candidate partitions

### Takeaway
Strehl and Ghosh (JMLR 2002) formalize consensus clustering as maximizing average shared (normalized) mutual information with the ensemble members. ANMI with an ensemble can serve as a selection criterion between candidate partitions: pick the candidate that agrees most with a diverse ensemble. The outcome depends heavily on how the ensemble is built. An ensemble of k-cluster runs favours A; an ensemble with mixed k favours whichever granularity dominates. Akhanli and Hennig's calibrated aggregation of several CVIs (2020) is a principled alternative to any single index.

### Cited Findings
- Strehl and Ghosh, "Cluster Ensembles – A Knowledge Reuse Framework for Combining Multiple Partitions", *JMLR* 3:583–617 (2002). They pose combining partitions without access to features as optimizing shared mutual information, with three consensus functions (CSPA similarity-based reclustering, HGPA hypergraph partitioning, MCLA meta-clustering) — [JMLR abstract](https://jmlr.org/papers/v3/strehl02a.html); [PDF mirror at CMU](https://www.stat.cmu.edu/~brian/780/stanford%20social%20network%20labs/03%20Clusters,%20Factions%20and%20Cores/cluster%20papers/Strehl-Ghosh-cluster-ensembles.pdf)
- ANMI, the average NMI between a consensus partition and the ensemble partitions, is used in later work to pick the "best consensus partition", an idea attributed to Strehl and Ghosh — [SciTePress 2009](https://www.scitepress.org/Papers/2009/23085/23085.pdf). Fern and Lin study ensemble member selection, i.e. how quality and diversity of members affect consensus — [Oregon State PDF](https://web.engr.oregonstate.edu/~xfern/ensem_select.pdf)
- Akhanli and Hennig, "Comparing clusterings and numbers of clusters by aggregation of calibrated clustering validity indexes" (Statistics and Computing 2020; arXiv 2002.01822). Each index is calibrated by computing it on random clusterings of the same data, the calibrated values are aggregated with user-chosen weights, and the result is used to compare clusterings from different methods and different k — [arXiv 2002.01822](https://arxiv.org/pdf/2002.01822) (summary; venue from background knowledge)

### Inferences
- ANMI arbiter for our problem: build an ensemble E of base partitions from cheap, diverse algorithms run at the given k, e.g. k-means, GMM, Ward, spectral, plain FCM, with several seeds each. Compute ANMI(A, E) and ANMI(B, E) and pick the larger.
  - Bias: if E is generated at exactly k, members split large classes consistently. NMI rewards matching the shared granularity, so A tends to win. If E contains merged solutions, B gains.
  - NMI normalisation also matters. Arithmetic or sqrt-normalised NMI tends to favour more clusters when compared at different k; adjusted MI (`sklearn.metrics.adjusted_mutual_info_score`) corrects for chance and is safer when A and B differ in k.
  - The arbiter is cheap (only base clusterings plus O(N) per NMI) and fully available in sklearn.
- A co-association variant is also possible. Build the N×N co-association matrix from E, then for each pair of A's clusters that B merges, check the mean co-association between their points. If it is high (say > 0.5), ensemble members also put them together, which supports B; if low, A. This gives a per-merge decision rather than a global one, which is attractive because B's merges can be partly right and partly wrong.
- Calibrated aggregation (Akhanli & Hennig): z-score each index (CH, DB, silhouette, PCAES, XB, ANMI, stability) against its distribution on random partitions with the *same number of clusters*. This directly removes the "favours smaller c" baseline effect that our raw CH/DB/silhouette suffer from. It is the most promising general-purpose fix for the bias we observed.

### Gaps
- Could not open the JMLR full text to confirm the exact "supra-consensus" selection rule (picking among CSPA/HGPA/MCLA by ANMI), which is background knowledge.
- No source found on ANMI-based selection when candidates differ in number of clusters under imbalance.

## Q6. Work specifically on "k given but true structure has fewer groups": split/merge tests (dip, G-means, X-means, SigClust)

### Takeaway
Split-test methods (X-means/BIC, G-means/Anderson-Darling, dip-means/Hartigan dip) answer "should this cluster be split?". The same test applied to the union of two of A's clusters answers "should these two be merged?". G-means is reported to overestimate k (over-split). Dip-means tends to under-split in high dimensions but is fine at D ≤ 13. SigClust (Liu et al. 2008) tests whether a pair of clusters is significantly better than a single Gaussian; its hierarchical extension SHC applies it along a dendrogram. These give a hypothesis-test-based, label-free merge decision, but they assume Gaussian or unimodal clusters.

### Cited Findings
- G-means (Hamerly & Elkan, NIPS 2003) projects a cluster's points onto a high-variance axis and splits if an Anderson-Darling normality test rejects. A 2024 simulation study on Gaussian mixtures reports that G-means tends to significantly overestimate k. A face-clustering paper also finds it over-clusters on all datasets tested — [arXiv 2407.19199](https://arxiv.org/pdf/2407.19199); [arXiv 1908.03381](https://arxiv.org/pdf/1908.03381)
- Dip-means (Kalogeratos & Likas, NIPS 2012) tests each cluster for unimodality with Hartigan's dip test on distances from each member and splits multimodal clusters. The 2024 study found it fails for large p; another paper reports it under-splits on a high-dimensional dataset — [arXiv 2407.19199](https://arxiv.org/pdf/2407.19199); [ResearchGate](https://www.researchgate.net/publication/304462885_Dip-means_An_incremental_clustering_method_for_estimating_the_number_of_clusters); projected dip-means variant [SETN 2018](https://www.cs.uoi.gr/~arly/full/conferences/setn18.pdf); efficient unimodality test [arXiv 1401.1895](https://arxiv.org/pdf/1401.1895); multivariate dip-based test [arXiv 2311.16614](https://arxiv.org/pdf/2311.16614)
- X-means (Pelleg & Moore 2000) splits clusters while BIC improves, stopping at K_max. The only over-estimation evidence found was tied to hitting K_max, so no general BIC overestimation claim is confirmed — [arXiv 1908.03381](https://arxiv.org/pdf/1908.03381)
- SigClust (Liu, Hayes, Nobel & Marron, *JASA* 103(483):1281–1293, 2008) tests H0 "the data come from a single Gaussian". The statistic is the 2-means cluster index (within-cluster SS / total SS), with a null distribution simulated from a fitted single Gaussian. It was designed for high-dimension, low-sample-size data. Huang et al. (JCGS 2015) added soft-thresholded covariance estimation. Kimes et al. extended it to hierarchical clustering (SHC). R package `sigclust` 1.1.0.1 — [CRAN sigclust](https://cran.r-project.org/web/packages/sigclust/refman/sigclust.html); [PMC4706235](https://pmc.ncbi.nlm.nih.gov/articles/PMC4706235); [PMC5708128](https://pmc.ncbi.nlm.nih.gov/articles/PMC5708128)
- Baudry et al. (2010) and Hennig (2010) (see Q4) explicitly address "the fitted number of components exceeds the number of clusters", the closest published framing of our "k given, true structure smaller" problem — [PMC2953822](https://pmc.ncbi.nlm.nih.gov/articles/PMC2953822); [DOI](https://doi.org/10.1007/s11634-010-0058-3)

### Inferences
- A "pairwise merge test" arbiter built from A:
  - For each pair of adjacent clusters (i, j), for instance the nearest-centre pairs or the pairs B merged, pool their points.
  - Run either (a) the Anderson-Darling test on the projection onto v_i − v_j (G-means style; `scipy.stats.anderson`), (b) the dip test on the same projection (`diptest` package), or (c) a SigClust-style Monte Carlo: fit a single Gaussian to the pooled points, simulate M datasets, compute the 2-means cluster index each time, and compare. This is about 40 lines of numpy/sklearn.
  - If no pair is significant for "one group", keep A; otherwise merge those pairs (this effectively yields B, or a more targeted merge).
  - Bias: Gaussian-null tests reject easily at large n and for skewed or heavy-tailed real clusters. They will therefore tend to keep splits (favour A), consistent with G-means over-splitting. The dip test is more conservative (it needs real bimodality) and will merge more readily (favour B).
  - Small clusters (n < 10 for some Ecoli classes) give low power, so tests will often fail to reject, which leads to merging. That matches the Ecoli behaviour we want, but for the wrong reason.
- Multiple testing: with k = 8 there are up to 28 pairs. Use Holm or restrict testing to the pairs B actually merges (typically 3–4 tests).
- Cost: negligible for AD and dip. SigClust Monte Carlo with M = 100–1000 simulations × 2-means at N ≤ 3000 runs in seconds.

### Gaps
- No direct evaluation found of SigClust or dip-based pairwise merge tests on small UCI benchmarks (Iris, Ecoli, Wine etc.).
- Original G-means / X-means / dip-means papers not read in full; bias statements come from secondary simulation studies.

## Q7. Summary table: cost, Python availability, expected bias direction (A = exactly k, B = merged)

### Takeaway
The candidates least likely to inherit the "merged always looks better" bias are per-merge decisions made on A's own clusters: dip/AD/SigClust pairwise tests, Bhattacharyya/entropy merging, co-association, and calibrated index aggregation. Global indices and global stability are expected to fail as arbiters for the reasons above.

### Cited Findings
| Candidate | Source | Python availability | Cost (N ≤ 3000) | Expected bias |
|---|---|---|---|---|
| Raw CH / DB / silhouette | our experiments; [Arbelaitz 2013](https://bibbase.org/network/publication/arbelaitz-gurrutxaga-muguerza-prez-perona-anextensivecomparativestudyofclustervalidityindices-2013) | sklearn.metrics | trivial | toward B (observed) |
| PC / PE | [Wang & Zhang via review](https://www.scitepress.org/Papers/2010/31102/31102.pdf) | numpy / scikit-fuzzy | trivial | toward B (monotone in c) |
| XB, Kwon, PBM, FS | [review](https://www.scitepress.org/Papers/2010/31102/31102.pdf); [Kwon](https://scientiairanica.sharif.edu/article_3359_05096886dbe7a956b1c4ad9b2de6ab0a.pdf) | numpy (~10 lines each) | trivial | mostly toward B; prototypes must be deduplicated in B |
| PCAES | [Wu & Yang 2005](https://www.sciencedirect.com/science/article/abs/pii/S0167865504003629) | numpy | trivial | unclear; separation term may reward small clusters |
| Normalized stability (Lange) | [reval](https://arxiv.org/pdf/2009.01077) | `reval` package or custom | B × pipeline | small-k bias reduced, not removed; A favoured by our tuning |
| Per-cluster Jaccard (clusterboot) | [fpc docs](https://search.r-project.org/CRAN/refmans/fpc/html/clusterboot.html) | custom + scipy Hungarian | B × PFCM | neutral-ish; tiny clusters dissolve, favouring B |
| Prediction strength | [Tibshirani & Walther 2005](https://search.r-project.org/CRAN/refmans/fpc/html/prediction.strength.html) | custom | 2 × B × PFCM | strongly toward B (min over clusters, half samples) |
| Gap statistic | [arXiv 1103.4767](https://arxiv.org/pdf/1103.4767); [PMC5373427](https://pmc.ncbi.nlm.nih.gov/articles/PMC5373427/) | `gap-statistic` (unverified) / custom | B_ref × clustering | conflicting under imbalance |
| Calibrated CVI aggregation | [Akhanli & Hennig](https://arxiv.org/pdf/2002.01822) | custom | moderate | designed to remove k-baseline bias |
| ANMI / AMI vs. ensemble | [Strehl & Ghosh](https://jmlr.org/papers/v3/strehl02a.html) | sklearn (AMI/NMI) | cheap | depends on ensemble k; AMI safer |
| Merge tests: dip / AD / SigClust | [CRAN sigclust](https://cran.r-project.org/web/packages/sigclust/refman/sigclust.html); [arXiv 2407.19199](https://arxiv.org/pdf/2407.19199) | `diptest`, `scipy.stats.anderson`, custom | cheap | AD/Gaussian tests favour A; dip favours B; low power on tiny clusters favours B |
| Mixture merging: Bhattacharyya / entropy / ridgeline | [Hennig 2010](https://search.r-project.org/CRAN/refmans/fpc/html/mergenormals.html); [Baudry 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC2953822) | R only (fpc, mclust); custom in numpy | cheap | threshold-dependent; needs dev-set tuning |

### Inferences
- Suggested dev-set experiment order, cheapest and most promising first:
  1. Pairwise merge tests applied only to the pairs B merges (dip, AD, Bhattacharyya, entropy change).
  2. Co-association / AMI against a k-fixed ensemble of cheap algorithms.
  3. Calibrated aggregation of CH/DB/silhouette/PCAES against same-c random partitions.
  4. Per-cluster bootstrap Jaccard of A, computed with a perturbation different from the one used for tuning.
- Guard against overfitting the arbiter: the oracle headroom is 0.0154 ARI averaged over the benchmark. With about 10 datasets, one or two dataset flips decide the result, so evaluate the arbiter with leave-one-dataset-out and report how many datasets it gets right, not only the mean ARI.
- Hennig's point (merging requires a cluster concept) implies no rule is universally correct. The arbiter's cluster concept (e.g. "a cluster is a unimodal region") should be stated explicitly in the paper as a modelling choice.

### Gaps
- No reliable published benchmark found that compares these arbiters for the specific "k given, merged-or-not" decision on imbalanced tabular data. Results must come from our own dev set.
- Full-text verification was blocked for most primary PDFs (see method note at top).
