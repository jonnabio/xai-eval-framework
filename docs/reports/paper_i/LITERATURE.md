# Paper I (RI-002 / G3): Verified Literature Review and Novelty Assessment (WP1)

**Date:** 2026-12-22 (revised 2026-12-24 after PR #203 audit)
**Role:** Scientific Advisor (search, primary-source verification, novelty gate) -> Scientific Editor (synthesis and BibTeX curation)
**Lane:** `paper-i` (`paper/i-wp1-literature`)
**Plan reference:** [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md) (Draft 1, 2026-12-21; not prespecified) and [ADR-0025](../../adr/0025-paper-i-retraining-stability.md)
**Bibliography file:** [references.bib](references.bib)

---

## 1. Executive Novelty Verdict (STOP Gate for PI Review)

**Positioning principle:** Paper I's novelty and scientific framing are anchored on **peer-reviewed and accepted literature** — primarily `hwang2026multiplicity` (accepted at NeurIPS 2026, Evaluations and Datasets Track) together with the peer-reviewed journal and conference literature (`laberge2023partial`, `muller2023empirical`, `donnelly2023rid`, `rudin2024amazing`, `biecek2024question`, `kobylinska2024medical`, `gunasekaran2024mamcr`, `hwang2025representation`, `lin2025credit`, `saadallah2025regularization`, `spieker2026metamorphic`, `donnelly2026universe`, `cavus2026rashomon`, `haghighat2026resolving`, `gao2026uncertainty`, and `apicella2027stochasticity`). Concurrent unreviewed preprints — specifically `caraker2026firstmover` (under review) and `pant2026calibrating` (self-archived preprint) — are treated strictly as complementary unreviewed work; **no claim in Paper I rests on a preprint alone**.

**Overall verdict:** None of the reviewed works — and in particular **none of the three closest 2026 works** (`hwang2026multiplicity`, `caraker2026firstmover`, `pant2026calibrating`) — answers Paper I's full crossed design and four hypotheses (**H1–H4**) together. Paper I's specific combination — a balanced $5 \times 5$ crossed **model-seed $\times$ bootstrap-resampling** grid under fixed hyperparameters and a fixed feature encoder, paired with **exact interventional TreeSHAP** (zero explainer noise), **pilot-calibrated fixed-background KernelSHAP (`l1_reg=False`)**, and **declared-contribution LIME** (RCA-005), across **16 real tabular datasets** and **4 model families** (including a verifiable Logistic Regression zero-seed-variance control) with dataset-level inferential testing — remains distinct.

**Three closest 2026 works bordering individual hypotheses:**

1. **Hwang et al. (2026), *Explanation Multiplicity in SHAP* (`hwang2026multiplicity`, accepted at NeurIPS 2026, Evaluations and Datasets Track; peer-reviewed anchor):**
   - *What is established:* Introduces a dual-seed protocol comparing *model-induced* variability (varying training seed with fixed explainer) against *explainer-induced* variability (varying background resampling on a fixed model) in KernelSHAP and PermutationSHAP across 4 tabular datasets (*ACS Income*, *German Credit*, *GMSC*, *Diabetes*) and 5 model families (DT, RF, XGBoost, MLP, FT-Transformer) at $K = 100$ and up to $\min(2^d, 1024)$ coalitions. Background resampling is part of explainer-induced variability, internal coalition sampling is not controlled by the seed parameter in the subsampled setting, and model-induced variability varies the training seed only (no bootstrap resampling). Their pooled collection across background-selection methods is not a full factorial experiment: Random and K-Means include both model-seed and background-seed pools, whereas PredStrat and CTE include only the background-seed pool (Sec. 4).
   - *Constraint on Paper I (**H1**):* On *German Credit* and *Diabetes*, model-induced disagreement is generally greater; on *ACS Income* and *GMSC*, explainer-induced disagreement is greater. Paper I cannot claim to be the first comparison of model vs. explainer variability in SHAP.
   - *Gap Paper I fills:* Hwang et al. explicitly state that their distributions *"do not establish formal variance dominance"* (Appendix E), do not cross training seed with bootstrap resampling (**H2**), do not evaluate exact TreeSHAP (**H3**) or LIME (left to future work, **H1**), omit Logistic Regression, and do not perform dataset-level inferential tests across 16 datasets (**H1–H4**). Paper I holds one $K = 100$ background fixed across repeats and calibrates explainer budgets via its pilot, separating pure explainer sampling noise from crossed seed $\times$ bootstrap retraining.

2. **Caraker, Arnold, & Rhoads (2026), *First-Mover Bias in Gradient Boosting Explanations* (`caraker2026firstmover`, arXiv:2603.22346v2; under review, `"Major revision for TMLR"` per arXiv v2 comment — concurrent unreviewed work):**
   - *What is established:* Investigates sequential residual dependency ("first-mover bias") in XGBoost interventional TreeSHAP under multicollinearity on synthetic data ($N = 5{,}000$, $P = 50$) and 3 real datasets. In Sec. 6.2, conducts a $7 \times 7$ crossed factorial experiment (7 data seeds $\times$ 7 model seeds $= 49$ cells) with two-way ANOVA at $\rho = 0.9$: for `Single Best`, model selection accounts for **40.6%** of total variance vs. **37.6%** for data sampling (residual 21.8%); for `DASH (MaxMin)`, data accounts for **73.6%** vs. **16.2%** for model selection (residual 10.2%).
   - *Primary-source audit of ambiguities:* Table 2 defines `Single Best` as the best of 30 hyperparameter-tuned models, and Sec. 3.1 (Eq. 1) defines the global importance vector $\bar{I}_j(f_\theta) = \frac{1}{N'}\sum_i |\phi_j^{(i)}(f_\theta)|$. However, **Sec. 6.2 and footnotes 3–4 of the paper text do not explicitly state** what one `model_seed` varies inside the $7 \times 7$ factorial or explicitly name the ANOVA target vector (footnote 3 says only *"one $P$-dimensional importance vector"*). Inspection of the accompanying code repository (`github.com/DrakeCaraker/dash-shap`, `run_experiments_parallel.py`, `_run_crossed_data_seed`, and `results/tables/variance_decomposition_crossed.json`) settles both: each `model_seed` is passed to `SingleBestBaseline(n_trials=30, seed=model_seed)` (and `DASHPipeline(M=200, K=30, ..., seed=model_seed)`), and each cell stores `global_importance_`.
   - *Complementarity with Paper I (**H2**):* Caraker et al.'s crossed ANOVA covers global importance for XGBoost on one synthetic correlated linear DGP; Paper I evaluates local (instance-level) attributions under fixed hyperparameters across 16 real datasets, four model families (RF, XGBoost, MLP, LR), and three explainers (TreeSHAP, KernelSHAP, LIME).

3. **Pant (2026), *Calibrating Explanation Stability* (`pant2026calibrating`, Zenodo v1.0 `10.5281/zenodo.23449898`, concept DOI `10.5281/zenodo.23449897`; self-archived preprint by an independent researcher — concurrent unreviewed work):**
   - *What is established (verified directly from the Zenodo record and attached PDF `SHAP_calibration_manuscript_Clean.pdf`, 8 pp.):* Across 13 real tabular datasets and 3 model classes (RF, XGBoost, L2-regularized logistic regression), compares exact SHAP changes under 1–10% independent and correlation-preserving Gaussian input noise against a retraining floor of 10 stratified bootstrap resamples (Sec. 3). Exact SHAP is computed via path-dependent `TreeExplainer` for RF/XGBoost and the analytic form for logistic regression in each model's native output space (Sec. 3, "Explanations"). Inference uses `(dataset, model)` pairs with cluster-bootstrap 95% CIs and Wilcoxon signed-rank tests with Holm correction (Sec. 3, "Statistics"; Sec. 4, Table 3). Global SHAP rankings change 5–7% as much under 5% input noise as under retraining for tree ensembles (Holm $p \le 0.0012$ vs. prediction shifts). Local explanations at 10% noise change comparably to retraining and track prediction flips — labelled **exploratory** (Zenodo abstract gives $\rho \approx 0.6$ without sample size; PDF Sec. 4 reports Spearman $\rho = 0.61$ at 5% and $0.65$ at 10% across $n = 39$ dataset–model units, explicitly noting units are not independent across models).
   - *Complementarity with Paper I (**H1, H2, H4**):* Compares *input perturbation noise* against *bootstrap retraining* rather than *explainer sampling noise* against retraining (**H1**); primary analysis does not cross model seed with bootstrap resampling (**H2**; a post hoc RF seed-only floor is noted in Sec. 4); and explicitly leaves KernelSHAP, LIME, and neural networks untested (Sec. 5, Limitation 2).

---

## 2. Reference Verification, Age Compliance, and Publication Status Table

Every entry in [references.bib](references.bib) was verified programmatically on **2026-12-24** against the **`doi.org` Handle API** (`responseCode == 1`), **Crossref / DataCite REST APIs**, and **official publisher pages** (PMLR `v300/donnelly26a.html`, CEUR-WS `Vol-4017`, `proceedings.neurips.cc`, and Zenodo API records `23449897`/`23449898`).

**Pre-submission verification rule:** Recheck every preprint, accepted, and under-review entry against official publisher pages immediately before manuscript submission, upgrading any newly published item to its archival proceedings or journal citation and DOI.

### Summary Counts

| Check / Category | Count / Share | Rule / Target |
| --- | --- | --- |
| Total verified entries in `references.bib` | **29** | All verified against primary source |
| Resolving DOI handles (`doi.org` code 1) | **29 / 29 (100%)** | 100% required (`.aceconfig`) |
| Crossref / DataCite metadata verified | **29 / 29 (100%)** | 100% required (WP1) |
| Dated 2024 or later (all entries) | **26 / 29 (89.7%)** | $\ge 80\%$ required (`.aceconfig`) |
| Dated 2024 or later (excluding author boundary Papers A, E, F) | **23 / 26 (88.5%)** | $\ge 80\%$ even without self-citations |
| **Peer-reviewed** | **18 / 29 (62.1%)** | Anchors Paper I framing |
| **Accepted** (proceedings not yet published) | **1 / 29 (3.4%)** | `hwang2026multiplicity` |
| **Under review** (unreviewed preprints) | **2 / 29 (6.9%)** | `caraker2026firstmover`, `fataki2026nids` |
| **Preprint** (unreviewed) | **7 / 29 (24.1%)** | Recheck before submission |
| **Dataset** (code/data archive) | **1 / 29 (3.4%)** | `herrera2026dataset` (Zenodo v0.15.0; Paper F itself is a separate entry, in press at JCSI) |

### Per-Reference Status Register

| Key | Year | Venue / Source | Status | Verified DOI |
| --- | --- | --- | --- | --- |
| `apicella2027stochasticity` | 2027 | *Neurocomputing*, 714, 135822 | Peer-reviewed | `10.1016/j.neucom.2026.135822` |
| `spieker2026metamorphic` | 2026 | *IEEE COMPSAC 2026*, pp. 2477–2482 | Peer-reviewed | `10.1109/COMPSAC69091.2026.00371` |
| `donnelly2026universe` | 2026 | *AISTATS 2026*, PMLR 300, pp. 802–810 | Peer-reviewed | `10.48550/arXiv.2510.12734` |
| `gao2026uncertainty` | 2026 | *ICPRAM 2026*, pp. 435–442 | Peer-reviewed | `10.5220/0014435900004067` |
| `cavus2026rashomon` | 2026 | *Information Systems Frontiers* (online) | Peer-reviewed | `10.1007/s10796-026-10698-3` |
| `haghighat2026resolving` | 2026 | *AAAI 2026*, 40(44), pp. 37435–37442 | Peer-reviewed | `10.1609/aaai.v40i44.41076` |
| `herrera2026framework` | 2026 | *RIMI*, (3) [Paper A] | Peer-reviewed | `10.69850/rimi.vi3.307` |
| `herrera2026agreement` | 2026 | *AAIR*, 6 [Paper E] | Peer-reviewed | `10.54569/aair.2067827` |
| `hwang2025representation` | 2025 | *ACM FAccT 2025*, pp. 1588–1601 | Peer-reviewed | `10.1145/3715275.3732105` |
| `lin2025credit` | 2025 | *Risks*, 13(12), 238 | Peer-reviewed | `10.3390/risks13120238` |
| `saadallah2025regularization` | 2025 | *xAI 2025 LBW/Demos/DC*, CEUR-WS 4017, pp. 9–16 | Peer-reviewed | `10.48550/arXiv.2507.23665` |
| `kobylinska2024medical` | 2024 | *IEEE JBHI*, 28(11), pp. 6454–6465 | Peer-reviewed | `10.1109/JBHI.2024.3443069` |
| `gunasekaran2024mamcr` | 2024 | *SN Computer Science*, 5(5), 503 | Peer-reviewed | `10.1007/s42979-024-02810-8` |
| `rudin2024amazing` | 2024 | *ICML 2024 Spotlight*, PMLR 235 | Peer-reviewed | `10.48550/arXiv.2407.04846` |
| `biecek2024question` | 2024 | *ICML 2024*, PMLR 235, pp. 3996–4006 | Peer-reviewed | `10.48550/arXiv.2402.13914` |
| `laberge2023partial` | 2023 | *JMLR*, 24(364), pp. 1–50 | Peer-reviewed | `10.48550/arXiv.2110.13369` |
| `muller2023empirical` | 2023 | *ECML PKDD 2023*, LNCS, pp. 462–478 | Peer-reviewed | `10.1007/978-3-031-43418-1_28` |
| `donnelly2023rid` | 2023 | *NeurIPS 2023*, 36, pp. 6267–6279 | Peer-reviewed | `10.52202/075280-0274` |
| `hwang2026multiplicity` | 2026 | NeurIPS 2026 (E&D Track); arXiv:2601.12654 | Accepted | `10.48550/arXiv.2601.12654` |
| `herrera2026dataset` | 2026 | Zenodo v0.15.0 (code and data archive for Paper F; Paper F itself is a separate entry, in press at JCSI) | Dataset | `10.5281/zenodo.23325483` |
| `caraker2026firstmover` | 2026 | arXiv:2603.22346v2 (arXiv comment: major rev. TMLR) | Under review | `10.48550/arXiv.2603.22346` |
| `fataki2026nids` | 2026 | arXiv:2612.24426v1 (arXiv comment: submitted) | Under review | `10.48550/arXiv.2612.24426` |
| `pant2026calibrating` | 2026 | Zenodo v1.0 (independent researcher) | Preprint | `10.5281/zenodo.23449898` |
| `xiang2026roshap` | 2026 | arXiv:2605.15154v1 | Preprint | `10.48550/arXiv.2605.15154` |
| `rawal2026disambiguate` | 2026 | arXiv:2601.08703v1 (non-archival MURE @ AAAI 2026) | Preprint | `10.48550/arXiv.2601.08703` |
| `zhu2026interval` | 2026 | arXiv:2610.11953v1 | Preprint | `10.48550/arXiv.2610.11953` |
| `williams2026bagging` | 2026 | arXiv:2604.17694v1 | Preprint | `10.48550/arXiv.2604.17694` |
| `bensmail2025genepanels` | 2025 | arXiv:2512.22240 | Preprint | `10.48550/arXiv.2512.22240` |
| `li2024guidance` | 2024 | arXiv:2407.18482v1 | Preprint | `10.48550/arXiv.2407.18482` |

---

## 3. Comparison Against the Three Closest 2026 Works & Hypothesis Coverage Matrix

### Side-by-Side Comparison of the Three Closest 2026 Works vs. Paper I

| Dimension | `hwang2026multiplicity` (Accepted, NeurIPS 2026) | `caraker2026firstmover` (Under review, preprint) | `pant2026calibrating` (Preprint, Zenodo v1.0) | **Paper I (Plan Draft 1)** |
| --- | --- | --- | --- | --- |
| **Explainers** | KernelSHAP, PermutationSHAP | Interventional TreeSHAP (attribution-agnostic LIME demo in App. G only) | Exact SHAP: path-dependent `TreeExplainer` (RF, XGBoost) and analytic form (LR) (PDF Sec. 3) | **Exact interventional TreeSHAP + KernelSHAP (`l1_reg=False`) + LIME (contributions)** |
| **Explainer noise** | Background resampling + uncontrolled internal coalition seed | None (TreeSHAP deterministic) | None (compares *input* Gaussian noise, not explainer sampling repeats) | **Fixed $K=100$ background; pure coalition/perturbation repeats ($J=3$)** |
| **Retraining factors** | Training seed only (grid-search tuned per fold); no bootstrap | $7 \times 7$ data seed $\times$ model seed ANOVA at $\rho = 0.9$ (paper Sec. 6.2 does not state what `model_seed` varies; repo `run_experiments_parallel.py` passes `seed=model_seed` to 30-trial `SingleBestBaseline` and `DASHPipeline`) | 10 stratified bootstrap resamples (primary); post hoc RF seed-only floor (PDF Sec. 4) | **Crossed $5 \times 5$ model seed $\times$ bootstrap, fixed hyperparameters, fixed encoder** |
| **Model families** | DT, RF, XGBoost, MLP, FT-Transformer (no LR) | XGBoost (RF discussed as independence control) | RF, XGBoost, L2-regularized LR (no MLP) | **RF, XGBoost, MLP + LR (verifiable zero-seed control)** |
| **Level & Outcomes** | Local: $\ell_2$, Top-$k$ Jaccard, $1 - \text{RBO}$ | Global importance (paper Sec. 6.2 footnote 3 says "$P$-dimensional importance vector"; repo stores `global_importance_`, Eq. 1) | Global: weighted/unweighted Kendall $\tau$, Top-5 Jaccard; Local: cosine, relative $L_2$; Prediction: flip rate, TV (PDF Sec. 3) | **Local: Top-$k$ Jaccard, Spearman, sign agreement + variance decomposition** |
| **Datasets & Inference** | 4 real datasets; descriptive exceedance over null baselines | 1 synthetic linear DGP (crossed ANOVA) + 3 real datasets (no crossed ANOVA) | 13 real datasets; `(dataset, model)` cluster-bootstrap CIs + Wilcoxon signed-rank with Holm (PDF Sec. 3, Table 3) | **16 real datasets; dataset-level Wilcoxon / Friedman with Holm** |

*Uncontested territory relative to these three works:* **None of these three works** evaluates LIME under crossed retraining against LIME's own perturbation noise with declared slope-to-contribution semantics (RCA-005); **none of these three works** pairs exact interventional TreeSHAP directly alongside stochastic KernelSHAP (`l1_reg=False`) and LIME on identical crossed seed $\times$ bootstrap retraining grids; **none of these three works** runs a confounder-free dataset-level cross-family test across RF, XGBoost, and MLP on one common explainer plus a verified deterministic LR control across 16 real tabular datasets; and **none of these three works** tests attribution sign agreement on top features across retrainings vs. explainer repeats.

### Hypothesis-by-Hypothesis Coverage Matrix

| Hypothesis | Closest Prior Work | What Prior Work Establishes (Verified) | What Remains Unanswered by These Works (Paper I) |
| --- | --- | --- | --- |
| **H1** (Retraining vs. explainer noise) | `hwang2026multiplicity` (accepted), `fataki2026nids` (under review), `pant2026calibrating` (preprint) | Hwang et al. show explainer variability (background resampling + uncontrolled coalition seed) exceeds model-seed variability on 2 larger datasets; Fataki & Motumbe audit 3 NIDS datasets; Pant compares input Gaussian noise (not explainer repeats) against bootstrap retraining. | Dataset-level inferential test ($n = 16$) comparing crossed **seed $\times$ bootstrap** retraining against **fixed-background, pilot-calibrated** explainer repeats for **both KernelSHAP (`l1_reg=False`) and declared-contribution LIME**. |
| **H2** (Bootstrap share $>$ seed share) | `apicella2027stochasticity` (peer-reviewed), `caraker2026firstmover` (under review), `williams2026bagging` (preprint), `xiang2026roshap` (preprint) | Apicella et al. isolate NN algorithmic stochasticity (init, batch order, dropout) without bootstrap; Caraker et al. run a $7 \times 7$ two-way ANOVA on synthetic global XGBoost importance (`Single Best` 40.6% model vs. 37.6% data; `DASH` 73.6% data vs. 16.2% model at $\rho = 0.9$); Williams & Schuler study predictive seed stability via bagging. | Instance-level crossed $5 \times 5$ **seed $\times$ bootstrap** variance decomposition under **fixed hyperparameters** across **16 real datasets** and **3 stochastic families (RF, XGBoost, MLP)** plus **LR** zero-seed control. |
| **H3** (Exact TreeSHAP disagreement without explainer noise) | `laberge2023partial` (peer-reviewed), `lin2025credit` (peer-reviewed), `zhu2026interval` (preprint), `pant2026calibrating` (preprint) | Laberge et al. derive Rashomon partial orders on 3 use cases; Lin & Wang measure XGBoost seed stability on 1 credit dataset ($W = 0.93$ top-5, $0.34$ mid-tier); Zhu et al. bound leaf-level Shapley intervals without retraining; Pant reports global/local bootstrap retraining shifts on 13 datasets using path-dependent TreeSHAP. | Multi-dataset ($n = 16$) prespecified threshold test ($\tau = 0.8$) of **instance-level** exact interventional TreeSHAP agreement (fixed $K = 100$ masker) under crossed retraining for both RF and XGBoost. |
| **H4** (Model family matters on common KernelSHAP) | `hwang2026multiplicity` (accepted), `muller2023empirical` (peer-reviewed), `spieker2026metamorphic` (peer-reviewed), `gao2026uncertainty` (peer-reviewed) | Hwang et al. observe neural models often exhibit higher variability on 4 datasets but note dataset/source dependence without formal cross-family inference; Müller et al. and Spieker et al. compare across Rashomon sets on small dataset pools without a common KernelSHAP ANOVA. | Confounder-free cross-family Friedman + paired Wilcoxon-Holm test over **16 real datasets** using one common explainer (**KernelSHAP, `l1_reg=False`**, fixed $K = 100$) under matched crossed retraining grids. |

---

## 4. Per-Reference Synthesis and Verification Record

### Group A — Explanation Multiplicity, Retraining Stability, and Variance Decomposition

1. **`hwang2026multiplicity`** *(Accepted, NeurIPS 2026)* — Hwang, H., Lee, S., Rosenblatt, L., Whang, S. E., & Stoyanovich, J. (2026). *Explanation Multiplicity in SHAP: Characterization and Assessment*. Accepted at NeurIPS 2026 (Evaluations and Datasets Track); arXiv:2601.12654.
   - **What it shows:** Formalizes intra-method *explanation multiplicity* in KernelSHAP and PermutationSHAP using a dual-seed protocol (model training seed vs. background-sampling seed) across 4 tabular datasets (*ACS Income*, *German Credit*, *GMSC*, *Diabetes*) and 5 models (DT, RF, XGBoost, MLP, FT-Transformer) at $K = 100$ and $\le \min(2^d, 1024)$ coalitions. Shows $\ell_2$ distance masks top-$k$ Jaccard and RBO rank churn even on high-confidence predictions, with model-seed disagreement larger on the two smaller datasets and explainer-seed disagreement larger on the two larger datasets. Notes that background resampling is part of explainer-induced variability, internal coalition sampling is not controlled by the seed parameter in the subsampled setting, and the pooled collection across background-selection methods (Random/K-Means vs. PredStrat/CTE) is not a full factorial experiment (Sec. 4).
   - **How H1–H4 differ:** Explicitly disclaims formal variance dominance (Appendix E); omits bootstrap data resampling (H2), exact TreeSHAP (H3), LIME (H1), Logistic Regression, fixed-hyperparameter isolation (models are grid-search tuned per fold), and dataset-level inference over 16 datasets (H1–H4).
   - **Verification:** `https://doi.org/10.48550/arXiv.2601.12654` — `doi.org` handle code 1, DataCite & arXiv API (`2601.12654v3`, updated 2026-10-07), full HTML inspected. Official `proceedings.neurips.cc/paper_files/paper/2026` returned HTTP 404 on 2026-12-24 (proceedings not yet published).

2. **`apicella2027stochasticity`** *(Peer-reviewed)* — Apicella, A., Isgrò, F., Pollastro, A., & Prevete, R. (2027). *The impact of stochasticity on the Rashomon effect in machine learning*. *Neurocomputing*, 714, 135822.
   - **What it shows:** Independently controls three neural-network training stochasticity sources (weight initialization, mini-batch ordering, dropout) on tabular and image benchmarks, measuring solution-space multiplicity, predictive ambiguity, and decision-basis (XAI attribution) multiplicity. Shows these three dimensions are decoupled: larger empirical Rashomon sets do not automatically correspond to lower explanation agreement.
   - **How H1–H4 differ:** Neural networks and algorithmic stochasticity only; omits bootstrap resampling (H2), tree ensembles and linear baselines (H3, H4), and KernelSHAP/LIME explainer sampling repeats (H1).
   - **Verification:** `https://doi.org/10.1016/j.neucom.2026.135822` — `doi.org` handle code 1, Crossref verified (Vol. 714, p. 135822, print date 2027-02), arXiv `2609.32934v2` HTML inspected.

3. **`lin2025credit`** *(Peer-reviewed)* — Lin, L., & Wang, Y. (2025). *SHAP Stability in Credit Risk Management: A Case Study in Credit Card Default Model*. *Risks*, 13(12), 238.
   - **What it shows:** Trains 100 XGBoost models with different random seeds on the Default of Credit Card dataset (30,000 rows), finding strong SHAP rank consistency for the top-5 features (Kendall's $W = 0.93$) but low stability for six mid-importance features ($W = 0.34$).
   - **How H1–H4 differ:** Single dataset, single model family (XGBoost), model seeds only (no bootstrap resampling, no KernelSHAP/LIME explainer noise, no cross-family comparison).
   - **Verification:** `https://doi.org/10.3390/risks13120238` — `doi.org` handle code 1, Crossref & OpenAlex abstract verified.

4. **`gao2026uncertainty`** *(Peer-reviewed)* — Gao, Y., Özyilmaz, Ö., & Valdenegro-Toro, M. (2026). *Explanation Uncertainty in Tabular Data Models*. *Proceedings of ICPRAM 2026*, 435–442.
   - **What it shows:** Investigates interpretability of GBDT and tabular transformer models when post-hoc XAI is paired with uncertainty estimation across classification and regression tasks.
   - **How H1–H4 differ:** Evaluates uncertainty-quantified architectures rather than crossing model seed $\times$ bootstrap resampling against exact TreeSHAP and repeated KernelSHAP/LIME draws (H1–H4).
   - **Verification:** `https://doi.org/10.5220/0014435900004067` — `doi.org` handle code 1, Crossref & OpenAlex abstract verified.

5. **`caraker2026firstmover`** *(Under review — concurrent unreviewed preprint)* — Caraker, D., Arnold, B., & Rhoads, D. (2026). *First-Mover Bias in Gradient Boosting Explanations: Mechanism, Detection, and Resolution*. arXiv:2603.22346v2 (arXiv v2 comment: `"Major revision for TMLR"`).
   - **What it shows:** Identifies sequential residual dependency ("first-mover bias") in XGBoost interventional TreeSHAP under multicollinearity and proposes consensus averaging (DASH). In Sec. 6.2, conducts a $7 \times 7$ crossed factorial (7 data seeds $\times$ 7 model seeds $= 49$ cells) with two-way ANOVA at $\rho = 0.9$: for `Single Best`, model selection accounts for 40.6% of total variance vs. 37.6% for data sampling (residual 21.8%); for `DASH (MaxMin)`, data accounts for 73.6% vs. 16.2% for model selection (residual 10.2%). Sec. 6.2 and footnotes 3–4 of the paper text do not explicitly state what one `model_seed` varies or name the ANOVA target vector; inspection of `github.com/DrakeCaraker/dash-shap` (`run_experiments_parallel.py`, `_run_crossed_data_seed`, and `results/tables/variance_decomposition_crossed.json`) confirms `model_seed` is passed to `SingleBestBaseline(n_trials=30, seed=model_seed)` and `DASHPipeline(..., seed=model_seed)`, and the ANOVA target is `global_importance_` (global mean $|\phi|$, Eq. 1).
   - **How H1–H4 differ:** Concurrent unreviewed preprint; global importance on one synthetic linear DGP for the crossed ANOVA, XGBoost-focused (3 real datasets without crossed ANOVA), no instance-level top-$k$ agreement across 16 real datasets, no MLP/LR or KernelSHAP/LIME explainer-noise variance decomposition (H1, H4).
   - **Verification:** `https://doi.org/10.48550/arXiv.2603.22346` — `doi.org` handle code 1, DataCite, arXiv API (`2603.22346v2`), full HTML text, and GitHub repo inspected 2026-12-24.

6. **`pant2026calibrating`** *(Preprint — concurrent unreviewed preprint)* — Pant, B. R. (2026). *Calibrating Explanation Stability: Input Noise Moves SHAP Rankings Far Less Than Retraining Does*. Zenodo, Version 1.0 (self-archived by an independent researcher; not peer-reviewed).
   - **What it shows:** Verified directly from Zenodo record `23449898` and attached PDF `SHAP_calibration_manuscript_Clean.pdf`: across 13 real tabular datasets and 3 model classes (RF, XGBoost, L2-regularized LR), calibrates exact SHAP changes under 1–10% independent and correlation-preserving Gaussian input noise against a retraining floor of 10 stratified bootstrap resamples (PDF Sec. 3). Exact SHAP uses path-dependent `TreeExplainer` for RF/XGBoost and the analytic form for LR in native output space (PDF Sec. 3, "Explanations"). Inference uses `(dataset, model)` pairs with cluster-bootstrap 95% CIs and Wilcoxon signed-rank tests with Holm correction (PDF Sec. 3, "Statistics"; Sec. 4, Table 3). Global SHAP rankings change 5–7% as much under 5% input noise as under retraining for tree ensembles (Holm $p \le 0.0012$ vs. predictions). Local explanations at 10% noise shift comparably to retraining and track prediction flips — explicitly labelled **exploratory** (Zenodo abstract reports $\rho \approx 0.6$ without $n$; PDF Sec. 4 reports Spearman $\rho = 0.61$ at 5% and $0.65$ at 10% across $n = 39$ non-independent dataset–model units).
   - **How H1–H4 differ:** Concurrent unreviewed preprint; calibrates *input perturbation noise* rather than *explainer sampling noise* (H1), does not cross model seed with bootstrap resampling in its primary design (H2; post hoc RF seed-only floor in Sec. 4), and leaves KernelSHAP, LIME, and neural networks untested (Sec. 5, Limitation 2).
   - **Verification:** Version DOI `https://doi.org/10.5281/zenodo.23449898` (v1.0, 2026-10-18; concept DOI `10.5281/zenodo.23449897`) — both resolved via `doi.org` handle code 1, Zenodo API, DataCite (`IsVersionOf`/`HasVersion`), and full 8-page PDF read 2026-12-24.

7. **`xiang2026roshap`** *(Preprint)* — Xiang, L., Shi, L., Ye, Y., Jiang, B., Zhou, D., & Guo, F. (2026). *RoSHAP: A Distributional Framework and Robust Metric for Stable Feature Attribution*. arXiv:2605.15154.
   - **What it shows:** Models the distribution of SHAP attributions across bootstrap resamples via KDE and an asymptotic Gaussian approximation, proposing RoSHAP for stable feature selection on simulations and 4 real datasets (Golub, Musk v2, UJIIndoorLoc, CIFAR-10).
   - **How H1–H4 differ:** Unreviewed preprint proposing a bootstrap feature-selection metric; does not decompose algorithmic seed vs. bootstrap vs. explainer sampling variance (H1, H2) or test local stability across 16 tabular datasets and 4 families (H3, H4).
   - **Verification:** `https://doi.org/10.48550/arXiv.2605.15154` — `doi.org` handle code 1, DataCite, arXiv HTML inspected; re-searched Crossref/web 2026-12-24 (no published version found).

8. **`fataki2026nids`** *(Under review — preprint)* — Fataki, C. A., & Motumbe, P. K. (2026). *How Reliable Are SHAP and LIME Explanations for Network Intrusion Detection? Stability, Faithfulness and Manipulability*. arXiv:2612.24426.
   - **What it shows:** Audits TreeSHAP, KernelSHAP, and LIME on RF, XGBoost, and MLP across 3 flow-based NIDS datasets along stability (explainer seed, input jitter, retraining), faithfulness, and manipulation, reporting 87–100% LIME top-5 churn across seed reruns.
   - **How H1–H4 differ:** Unreviewed preprint; domain-specific 3-dataset security audit without crossed seed $\times$ bootstrap ANOVA (H2) or 16-dataset general tabular inference (H1–H4).
   - **Verification:** `https://doi.org/10.48550/arXiv.2612.24426` — `doi.org` handle code 1, DataCite & arXiv API (`2612.24426v1`, 2026-12-15) + HTML inspected.

9. **`bensmail2025genepanels`** *(Preprint)* — Bensmail, C., & Ommane, Y. (2025). *Similar Accuracy, Different Gene Panels: How Shifting the Hyperparameter Grid Changes Averaged Explanations*. arXiv:2512.22240.
   - **What it shows:** Fits 10,000 $L_2$-regularized logistic regression models (100 regularization strengths $\times$ 100 splits) on TCGA pan-cancer data, showing hyperparameter-grid placement shifts averaged LIME/explanation top-50 gene panels despite 0.06–0.21 pp accuracy differences.
   - **How H1–H4 differ:** Unreviewed preprint studying regularization-grid multiplicity for LR on one genomics task; supports Paper I's choice to hold hyperparameters fixed (Plan Sec. 3).
   - **Verification:** `https://doi.org/10.48550/arXiv.2512.22240` — `doi.org` handle code 1, DataCite & arXiv API verified; re-searched Crossref/web 2026-12-24 (no published version found).

### Group B — Rashomon Sets, Consensus Attributions, and Model/Explanation Multiplicity

10. **`laberge2023partial`** *(Peer-reviewed)* — Laberge, G., Pequignot, Y., Mathieu, A., Khomh, F., & Marchand, M. (2023). *Partial Order in Chaos: Consensus on Feature Attributions in the Rashomon Set*. *JMLR*, 24(364), 1–50.
    - **What it shows:** Extracts partial orders of local/global feature importance consistent across all models in tractable Rashomon sets (additive models, kernel ridge, random forests).
    - **How H1–H4 differ:** Normative consensus partial orders over tractable Rashomon sets; Paper I empirically quantifies opportunistic *retraining multiplicity* (seed $\times$ bootstrap) and separates it from explainer sampling noise (H1–H4).
    - **Verification:** `https://doi.org/10.48550/arXiv.2110.13369` (JMLR does not mint Crossref DOIs; arXiv DataCite DOI resolves with `journal_ref: Journal of Machine Learning Research, 2023, vol. 24, no 364, p. 1-50`) — `doi.org` handle code 1, DataCite & arXiv verified.

11. **`muller2023empirical`** *(Peer-reviewed)* — Müller, S., Toborek, V., Beckh, K., Jakobs, M., Bauckhage, C., & Welke, P. (2023). *An Empirical Evaluation of the Rashomon Effect in Explainable Machine Learning*. *ECML PKDD 2023*, LNCS, 462–478.
    - **What it shows:** Early quantitative empirical evaluation of how the Rashomon effect impacts comparability of explanations across datasets, models, attribution methods, and metrics.
    - **How H1–H4 differ:** Cross-model Rashomon disagreement without crossed seed $\times$ bootstrap retraining or balanced variance decomposition against explainer repeats (H1–H4).
    - **Verification:** `https://doi.org/10.1007/978-3-031-43418-1_28` — `doi.org` handle code 1, Crossref & arXiv `2306.15786v2` verified.

12. **`donnelly2023rid`** *(Peer-reviewed)* — Donnelly, J., Katta, S., Rudin, C., & Browne, E. (2023). *The Rashomon Importance Distribution: Getting RID of Unstable, Single Model-based Variable Importance*. *NeurIPS 2023*, 36, 6267–6279.
    - **What it shows:** Combines Rashomon-set enumeration with bootstrap resampling to estimate variable importance distributions (RID) with consistency guarantees.
    - **How H1–H4 differ:** Global variable importance over enumerated Rashomon sets; Paper I diagnoses local SHAP/LIME variance across crossed seed $\times$ bootstrap retrainings vs. explainer sampling noise (H1–H4).
    - **Verification:** `https://doi.org/10.52202/075280-0274` — `doi.org` handle code 1, Crossref & OpenAlex verified.

13. **`spieker2026metamorphic`** *(Peer-reviewed)* — Spieker, H., Betten, J. E., & Gotlieb, A. (2026). *Metamorphic Testing with the Rashomon Set: Explanation Faithfulness in Machine Learning*. *2026 IEEE 50th Annual COMPSAC*, 2477–2482.
    - **What it shows:** Proposes five oracle-free metamorphic relations evaluating SHAP and LIME faithfulness across an $\varepsilon$-Rashomon set (6 model families, 4 seeds each) on 2 tabular regression datasets.
    - **How H1–H4 differ:** Evaluates oracle-free *faithfulness* on 2 regression datasets; does not decompose seed, bootstrap, and explainer-repeat variance on 16 binary classification benchmarks (H1–H4).
    - **Verification:** `https://doi.org/10.1109/COMPSAC69091.2026.00371` — `doi.org` handle code 1, Crossref & arXiv `2606.06056v1` HTML inspected.

14. **`donnelly2026universe`** *(Peer-reviewed)* — Donnelly, J., Katta, S., Borgonovo, E., & Rudin, C. (2026). *Doctor Rashomon and the UNIVERSE of Madness: Variable Importance with Unobserved Confounding and the Rashomon Effect*. *AISTATS 2026*, PMLR 300, 802–810.
    - **What it shows:** Adapts Rashomon sets to bound true variable importance under unobserved confounding, with theoretical guarantees and credit-risk experiments.
    - **How H1–H4 differ:** Causal/confounded global variable importance bounds rather than local SHAP/LIME retraining vs. explainer sampling variance.
    - **Verification:** Official PMLR proceedings page `https://proceedings.mlr.press/v300/donnelly26a.html` verified 2026-12-24 (Vol. 300, pp. 802–810, 2026); `https://doi.org/10.48550/arXiv.2510.12734` — `doi.org` handle code 1, DataCite verified.

15. **`cavus2026rashomon`** *(Peer-reviewed)* — Cavus, M., van Rijn, J. N., & Biecek, P. (2026). *Quantifying Model Uncertainty with AutoML and Rashomon Partial Dependence Profiles: Enabling Trustworthy and Human-centered XAI*. *Information Systems Frontiers* (online 2026-02-09).
    - **What it shows:** Introduces Rashomon Partial Dependence Profiles (PDPs) across AutoML Rashomon sets to quantify global feature-effect uncertainty.
    - **How H1–H4 differ:** Global PDP curves across AutoML pipelines rather than local SHAP/LIME variance components under fixed-architecture seed $\times$ bootstrap retraining.
    - **Verification:** `https://doi.org/10.1007/s10796-026-10698-3` — `doi.org` handle code 1, Crossref & OpenAlex verified.

16. **`haghighat2026resolving`** *(Peer-reviewed)* — Haghighat, P., Anahideh, H., & Rudin, C. (2026). *Resolving Predictive Multiplicity for the Rashomon Set*. *Proceedings of the AAAI Conference on Artificial Intelligence*, 40(44), 37435–37442.
    - **What it shows:** Studies predictive multiplicity in the Rashomon set and proposes outlier correction and related approaches to reduce prediction inconsistency.
    - **How H1–H4 differ:** Targets *predictive* disagreement rather than *feature-attribution* variance under retraining (H1–H4).
    - **Verification:** `https://doi.org/10.1609/aaai.v40i44.41076` — `doi.org` handle code 1, Crossref & OpenAlex verified.

17. **`kobylinska2024medical`** *(Peer-reviewed)* — Kobylińska, K., Krzyziński, M., Machowicz, R., Adamek, M., & Biecek, P. (2024). *Exploration of the Rashomon Set Assists Trustworthy Explanations for Medical Data*. *IEEE JBHI*, 28(11), 6454–6465.
    - **What it shows:** Shows on clinical data that exploring the Rashomon set exposes explanation variability hidden by single-best-model selection.
    - **How H1–H4 differ:** Single-domain clinical Rashomon exploration without crossed seed $\times$ bootstrap $\times$ explainer-repeat variance decomposition across 16 benchmark tables (H1–H4).
    - **Verification:** `https://doi.org/10.1109/JBHI.2024.3443069` — `doi.org` handle code 1, Crossref & OpenAlex verified.

18. **`gunasekaran2024mamcr`** *(Peer-reviewed)* — Gunasekaran, A., Mistry, P., & Chen, M. (2024). *Which Explanation Should be Selected: A Method Agnostic Model Class Reliance Explanation for Model and Explanation Multiplicity*. *SN Computer Science*, 5(5), 503.
    - **What it shows:** Proposes Method-Agnostic Model Class Reliance (MAMCR) to bound global variable importance across multiple explainers and multiple near-optimal Rashomon models.
    - **How H1–H4 differ:** Aggregates global importance ranges rather than testing local variance components under crossed retraining vs. explainer repeats (H1–H4).
    - **Verification:** `https://doi.org/10.1007/s42979-024-02810-8` — `doi.org` handle code 1, Crossref (Vol. 5, Issue 5, Article 503) & OpenAlex verified.

19. **`rudin2024amazing`** *(Peer-reviewed)* — Rudin, C., Zhong, C., Semenova, L., Seltzer, M., Parr, R., Liu, J., Katta, S., Donnelly, J., Chen, H., & Boner, Z. (2024). *Amazing Things Come From Having Many Good Models*. *ICML 2024 (Spotlight)*, PMLR 235.
    - **What it shows:** Authoritative position paper synthesizing how the Rashomon effect shapes tabular modeling, uncertainty in explanations, and reliable variable importance.
    - **How H1–H4 differ:** Conceptual synthesis establishing theoretical motivation; Paper I contributes a prespecified empirical variance decomposition for retraining multiplicity.
    - **Verification:** `https://doi.org/10.48550/arXiv.2407.04846` — `doi.org` handle code 1, DataCite & arXiv API (`2407.04846v2`, `journal_ref: ICML (spotlight), 2024`) verified.

20. **`biecek2024question`** *(Peer-reviewed)* — Biecek, P., & Samek, W. (2024). *Position: Explain to Question not to Justify*. *ICML 2024*, PMLR 235, 3996–4006.
    - **What it shows:** Separates validation-oriented ("RED") XAI from justification-oriented ("BLUE") XAI, advocating explanations as diagnostic probes of model reliability.
    - **How H1–H4 differ:** Normative framing motivating Paper I's audit perspective (treating attribution shifts under retraining as a diagnostic of fit dependence).
    - **Verification:** `https://doi.org/10.48550/arXiv.2402.13914` — `doi.org` handle code 1, DataCite & arXiv API (`2402.13914v2`, `journal_ref: PMLR 235:3996-4006, 2024`) verified.

21. **`rawal2026disambiguate`** *(Preprint; non-archival workshop)* — Rawal, K., Delaney, E., Fu, Z., Wachter, S., & Russell, C. (2026). *Evaluating the Ability of Explanations to Disambiguate Models in a Rashomon Set*. arXiv:2601.08703 (presented at the non-archival MURE Workshop at AAAI 2026).
    - **What it shows:** Argues ground-truth-based explanation metrics can obscure behavioral differences and miss adversarial fairwashing within Rashomon sets, whereas AXE distinguishes models using protected attributes.
    - **How H1–H4 differ:** Unreviewed workshop preprint focused on model disambiguation and fairwashing detection rather than decomposing retraining multiplicity from explainer sampling noise (H1–H4).
    - **Verification:** `https://doi.org/10.48550/arXiv.2601.08703` — `doi.org` handle code 1, DataCite & arXiv API (`2601.08703v1`); MURE @ AAAI 2026 confirmed non-archival (no proceedings DOI) on 2026-12-24.

22. **`li2024guidance`** *(Preprint)* — Li, S., Barnard, A. S., & Deng, Q. (2024). *Practical Attribution Guidance for Rashomon Sets*. arXiv:2407.18482.
    - **What it shows:** Proposes generalizability and implementation-sparsity axioms for Rashomon-set sampling in XAI and an $\varepsilon$-subgradient sampling method.
    - **How H1–H4 differ:** Unreviewed preprint proposing a Rashomon-set sampling algorithm rather than diagnosing standard retraining multiplicity across seed $\times$ bootstrap grids.
    - **Verification:** `https://doi.org/10.48550/arXiv.2407.18482` — `doi.org` handle code 1, DataCite & arXiv API verified; re-searched Crossref/web 2026-12-24 (no published version found).

### Group C — Representation Sensitivity, Bagging/Seed Stability, and Tree/Training Mitigations

23. **`hwang2025representation`** *(Peer-reviewed)* — Hwang, H., Bell, A., Fonseca, J., Pliatsika, V., Stoyanovich, J., & Whang, S. E. (2025). *SHAP-based Explanations are Sensitive to Feature Representation*. *ACM FAccT 2025*, 1588–1601.
    - **What it shows:** Demonstrates routine tabular data-engineering and feature-encoding choices substantially alter SHAP attributions and can manipulate audits.
    - **How H1–H4 differ:** Isolates preprocessing/representation sensitivity; directly supports Paper I's invariant of fitting the feature encoder **once** on the original training split and reusing it identically across every retraining (Plan Sec. 2).
    - **Verification:** `https://doi.org/10.1145/3715275.3732105` — `doi.org` handle code 1, Crossref & OpenAlex verified.

24. **`saadallah2025regularization`** *(Peer-reviewed workshop proceedings)* — Saadallah, A. (2025). *SHAP-Guided Regularization in Machine Learning Models*. *Joint Proceedings of the xAI 2025 Late-breaking Work, Demos and Doctoral Consortium*, CEUR Workshop Proceedings, Vol. 4017, 9–16.
    - **What it shows:** Integrates SHAP entropy and stability penalties directly into GBDT training objectives (XGBoost, LightGBM, CatBoost) to encourage sparse, sample-stable attributions.
    - **How H1–H4 differ:** Training-time intervention for tree models rather than a multi-family diagnostic variance decomposition separating seed, bootstrap, and explainer noise.
    - **Verification:** Official CEUR-WS page `https://ceur-ws.org/Vol-4017/` verified 2026-12-24 (Vol. 4017, pp. 9–16, 2025); `https://doi.org/10.48550/arXiv.2507.23665` — `doi.org` handle code 1, DataCite verified.

25. **`williams2026bagging`** *(Preprint)* — Williams, N., & Schuler, A. (2026). *Improving reproducibility by controlling random seed stability in machine learning based estimation via bagging*. arXiv:2604.17694.
    - **What it shows:** Formalizes random-seed stability via concentration conditions and proves subbagging / adaptive cross-bagging controls seed dependence in ML-based estimation.
    - **How H1–H4 differ:** Unreviewed preprint targeting predictive/debiased ML estimation stability rather than local SHAP/LIME feature attributions, while providing theoretical context for separating algorithmic seed randomness from data resampling (H2).
    - **Verification:** `https://doi.org/10.48550/arXiv.2604.17694` — `doi.org` handle code 1, DataCite & arXiv API verified; re-searched Crossref/web 2026-12-24 (no published version found).

26. **`zhu2026interval`** *(Preprint)* — Zhu, C., Nguyen, V.-L., Masson, M.-H., & Destercke, S. (2026). *Interval-valued SHAP in Tree-Based Models*. arXiv:2610.11953.
    - **What it shows:** Computes interval-valued Shapley/Banzhaf values for decision trees and random forests via an imprecise Dirichlet model over leaf nodes without full retraining.
    - **How H1–H4 differ:** Unreviewed preprint providing analytical leaf-perturbation bounds for a fixed tree structure rather than empirical retraining multiplicity across rebuilt models or comparison against MLP/LR and LIME/KernelSHAP noise (H1–H4).
    - **Verification:** `https://doi.org/10.48550/arXiv.2610.11953` — `doi.org` handle code 1, DataCite & arXiv API verified; re-searched Crossref/web 2026-12-24 (no published version found).

### Group D — Project Boundary Works (ADR-0025, Point 3; Zero Values Reprinted)

27. **`herrera2026framework`** *(Peer-reviewed; Paper A)* — Herrera-Vásquez, J., & Herrero-Uceda, M. (2026). *A framework for rigorous evaluation of model-agnostic explainability methods...* *RIMI*, (3).
    - **Boundary rule:** Establishes the overarching multi-metric benchmarking protocol and cites Laberge et al. (2023). No Paper A numeric result is reprinted.
    - **Verification:** `https://doi.org/10.69850/rimi.vi3.307` — `doi.org` handle code 1, Crossref verified.

28. **`herrera2026agreement`** *(Peer-reviewed; Paper E)* — Herrera-Vásquez, J. (2026). *Do Explainers Agree on Which Features Matter? Instance-Level Agreement between SHAP and LIME*. *AAIR*, 6.
    - **Boundary rule:** Explicitly names "refit one model per seed" as future work. Cited as motivation; no Paper E agreement values are reprinted.
    - **Verification:** `https://doi.org/10.54569/aair.2067827` — `doi.org` handle code 1, Crossref verified.

29. **`herrera2026dataset`** *(Dataset; Zenodo code and data archive v0.15.0)* — Herrera-Vásquez, J. (2026). *XAI Evaluation Framework* (Zenodo v0.15.0, archive for Paper F). Note: this entry is the Zenodo dataset/code record; Paper F itself (*How Dataset-Dependent Are Tabular Explainability Benchmarks?*, in press at JCSI), if cited, is a separate entry.
    - **Boundary rule:** Paper F reports seed-to-seed reproducibility while noting a seed changes split, classifier, instances, and explainer draws together and *"does not separate them"* (`paper_f.tex`). Cited as Paper I's motivation; no Paper F value is reprinted.
    - **Verification:** `https://doi.org/10.5281/zenodo.23325483` — `doi.org` handle code 1, DataCite verified.

*Unpublished/under-review project boundaries (not in `references.bib`; documented per ADR-0025):*
- **Paper D** (under review at *Tecnología en Marcha*): owns stratification by misclassified instances — Paper I does not stratify by correctness.
- **Paper G** (in review at *Informática y Sistemas*): uses retraining-based faithfulness metric M7 — Paper I states in one sentence how retraining multiplicity differs from M7 and prints no M7 result.
- **Paper H** (not yet submitted; Zenodo archive `https://doi.org/10.5281/zenodo.25207271`): studies compute budget vs. quality on fixed models — Paper I sets its budgets from its own pilot (Plan Sec. 6), not from Paper H.

---

## 5. Excluded, Unverified, or Omitted Candidates

- **Wang, T., Ragodos, R., Feng, L., [incomplete author metadata: "Yu", "Hu"] (2024)** (`arXiv:2408.16987`, `10.48550/arXiv.2408.16987`): Excluded from `references.bib` due to truncated author names in arXiv/DataCite metadata.
- **Sinclair, A. (2026)** (*Stability Before Fidelity...* via `jstarpublication.com`): **Unverified — excluded** (no verifiable Crossref/DataCite DOI).
- **Cavus, M., van Rijn, J. N., & Biecek, P. (2025)** (`10.1007/978-3-032-05461-6_29`, Discovery Science 2025): Verified, superseded by extended journal article `cavus2026rashomon` (`10.1007/s10796-026-10698-3`).
- **Khan et al. (2026)** (`arXiv:2612.20858`) and **Balfaqih & Arief (2026)** (`arXiv:2611.15716`): Scanned and omitted as narrow single-domain case studies adding no methodological contrast beyond `lin2025credit` and `fataki2026nids`.
- **Santos et al. (2026)** (*Rashomon Alignment*, `arXiv:2607.25680`): Verified, focused on geometric decision-boundary similarity rather than feature attributions; omitted to keep focus sharp.
