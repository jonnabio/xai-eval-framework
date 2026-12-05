# Paper H (RI-006 / G2) — Analysis and Execution Plan (version 1)

**Question:** How does the quality of KernelSHAP and LIME explanations change with sample budget and background size, and where does adding compute stop improving fidelity and stability?  
**Working title:** *How Many Samples Are Enough? Compute Budget Against Explanation Quality in Post-Hoc Tabular Explainability*  
**Status:** Version 1.1, 2026-12-05 (pre-confirmatory pilot refinement; original v1 prespecified 2026-12-03 before any Paper H dataset run, model training, or Sakana campaign; no confirmatory `--stage full` run has been executed yet).  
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
