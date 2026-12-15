# Paper H: results of the KernelSHAP re-run with `l1_reg=False` (deviation 7)

**Status:** verdicts accepted by the author on 2026-12-14. The manuscript was rewritten from these
results on that date. The claim registry holds these results (PR #181); Zenodo 0.18.0
(10.5281/zenodo.25207271) holds both runs.

**Run:** 160/160 shards, 0 failed, 512,000 KernelSHAP rows, commit `1d6f458ca`, host `JonaAsusROG`,
2026-12-12 14:30 to 2026-12-13 17:12 (`experiments/exp_h/l1off/HOST.md`). Instances, test AUC and
model rows are equal to the first run. LIME rows are those of the first run.
**Analysis:** `scripts/paper_h_reanalysis.py`, output `outputs/analysis/paper_h/l1off/full/`. With the
first-run rows the script reproduces the first `hypothesis_summary.json` (`--selftest`).

## Verdicts

| Hypothesis | Capped run | Re-run (accepted 2026-12-14) | Main evidence |
|---|---|---|---|
| H1 | Saturation supported; ordering reversed | **Ordering not supported, and not reversed; saturation at 512 withdrawn** | See below |
| H2 | Supported; none at B >= 2p | **Supported; the safe multiple is 4p, not 2p; blowups also occur just above p** | 30,465 blowups; 0 of 284,000 at B >= 4p |
| H3 | Supported | **Supported for rank fidelity; not for magnitude error** | K = 500 takes 69.6% of compute |
| H4 | Not supported | **Partly supported: stability yes; a faster decline with p only at B = 2,048; error not testable** | KernelSHAP more stable on 16 of 16 datasets at B = 2,048 |
| H5 | Partly supported | **Unchanged**, with a third silent default found | Largest nMAE on exhaustive `phoneme` 8.3e-5 |

## Effect of the cap (K = 100, mean over datasets; default -> `l1_reg=False`)

| Model | B | Spearman | nMAE | Top-5 | Repeat stability |
|---|---:|---|---|---|---|
| RF | 128 | 0.699 -> 0.783 | 0.402 -> 2.522 | 0.709 -> 0.738 | 0.691 -> 0.718 |
| RF | 512 | 0.774 -> 0.935 | 0.300 -> 0.099 | 0.825 -> 0.927 | 0.867 -> 0.907 |
| RF | 2048 | 0.791 -> 0.967 | 0.274 -> 0.042 | 0.869 -> 0.966 | 0.941 -> 0.954 |
| XGB | 128 | 0.710 -> 0.798 | 0.324 -> 2.312 | 0.767 -> 0.794 | 0.708 -> 0.740 |
| XGB | 512 | 0.785 -> 0.943 | 0.232 -> 0.051 | 0.873 -> 0.963 | 0.879 -> 0.912 |
| XGB | 2048 | 0.799 -> 0.964 | 0.212 -> 0.021 | 0.904 -> 0.985 | 0.945 -> 0.943 |

The cap was a quality ceiling at large budgets, and it protected the estimate at small ones: below
about 2p the full regression is ill-conditioned and its error is larger than that of the capped call.

## H1: elbows

- **Relative criterion** (K = 100, grid elbow). RF: 1,024 for Spearman, Top-5, stability and inverse
  nMAE; 512 for Top-3. XGBoost: 512 for all five. Top-k and stability do not saturate earlier as a group.
- **Fits are poorer:** R2 0.79 to 0.92 (0.99 in the capped run), because the error rises near B = p.
  Fitted asymptotes are now 1.00 to 1.04, as expected of a consistent estimator. Values above 1 are
  not attainable, and several continuous-elbow intervals end at the 8,192 search bound.
- **Absolute criterion** (Spearman >= 0.95 and nMAE <= 0.10): 1,024 on the dataset-mean curve for both
  models and all four K. By dataset it is reached by B = 2,048 in 11 to 13 of 16. `adult` and
  `amazon_employee` never reach it.
- **LIME** does not reach it on the dataset-mean curve by 10,000 samples (10 of 16 datasets for RF, 6
  of 16 for XGBoost). Its reference is its own 50,000-sample anchor.

## H2: blowups (nMAE > 10)

| B / p | Blowups | Rate |
|---|---:|---:|
| < 0.25 | 294 / 16,000 | 1.84% |
| 0.25 to 0.5 | 3,068 / 36,000 | 8.52% |
| 0.5 to 1 | 13,665 / 52,000 | 26.28% |
| 1 to 2 | 13,387 / 60,000 | 22.31% |
| 2 to 4 | 51 / 64,000 | 0.08% |
| >= 4 | 0 / 284,000 | 0% |

- Dataset-level test: rate below p higher in 9 of 13 datasets, lower in 4; exact Wilcoxon P = 0.017;
  pooled difference 12.2 points, 95% interval 6.1 to 17.1.
- The rate peaks around B = p and is not confined to B < p: 44% of blowups are at B >= p.
- The 51 blowups between 2p and 4p are in `electricity`, `jm1` and `kc1`. No blowup occurs at B >= 512.
- shap solves the normal equations directly and falls back to least squares only when the solver reports
  an exactly singular matrix. Near-singular systems can give errors of any size, so the largest nMAE
  values are numerical artefacts and should not be reported as magnitudes.

## H3: K against B (reference: exact TreeSHAP at K = 500)

| K, B | Spearman | Top-5 | nMAE | Seconds |
|---|---:|---:|---:|---:|
| 10, 2048 | 0.816 | 0.684 | 0.422 | 0.159 |
| 50, 256 | 0.872 | 0.800 | 0.259 | 0.090 |
| 50, 512 | 0.894 | 0.815 | 0.227 | 0.153 |
| 100, 512 | 0.912 | 0.850 | 0.183 | 0.272 |
| 500, 512 | 0.937 | 0.947 | 0.079 | 1.208 |
| 500, 2048 | 0.966 | 0.976 | 0.033 | 4.613 |

- K = 10 at B = 2,048 is still dominated by K = 50 at B = 256.
- At B = 512, K = 50 and K = 100 keep 95.4% and 97.3% of the K = 500 Spearman value, 7.9 and 4.4 times
  faster. Their nMAE is 2.9 and 2.3 times larger, so "diminishing gains" holds for ranks only. The
  K = 500 rows share the reference background, which favours them.
- **Mean or median nMAE.** The analysis takes the median within each cell and the mean over datasets.
  Using the median over datasets changes nMAE-frontier membership at eight of the 32 settings, six of
  them below B = 512. The other two, K = 50 at B = 512 and K = 100 at B = 2,048, leave the frontier;
  K = 100 at B = 256 then has a lower error than K = 50 at B = 512 (0.179 against 0.202) at about the
  same time. The Spearman frontier is not affected.

## H4: stability against LIME

| Comparison | KernelSHAP higher | Median gap | Wilcoxon P | Gap against p (Spearman, P) |
|---|---:|---:|---:|---|
| B = 512 vs LIME 5,000 | 13 / 16 | 0.036 | 0.0006 | 0.32, 0.23 |
| B = 512 vs LIME 10,000 | 11 / 16 | 0.014 | 0.039 | 0.21, 0.43 |
| B = 2,048 vs LIME 5,000 | 16 / 16 | 0.079 | 0.00003 | 0.59, 0.017 |
| B = 2,048 vs LIME 10,000 | 16 / 16 | 0.043 | 0.00003 | 0.57, 0.020 |

- These four tests are post hoc and not corrected for multiplicity.
- The first report's finding that LIME is more stable on numeric tables no longer holds (means: LIME
  5,000 0.950, KernelSHAP 512 0.962).
- The feature-type split for LIME is unchanged. KernelSHAP at B = 512 now shows one too (0.962 numeric,
  0.842 mixed, P = 0.023), with the lowest values in the two widest tables, `adult` and `amazon_employee`.

## Statements of the first manuscript that no longer held (all removed 2026-12-14)

1. "Rank fidelity saturated at 512 coalitions."
2. The H1 ordering "was reversed".
3. No blowups at B >= 2p, and the `nsamples >= 2p` floor. The data support 4p.
4. KernelSHAP default `max(2p, 512)`. B = 1,024 meets the absolute criterion on average, not on the
   widest tables.
5. H4 "not supported", and LIME more stable than KernelSHAP on numeric tables.
6. The exhaustive low-p check as a sufficient safeguard: at p = 5 it cannot detect the 10-feature cap.
