# Paper H (RI-006 / G2) — Analysis and Execution Plan (version 1)

**Question:** How does the quality of KernelSHAP and LIME explanations change with sample budget and background size, and where does adding compute stop improving fidelity and stability?  
**Working title:** *How Many Samples Are Enough? Compute Budget Against Explanation Quality in Post-Hoc Tabular Explainability*  
**Status:** Version 1.2, 2026-12-06 (preregistered hypotheses H1–H5 and literature framing added strictly before any confirmatory `--stage full` run; original v1 prespecified 2026-12-03; v1.1 pilot refinement 2026-12-05).  
**Lane:** `paper-h` (branch `paper/h-*`, main folder), owning `docs/reports/paper_h/**`, `experiments/exp_h/**`, `exploratory/sakana_tasks/paper_h_ri006/**`, `outputs/analysis/paper_h/**`, `docs/planning/paper_h_*`, `scripts/paper_h_*`, `tests/analysis/test_paper_h_*` (`scripts/pubs/lanes.toml`).  
**Governance:** Governed by ACE (`.aceconfig`, FOM-7, RCA-001 to RCA-007) and [ADR-0024](../../adr/0024-sakana-ai-scientist-v3-integration.md).

---

## 1. Scientific Scope and Non-Overlap Boundary

Practitioners select KernelSHAP `nsamples`, background set size $K$, and LIME `num_samples` largely by library default or habit, without empirical guidance on where marginal fidelity gains saturate relative to runtime cost.

This study has two **strictly separated components**:

1. **Confirmatory ACE study (primary paper contribution):** Prespecified log-scale budget sweeps for KernelSHAP and LIME across the 16 public binary tabular datasets of the Paper F pool (code reused; brand-new splits, models, and explanation runs — zero reuse of Papers A–G results). Measures convergence error, run-to-run stability, and wall time, fitting saturation/elbow curves with bootstrap confidence intervals.
2. **Exploratory Sakana AI Scientist v3 module (secondary, explicitly labeled exploratory):** One PI-approved fixed-budget algorithmic search under `exploratory/sakana_tasks/paper_h_ri006/` testing whether an automated sampling strategy can reduce estimation error against exact interventional TreeSHAP at a fixed model-call budget relative to default `shap.KernelExplainer`. Any winning candidate is independently reproduced under ACE on unseen datasets and reported strictly in an explicitly labeled *Exploratory* section.

**Boundary with Paper B:** Paper B reported LIME kernel-width sensitivity and masking sensitivity on Adult. Paper H does **not** sweep kernel width or masking strategies; it holds explainer hyperparameters fixed and measures **sample and background budget convergence against an exact (SHAP) or high-budget (LIME) reference**.

---

## 1.1 Preregistered Scientific Hypotheses (Added Pre-Confirmatory, v1.2)

Before executing any confirmatory `--stage full` shard, we preregister five falsifiable hypotheses directly mapped to the metrics and statistical analyses in Section 3:

- **H1 (Metric-Dependent Saturation Elbows):** Explanation quality as a function of sample budget $B$ follows a concave power-law saturation trajectory $q(B) = a - b B^{-c}$ ($b > 0, c > 0$). Practical saturation elbows ($\ge 95\%$ of asymptotic ceiling) occur significantly earlier for **decision-critical top-$k$ feature overlap** (Top-3 / Top-5 Jaccard) and **run-to-run repeat stability** than for **full-vector rank correlation** (Spearman $\rho$) and **magnitude error** (normalized $L_1$, `nMAE`).
- **H2 (Under-Determined Phase Transition at `nsamples < p`):** When KernelSHAP's coalition budget is below the encoded feature dimension (`nsamples < p`), weighted least-squares (WLS) estimation exhibits both steep fidelity collapse and non-zero **catastrophic numerical blowups** (`nMAE > 10`), which subside to zero once `nsamples` exceeds a small multiple of $p$.
- **H3 (Two-Axis Compute Asymmetry — `nsamples` vs. Background Size $K$):** Because KernelSHAP evaluation cost scales linearly as $O(K \cdot \text{nsamples})$, a very small background ($K = 10$) imposes an irreducible background-sampling bias ceiling against the $K = 500$ population anchor that increasing `nsamples` cannot eliminate, whereas expanding $K$ from `100` to `500` dominates runtime (~60%+ of total compute) with diminishing marginal accuracy gains. Consequently, intermediate combinations ($K \in \{50, 100\}$, `nsamples` $\in \{256, 512\}$) Pareto-dominate misallocated budgets under fixed model-call constraints.
- **H4 (Dimensionality-Driven KernelSHAP vs. LIME Divergence):** On low-dimensional tables ($p \le 10$), both KernelSHAP and LIME converge rapidly and stably; as encoded dimensionality $p$ increases, LIME's perturbation sample complexity degrades substantially faster than KernelSHAP's, leaving LIME's default `num_samples = 5,000` (and even `10,000`) with markedly lower repeat stability and higher relative error than KernelSHAP at `nsamples = 512–2048`.
- **H5 (Methodological — Silent Estimand Drift in Default Library Calls):** Naive `shap` API usage introduces silent estimand mismatches in empirical benchmarks (`TreeExplainer(..., data=B)` silently caps $B$ at `max_samples=100` via `shap.maskers.Independent`, and `TreeExplainer(xgb, model_output="probability")` uses a linearized link approximation rather than exact probability-space Shapley values). Enforcing explicit masker sizing and model-native exact additive outputs eliminates these artificial error floors ($< 10^{-6}$ discrepancy on exhaustive low-$p$ tasks).

---

## 1.2 Literature Motivation (2020–2025)

Paper H sits at the intersection of four active research threads in tabular XAI:

1. **KernelSHAP sample complexity and regression variance:** Covert & Lee (AISTATS 2021, *Improving KernelSHAP*) showed that default KernelSHAP lacks native convergence guarantees and exhibits high variance at small budgets, introducing paired sampling and on-the-fly standard-error stopping. Mitchell et al. (JMLR 2022) analyzed combinatorial permutation sampling; Fumagalli, Muschalik et al. (NeurIPS 2023 / ICML 2024, `shapiq` / `KernelSHAP-IQ`) and subsequent coalition-weighting studies (2024–2025) demonstrated 5%–50% budget reductions via structured weighting; and Musco & Witter (ICLR 2025 Spotlight, *Leverage SHAP*) proved tight non-asymptotic $O(p \log p)$ sample complexity bounds for regression-based Shapley estimation, directly motivating **H2**.
2. **Interventional SHAP and background dataset size sensitivity:** Janzing, Minorics & Blöbaum (AISTATS 2020) established the causal basis for interventional SHAP relative to an explicit background distribution $B$, while Yuan et al. (2022/2023) empirically documented severe one-shot ranking volatility at small $K$ and a U-shaped rank-stability profile (top/bottom features stabilizing faster than mid-ranked features) on deep models — directly motivating **H1** and **H3** on tabular ensembles.
3. **LIME perturbation sample size and convergence:** Zhou, Hooker & Wang (KDD 2021, *S-LIME*) demonstrated that LIME's default `num_samples = 5,000` is arbitrary and frequently insufficient for stable feature rankings, introducing a CLT-based sample-size test, while Visani et al. (2020/2022, *OptiLIME*) formalized the stability–adherence trade-off via VSI/CSI — directly motivating **H4**.
4. **Research gap addressed by Paper H:** Existing works either prove single-method theoretical/algorithmic bounds or inspect background sensitivity in isolation. Paper H contributes a unified, estimand-aligned, 16-dataset empirical benchmark jointly quantifying the 2D KernelSHAP `nsamples × K` frontier against exact interventional TreeSHAP, LIME's high-dimensional convergence against a 50k anchor, formal saturation elbows with cluster-bootstrap CIs, and metered model-call / wall-time budgets.

---

## 2. Estimand Alignment (RCA-005 Compliance)

Every explainer–reference pair declares its exact output coordinates and estimand before execution:

- **SHAP (exact reference available on tree models):**
  - **Reference:** Exact interventional `TreeSHAP` (`shap.TreeExplainer(model, data=shap.maskers.Independent(B, max_samples=len(B)), feature_perturbation="interventional", model_output=...)`), evaluated in each model's **exact additive tree output space**: class-1 probability $P(y=1 \mid x)$ (`model_output="probability"`) for `RandomForestClassifier`, and class-1 log-odds margin (`model_output="raw"`) for `XGBClassifier`.
  - **Approximator:** `KernelSHAP` (`shap.KernelExplainer(f_native, B)`) evaluated on the **exact same background matrix $B$** and exact same additive output $f_{\text{native}}(x)$. Because both target the identical interventional Shapley estimand, approximation error converges to exact machine precision ($< 10^{-6}$) as `nsamples` exhausts the coalition space.
  - **Pre-confirmatory pilot refinement (v1.1, 2026-12-05):** The initial 2-dataset timing pilot (`phoneme`, `adult`) revealed two silent `shap` library mismatches before any confirmatory `--stage full` run: (a) passing a raw NumPy array `data=B` with $|B| = 500$ to `shap.TreeExplainer` silently invokes `shap.maskers.Independent(B, max_samples=100)`, discarding 400 background rows; and (b) `shap.TreeExplainer(xgb, model_output="probability")` uses a first-order linearized link rescaling rather than exact probability-space Shapley values, leaving a 22%–27% irreducible `nMAE` floor even on 5-feature exhaustive `phoneme`. Both are eliminated by passing `Independent(B, max_samples=len(B))` and aligning XGBoost KernelSHAP/TreeSHAP in exact additive log-odds space (verified $< 10^{-6}$ max absolute error for both `rf` and `xgb` at $K=500$). In addition, because under-determined KernelSHAP (`nsamples < p`) can occasionally trigger singular WLS blowups (`nMAE > 10^14`), instance-level `nMAE` is aggregated per cell via the median while explicitly reporting `nmae_blowup_rate` (fraction of instances with `nMAE > 10`).
- **LIME (no closed-form exact reference):**
  - **Reference:** High-budget LIME convergence anchor (`num_samples = 50,000`, averaged over 5 independent repeats per instance with fixed kernel width and `discretize_continuous=False`, matching the attribution coordinate convention recorded in RCA-005).
  - **Approximator:** LIME evaluated at smaller `num_samples` budgets against its own high-budget reference, plus repeat-to-repeat stability at each budget level.

---

## 3. Confirmatory Design (ACE Side)

### 3.1 Datasets and Models
- **Datasets:** The 16 public binary tabular datasets in `outputs/analysis/paper_f/datasets.csv` (reusing the `scripts/paper_f_lib.py` loader code only; fresh stratified 80/20 splits on Paper H seeds).
- **Models:** Tree ensembles with exact interventional TreeSHAP support:
  1. `RandomForestClassifier`
  2. `XGBClassifier` (or `GradientBoostingClassifier` when comparing pure-sklearn baselines)
- **Seeds & Instances:** 5 seeds (`42, 123, 456, 789, 101112`), 100 stratified test instances per dataset × model × seed (stratified by predicted class).

### 3.2 Prespecified Budget Grids
- **KernelSHAP `nsamples` (log scale):** `{16, 32, 64, 128, 256, 512, 1024, 2048}`
- **KernelSHAP background size $K$ (stratified subsample of training data):** `{10, 50, 100, 500}`
- **LIME `num_samples` (log scale):** `{50, 100, 250, 500, 1000, 2500, 5000, 10000}` against the `50,000`-sample reference

### 3.3 Outcomes and Statistical Analysis
For every `(dataset, model, seed, instance, budget)` cell:
1. **Spearman rank correlation** ($\rho$) between $\hat\phi$ and reference $\phi^*$
2. **Top-$k$ feature overlap** ($k \in \{3, 5\}$, Jaccard index on top-$k$ features by $|\phi_j|$)
3. **Normalized $L_1$ error:** $\|\hat\phi - \phi^*\|_1 / (\|\phi^*\|_1 + 10^{-8})$
4. **Repeat stability:** Pairwise Spearman $\rho$ across 3 repeated explanation draws at the same budget
5. **Wall time** (seconds per explanation) and **exact model evaluations** (rows passed to `predict_proba`)

**Saturation / elbow estimation:** Per dataset and model family, fit a monotone saturating curve (piecewise linear in $\log_2(\text{budget})$ and asymptotic exponential $a - b \cdot B^{-c}$) and define the **practical elbow** as the smallest budget reaching $\ge 95\%$ of the asymptotic ceiling (or $\rho \ge 0.95$ and normalized $L_1 \le 0.10$), reporting 95% cluster-bootstrap confidence intervals across datasets and seeds.

All confirmatory results will be committed under `outputs/analysis/paper_h/` and registered in `pub/claim_registry.toml` (RCA-001).

---

## 4. Exploratory Design (Sakana AI Scientist v3 Side)

- **Task directory (tracked, read-only mount):** `exploratory/sakana_tasks/paper_h_ri006/`
- **Raw run directory (gitignored):** `sakana_runs/paper_h_ri006/`
- **Question:** Under a strict, metered per-instance model-evaluation budget (`max_model_calls = 1320` rows for $K=20$, matching default `KernelSHAP` at `nsamples=64`), can a searched sampling/regression estimator beat default `shap.KernelExplainer` against exact interventional TreeSHAP?
- **Anti-leakage & tamper-proofing:**
  - `evaluate.py` wraps `predict_proba` in a hard row-counting `MeteredPredictor`; exceeding `max_model_calls` or bypassing the wrapper marks `correct: false`.
  - Search (`--profile search`) evaluates only on the 3 development datasets; held-out validation (`--profile full`) evaluates on 3 unseen datasets that Sakana never sees during search, followed by independent ACE reproduction on the 16 OpenML Paper F datasets.
- **Campaign launch constraints (ADR-0024):**
  - Launched only after explicit PI budget approval via `agsci run` inside Docker (`container.enabled=true`, `agent.name=gemini`, explicit `execution.phases=investigation`).
  - Phase 1 pilot: `investigation.execution.max_idea_cycles=1`, `workers=1`.
  - Phase 2 (optional, separate PI approval): `investigation.execution.max_idea_cycles=3`, `workers=1`.
  - Every run is logged in [SAKANA_PROVENANCE.md](SAKANA_PROVENANCE.md).

---

## 5. Risks and Mitigations

1. **Estimator novelty:** Variance-reduced Shapley estimators (paired/antithetic sampling, leverage/stratified sampling) exist in the literature. Mitigation: the **confirmatory budget curves and practical elbows** are the primary contribution; Sakana’s exploratory estimator is positioned transparently as an empirical stress-test against default `shap.KernelExplainer`.
2. **LIME lacks an exact ground truth:** Mitigation: evaluate LIME convergence against its own high-budget (`50,000`-sample) reference and report repeat stability separately from SHAP exact error.
3. **Compute & API cost:** Mitigation: start with a 1-cycle investigation-only pilot under `agsci run` with `execution.phases=investigation` (avoiding upstream’s default `paper` phase).

---

## 6. Deviations and post hoc additions after the confirmatory run (logged 2026-12-08)

Logged after the ACE review of 2026-12-08. The prespecified hypotheses H1–H5 above are **unchanged**;
the manuscript now prints them as written here, with plain verdicts.

1. **H2 inference unit (deviation).** Fisher's exact test on 512,000 instance rows treats nested,
   correlated observations as independent. It is kept as descriptive. The inferential test is now
   dataset-level: per dataset with both regimes (13), blowup rate below p minus rate at or above p,
   exact two-sided Wilcoxon signed-rank test, plus a 2,000-resample dataset-bootstrap interval of the
   pooled difference (`scripts/paper_h_hypotheses.py`, `compute_h2_blowups`, `cluster_*` keys).
2. **H4 feature-type split (post hoc).** The split between pure-numeric and mixed/categorical
   datasets was found after the run and is reported as post hoc, with width checks: Spearman
   correlation of stability with p within each group, and the comparison restricted to the width
   range both groups cover (`compute_h4_posthoc`, `h4_posthoc_width_checks`).
3. **LIME configuration disclosed.** One-hot columns were passed to `LimeTabularExplainer` as numeric
   (no `categorical_features`). This was the configuration from the start (v1); it is now stated in
   the manuscript as the likely mechanism of the post hoc split. A run declaring them categorical
   would test it; not run.
4. **Error comparison across references removed.** LIME nMAE (against its 50k anchor) and KernelSHAP
   nMAE (against exact TreeSHAP) have different references; their difference is no longer reported or
   tested, and Fig. 4(b) now shows stability against encoded width.
5. **Continuous LIME elbows** at the 40,000 bound of the search are reported as not identified.

6. **Pilot discrepancies re-measured (logged 2026-12-12).** The four pilot values (2.74e-2 -> 3.10e-9,
   2.65e-2 -> 5.19e-8) were console output with no artifact. `scripts/paper_h_alignment_check.py` re-runs
   both comparisons on the pilot shard (phoneme, seed 42, 10 instances, K = 500, exhaustive KernelSHAP)
   and the paper now prints its values: 2.06e-2 -> 2.36e-9 and 3.47e-2 -> 3.21e-7 (largest absolute
   difference); median nMAE before the fixes 10% and 20%, replacing the unsourced 10%-27%. Both
   aligned values stay below the 1e-6 criterion; no verdict changes.
7. **KernelSHAP feature selection (deviation, logged 2026-12-12).** `shap` 0.50.0
   `KernelExplainer.shap_values` defaults to `l1_reg="num_features(10)"`: a LARS step keeps at
   most 10 features with non-zero attributions, at every budget. The run of commit `acf5a27bc`
   used that default without overriding it, so on the 14 datasets with p > 10 it measured a capped
   estimator, not the full weighted least-squares KernelSHAP that the plan and the manuscript
   describe (evidence: `scripts/paper_h_l1reg_check.py`, `outputs/analysis/paper_h/l1reg_check.json`;
   review: `review/DEEP_REVISION_2026-12-12.md`, F01). The KernelSHAP arm is re-run with
   `budgets.shap.l1_reg = false` (config), all 160 shards, same seeds, grids, backgrounds and
   references, into `experiments/exp_h/l1off/full/` (`--explainer shap`). LIME rows are not re-run:
   the LIME arm is unaffected (with `num_features = p` its selection keeps every feature). The
   capped run stays archived as the library-default arm. The re-run is on the host of the first
   run (`JonaAsusROG`, Windows 11, Ryzen 5 4600H, Python 3.11.11, 7 workers), by the author's
   decision of 2026-12-12, taken before any shard was run; the Linux run host named in the first
   version of this entry is not used. The KernelSHAP and LIME wall times therefore come from one
   machine, although from two runs.
   Hypotheses H1-H5 are unchanged. The prespecified absolute elbow criterion (rho >= 0.95 and
   nMAE <= 0.10, section 3.3), which the first report omitted, is reported in the re-analysis.
   Instructions: `RERUN_KERNELSHAP_L1OFF.md`.
8. **Elbow definitions as coded (clarification, logged 2026-12-14).** Section 3.3 says "per dataset and
   model family" and ">= 95% of the asymptotic ceiling". The code (`paper_h_lib.py`,
   `fit_saturation_elbow`), unchanged since the first run, fits the curve averaged over the 16 datasets
   and has two relative elbows: the grid elbow uses 95% of the observed range, q_min + 0.95 (q_max - q_min),
   or the value 0.95 if lower; the continuous elbow uses 95% of the fitted asymptote. The first manuscript
   described both as 95% of the asymptote. The manuscript now states the definitions as coded. The
   absolute elbow is computed on the averaged curve and per dataset. No value changes.
9. **H4 tests (post hoc, logged 2026-12-14).** The Wilcoxon tests of KernelSHAP against LIME stability and
   the correlations of their gap with p (`h4_stability_gap_vs_p.csv`) were added after the re-run. They
   are reported as post hoc and uncorrected. The "higher relative error" clause of H4, omitted from the
   first manuscript, is now printed and reported as not testable (the two errors have different references).
