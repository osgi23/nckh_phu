# Test, metric = ami, 150 records

## Summary (dataset level, n = 5)

| Arm | mean ami | Δ vs baseline | 90% CI | +/- | Wilcoxon p | ROPE ±0.01 | mean SD | log SD ratio | datasets better (Holm<0.05) | worse |
|---|---:|---:|---|---:|---:|---|---:|---:|---:|---:|
| baseline (Z_u) | 0.2878 | +0.0000 | [+0.0000, +0.0000] | 0/0 | 1.000 | yes | 0.0094 | +0.00 | — | — |
| C* Lamarckian (Z_k) | 0.2969 | +0.0091 | [+0.0036, +0.0153] | 5/0 | 0.062 | no | 0.0114 | +0.25 | 3 | 0 |
| rule A (pre-declared) | 0.2961 | +0.0083 | [+0.0036, +0.0137] | 5/0 | 0.062 | no | 0.0114 | +0.25 | 3 | 0 |
| A_sym (exploratory) | 0.2970 | +0.0092 | [+0.0032, +0.0156] | 5/0 | 0.062 | no | 0.0114 | +0.25 | 3 | 0 |
| rule B (rejected on dev) | 0.1480 | -0.1399 | [-0.3648, +0.0026] | 2/3 | 0.625 | no | 0.0019 | -2.39 | 2 | 3 |
| M4 of branch main | 0.3187 | +0.0309 | [+0.0008, +0.0842] | 4/1 | 0.188 | no | 0.0045 | -0.74 | 2 | 1 |

## Per dataset (mean ± SD over seeds; [mean observed clusters])

| Dataset | k | baseline (Z_u) | C* Lamarckian (Z_k) | rule A (pre-declared) | A_sym (exploratory) | rule B (rejected on dev) | M4 of branch main |
|---|---:|---:|---:|---:|---:|---:|---:|
| ionosphere | 2 | 0.118±0.006 [2.0] | 0.129±0.004* [2.0] | 0.129±0.004* [2.0] | 0.129±0.004* [2.0] | 0.129±0.004* [2.0] | 0.130±0.003* [2.0] |
| sonar | 2 | 0.005±0.001 [2.0] | 0.005±0.004 [2.0] | 0.005±0.004 [2.0] | 0.005±0.004 [2.0] | 0.000±0.000* [1.0] | 0.005±0.000 [2.0] |
| statlog | 7 | 0.605±0.003 [6.8] | 0.607±0.002* [6.9] | 0.607±0.002* [6.8] | 0.607±0.002* [6.9] | 0.611±0.005* [6.4] | 0.603±0.001* [7.0] |
| wdbc | 2 | 0.614±0.011 [2.0] | 0.623±0.008* [2.0] | 0.623±0.008* [2.0] | 0.623±0.008* [2.0] | 0.000±0.000* [1.0] | 0.617±0.004 [2.0] |
| yeast | 10 | 0.097±0.026 [4.4] | 0.120±0.039 [3.8] | 0.117±0.039 [3.9] | 0.121±0.039 [3.8] | 0.000±0.000* [1.0] | 0.239±0.015* [9.9] |

`*` = Bonferroni-significant vs baseline over seeds (conservative stand-in for Holm).

Rule A decisions: {'zu_full_k': 115, 'some_bimodal': 11, 'no_merged_pair': 13, 'all_unimodal': 11}
A_sym decisions: {'equal_counts': 118, 'some_bimodal': 10, 'all_unimodal': 22}
