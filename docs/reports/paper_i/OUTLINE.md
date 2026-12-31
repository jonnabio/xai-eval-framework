# Paper I (RI-002 / G3) — Manuscript Outline for Acta Informatica Pragensia

**Status:** WP6 Step 1 outline for PI review (no manuscript prose drafted).  
**Venue:** *Acta Informatica Pragensia* (see [VENUE_AIP.md](VENUE_AIP.md)).  
**Governing sources:** [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md) (prespecified at `030db449e`; Deviation 1 at `d5790324a`), [RESULTS_FULL.md](RESULTS_FULL.md), and `outputs/analysis/paper_i/full/full_summary.json` (plus `full_cells.csv`).

---

## 1. Decided Title (Author Decision, 2026-12-30)

- **Title (79 characters; AIP limit 100):**  
  *The Model or the Explainer? Sources of Variance in Tabular Feature Attributions*

Replaces the earlier Options 1–3 and the working title's *"Same accuracy"* wording (1,052 of 1,280 models fall within ±0.01 test AUC of their grid median, supporting *"comparable accuracy"* in the text rather than strict equality). This title will be used verbatim in the manuscript source.

---

## 2. Front Matter Blueprint (AIP Template `000037.docx` Order)

- **Authors & Affiliations:** Full author name(s), ORCID, institutional affiliation(s), and **university email** for the corresponding author (per bracketed note in `000037.docx`, the sole source of this requirement).
- **Structured Abstract (target ~240–280 words, hard cap 300 words, zero citations):**
  - *Background* (1–2 sentences): Post-hoc tabular attributions are audited on a single fitted model; retraining multiplicity across models of comparable accuracy threatens whether an attribution describes the task or the fit.
  - *Objective* (1–2 sentences): Separate and quantify variance from model retraining (algorithmic seed, bootstrap data resampling, and their interaction) against explainer sampling noise across model families and tabular datasets.
  - *Methods* (2–3 sentences): Prespecified balanced 5 × 5 crossed retraining grid (1,280 models across 16 OpenML binary tables and four families: LR, RF, XGBoost, MLP), fixed single-fit encoder, 100 fixed test instances, fixed K = 100 background, exact interventional TreeSHAP plus 3-repeat KernelSHAP (`nsamples = 4096`, `l1_reg=False`) and LIME (`num_samples = 10000`, standardized training-mean contributions); per-instance L1-normalised random-effects ANOVA and dataset-level exact Wilcoxon/Friedman tests with Holm adjustment.
  - *Results* (3–4 sentences): Report exact H1 (8/8 significant, retraining share 0.86–1.00 vs repeat 0.00–0.14, $p_{\text{Holm}} \le 0.00015$), H2 (3/3 significant, bootstrap > seed by +0.32 to +0.55, $p_{\text{Holm}} \le 0.00084$), H3 (exact TreeSHAP top-$k$ Jaccard < 0.8 on 15/16 datasets for RF [median 0.53] and 16/16 for XGBoost [median 0.51]), H4 (Friedman $p = 0.0195$; RF and XGBoost > MLP, $p_{\text{Holm}} = 0.0125$ and $0.0499$), and the equal-accuracy caveat accurately without overclaiming (1,052/1,280 models within ±0.01 AUC; in the reduced-$n$ within-tolerance sensitivity subset, H3 remains supported and H2 stays significant for RF and XGBoost but not MLP [$p_{\text{Holm}} = 0.219$], while H1 remains Holm-significant in 3 of 8 arms [LR KernelSHAP, LR LIME, XGB KernelSHAP] and H4 Friedman stays significant at $n = 4$ [$p = 0.0388$] without Holm-significant pairwise differences).
  - *Conclusion* (1–2 sentences): Retraining—especially data resampling—dominates attribution variability over explainer noise even when exact TreeSHAP removes sampling variance; tabular explanation audits must report retraining stability alongside predictive accuracy.
- **Keywords (7 keywords, within AIP's 5–10 range):**  
  `Explainable Artificial Intelligence; Retraining Multiplicity; Feature Attribution Stability; SHAP; LIME; Variance Decomposition; Tabular Classification.`
- **Additional Information and Declarations (between Keywords and Introduction, per `000037.docx`):**
  - *Acknowledgments* (if applicable; otherwise delete per AIP rule).
  - *Funding* (state funding or none).
  - *Conflict of Interests* (`The authors declare no conflict of interest.`).
  - *Author Contributions* (CRediT 14 roles or sole-author statement).
  - *Statement on the Use of Artificial Intelligence Tools* (**must replace** the default *"didn't use artificial intelligence tools"* sentence in `000037.docx`): name **both** AI tools used on Paper I — **Antigravity / Gemini** (experiment scripting, unit tests, run orchestration, pilot/full reports, and — if used in Step 2 — manuscript drafting/formatting assistance) and **Claude** (analysis-plan review, independent analysis rerun, and result verification) — under human author governance, with full human accountability and independent verification of all code, outputs, citations, and text.
  - *Data Availability* (placed **only** here in front matter, which AIP's Managing Editor strips for double-blind review; **never** put the author-identifying GitHub URL in the manuscript body): 16 public OpenML dataset IDs; code, prespecified plan, shard metadata, SHA-256 manifest (`experiments/exp_i/full/NPZ_SHA256_MANIFEST.csv`), and aggregated outputs via GitHub/Zenodo. **Pre-submission action:** the 64 raw `.npz` shards (`254.31 MiB`) are currently local on `JonaAsusROG` and not yet archived on Zenodo; archive them on Zenodo and verify every file against `NPZ_SHA256_MANIFEST.csv` before submission.
  - *(Omit IRB Statement and Informed Consent Statement — no human subjects or animals.)*

---

## 3. IMRaD Section-by-Section & Paragraph-by-Paragraph Outline (≤ 3 Heading Levels)

### 1. Introduction (Level 1 — `Nadpis1`)

- **P1.1 — Problem motivation:** Explain why single-model attribution audits conflate task structure with fit-specific variance when retrained models achieve comparable test AUC. Define **retraining multiplicity** (distinguishing opportunistic retraining samples from full Rashomon-set enumeration; cite Laberge et al., 2023; Rudin et al., 2024; Biecek & Samek, 2024).
- **P1.2 — Prior-work gap & project boundaries:** Summarize what prior studies leave unseparated: Paper F (`herrera2026dataset`) varies split, model, instances, and explainer draws jointly without separating them; Paper E (`herrera2026agreement`) names per-seed refitting as future work; note in one sentence how retraining multiplicity differs from retraining-based faithfulness masking (M7); anchor on peer-reviewed 2024–2027 multiplicity works (Hwang et al., 2026 [NeurIPS 2026]; Apicella et al., 2027; Cavus et al., 2026; Kobylińska et al., 2024; Donnelly et al., 2026; Müller et al., 2023; Spieker et al., 2026; Gao et al., 2026; Haghighat et al., 2026; Hwang et al., 2025; Lin & Wang, 2025; Gunasekaran et al., 2024).
- **P1.3 — Concurrent preprint boundaries:** Concisely position against the two concurrent unreviewed preprints (Caraker et al., 2026, preprint — tuned XGBoost global importance on one synthetic DGP; Pant, 2026, preprint — bootstrap vs input noise), noting Paper I's distinct contribution: crossed seed × bootstrap local variance decomposition across four families and 16 real tables with fixed background and fixed hyperparameters.
- **P1.4 — Research question, prespecified hypotheses (H1–H4), and contributions:** State the research question verbatim from `ANALYSIS_PLAN.md`, list H1–H4 with their exact prespecified directions/rules, and summarize the three empirical contributions.

#### 1.1 Related Work (Level 2 — `Nadpis2`, optional if folded into P1.2–P1.3; kept compact)
- **P1.1.1 — Rashomon sets and explanation multiplicity:** Synthesize peer-reviewed attribution consensus and multiplicity literature (Laberge et al., 2023; Müller et al., 2023; Donnelly et al., 2026; Kobylińska et al., 2024; Cavus et al., 2026; Apicella et al., 2027).
- **P1.1.2 — Explainer stochasticity vs model retraining:** Contrast background/sampling variability (Hwang et al., 2025, 2026; Gao et al., 2026) with model retraining variability and motivate separating all three sources in one balanced factorial design.

### 2. Methods (Level 1 — `Nadpis1`)

#### 2.1 Datasets, Preprocessing, and Fixed Evaluation Protocol (Level 2 — `Nadpis2`)
- **P2.1.1 — Dataset pool & split:** 16 OpenML binary tables (`split_seed = 20261220`, stratified 80/20 split; `encoded_p` from 5 [`phoneme`] to 180 [`amazon_employee`]); cite dataset pool provenance cleanly without reprinting any earlier study's metrics. Reference **Table 1**.
- **P2.1.2 — Invariance controls:** Single-fit encoder on original training split (never refitted on bootstraps); 100 test instances stratified by **true** label (identical across all models; never stratified by correctness); fixed `K = 100` background from original training split passed via full `Independent` masker to TreeSHAP.

#### 2.2 Crossed Retraining Design and Equal-Accuracy Protocol (Level 2 — `Nadpis2`)
- **P2.2.1 — Balanced 5 × 5 factorial:** `S = 5` model seeds × `R = 5` bootstrap samples (shared across families on a dataset, independent of model seed; all cells resampled) for RF, XGBoost (`subsample = colsample_bytree = 0.8`), and MLP; LR enters under `R = 5` bootstrap samples only (deterministic structural zero verified in unit tests). Fixed hyperparameters (no tuning) to isolate retraining from tuning variance. Total: 1,280 models.
- **P2.2.2 — Equal-accuracy flagging & sensitivity:** Record test AUC per model; flag models within $\varepsilon = 0.01$ of grid median without dropping any model from the balanced primary grid; define the within-tolerance sensitivity analysis on grids where 100% of models lie within $\pm 0.01$.

#### 2.3 Explainers, Output-Space Semantics, and Pilot-Set Budgets (Level 2 — `Nadpis2`)
- **P2.3.1 — Explainers & RCA-005 output spaces:** Cite KernelSHAP to Lundberg & Lee (2017) and LIME to Ribeiro et al. (2016); name TreeSHAP, RF and XGBoost by software and version. Exact interventional TreeSHAP ($J = 1$; RF `probability`, XGBoost `log_odds`); KernelSHAP (`l1_reg=False`, $J = 3$, matching family additive output spaces); LIME (`discretize_continuous=False`, `kernel_width = 3.0`, $J = 3$, slopes converted to signed contributions $c_j = w_j(x_j - \mu_j)/s_j$ relative to LIME's fitted training mean). Independent `SeedSequence` explainer seeds per call.
- **P2.3.2 — Pilot budget lock & LIME shortfall:** Summarize the WP3 pilot (`phoneme` and `adult`, 10 instances) that locked `kernelshap_nsamples = 4096` (all 8 cells reached `1.000` repeat Jaccard) and `lime_num_samples = 10000` (with **LIME's budget shortfall** documented: `adult` RF/XGB/MLP plateaued at ~0.78; budget grid not extended after pilot), verified TreeSHAP–KernelSHAP semantic parity (exact on `phoneme`; `adult/rf` 0.79 within KernelSHAP's own 0.73 repeat agreement), and confirmed 7-worker compute feasibility. Note `phoneme` ($p = 5$) exactness over all $2^5 = 32$ coalitions (repeat share 0; reported, not changed).

#### 2.4 Variance Decomposition, Outcomes, and Confirmatory Inference (Level 2 — `Nadpis2`)
- **P2.4.1 — Per-instance balanced random-effects ANOVA:** State L1-normalisation, method-of-moments variance components (`seed`, `bootstrap`, `seed × bootstrap`, `repeat`; negative estimates floored at 0; TreeSHAP residual counts as retraining; LR has `bootstrap` and `repeat` only), L1-normalised mean-$|\text{attribution}|$ feature weights, zero-variance feature exclusion (weight 0), exclusion/count reporting of all-zero-variance instances, and separate descriptive between-instance variance. Present **Equation (1)** (variance share aggregation).
- **P2.4.2 — Pairwise agreement & confirmatory tests (H1–H4):** Adaptive top-$k$ size $k = \min(5, \lfloor p/2 \rfloor)$ (`phoneme` $k = 2$, others $k = 5$), Spearman rank correlation, sign agreement over top-$k$ union (`zero_sign_tol = 1e-12`); mean over pairs within an instance, then median over instances. Dataset ($n = 16$) as unit of analysis: H1 & H2 exact Wilcoxon one-sided (`greater`) with Holm over 8 and 3 tests; H3 count against $\tau = 0.8$ with 2,000-resample bootstrap 95% CI; H4 two-sided Friedman + two-sided paired Wilcoxon with Holm over 3 pairs.
- **P2.4.3 — Exploratory secondary measures (closed at prespecification):** List the five exploratory measures (AUC spread vs agreement, encoded width $p$ vs agreement, prediction-consensus stratification at threshold 0.5, global importance stability/ANOVA, and dataset collinearity vs seed share).

#### 2.5 Prespecification, Deviation 1, Reproducibility, and AI Tool Disclosure (Level 2 — `Nadpis2`)
- **P2.5.1 — Prespecification & Deviation 1:** Plan frozen at commit `030db449e` before WP5 (keep body double-blind: omit author-identifying GitHub URLs from the body; place repository URL only in front-matter Data Availability). Document **Deviation 1** (`d5790324a`, PI-approved 2026-12-29 / 2026-12-30): 31-bit birthday coincidences across distinct `(explainer, instance)` groups caused 3 shards (`ozone_level/mlp`, `pc4/xgb`, `phoneme/xgb`) to fail the overly strict shard-wide uniqueness check and motivated stopping `electricity/rf` early after `compas/rf` finished; narrowing the check to per-`(explainer, instance)` without altering seed derivation had zero effect on values; all 64 shards completed (60 main run + 4 rerun; 45.38 h active wall time vs 16–35 h pilot projection and 96 h ceiling; 0 convergence warnings).
- **P2.5.2 — Transparent AI tool disclosure (required by AIP Ethics Policy in Methods):** State clearly **all** AI tools used and their exact roles: **Antigravity / Gemini** (experiment runner and analysis scripting, invariant unit tests, run orchestration, pilot/full reports, and — if used in Step 2 — manuscript drafting and DOCX/LaTeX formatting assistance) and **Claude** (analysis-plan review, independent analysis rerun, and result verification), all operated under human-author governance with independent human verification of every test, statistical output, citation, and sentence. Must match the front-matter `Statement on the Use of Artificial Intelligence Tools` (which replaces `000037.docx`'s default no-AI sentence).

### 3. Results (Level 1 — `Nadpis1`)

#### 3.1 Run Integrity and Equal-Accuracy Diagnostics (Level 2 — `Nadpis2`)
- **P3.1.1 — Execution & AUC tolerance spread:** Report 64/64 shards, 1,280 models, 0 convergence warnings, 12/16,000 zero-variance cell-instances excluded. Present the **equal-accuracy caveat** upfront: **1,052 / 1,280 models (82.2%)** fall within $\pm 0.01$ of grid median AUC, and **32 / 64 grids** have all models within tolerance (`lr`: 12/16, `xgb`: 9/16, `rf`: 6/16, `mlp`: 5/16; only 4 datasets have RF, XGB, and MLP all within tolerance simultaneously — `adult`, `electricity`, `magic_telescope`, `phoneme`). Reference **Table 1**.

#### 3.2 Retraining Variance Dominates Explainer Noise (H1) (Level 2 — `Nadpis2`)
- **P3.2.1 — H1 primary results:** Report all 8/8 significant tests ($p_{\text{Holm}} \le 0.000153$; median `retraining − repeat` share: KernelSHAP `+0.957` to `+0.996`, LIME `+0.722` to `+0.958`). Note `phoneme` KernelSHAP exactness (`repeat ≈ 0`) and LIME's larger repeat share on RF (`0.1389`) and XGB (`0.1203`) reflecting its pilot shortfall, yet retraining still dominates by > +0.72. Reference **Table 2** and **Figure 1**.

#### 3.3 Data Resampling Dominates Algorithmic Randomness (H2) (Level 2 — `Nadpis2`)
- **P3.3.1 — H2 primary results:** Report all 3/3 significant tests (`rf` TreeSHAP `+0.435`, $p_{\text{Holm}} = 4.58 \times 10^{-5}$; `xgb` TreeSHAP `+0.546`, $p_{\text{Holm}} = 4.58 \times 10^{-5}$; `mlp` KernelSHAP `+0.320`, $p_{\text{Holm}} = 8.39 \times 10^{-4}$). Note the substantial `seed × bootstrap` interaction share (`0.467` RF TreeSHAP, `0.355` XGB TreeSHAP, `0.306` MLP KernelSHAP) alongside the main `seed` share (`0.0365` RF, `0.0342` XGB, `0.1343` MLP). Reference **Table 2** and **Figure 1**.

#### 3.4 Attribution Shifts Persist Without Explainer Noise (H3) and Vary by Model Family (H4) (Level 2 — `Nadpis2`)
- **P3.4.1 — H3 primary results:** Exact TreeSHAP median between-retraining top-$k$ Jaccard falls below $\tau = 0.8$ on **15 / 16 datasets (93.75%)** for RF (median `0.5285`, 95% CI `[0.5020, 0.6541]`; only `phoneme` exceeds 0.8 at `0.8133`) and **16 / 16 datasets (100%)** for XGBoost (median `0.5120`, 95% CI `[0.4527, 0.6920]`), while sign agreement on the top-$k$ union remains high (`0.9821` RF, `0.9544` XGB). Reference **Table 2** and **Figure 2**.
- **P3.4.2 — H4 primary results:** KernelSHAP between-retraining top-$k$ Jaccard differs across families (Friedman $\chi^2_F = 7.875$, $p = 0.0195$); pairwise Holm tests show **RF > MLP** (`+0.0642`, $p_{\text{Holm}} = 0.0125$) and **XGB > MLP** (`+0.0526`, $p_{\text{Holm}} = 0.0499$), while **RF vs XGB** does not differ (`+0.0101`, $p_{\text{Holm}} = 0.6322$). Reference **Table 2** and **Figure 3**.

#### 3.5 Within-Tolerance AUC Sensitivity Analysis (Level 2 — `Nadpis2`)
- **P3.5.1 — Sensitivity findings & small-$n$ caveat:** Report exact sensitivity results from `full_summary.json` (**Table 3**): H3 stays supported (`5/6` RF, `9/9` XGB), H2 stays significant for RF (`n = 6`, $p_{\text{Holm}} = 0.0313$) and XGB (`n = 9`, $p_{\text{Holm}} = 0.0059$) and positive but non-significant for MLP (`n = 5`, $+0.068$, $p_{\text{Holm}} = 0.219$), H1 retains large positive medians (`+0.559` to `+0.998`) with exact-test power ceilings at `n = 5` and `n = 6` limiting Holm significance to LR (`n = 12`) and XGB KernelSHAP (`n = 9`), and H4 Friedman remains significant (`n = 4`, $\chi^2_F = 6.50$, $p = 0.0388$) while exact two-sided pairwise tests cannot drop below $p = 0.125$ at `n = 4`.

#### 3.6 Exploratory Secondary Analyses (Level 2 — `Nadpis2`, explicitly labelled *Exploratory*)
- **P3.6.1 — AUC spread and encoded width $p$ (Exploratory; unadjusted $p$ across 44 exploratory correlations):** Explicitly state that none of the **44 exploratory cross-dataset correlations** are multiplicity-adjusted. Report the strong negative correlation between grid `auc_spread` and between-retraining top-$k$ Jaccard across every family and explainer ($\rho = -0.615$ to $-0.802$, all unadjusted $p \le 0.0113$), whereas `encoded_p` shows weak, non-significant correlations ($\rho = -0.329$ to $+0.009$, all unadjusted $p \ge 0.21$). Reference **Figure 4** and **Table 4**.
- **P3.6.2 — Prediction consensus, global importance, and collinearity (Exploratory; no multiplicity correction):** Report prediction-consensus vs non-consensus Jaccard (consensus higher on MLP [`0.524` vs `0.440` KS], similar or slightly lower on LR/RF/XGB where non-consensus counts are small [4–14.5 median instances]); global importance stability (higher rank stability `0.78–0.90` Spearman for LR/RF/XGB, `0.62–0.80` MLP, with > 98.9% retraining share); and **all three** collinearity relations vs seed share for MLP KernelSHAP — **`median |r|` is negative ($\rho = -0.506$, unadjusted $p = 0.0456$)**, while **`max |r|` ($\rho = +0.636$, $p = 0.0081$) and condition number ($\rho = +0.612$, $p = 0.0118$) are positive** — alongside absent/weak correlations across all three metrics for RF and XGBoost under fixed hyperparameters. Reference **Table 4**.

### 4. Discussion (Level 1 — `Nadpis1`)

- **P4.1 — Synthesis of H1–H4:** Interpret the core empirical finding strictly within the study's scope: at adequate budgets, attribution instability is primarily a property of **model retraining** (dominated by data resampling and seed × bootstrap interaction), not explainer Monte Carlo noise, and persists under noise-free exact TreeSHAP.
- **P4.2 — Comparison with prior and concurrent literature:** Situate findings against Hwang et al. (2026) (who bundle background resampling into explainer noise and vary only training seed), Laberge et al. (2023) / Apicella et al. (2027) (Rashomon/stochasticity), and the two concurrent preprints (Caraker et al., 2026 — why our fixed-hyperparameter XGBoost seed share is `0.034` whereas tuned best-of-30 global importance shows larger model-selection share; Pant, 2026 — alignment on bootstrap dominance).
- **P4.3 — Practical implications for XAI auditing:** Recommend reporting retraining-multiplicity intervals (at least across bootstrap resamples) alongside single-model attributions, and note that raising explainer budgets beyond adequacy cannot remove retraining variance.
- **P4.4 — Limitations and threats to validity:** Explicitly cover all required limitations:
  1. **Equal-accuracy caveat:** 1,052/1,280 models within ±0.01 AUC and small-dataset grids (`german_credit`, `pc3`, `kc1`) exhibit wide bootstrap AUC spreads, strongly associated with lower Jaccard (Exploratory 5.3); within-tolerance sensitivity confirms direction but has low exact-test power (`n = 4–6`).
  2. **Opportunistic retraining multiplicity vs full Rashomon set:** 25 retrained models sample only a small neighborhood of the Rashomon set; fixed hyperparameters exclude tuning multiplicity.
  3. **Explainer & dataset scope:** LIME's pilot budget shortfall on `adult` (~0.78 at 10,000 samples); `phoneme` ($p = 5$) exact KernelSHAP enumeration; fixed `K = 100` background (background-draw variance intentionally held constant); 16 binary tabular OpenML benchmarks only.
  4. **Deviation 1 transparency:** Cross-group 31-bit seed coincidences on 4 shards and early stop of `electricity/rf` documented with zero effect on values.

### 5. Conclusion (Level 1 — `Nadpis1`)

- **P5.1 — Concise takeaways & future work:** Three concise, evidence-bound takeaways tied directly to H1–H4 and the equal-accuracy caveat, plus concrete next steps (combining retraining variance with background resampling and hyperparameter-tuning multiplicity).

### References (Level 1 — `Nadpis1`)
- Alphabetical APA 7 list with DOIs (**22 references** per author decision 2026-12-30: **18 / 22 [81.8%]** from 2024 or later and **18 / 22 [81.8%]** WoS/Scopus-indexed including the foundational `lundberg2017unified` (SHAP, KernelSHAP) and `ribeiro2016why` (LIME), with `donnelly2023rid` removed; 2 required project boundary citations [Papers E & F], and 2 clearly labelled concurrent preprints [`caraker2026firstmover`, `pant2026calibrating`]; no further pre-2024 reference; TreeSHAP, random forest and XGBoost are named by software and version).

---

## 4. Planned Tables (4) and Figures (4)

### Planned Tables (within 2–4 target)

| Table | Placement | Content | Exact Data Source |
| --- | --- | --- | --- |
| **Table 1** | Sec. 2.1 / 3.1 | 16-dataset pool (`p`, `k`), median test AUC, AUC spread, and models within `±0.01` per family (summary of the 64 grids; flags the 32 all-within-tolerance grids) | `full_cells.csv` + `experiments/exp_i/full/*/*/meta.json` |
| **Table 2** | Sec. 3.2–3.4 | Primary confirmatory results for **H1, H2, H3, and H4** (`n = 16`): median differences/counts, test statistics, raw $p$, Holm $p$, 95% CIs, and decisions | `full_summary.json → primary_hypotheses` |
| **Table 3** | Sec. 3.5 | Within-AUC-tolerance (`±0.01`) **sensitivity analysis** for H1–H4 showing exact `n` datasets retained per arm (`12, 9, 6, 5, 4`), effects, raw $p$, and Holm $p$ | `full_summary.json → sensitivity_within_auc_tolerance` |
| **Table 4** | Sec. 3.6 | **Exploratory** secondary measures summary (clearly labelled *Exploratory*; explicitly noting **no multiplicity correction across the 44 correlations**): median prediction-consensus vs non-consensus Jaccard, global importance Spearman & ANOVA shares, and `auc_spread`, `encoded_p`, and all three collinearity metrics (`median |r|`, `max |r|`, `cond`) vs `seed_share` | `full_summary.json → exploratory_secondary` |

### Planned Figures (within 2–4 target; all ≥ 300 DPI, ≥ 1,000 px wide, PNG + PDF vector masters)

| Figure | Placement | Visual Design & Message | Exact Data Source |
| --- | --- | --- | --- |
| **Figure 1** | Sec. 3.2–3.3 | **Stacked horizontal variance-share decomposition** (10 explainer × family arms, median across 16 datasets: `bootstrap`, `seed`, `seed × bootstrap`, `repeat`) visually anchoring **H1** (retraining vs repeat) and **H2** (bootstrap vs seed) in one glance | `full_cells.csv` (`seed_share`, `bootstrap_share`, `seed_x_bootstrap_share`, `repeat_share`) |
| **Figure 2** | Sec. 3.4 (H3) | **Per-dataset exact TreeSHAP between-retraining top-$k$ Jaccard** dot/dumbbell plot across all 16 datasets for RF and XGBoost against the $\tau = 0.8$ threshold line, marking all-within-tolerance grids with filled vs hollow markers | `full_cells.csv` (`explainer == "treeshap"`, `retraining_jaccard`, `all_within_auc_tolerance`) |
| **Figure 3** | Sec. 3.4 (H4) | **Model-family comparison on KernelSHAP** (paired dataset distributions / strip + median + IQR across LR, RF, XGB, MLP) highlighting Friedman $p = 0.0195$ and RF/XGB > MLP | `full_cells.csv` (`explainer == "kernelshap"`, `retraining_jaccard`) |
| **Figure 4** | Sec. 3.6 (Exploratory) | **Two-panel exploratory diagnostic:** (A) `auc_spread` vs between-retraining top-$k$ Jaccard across 16 datasets (showing why wider AUC spreads lower agreement, $\rho \approx -0.73$); (B) Local vs Global retraining Spearman & consensus vs non-consensus Jaccard | `full_cells.csv` + `full_summary.json → exploratory_secondary` |
