# Paper I (RI-002 / G3): WP3 Pilot Report

**Date:** 2026-12-28  
**Branch / Commit:** `paper/i-wp3-pilot` (code commit `db1430ff4ac6`, PR #207 merged on `main`)  
**PI Approval:** 2026-12-28  
**Status:** WP3 complete. **Pilot values are for setting explainer budgets and verifying runtime/semantics only; they never enter the confirmatory analysis or any manuscript.** `ANALYSIS_PLAN.md` was not modified in WP3 (locking the budgets and prespecification belong to WP4).

---

## 1. Host, Software Versions, and Run Log

Mirrored in `experiments/exp_i/pilot/HOST.md` (following Paper H's `HOST.md` convention):

- **Host:** `JonaAsusROG` (ASUS TUF Gaming A15 FA506IH; AC mains power confirmed, 100% battery; no other heavy workload running)
- **OS:** `Windows-10-10.0.26300-SP0`
- **CPU / RAM:** AMD Ryzen 5 4600H with Radeon Graphics (6 physical cores / 12 logical processors); 31.4 GiB RAM
- **Environment:** Python `3.11.11`, NumPy `2.2.6`, SciPy `1.16.3`, scikit-learn `1.7.1`, XGBoost `3.1.2`, SHAP `0.50.0`, LIME `0.2.0.1`
- **Command:** `.venv\Scripts\python.exe scripts/paper_i_run.py --stage pilot --jobs 7` (all BLAS/OpenMP threads pinned to `1` per worker)
- **Start / End:** `2026-12-28T15:52:43Z` to `2026-12-28T16:21:14Z` (`09:52:43` to `10:21:14` UTC-6)
- **Wall-clock duration:** **1,705.42 s (28 min 25 s)** — 8/8 shards succeeded on the first attempt, **0 failures**, **0 convergence warnings**, **100% unique explainer seeds** across every shard (`240` seeds for LR/MLP, `250` for RF/XGB including semantics check)
- **Storage:** All pilot outputs live strictly under `experiments/exp_i/pilot/` (plus `experiments/exp_i/heartbeat_pilot.json`). The 8 shard `.npz` files total **815,008 bytes (0.78 MiB)** — well below the 50 MiB limit — so shard `.npz`, metadata, and summaries are committed together.
- **Analysis command:** `.venv\Scripts\python.exe scripts/paper_i_analyze.py --stage pilot --out-dir experiments/exp_i/pilot/analysis` → `experiments/exp_i/pilot/analysis/pilot_summary.json`.

---

## 2. Timing Per Dataset, Family, and Explainer

### 2.1 Shard-Level Wall Time (full 5×5 grid fit, exact TreeSHAP on 10 instances, semantics check, and 4-budget sweeps)

| Dataset | Family | Models (`S_eff × R`) | Fit (s) | TreeSHAP (s) | Semantics Check (s) | KS Sweep Total (s) | LIME Sweep Total (s) | Shard Total Wall (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `phoneme` ($p=5, k=2$) | `lr` | 5 | 0.016 | — | — | 0.406 | 6.140 | **7.03** |
| `phoneme` ($p=5, k=2$) | `rf` | 25 | 23.185 | 13.609 | 0.484 | 5.485 | 10.656 | **54.56** |
| `phoneme` ($p=5, k=2$) | `xgb` | 25 | 3.813 | 1.313 | 0.109 | 1.234 | 6.546 | **13.67** |
| `phoneme` ($p=5, k=2$) | `mlp` | 25 | 182.751 | — | — | 0.578 | 4.798 | **188.59** |
| `adult` ($p=84, k=5$) | `lr` | 5 | 4.249 | — | — | 22.571 | 6.970 | **37.58** |
| `adult` ($p=84, k=5$) | `rf` | 25 | 179.093 | 47.611 | 21.704 | 259.438 | 13.326 | **530.53** |
| `adult` ($p=84, k=5$) | `xgb` | 25 | 34.375 | 0.984 | 7.625 | 79.767 | 7.344 | **135.25** |
| `adult` ($p=84, k=5$) | `mlp` | 25 | 1,648.387 | — | — | 33.046 | 5.202 | **1,689.62** |

*Note:* Total pilot wall time (1,705.42 s) was dominated by the single `adult/mlp` shard (1,689.62 s, of which 1,648.39 s was fitting 25 MLPs on 39,073 × 84 training rows); all other 7 shards completed in parallel during the first 9 minutes.

### 2.2 Measured Seconds Per Explanation (30 calls per cell: 10 instances × `J = 3` repeats)

| Dataset | Family | KS 512 | KS 1024 | KS 2048 | KS 4096 | LIME 1000 | LIME 2500 | LIME 5000 | LIME 10000 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `phoneme` | `lr` | 0.0031 | 0.0042 | 0.0031 | 0.0031 | 0.0516 | 0.0453 | 0.0594 | 0.0484 |
| `phoneme` | `rf` | 0.0464 | 0.0474 | 0.0432 | 0.0459 | 0.0594 | 0.0703 | 0.0948 | 0.1307 |
| `phoneme` | `xgb` | 0.0104 | 0.0099 | 0.0104 | 0.0104 | 0.0375 | 0.0484 | 0.0599 | 0.0724 |
| `phoneme` | `mlp` | 0.0047 | 0.0047 | 0.0042 | 0.0057 | 0.0281 | 0.0338 | 0.0407 | 0.0573 |
| `adult` | `lr` | 0.0625 | 0.1140 | 0.1979 | 0.3780 | 0.0120 | 0.0318 | 0.0630 | 0.1255 |
| `adult` | `rf` | 0.5510 | 1.3573 | 2.2750 | 4.4646 | 0.0318 | 0.0666 | 0.1219 | 0.2239 |
| `adult` | `xgb` | 0.1885 | 0.3459 | 0.6886 | 1.4359 | 0.0167 | 0.0360 | 0.0677 | 0.1245 |
| `adult` | `mlp` | 0.0745 | 0.1453 | 0.2870 | 0.5947 | 0.0104 | 0.0271 | 0.0469 | 0.0891 |

---

## 3. Semantics Check Results (Exact TreeSHAP vs KernelSHAP at `nsamples = 2048`, Cell `(0, 0)`)

| Dataset | Family | Declared Output Space | `nsamples` | `max_abs_diff` | `nMAE` | Median Spearman | Wall (s) | Verdict |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `phoneme` ($p=5$) | `rf` | `probability` | 2048 | `0.000000` | `0.000000` | `1.000000` | 0.484 | **PASS (exact)** |
| `phoneme` ($p=5$) | `xgb` | `log_odds` | 2048 | `0.000000` | `0.000000` | `1.000000` | 0.109 | **PASS (exact)** |
| `adult` ($p=84$) | `rf` | `probability` | 2048 | `0.010606` | `0.166583` | `0.787239` | 21.704 | **PASS (same scale; MC tail noise at $p=84$)** |
| `adult` ($p=84$) | `xgb` | `log_odds` | 2048 | `0.004686` | `0.017678` | `0.930229` | 7.625 | **PASS (same scale)** |

On `phoneme` ($p = 5$, exhaustive over all $2^5 = 32$ coalitions), KernelSHAP matches exact interventional TreeSHAP to machine precision (`max_abs_diff = 0.0`) for both `rf` (`probability`) and `xgb` (`log_odds`), confirming the RCA-005 output-space contract. On `adult` ($p = 84$), `nsamples = 2048` is a finite Monte Carlo coalition sample; `max_abs_diff` is `0.0106` (probability) for `rf` and `0.0047` (log-odds) for `xgb`. The lower full-vector Spearman on `adult/rf` (`0.787`) comes from near-zero one-hot features whose small Monte Carlo residuals jitter ranks across the 84 columns; top-5 repeat Jaccard on `adult/rf` is already `1.000` from `nsamples = 1024` upward.

---

## 4. AUC Spread and Tolerance (`epsilon = 0.01` Around Grid Median)

| Dataset | Family | Median Test AUC | AUC Spread (`max − min`) | Within `±0.01` of Median | Convergence Warnings |
| --- | --- | ---: | ---: | ---: | ---: |
| `phoneme` | `lr` | 0.806258 | 0.001842 | **5 / 5** | 0 |
| `phoneme` | `rf` | 0.955070 | 0.006836 | **25 / 25** | 0 |
| `phoneme` | `xgb` | 0.935501 | 0.005871 | **25 / 25** | 0 |
| `phoneme` | `mlp` | 0.930137 | 0.015137 | **25 / 25** | 0 |
| `adult` | `lr` | 0.907784 | 0.000817 | **5 / 5** | 0 |
| `adult` | `rf` | 0.900039 | 0.004405 | **25 / 25** | 0 |
| `adult` | `xgb` | 0.926678 | 0.001797 | **25 / 25** | 0 |
| `adult` | `mlp` | 0.880461 | 0.011259 | **25 / 25** | 0 |

All **160 / 160** fitted models are within `epsilon = 0.01` of their grid median test AUC, with **0 convergence warnings**. Note that `phoneme/mlp` (`spread = 0.0151`) and `adult/mlp` (`spread = 0.0113`) have full `max − min` spreads slightly above `0.01`, yet every individual model lies within `±0.01` of the grid median.

---

## 5. Budget Sweep Table and Rule Selection

Metric: dataset median (over 10 instances) of the per-instance **mean** between-repeat top-$k$ Jaccard (`k = 2` on `phoneme`, `k = 5` on `adult`), across `J = 3` independent repeats on cell `(0, 0)`.  
PI rule (2026-12-27): smallest grid value at which **all four families** reach **0.9** on **both** pilot datasets within the 4-day (96 h) ceiling projected at **7 workers**; otherwise the largest grid value within the ceiling with shortfall reported.

### 5.1 KernelSHAP (`l1_reg = False`)

| `nsamples` | `phoneme` (`lr`/`rf`/`xgb`/`mlp`) | `adult/lr` | `adult/rf` | `adult/xgb` | `adult/mlp` | Min Across All 8 Cells | All 8 ≥ 0.9? | Automated 7-Worker Proj. (h) | Within 96 h? |
| ---: | :---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | :---: |
| 512 | `1.000 / 1.000 / 1.000 / 1.000` | 1.0000 | 0.8889 | 1.0000 | 0.7778 | 0.7778 | No | 1.79 | Yes |
| 1024 | `1.000 / 1.000 / 1.000 / 1.000` | 1.0000 | 1.0000 | 1.0000 | 0.8889 | 0.8889 | No | 3.86 | Yes |
| 2048 | `1.000 / 1.000 / 1.000 / 1.000` | 1.0000 | 1.0000 | 1.0000 | 0.8889 | 0.8889 | No | 6.68 | Yes |
| **4096** | `1.000 / 1.000 / 1.000 / 1.000` | **1.0000** | **1.0000** | **1.0000** | **1.0000** | **1.0000** | **Yes** | **13.22** | **Yes** |

- **Rule selection for KernelSHAP:** **`kernelshap_nsamples = 4096`** (`shortfall_below_target = False`). Every cell hits `1.0000` top-$k$ Jaccard; `adult/mlp` is the binding family (`0.8889` at `1024` and `2048`, rising to `1.0000` at `4096`).

### 5.2 LIME (`discretize_continuous = False`, `kernel_width = 3.0`, training-mean contributions)

| `num_samples` | `phoneme` (`lr`/`rf`/`xgb`/`mlp`) | `adult/lr` | `adult/rf` | `adult/xgb` | `adult/mlp` | Min Across All 8 Cells | All 8 ≥ 0.9? | Automated 7-Worker Proj. (h) | Within 96 h? |
| ---: | :---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | :---: |
| 1000 | `1.000 / 1.000 / 1.000 / 1.000` | 0.7778 | 1.0000 | 0.6270 | 0.6984 | 0.6270 | No | 0.47 | Yes |
| 2500 | `1.000 / 1.000 / 1.000 / 1.000` | 0.7778 | 0.7778 | 0.7778 | 0.7778 | 0.7778 | No | 0.68 | Yes |
| 5000 | `1.000 / 1.000 / 1.000 / 1.000` | 0.8889 | 0.7778 | 0.7778 | 0.7222 | 0.7222 | No | 1.06 | Yes |
| **10000** | `1.000 / 1.000 / 1.000 / 1.000` | **1.0000** | **0.7778** | **0.7778** | **0.7778** | **0.7778** | **No** | **1.66** | **Yes** |

- **Rule selection for LIME:** **`lime_num_samples = 10000`** with **`shortfall_below_target = True`** (largest grid value within the 4-day ceiling). On `adult`, `lr` reaches `1.0000` at `10000`, while `rf`, `xgb`, and `mlp` plateau at `0.7778` (consistent with Paper H's finding that LIME on `adult` does not reach 0.9 by 10,000 samples). Notice that `median_repeat_sign` is `1.0000` for every family and budget across both datasets.

---

## 6. Projected Full-Run Compute at 7 Workers vs 4-Day (96-Hour) Ceiling

Full run workload: 16 datasets × 80 models (`5 LR + 25 RF + 25 XGB + 25 MLP = 1,280` fits), 80,000 exact TreeSHAP explanations, 384,000 KernelSHAP explanations, and 384,000 LIME explanations at `--jobs 7`.

| Component | Automated Pilot Mean (`pilot_summary.json`, 7 jobs) | Family-Weighted & Width-Scaled 16-Dataset Est. (7 jobs) | Conservative `adult`-Rate Upper Bound (7 jobs) |
| --- | ---: | ---: | ---: |
| KernelSHAP (`nsamples = 4096`) | 13.22 h | 15.72 h | 31.29 h |
| LIME (`num_samples = 10000`) | 1.66 h | 1.74 h | 2.20 h |
| Model fitting (1,280 models) | — | ~0.66 h | 1.18 h |
| Exact TreeSHAP (80,000 calls) | — | ~0.16 h | 0.31 h |
| **Total projected wall time** | **~15.7 h (0.65 d)** | **~18.3 h (0.76 d)** | **~35.0 h (1.46 d)** |

All projections are comfortably inside the **96-hour (4-day) ceiling** (with a > 2.7× margin even under the conservative `adult`-rate upper bound).

---

## 7. Convergence Warnings and Unexpected / Notable Observations

1. **Convergence warnings:** **0** across all 160 models (`lr`, `rf`, `xgb`, `mlp` on both `phoneme` and `adult`).
2. **`phoneme` ($p = 5$) exactness (as documented in `ANALYSIS_PLAN.md`):** KernelSHAP enumerates all $2^5 = 32$ coalitions at every budget (`512` through `4096`), yielding constant runtime (~`0.003–0.047 s/exp`) and repeat Jaccard = `1.000` (repeat share = `0.0`). Reported, not changed.
3. **Single-shard tail straggler risk in the full run (`rf` on wide tables):** `adult/rf` at `nsamples = 4096` averaged `4.465 s/exp` — on 25 models × 100 instances × 3 repeats (`7,500` calls), the single shard `adult/rf` will take ~`9.3 hours` on one worker, and `amazon_employee/rf` ($p = 180$, 2.14× `adult`'s width) could take **~18–22 hours on a single worker**. Because the runner shards by `dataset × family`, launching the widest datasets first (or sorting shards descending by `encoded_p`) avoids idle workers at the tail of the run while keeping total wall time around ~20–26 hours.
4. **LIME `adult/rf` non-monotonicity at `1000` vs `2500–10000`:** On `adult/rf` (`n = 10` pilot instances), median repeat Jaccard happened to be `1.0` at `1000` and `0.7778` at `2500`/`5000`/`10000`, while full-vector Spearman rose monotonically (`0.445 → 0.463 → 0.510 → 0.550`). This is small-sample discreteness on 10 instances × 3 pairs (`0.7778 = (1 + 2/3 + 2/3)/3`, i.e., a single 5th-place feature swap on 2 of 3 pairs) and confirms why `10000` is the right budget with shortfall documented.
5. **Collinearity diagnostic on `adult`:** One-hot encoding with `OneHotEncoder(max_categories=20)` creates linearly dependent dummy groups per categorical variable (`condition_number ≈ 4.47 × 10^15`, `max_abs_spearman_r ≈ 1.0`). This is an expected property of un-dropped one-hot columns and will be noted when interpreting Exploratory Secondary 6(c) (collinearity vs seed share) in WP5.
