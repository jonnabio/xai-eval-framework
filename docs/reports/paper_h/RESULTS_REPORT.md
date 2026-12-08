# Paper H (RI-006 / G2) — Confirmatory Results Report

**Working title:** *How Many Samples Are Enough? Compute Budget Against Explanation Quality in Post-Hoc Tabular Explainability*  
**Venue:** *Journal of Computer Sciences Institute* (JCSI, ISSN 2544-0764; see [VENUE_JCSI.md](VENUE_JCSI.md))  
**Preregistered plan:** [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md) v1.2 (committed at `acf5a27bc` prior to shard 1)  
**Confirmatory run:** `160 / 160` shards completed, `0` failed, `640,000` raw explanations (`16` OpenML datasets × `2` tree ensembles × `5` seeds × `100` stratified held-out test instances), `173.42` core-hours (`$0` API cost).  
**Provenance artifacts:**
- Raw compressed shards: `experiments/exp_h/full/**/*.jsonl.gz` + `*.done` (`320` files, `20.14 MB`, stamped with commit `acf5a27bc`)
- Aggregated tables & tests: `outputs/analysis/paper_h/full/` (`budget_curves_by_cell.csv`, `budget_curves_summary.csv`, `elbow_estimates.csv`, `h1_multimetric_elbows.csv`, `h2_underdetermined_blowups.csv`, `h3_pareto_frontier.csv`, `h4_feature_type_split.csv`, `h5_exactness_verification.csv`, `hypothesis_summary.json`, `summary.json`)
- Figures & JCSI alt-text: `docs/reports/paper_h/figures/` (`fig1_h1_saturation_elbows`, `fig2_h2_underdetermined_cliff`, `fig3_h3_pareto_frontier`, `fig4_h4_feature_type_split` in PDF/SVG/PNG + `ALT_TEXT.md`)

---

## 1. Executive Summary of Preregistered Hypotheses (H1–H5)

| Hypothesis | Verdict | Key Confirmatory Evidence (`640,000` explanations, 16 datasets, 5 seeds) |
|---|---|---|
| **H1 (Saturation & Elbows)** | **Supported (with metric nuance)** | Power-law fits $q(B) = a - b B^{-c}$ achieve $R^2 = 0.991\text{--}0.998$ (KernelSHAP) and $R^2 = 0.972\text{--}0.9997$ (LIME). KernelSHAP hits its Spearman & `1/(1+nMAE)` 95%-ceiling elbow at **$B = 512$** (95% CI `[512, 512]` for Spearman; continuous `398–749`). Top-5 Jaccard (`0.849`) and Repeat Stability (`0.873`) reach higher *absolute* quality by $B = 512$, while their *relative* 95%-of-asymptote elbow lands one step later at **$B = 1024$** (`[1024, 1024]`) because their ceilings approach `0.95–1.00` rather than `~0.83`. LIME saturates far later (`5,000–10,000` grid elbow; continuous elbow hits the `40,000` upper cap). |
| **H2 (`nsamples < p` Blowups)** | **Strongly Confirmed** | **`514 / 515` (`99.81%`)** catastrophic WLS blowups (`nMAE > 10`) occurred strictly when `nsamples < p` (`0.494%` of `104,000` obs, 95% Wilson CI `[0.453%, 0.539%]`), vs. **`1 / 408,000`** (`0.000245%`) when `nsamples >= p` — **Fisher's exact OR = `2,026.5`, $p < 10^{-300}$**. Zero blowups (`0 / 348,000`) once `nsamples / p >= 2.0` (and `0 / 320,000` for `nsamples >= 128`). Crossing `nsamples >= p` cuts median `nMAE` **3.8×** (`1.059 → 0.282`) and lifts mean Spearman from `0.270 → 0.765`. |
| **H3 (`nsamples` vs. $K$ Pareto)** | **Strongly Confirmed** | $K = 10$ hits an unfixable bias ceiling (`Spearman_ref = 0.716`, `nMAE_ref = 0.496` even at `2,048` samples, `0.158 s`), strictly dominated by $K = 50$ at just `256` samples (`Spearman_ref = 0.732`, `nMAE_ref = 0.382`, `0.088 s`). Meanwhile $K = 500$ consumes **`69.2%`** of all sweep compute (`173.4 core-h`), whereas **$K = 50\text{--}100$ at $B = 512$** captures **97.2%–98.3%** of $K = 500$ rank fidelity (`0.755–0.764` vs. `0.777`) at **4.5×–7.8× lower wall time** (`0.149–0.259 s` vs. `1.167 s`). |
| **H4 (SHAP vs. LIME Divergence)** | **Confirmed & Refined (Feature-Type Split)** | LIME's high-dimensional breakdown is governed by **one-hot categorical/mixed encoding**, not feature count alone. Across all 16 datasets, LIME `5k` repeat stability separates **pure-numeric** (`n = 9`, mean **`0.950`**, median `0.958`) from **mixed/categorical** (`n = 7`, mean **`0.650`**, median `0.680`) with **zero overlap** (exact Mann-Whitney $U = 63.0$, $p = 0.000175$; 10k permutation $p = 0.0002$), collapsing on `adult` (`0.412`, `nMAE 0.701`) and `amazon_employee` (`0.489`, `nMAE 0.843`). KernelSHAP `512` shows no feature-type penalty (`0.887` vs. `0.855`, $p = 0.351$). On pure-numeric tables up to `p = 72`, LIME `5k` achieves lower `nMAE` than KernelSHAP `512` on 7 of 9 datasets (error-gap MWU $p = 0.0115$, perm $p = 0.0021$). |
| **H5 (Estimand Alignment)** | **100% Verified** | Across all `28,000` exhaustive `phoneme` (`p = 5`, `budget >= 32`) observations (`rf` + `xgb`, 5 seeds, `K ∈ {10, 50, 100, 500}`): `min Spearman = 1.000000`, `min Top-5 Jaccard = 1.000000`, `max nMAE = 8.3e-5`, and `max efficiency error = 0.000000`. |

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
| $K=500,\, B=512$ | 241,438 | 1.167 | 0.777 | 0.845 | 0.270 | High-cost reference tier |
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
| LIME `5k` Median `nMAE` | 0.142 (0.126) | 0.375 (0.296) | 17.0 (0.1416) | 0.0344 |
| Error Gap (`LIME_5k − KS_512`) | **−0.143** (−0.146) | **+0.139** (+0.038) | 8.0 (**0.0115**) | **0.0021** |

---

## 3. Practitioner Budget Rules Derived from Paper H

1. **Never run KernelSHAP below `nsamples = 2p`** (minimum safe floor `max(2p, 256)`): eliminates 100% of catastrophic WLS blowups (`0 / 348,000` observations) and recovers the steep low-budget fidelity cliff.
2. **Default KernelSHAP sweet spot: `K = 50–100`, `nsamples = 512`** (or `1024` when strict Top-5/stability ≥ 0.90 is critical): avoids the `K = 10` bias ceiling while running **4.5×–7.8× faster** than `K = 500`.
3. **Choose explainer budgets by feature encoding, not feature count alone:** LIME's default `num_samples = 5,000` is fast and highly stable (`0.87–0.99`) on pure-numeric tables up to `p = 72`, but becomes severely unstable (`0.41–0.74`) on one-hot mixed/categorical tables where KernelSHAP (`K = 100, nsamples = 512`) should be preferred.
4. **Verify exact low-$p$ estimand alignment before benchmarking:** Always pass `shap.maskers.Independent(B, max_samples=len(B))` to `TreeExplainer` and match each tree family's exact additive output space (probability for RF, raw log-odds margin for XGBoost).
