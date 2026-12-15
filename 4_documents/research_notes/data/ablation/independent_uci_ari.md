# Test, metric = ari, 150 records

## Summary (dataset level, n = 5)

| Arm | mean ari | Δ vs baseline | 90% CI | +/- | Wilcoxon p | ROPE ±0.01 | mean SD | log SD ratio | datasets better (Holm<0.05) | worse |
|---|---:|---:|---|---:|---:|---|---:|---:|---:|---:|
| baseline (Z_u) | 0.2914 | +0.0000 | [+0.0000, +0.0000] | 0/0 | 1.000 | yes | 0.0094 | +0.00 | — | — |
| C* Lamarckian (Z_k) | 0.3009 | +0.0096 | [+0.0046, +0.0151] | 5/0 | 0.062 | no | 0.0098 | +0.19 | 3 | 0 |
| rule A (pre-declared) | 0.3005 | +0.0091 | [+0.0044, +0.0145] | 5/0 | 0.062 | no | 0.0098 | +0.18 | 3 | 0 |
| A_sym (exploratory) | 0.3012 | +0.0099 | [+0.0043, +0.0154] | 5/0 | 0.062 | no | 0.0097 | +0.19 | 3 | 0 |
| rule B (rejected on dev) | 0.1345 | -0.1569 | [-0.4332, -0.0002] | 1/4 | 0.312 | no | 0.0042 | -2.33 | 1 | 3 |
| M4 of branch main | 0.3088 | +0.0174 | [+0.0017, +0.0350] | 4/1 | 0.188 | no | 0.0033 | -0.90 | 3 | 0 |



## Per dataset (mean ± SD over seeds; [mean observed clusters])

| Dataset | k | baseline (Z_u) | C* Lamarckian (Z_k) | rule A (pre-declared) | A_sym (exploratory) | rule B (rejected on dev) | M4 of branch main |
|---|---:|---:|---:|---:|---:|---:|---:|
| ionosphere | 2 | 0.150±0.012 [2.0] | 0.171±0.006* [2.0] | 0.171±0.006* [2.0] | 0.171±0.006* [2.0] | 0.171±0.006* [2.0] | 0.175±0.003* [2.0] |
| sonar | 2 | 0.006±0.001 [2.0] | 0.007±0.005 [2.0] | 0.007±0.005 [2.0] | 0.007±0.005 [2.0] | 0.000±0.000* [1.0] | 0.007±0.001 [2.0] |
| statlog | 7 | 0.506±0.005 [6.8] | 0.509±0.004* [6.9] | 0.510±0.004* [6.8] | 0.509±0.004* [6.9] | 0.502±0.014 [6.4] | 0.504±0.002 [7.0] |
| wdbc | 2 | 0.727±0.011 [2.0] | 0.738±0.007* [2.0] | 0.738±0.007* [2.0] | 0.738±0.007* [2.0] | 0.000±0.000* [1.0] | 0.733±0.004* [2.0] |
| yeast | 10 | 0.067±0.018 [4.4] | 0.079±0.026 [3.8] | 0.077±0.026 [3.9] | 0.081±0.025 [3.8] | 0.000±0.000* [1.0] | 0.126±0.007* [9.9] |

`*` = Bonferroni-significant vs baseline over seeds (conservative stand-in for Holm).

Rule A decisions: {'zu_full_k': 115, 'some_bimodal': 11, 'no_merged_pair': 13, 'all_unimodal': 11}
A_sym decisions: {'equal_counts': 118, 'some_bimodal': 10, 'all_unimodal': 22}
