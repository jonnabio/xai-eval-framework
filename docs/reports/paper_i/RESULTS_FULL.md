# Paper I (RI-002 / G3): WP5 Full Confirmatory Results

**Date:** 2026-12-30  
**Branch:** `paper/i-wp5-full`  
**Prespecification commit:** `030db449e` (merged on `main` at `fca3bc473`, PR #216)  
**Deviation 1 commit:** `d5790324a` (PI-approved 2026-12-29; timing update 2026-12-30)  
**Analysis artifacts:** `outputs/analysis/paper_i/full/full_summary.json`, `outputs/analysis/paper_i/full/full_cells.csv`  
**Host & checksums:** `experiments/exp_i/full/HOST.md`, `experiments/exp_i/full/NPZ_SHA256_MANIFEST.csv`

*This document reports exact WP5 outputs as produced by `scripts/paper_i_analyze.py --stage full`. No interpretation beyond the prespecified plan is added; nothing has been entered into any manuscript, thesis, or `pub/claim_registry.toml` (WP6 awaits separate PI approval).*

---

## 1. Run Facts, Timing vs Pilot Projection, and Deviation 1

- **Completion:** **64 / 64 shards `done`**, **0 `failed`** after Deviation 1 rerun (`60` shards from main run on commit `fca3bc4734a6`, `4` rerun shards on commit `d5790324a931`).
- **Convergence warnings:** **0** across all **1,280** fitted models (`16 datasets × (5 LR + 25 RF + 25 XGB + 25 MLP)`).
- **Actual run time vs pilot projection (`16–35 h` at `--jobs 7`; 4-day / 96 h ceiling):**
  - Main run (`2026-12-29T00:19:13Z` to `2026-12-30T13:42:46Z`): **37.39 h** (`134,613 s`).
  - Rerun of 4 shards (`2026-12-30T13:47:23Z` to `2026-12-30T21:46:31Z`): **7.99 h** (`28,748 s`).
  - **Combined active wall time:** **45.38 h** (`1.89 days`; total elapsed span including the 4 m 37 s Deviation 1 commit pause: **45.45 h**; cumulative single-core shard CPU time: **249.05 CPU-h**).
  - **Comparison to pilot projection:** actual active wall time (**45.4 h**) was ~10 h above the pilot projection upper bound (`16–35 h`), driven mainly by wide/large-tree RF shards (`amazon_employee/rf` `33.93 h`, `adult/rf` `23.41 h`, `bank_marketing/rf` `15.77 h`, `credit_default/rf` `12.62 h`) and the rerun of `electricity/rf` (`7.98 h`), while staying well within the prespecified **4-day (96 h) ceiling** (47% of ceiling).
  - Analysis runtime (`paper_i_analyze.py --stage full`): `1 h 26 m 39 s`.
- **Seed deviation (Deviation 1; `ANALYSIS_PLAN.md`):** Three shards (`ozone_level/mlp`, `pc4/xgb`, `phoneme/xgb`) failed the original shard-wide 31-bit uniqueness check in the main run (each 15,000 calls vs 14,999 unique), and `electricity/rf` was stopped early after `compas/rf` finished per PI decision (2026-12-30) because it carried the fourth pre-audited cross-group coincidence and would have failed after ~10 more hours. All four coincidences occurred across distinct `(explainer, instance)` groups; zero within-`(explainer, instance)` duplicates exist in any of the 64 shards. Commit `d5790324a` narrowed the check to per-`(explainer, instance)` uniqueness across `(s, r, repeat)` without changing `explainer_seed_for`, and all four shards passed on rerun with their single cross-group coincidence logged in `meta.json` (`explainer_seed_coincidences`).
- **Clarification on `"explainer_seeds_unique": true` in `meta.json`:** For the **60 main-run shards** (`fca3bc4734a6`), this flag means **unique across the whole shard**. For the **4 rerun shards** (`d5790324a931`), it means **unique within each `(explainer, instance)` group** (each recording `count = 1` cross-group coincidence in `explainer_seed_coincidences`).
- **`phoneme` ($p = 5$) KernelSHAP exactness (documented in `ANALYSIS_PLAN.md` Sec. 5–6):** KernelSHAP enumerates all $2^5 = 32$ coalitions at `nsamples = 4096`; its `repeat_share` on `phoneme` is `0` to floating-point precision ($\le 1.02 \times 10^{-30}$ across all 4 families). Reported, not changed.
- **LIME budget shortfall (documented in `ANALYSIS_PLAN.md` Sec. 6):** LIME ran at `num_samples = 10000` (largest pilot grid value; median between-repeat top-$k$ Jaccard across 16 datasets was `0.9556` for LR, `0.8762` for RF, `0.8525` for XGB, `0.8657` for MLP).
- **Zero-variance instances excluded (Sec. 5 rule):** Across all 160 `(dataset, family, explainer)` cells × 100 instances = 16,000 cell-instances, **12** instances (`0.075%`, max 1 per cell) had zero total variance across all features and were excluded from their cell's dataset median (`n_excluded_zero_var_instances` logged in `full_cells.csv`).
- **Storage & checksums:** The 64 `shard.npz` files total **254.31 MiB** (`266,666,851` bytes, > 50 MiB); they are retained locally on `JonaAsusROG` and not committed to git. Every `.npz` path, byte size, and SHA-256 hash is committed in `experiments/exp_i/full/NPZ_SHA256_MANIFEST.csv`.

---

## 2. Primary Confirmatory Results (H1–H4, All `n = 16` Datasets)

Decision threshold: $\alpha = 0.05$ after Holm adjustment (H1, H2, H4 pairwise); count rule $\ge 8/16$ datasets below $\tau = 0.8$ (H3). All values are verbatim from `outputs/analysis/paper_i/full/full_summary.json`.

### 2.1 H1 — Retraining Share Exceeds Repeat Share (`retraining_share − repeat_share > 0`)

Exact Wilcoxon signed-rank test over `n = 16` datasets, **one-sided (`greater`)**, Holm adjustment over `2 × 4 = 8` tests:

| Explainer | Family | `n` (`n_nonzero`) | Median Diff | Statistic ($W$) | Raw $p$ | Holm $p$ | Decision ($\alpha = 0.05$) |
| --- | --- | :---: | ---: | ---: | ---: | ---: | --- |
| `kernelshap` | `lr` | 16 (16) | `0.985213` | `136.0` | `1.5259e-05` | `1.2207e-04` | **Supported** |
| `kernelshap` | `rf` | 16 (16) | `0.973177` | `136.0` | `1.5259e-05` | `1.2207e-04` | **Supported** |
| `kernelshap` | `xgb` | 16 (16) | `0.995880` | `136.0` | `1.5259e-05` | `1.2207e-04` | **Supported** |
| `kernelshap` | `mlp` | 16 (16) | `0.956979` | `136.0` | `1.5259e-05` | `1.2207e-04` | **Supported** |
| `lime` | `lr` | 16 (16) | `0.958471` | `136.0` | `1.5259e-05` | `1.2207e-04` | **Supported** |
| `lime` | `rf` | 16 (16) | `0.722103` | `133.0` | `7.6294e-05` | `1.5259e-04` | **Supported** |
| `lime` | `xgb` | 16 (16) | `0.759425` | `132.0` | `1.0681e-04` | `1.5259e-04` | **Supported** |
| `lime` | `mlp` | 16 (16) | `0.903333` | `136.0` | `1.5259e-05` | `1.2207e-04` | **Supported** |

**H1 outcome:** **8 / 8** tests reject the null ($p_{\text{Holm}} \le 0.000153$).

### 2.2 H2 — Bootstrap Share Exceeds Seed Share (`bootstrap_share − seed_share > 0`)

Exact Wilcoxon signed-rank test over `n = 16` datasets, **one-sided (`greater`)**, Holm adjustment over `3` tests:

| Family | Explainer | `n` (`n_nonzero`) | Median Diff | Statistic ($W$) | Raw $p$ | Holm $p$ | Decision ($\alpha = 0.05$) |
| --- | --- | :---: | ---: | ---: | ---: | ---: | --- |
| `rf` | `treeshap` | 16 (16) | `0.434790` | `136.0` | `1.5259e-05` | `4.5776e-05` | **Supported** |
| `xgb` | `treeshap` | 16 (16) | `0.545572` | `136.0` | `1.5259e-05` | `4.5776e-05` | **Supported** |
| `mlp` | `kernelshap` | 16 (16) | `0.320332` | `125.0` | `8.3923e-04` | `8.3923e-04` | **Supported** |

**H2 outcome:** **3 / 3** tests reject the null ($p_{\text{Holm}} \le 0.000839$).

### 2.3 H3 — Exact TreeSHAP Between-Retraining Top-$k$ Jaccard Below $\tau = 0.8$

Count rule against $\tau = 0.8$ ($\ge 8 / 16$ datasets; no sidedness), with 2,000-resample dataset-level bootstrap 95% CI:

| Family | Explainer | $\tau$ | Datasets Below $\tau$ | Share Below $\tau$ | Median Across Datasets | 95% Bootstrap CI | Meets $\ge 1/2$ Rule? |
| --- | --- | ---: | :---: | ---: | ---: | --- | --- |
| `rf` | `treeshap` | 0.8 | **15 / 16** (`phoneme` = `0.8133`) | `93.75%` | `0.528522` | `[0.501958, 0.654060]` | **Supported (`True`)** |
| `xgb` | `treeshap` | 0.8 | **16 / 16** | `100.00%` | `0.511971` | `[0.452679, 0.691964]` | **Supported (`True`)** |

**H3 outcome:** **Both RF (15/16) and XGBoost (16/16)** meet the prespecified threshold.

### 2.4 H4 — Model Family Differences on KernelSHAP Between-Retraining Top-$k$ Jaccard

**Two-sided** Friedman test across `RF`, `XGB`, `MLP` over `n = 16` datasets, followed by **two-sided** exact paired Wilcoxon signed-rank tests with Holm adjustment over 3 pairs:

- **Omnibus Friedman test:** `n = 16`, $\chi^2_F = 7.8750$, **$p = 0.019497$** (**Supported** at $\alpha = 0.05$).

| Pair (`f1 − f2`) | `n` (`n_nonzero`) | Median Diff | Statistic ($W$) | Raw $p$ (two-sided) | Holm $p$ | Decision ($\alpha = 0.05$) |
| --- | :---: | ---: | ---: | ---: | ---: | --- |
| `rf_vs_xgb` | 16 (16) | `+0.010143` | `58.0` | `0.632172` | `0.632172` | Not significant |
| `rf_vs_mlp` | 16 (16) | `+0.064193` | `15.0` | `0.004181` | `0.012543` | **Significant (`RF > MLP`)** |
| `xgb_vs_mlp` | 16 (16) | `+0.052601` | `25.0` | `0.024963` | `0.049927` | **Significant (`XGB > MLP`)** |

**H4 outcome:** Omnibus Friedman test rejects equality ($p = 0.0195$); pairwise Holm tests detect `RF > MLP` ($p_{\text{Holm}} = 0.0125$) and `XGB > MLP` ($p_{\text{Holm}} = 0.0499$), while `RF vs XGB` does not differ ($p_{\text{Holm}} = 0.6322$).

---

## 3. Descriptive Variance Shares and Pairwise Agreement (Median Across 16 Datasets)

| Explainer | Family | `seed` | `bootstrap` | `seed×boot` | `repeat` | `retraining` | Retr. Jaccard | Retr. Spearman | Retr. Sign | Repeat Jaccard | Repeat Spearman | Repeat Sign | Between-Inst. Var (w) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `treeshap` | `rf` | 0.0365 | 0.4900 | 0.4669 | 0.0000 | 1.0000 | 0.5285 | 0.7492 | 0.9821 | — | — | — | 0.0077 |
| `treeshap` | `xgb` | 0.0342 | 0.5857 | 0.3546 | 0.0000 | 1.0000 | 0.5120 | 0.7411 | 0.9544 | — | — | — | 0.0156 |
| `kernelshap` | `lr` | 0.0000 | 0.9926 | 0.0000 | 0.0074 | 0.9926 | 0.5479 | 0.8358 | 0.9873 | 1.0000 | 0.9966 | 1.0000 | 0.0068 |
| `kernelshap` | `rf` | 0.0360 | 0.4727 | 0.4458 | 0.0134 | 0.9866 | 0.5273 | 0.7311 | 0.9829 | 0.9556 | 0.9868 | 1.0000 | 0.0077 |
| `kernelshap` | `xgb` | 0.0341 | 0.5848 | 0.3531 | 0.0021 | 0.9979 | 0.5135 | 0.7342 | 0.9548 | 0.9911 | 0.9958 | 1.0000 | 0.0156 |
| `kernelshap` | `mlp` | 0.1343 | 0.4433 | 0.3059 | 0.0215 | 0.9785 | 0.4871 | 0.6699 | 0.9049 | 0.9346 | 0.9866 | 1.0000 | 0.0039 |
| `lime` | `lr` | 0.0000 | 0.9792 | 0.0000 | 0.0208 | 0.9792 | 0.5397 | 0.8352 | 0.9932 | 0.9556 | 0.9926 | 1.0000 | 0.0059 |
| `lime` | `rf` | 0.0350 | 0.4547 | 0.3394 | 0.1389 | 0.8611 | 0.6547 | 0.8477 | 0.9951 | 0.8762 | 0.9614 | 1.0000 | 0.0090 |
| `lime` | `xgb` | 0.0397 | 0.5595 | 0.2537 | 0.1203 | 0.8797 | 0.5879 | 0.6496 | 0.9572 | 0.8525 | 0.8983 | 1.0000 | 0.0130 |
| `lime` | `mlp` | 0.1519 | 0.3924 | 0.1917 | 0.0483 | 0.9517 | 0.5205 | 0.6816 | 0.9209 | 0.8657 | 0.9751 | 1.0000 | 0.0033 |

---

## 4. AUC Tolerance Flags (`epsilon = 0.01`) and Within-Tolerance Sensitivity Analysis

### 4.1 Per-Dataset and Per-Family Models Within `±0.01` of Grid Median Test AUC

Across all 64 grids: **1,052 / 1,280 models (82.2%)** are within `±0.01` of their grid median, and **32 / 64 grids** have every model within tolerance (`lr`: 12/16, `xgb`: 9/16, `rf`: 6/16, `mlp`: 5/16).

| Dataset | $p$ | $k$ | `lr` (of 5) | `rf` (of 25) | `xgb` (of 25) | `mlp` (of 25) | `lr` AUC (spread) | `rf` AUC (spread) | `xgb` AUC (spread) | `mlp` AUC (spread) |
| --- | ---: | ---: | :---: | :---: | :---: | :---: | --- | --- | --- | --- |
| `adult` | 84 | 5 | **5/5** | **25/25** | **25/25** | **25/25** | 0.9078 (0.0008) | 0.9000 (0.0044) | 0.9267 (0.0018) | 0.8805 (0.0113) |
| `amazon_employee` | 180 | 5 | **5/5** | 15/25 | **25/25** | 18/25 | 0.7303 (0.0106) | 0.7678 (0.0283) | 0.7412 (0.0137) | 0.7747 (0.0213) |
| `bank_marketing` | 51 | 5 | **5/5** | **25/25** | **25/25** | 24/25 | 0.9075 (0.0027) | 0.9247 (0.0067) | 0.9306 (0.0029) | 0.8835 (0.0196) |
| `churn` | 33 | 5 | **5/5** | 22/25 | **25/25** | 24/25 | 0.8657 (0.0122) | 0.9165 (0.0224) | 0.9237 (0.0166) | 0.9081 (0.0186) |
| `compas` | 19 | 5 | **5/5** | 17/25 | 24/25 | **25/25** | 0.7347 (0.0080) | 0.6530 (0.0348) | 0.7274 (0.0134) | 0.7262 (0.0134) |
| `credit_default` | 23 | 5 | **5/5** | 22/25 | **25/25** | 20/25 | 0.7189 (0.0072) | 0.7523 (0.0211) | 0.7777 (0.0063) | 0.7377 (0.0298) |
| `electricity` | 14 | 5 | **5/5** | **25/25** | **25/25** | **25/25** | 0.8239 (0.0036) | 0.9625 (0.0027) | 0.9227 (0.0060) | 0.8988 (0.0088) |
| `german_credit` | 61 | 5 | 4/5 | 10/25 | 5/25 | 10/25 | 0.7967 (0.0420) | 0.7916 (0.1092) | 0.8006 (0.0819) | 0.7623 (0.0823) |
| `jm1` | 21 | 5 | **5/5** | 20/25 | **25/25** | 14/25 | 0.7014 (0.0057) | 0.7289 (0.0250) | 0.7343 (0.0122) | 0.6844 (0.0395) |
| `kc1` | 21 | 5 | **5/5** | 15/25 | 11/25 | 12/25 | 0.7750 (0.0140) | 0.8145 (0.0456) | 0.8094 (0.0344) | 0.7692 (0.0628) |
| `magic_telescope` | 10 | 5 | **5/5** | **25/25** | **25/25** | **25/25** | 0.8448 (0.0018) | 0.9431 (0.0055) | 0.9373 (0.0077) | 0.9383 (0.0078) |
| `ozone_level` | 72 | 5 | **5/5** | 17/25 | 19/25 | 14/25 | 0.8886 (0.0172) | 0.9232 (0.0430) | 0.9251 (0.0386) | 0.9087 (0.0366) |
| `pc3` | 37 | 5 | 2/5 | 16/25 | 10/25 | 11/25 | 0.7891 (0.0252) | 0.8037 (0.0914) | 0.8076 (0.0771) | 0.8128 (0.1022) |
| `pc4` | 37 | 5 | 4/5 | 19/25 | 23/25 | 22/25 | 0.9096 (0.0151) | 0.9489 (0.0354) | 0.9477 (0.0222) | 0.9143 (0.0245) |
| `phoneme` | 5 | 2 | **5/5** | **25/25** | **25/25** | **25/25** | 0.8063 (0.0018) | 0.9551 (0.0068) | 0.9355 (0.0059) | 0.9301 (0.0151) |
| `qsar_biodeg` | 41 | 5 | 4/5 | **25/25** | 23/25 | 21/25 | 0.9176 (0.0288) | 0.9372 (0.0149) | 0.9369 (0.0220) | 0.9301 (0.0269) |

### 4.2 Sensitivity Analysis Results (Grids Where 100% of Models Are Within `±0.01`)

| Hypothesis | Arm / Comparison | Datasets Kept (`n`) | Effect / Count | Statistic | Raw $p$ | Holm $p$ |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| **H1** | `kernelshap / lr` | **12** | `median_diff = +0.9865` | `78.0` | `0.000244` | `0.001953` |
| **H1** | `kernelshap / rf` | **6** | `median_diff = +0.9654` | `21.0` | `0.015625` | `0.068359` |
| **H1** | `kernelshap / xgb` | **9** | `median_diff = +0.9952` | `45.0` | `0.001953` | `0.011719` |
| **H1** | `kernelshap / mlp` | **5** | `median_diff = +0.9978` | `15.0` | `0.031250` | `0.093750` |
| **H1** | `lime / lr` | **12** | `median_diff = +0.9161` | `78.0` | `0.000244` | `0.001953` |
| **H1** | `lime / rf` | **6** | `median_diff = +0.5593` | `20.0` | `0.031250` | `0.093750` |
| **H1** | `lime / xgb` | **9** | `median_diff = +0.6612` | `41.0` | `0.013672` | `0.068359` |
| **H1** | `lime / mlp` | **5** | `median_diff = +0.9041` | `15.0` | `0.031250` | `0.093750` |
| **H2** | `treeshap / rf` | **6** | `median_diff = +0.4242` | `21.0` | `0.015625` | `0.031250` |
| **H2** | `treeshap / xgb` | **9** | `median_diff = +0.4906` | `45.0` | `0.001953` | `0.005859` |
| **H2** | `kernelshap / mlp` | **5** | `median_diff = +0.0681` | `11.0` | `0.218750` | `0.218750` |
| **H3** | `treeshap / rf` | **6** | **5 / 6 (`83.3%`)** < 0.8; med `0.7834` (CI `[0.5403, 0.8031]`) | — | — | `meets_half_rule = True` |
| **H3** | `treeshap / xgb` | **9** | **9 / 9 (`100.0%`)** < 0.8; med `0.6920` (CI `[0.4817, 0.7712]`) | — | — | `meets_half_rule = True` |
| **H4** | Friedman (`rf, xgb, mlp`) | **4** (`adult`, `electricity`, `magic_telescope`, `phoneme`) | — | `6.500` | `0.038774` | — |
| **H4** | `rf_vs_xgb` | **4** | `median_diff = +0.0344` | `2.0` | `0.375000` | `0.375000` |
| **H4** | `rf_vs_mlp` | **4** | `median_diff = +0.1764` | `0.0` | `0.125000` | `0.375000` |
| **H4** | `xgb_vs_mlp` | **4** | `median_diff = +0.1081` | `0.0` | `0.125000` | `0.375000` |

*Sample-size note:* Exact one-sided Wilcoxon minimum attainable $p$-values are $2^{-5} = 0.03125$ (`n = 5`) and $2^{-6} = 0.015625$ (`n = 6`), which cannot reach $p_{\text{Holm}} < 0.05$ across 8 tests; exact two-sided Wilcoxon minimum attainable $p$ for `n = 4` is $2 \cdot 2^{-4} = 0.125$.

---

## 5. Exploratory Secondary Measures (All Labelled **Exploratory**, Closed at Prespecification)

### 5.1 Prediction-Consensus Stratification (**Exploratory**, Threshold 0.5; Never True-Label Correctness)

Median across the 16 datasets:

| Explainer | Family | Median Consensus Inst. | Median Non-Consensus Inst. | Consensus Median Jaccard | Non-Consensus Median Jaccard |
| --- | --- | ---: | ---: | ---: | ---: |
| `treeshap` | `rf` | 85.5 | 14.5 | `0.5377` | `0.5559` |
| `treeshap` | `xgb` | 88.0 | 12.0 | `0.5213` | `0.5783` |
| `kernelshap` | `lr` | 96.0 | 4.0 | `0.5446` | `0.5837` |
| `kernelshap` | `rf` | 85.5 | 14.5 | `0.5359` | `0.5518` |
| `kernelshap` | `xgb` | 88.0 | 12.0 | `0.5237` | `0.5848` |
| `kernelshap` | `mlp` | 82.0 | 18.0 | `0.5240` | `0.4404` |
| `lime` | `lr` | 96.0 | 4.0 | `0.5373` | `0.5825` |
| `lime` | `rf` | 85.5 | 14.5 | `0.6456` | `0.7015` |
| `lime` | `xgb` | 88.0 | 12.0 | `0.5794` | `0.6213` |
| `lime` | `mlp` | 82.0 | 18.0 | `0.5374` | `0.5086` |

### 5.2 Global Importance Stability and Global ANOVA (**Exploratory**)

Median across the 16 datasets (same L1-normalised ANOVA and zero-variance/weight rules):

| Explainer | Family | Global Median Spearman | Global `seed` | Global `bootstrap` | Global `repeat` | Global `retraining` |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `treeshap` | `rf` | `0.8972` | `0.0685` | `0.5564` | `0.0000` | `1.0000` |
| `treeshap` | `xgb` | `0.8026` | `0.0582` | `0.6431` | `0.0000` | `1.0000` |
| `kernelshap` | `lr` | `0.7869` | `0.0000` | `0.9997` | `0.0003` | `0.9997` |
| `kernelshap` | `rf` | `0.8970` | `0.0682` | `0.5580` | `0.0024` | `0.9976` |
| `kernelshap` | `xgb` | `0.8230` | `0.0583` | `0.6432` | `0.0001` | `0.9999` |
| `kernelshap` | `mlp` | `0.8046` | `0.1132` | `0.4703` | `0.0010` | `0.9990` |
| `lime` | `lr` | `0.7813` | `0.0000` | `0.9993` | `0.0007` | `0.9993` |
| `lime` | `rf` | `0.8791` | `0.0410` | `0.4867` | `0.0070` | `0.9930` |
| `lime` | `xgb` | `0.8396` | `0.0380` | `0.6080` | `0.0101` | `0.9899` |
| `lime` | `mlp` | `0.6158` | `0.1365` | `0.4102` | `0.0017` | `0.9983` |

### 5.3 Cross-Dataset Spearman Correlations (**Exploratory**, `n = 16` Datasets, Unadjusted $p$)

| Family | Explainer | `auc_spread` vs Retr. Jaccard ($\rho$, $p$) | `encoded_p` vs Retr. Jaccard ($\rho$, $p$) | Collinearity `median |r|` vs `seed` ($\rho$, $p$) | Collinearity `max |r|` vs `seed` ($\rho$, $p$) | Collinearity `cond` vs `seed` ($\rho$, $p$) |
| --- | --- | --- | --- | --- | --- | --- |
| `lr` | `kernelshap` | `-0.8021` (`0.00019`) | `-0.3287` (`0.2139`) | — (`seed=0`) | — (`seed=0`) | — (`seed=0`) |
| `lr` | `lime` | `-0.7246` (`0.00150`) | `-0.2883` (`0.2788`) | — (`seed=0`) | — (`seed=0`) | — (`seed=0`) |
| `rf` | `treeshap` | `-0.7588` (`0.00065`) | `-0.2975` (`0.2631`) | `-0.1147` (`0.6723`) | `+0.0299` (`0.9126`) | `-0.0765` (`0.7783`) |
| `rf` | `kernelshap` | `-0.7176` (`0.00175`) | `-0.2533` (`0.3438`) | `-0.0765` (`0.7783`) | `+0.0239` (`0.9300`) | `-0.0676` (`0.8034`) |
| `rf` | `lime` | `-0.6471` (`0.00674`) | `+0.0088` (`0.9741`) | `-0.1029` (`0.7044`) | `+0.0627` (`0.8176`) | `-0.0971` (`0.7207`) |
| `xgb` | `treeshap` | `-0.7588` (`0.00065`) | `-0.2901` (`0.2757`) | `-0.3765` (`0.1506`) | `+0.0209` (`0.9388`) | `-0.0206` (`0.9397`) |
| `xgb` | `kernelshap` | `-0.7353` (`0.00117`) | `-0.2784` (`0.2965`) | `-0.3618` (`0.1686`) | `-0.0179` (`0.9475`) | `-0.0529` (`0.8456`) |
| `xgb` | `lime` | `-0.6147` (`0.01128`) | `-0.1532` (`0.5712`) | `-0.1353` (`0.6174`) | `+0.2418` (`0.3669`) | `+0.0676` (`0.8034`) |
| `mlp` | `kernelshap` | `-0.7324` (`0.00125`) | `-0.2297` (`0.3920`) | `-0.5059` (`0.0456`) | `+0.6359` (`0.0081`) | `+0.6118` (`0.0118`) |
| `mlp` | `lime` | `-0.7088` (`0.00211`) | `-0.1090` (`0.6879`) | `-0.0206` (`0.9397`) | `+0.1821` (`0.4997`) | `+0.1294` (`0.6329`) |
