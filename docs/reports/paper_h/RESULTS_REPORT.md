# Paper H (RI-006 / G2) — Confirmatory Results Report

> **Superseded for KernelSHAP (2026-12-14).** This report describes the first run, in which `shap` kept at most
> 10 features per KernelSHAP explanation (ANALYSIS_PLAN.md, deviation 7). The results and verdicts in force are in
> [RESULTS_L1OFF_2026-12-13.md](RESULTS_L1OFF_2026-12-13.md). The budget rules of section 3 (2p, 512) are withdrawn.
> Kept as the record of the library-default arm.

**Working title:** *How Many Samples Are Enough? Compute Budget Against Explanation Quality in Post-Hoc Tabular Explainability*  
**Venue:** *Journal of Computer Sciences Institute* (JCSI, ISSN 2544-0764; see [VENUE_JCSI.md](VENUE_JCSI.md))  
**Prespecified plan:** [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md) v1.2 (committed at `acf5a27bc` prior to shard 1; an internal prespecification, not an external registry)  
**Revised:** 2026-12-08 after the ACE review: verdicts against the hypotheses as prespecified; H2 tested with the dataset as unit; the feature-type split labelled post hoc; no LIME-against-KernelSHAP error comparison (the two errors have different references).  
**Confirmatory run:** `160 / 160` shards completed, `0` failed, `640,000` raw explanations (`16` OpenML datasets × `2` tree ensembles × `5` seeds × `100` stratified held-out test instances), `173.42` core-hours (`$0` API cost).  
**Provenance artifacts:**
- Raw compressed shards: `experiments/exp_h/full/**/*.jsonl.gz` + `*.done` (`320` files, `20.14 MB`, stamped with commit `acf5a27bc`)
- Aggregated tables & tests: `outputs/analysis/paper_h/full/` (`budget_curves_by_cell.csv`, `budget_curves_summary.csv`, `elbow_estimates.csv`, `h1_multimetric_elbows.csv`, `h2_underdetermined_blowups.csv`, `h3_pareto_frontier.csv`, `h4_feature_type_split.csv`, `h5_exactness_verification.csv`, `hypothesis_summary.json`, `summary.json`)
- Figures & JCSI alt-text: `docs/reports/paper_h/figures/` (`fig1_h1_saturation_elbows`, `fig2_h2_underdetermined_cliff`, `fig3_h3_pareto_frontier`, `fig4_h4_feature_type_split` in PDF/SVG/PNG + `ALT_TEXT.md`)

---

## 1. Verdicts against the prespecified hypotheses (H1–H5)

| Hypothesis (as prespecified in ANALYSIS_PLAN v1.2) | Verdict | Evidence |
|---|---|---|
| **H1** Power-law saturation; elbows *earlier* for top-k overlap and repeat stability than for Spearman and nMAE | **Saturation supported; ordering not supported (reversed)** | Fits $R^2 = 0.9907$–$0.9984$ (KernelSHAP), $0.9720$–$0.9997$ (LIME). KernelSHAP Spearman grid elbow 512 in all 16 model × background × reference combinations (interval [512, 512] in 12); inverse-nMAE elbow 512; Top-5 and repeat stability elbow at 1024. LIME grid elbows 5,000–10,000; continuous LIME elbows at the 40,000 search bound are **not identified**. Narrow grid intervals reflect the doubling grid. |
| **H2** Blowups and collapse below `nsamples < p`, vanishing above a small multiple of p | **Supported (dataset-level test)** | 514 of 515 blowups below p. All 13 datasets with both regimes have a higher rate below p (exact two-sided Wilcoxon signed-rank P = 0.000244; pooled difference 0.4942 pp, 95% dataset-bootstrap CI [0.3865, 0.6028]). Zero blowups at `nsamples/p >= 2` (0 / 348,000). Row-level Fisher OR = 2,026.5 kept as **descriptive only** (rows are not independent). The threshold lies between p and 2p: consistent with, but not a test of, the $O(p\log p)$ leverage-sampling bound. |
| **H3** K = 10 bias ceiling; K = 500 dominates runtime; intermediate settings Pareto-superior | **Supported** | K = 10 at B = 2,048: ρ_ref 0.716; K = 50 at B = 256: 0.732 in 0.088 s. K = 500 takes 69.2% of compute. K = 50–100, B = 512 keep 97.2–98.3% of K = 500 fidelity in 4.5–7.8× less time. |
| **H4** As p grows LIME degrades faster than KernelSHAP; LIME 5k/10k less stable than KernelSHAP 512–2048 | **Not supported** | Stability falls with p for both methods at similar rates (Spearman ρ between p and stability: LIME −0.92, KernelSHAP −0.94 on numeric tables; −0.86 for both on mixed). On numeric tables LIME 5k is *more* stable than KernelSHAP 512 (0.950 vs 0.887). |
| **H4 post hoc** Feature-type split (not prespecified) | **Post hoc finding** | LIME 5k stability 0.874–0.988 on all 9 numeric tables, 0.412–0.798 on all 7 mixed tables (MWU U = 63.0, P = 0.000175; permutation P = 0.0002). Width-matched (p = 14–72): 0.874–0.974 (7 numeric) vs 0.656–0.798 (5 mixed), U = 35.0, P = 0.002525. KernelSHAP: no split (P = 0.351). One-hot columns were passed to LIME as numeric (no `categorical_features`), the likely mechanism; untested. |
| **H5** Explicit masker and exact additive outputs remove the mismatches, below 1e-6 on exhaustive low-p tasks | **Partly supported** | Reference alignment met it (2.36e-9 masker; 3.21e-7 XGBoost; re-measured by `scripts/paper_h_alignment_check.py`, `outputs/analysis/paper_h/alignment_check.json`). End-to-end KernelSHAP on exhaustive `phoneme` (28,000 obs): min Spearman 1.000000, min Top-5 1.000000, max nMAE **8.3e-5** (above 1e-6). |

---

## 2. Detailed Results by Hypothesis

### 2.1 H1 — Multi-Metric Saturation Curves and Practical Elbows (`Fig. 1`)

From `outputs/analysis/paper_h/full/h1_multimetric_elbows.csv` (`2,000` dataset-clustered bootstrap resamples, `K = 100` for KernelSHAP and `K = 0` for LIME, `within_bg`):

| Explainer | Model | Metric | Asymptote $a$ | Exponent $c$ | Fit $R^2$ | Grid Elbow [95% CI] | Continuous Elbow [95% CI] |
|---|---|---|---:|---:|---:|---|---|
| KernelSHAP ($K=100$) | RF | Spearman ($\rho$) | 0.822 | 0.663 | 0.9968 | **512** [512, 512] | 737 [307, 2145] |
| KernelSHAP ($K=100$) | RF | Top-3 Jaccard | 0.951 | 0.568 | 0.9957 | **1024** [512, 1024] | 1809 [593, 7214] |
| KernelSHAP ($K=100$) | RF | Top-5 Jaccard | 0.954 | 0.470 | 0.9940 | **1024** [1024, 1024] | 4713 [1350, 8192] |
| KernelSHAP ($K=100$) | RF | Repeat Stability | 1.000 | 0.496 | 0.9907 | **1024** [1024, 1024] | 4932 [1976, 8192] |
| KernelSHAP ($K=100$) | RF | $1/(1+\mathrm{nMAE})$ | 0.821 | 0.621 | 0.9984 | **512** [512, 1024] | 454 [205, 1046] |
| KernelSHAP ($K=100$) | XGB | Spearman ($\rho$) | 0.832 | 0.648 | 0.9961 | **512** [512, 512] | 749 [292, 2461] |
| KernelSHAP ($K=100$) | XGB | Top-3 Jaccard | 0.966 | 0.701 | 0.9939 | **512** [512, 1024] | 695 [301, 1847] |
| KernelSHAP ($K=100$) | XGB | Top-5 Jaccard | 0.967 | 0.554 | 0.9929 | **1024** [512, 1024] | 1953 [670, 7357] |
| KernelSHAP ($K=100$) | XGB | Repeat Stability | 1.000 | 0.512 | 0.9921 | **1024** [1024, 1024] | 3882 [1668, 8192] |
| KernelSHAP ($K=100$) | XGB | $1/(1+\mathrm{nMAE})$ | 0.860 | 0.644 | 0.9974 | **512** [512, 1024] | 398 [188, 855] |
| LIME (vs. 50k ref) | RF | Spearman ($\rho$) | 1.000 | 0.345 | 0.9995 | **5000** [5000, 10000] | 40000 [6005, 40000] |
| LIME (vs. 50k ref) | RF | Top-5 Jaccard | 1.000 | 0.318 | 0.9867 | **10000** [10000, 10000] | 40000 [40000, 40000] |
| LIME (vs. 50k ref) | XGB | Spearman ($\rho$) | 1.000 | 0.224 | 0.9997 | **10000** [5000, 10000] | 40000 [24265, 40000] |
| LIME (vs. 50k ref) | XGB | Repeat Stability | 1.000 | 0.207 | 0.9978 | **10000** [10000, 10000] | 40000 [40000, 40000] |

---

### 2.2 H2 — Under-Determined WLS Blowup Cliff (`Fig. 2`)

From `outputs/analysis/paper_h/full/h2_underdetermined_blowups.csv` (`512,000` KernelSHAP observations):

| Ratio Bin (`nsamples / p`) | Obs (`n`) | Datasets | Blowups (`nMAE > 10`) | Blowup % [95% Wilson CI] | Mean Spearman | Mean Top-5 | Median `nMAE` | Repeat Stability |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| `< 0.25` | 16,000 | 3 | 205 | 1.281% [1.118, 1.468] | 0.125 | 0.120 | 1.358 | 0.050 |
| `0.25–0.5` | 36,000 | 9 | 262 | 0.728% [0.645, 0.821] | 0.210 | 0.209 | 1.189 | 0.098 |
| `0.5–1.0` | 52,000 | 13 | 47 | 0.090% [0.068, 0.120] | 0.356 | 0.359 | 0.889 | 0.231 |
| `1.0–2.0` | 60,000 | 15 | 1 | 0.002% [0.000, 0.009] | 0.556 | 0.563 | 0.579 | 0.475 |
| `2.0–4.0` | 64,000 | 16 | **0** | **0.000%** [0.000, 0.006] | 0.698 | 0.728 | 0.384 | 0.698 |
| `4.0–8.0` | 64,000 | 16 | **0** | **0.000%** [0.000, 0.006] | 0.754 | 0.802 | 0.302 | 0.811 |
| `8.0–16.0` | 64,000 | 16 | **0** | **0.000%** [0.000, 0.006] | 0.781 | 0.845 | 0.262 | 0.879 |
| `>= 16.0` | 156,000 | 15 | **0** | **0.000%** [0.000, 0.003] | 0.870 | 0.905 | 0.167 | 0.946 |

---

### 2.3 H3 — Two-Axis KernelSHAP Compute Frontier (`Fig. 3`)

From `outputs/analysis/paper_h/full/h3_pareto_frontier.csv` and `hypothesis_summary.json` (pooled across 16 datasets and RF/XGB):

| Configuration ($K$, `nsamples`) | Mean Model Rows | Mean Wall Time (s) | Spearman vs. $K=500$ | Top-5 vs. $K=500$ | `nMAE` vs. $K=500$ | Practical Role |
|---|---:|---:|---:|---:|---:|---|
| $K=10,\, B=2048$ | 18,588 | 0.158 | 0.716 | 0.666 | 0.496 | **Dominated bias ceiling** |
| $K=50,\, B=256$ | 12,145 | 0.088 | 0.732 | 0.741 | 0.382 | Beats $K=10/2048$ in ~0.56× time |
| **$K=50,\, B=512$** | 24,145 | **0.149** | **0.755** | **0.767** | **0.358** | **Fast Pareto sweet spot (7.8× faster than $K=500$)** |
| **$K=100,\, B=512$** | 48,288 | **0.259** | **0.764** | **0.792** | **0.330** | **Balanced Pareto sweet spot (4.5× faster than $K=500$)** |
| $K=500,\, B=512$ | 241,438 | 1.166 | 0.776 | 0.845 | 0.270 | High-cost reference tier |
| $K=500,\, B=2048$ | 929,376 | 4.347 | 0.793 | 0.884 | 0.247 | Maximum-budget anchor (`69.2%` share for $K=500$ overall) |

---

### 2.4 H4 — Pure-Numeric vs. Mixed/Categorical Split (`Fig. 4`)

From `outputs/analysis/paper_h/full/h4_feature_type_split.csv` and `hypothesis_summary.json`:

| Metric | Pure-Numeric (`n = 9`) Mean (Median) | Mixed / Categorical (`n = 7`) Mean (Median) | Exact Mann-Whitney $U$ ($p$) | 10k Permutation $p$ |
|---|---:|---:|---:|---:|
| LIME `5k` Repeat Stability | **0.950** (0.958) | **0.650** (0.680) | 63.0 (**0.000175**) | **0.0002** |
| LIME `10k` Repeat Stability | **0.968** (0.972) | **0.691** (0.717) | 63.0 (**0.000175**) | **0.0002** |
| KernelSHAP `512` Repeat Stability | 0.887 (0.906) | 0.855 (0.866) | 41.0 (0.3510) | 0.4803 |
| Stability Gap (`KS_512 − LIME_5k`) | **−0.063** (−0.053) | **+0.205** (+0.184) | 0.0 (**0.000175**) | **0.0002** |

**Removed 2026-12-08:** the rows comparing LIME error with KernelSHAP error. LIME nMAE is measured against its own 50k anchor and KernelSHAP nMAE against exact TreeSHAP, so their difference has no common reference. The per-dataset values stay in `h4_feature_type_split.csv`.

**Post hoc width checks** (`hypothesis_summary.json`, `h4_posthoc_width_checks`): see the H4 post hoc row of Section 1.

---

## 3. Practitioner budget rules (consistent with the manuscript, 2026-12-08)

1. **KernelSHAP floor: `nsamples >= 2p`.** No blowup in 348,000 observations at `nsamples/p >= 2`.
2. **KernelSHAP default: `nsamples = max(2p, 512)` with a stratified background of K = 50–100** (1,024 when repeat stability above 0.90 is required); 97.2–98.3% of K = 500 rank fidelity in 4.5–7.8× less time.
3. **LIME on one-hot data:** with one-hot columns passed as numeric, default LIME (5,000) is stable on pure-numeric tables up to p = 72 (0.87–0.99) but not on mixed tables (0.41–0.80); there KernelSHAP (K = 100, B = 512) was more stable on all 7. Declaring the columns categorical was not tested.
4. **Exactness check before benchmarking:** pass `shap.maskers.Independent(Z, max_samples=len(Z))` and use exact additive outputs (probability for RF, log-odds margin for XGBoost); verify on an exhaustive low-p task (reached 8.3e-5 here).
