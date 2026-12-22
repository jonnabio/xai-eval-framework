# Paper I (RI-002 / G3): Verified Literature Review and Novelty Assessment (WP1)

**Date:** 2026-12-22
**Role:** Scientific Advisor (search, DOI verification, full-text audit of closest competitors, novelty gate) -> Scientific Editor (synthesis and BibTeX curation)
**Lane:** `paper-i` (`paper/i-wp1-literature`)
**Plan reference:** [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md) (Draft 1, 2026-12-21; not prespecified) and [ADR-0025](../../adr/0025-paper-i-retraining-stability.md)
**Bibliography file:** [references.bib](references.bib)

---

## 1. Executive Novelty Verdict (STOP Gate for PI Review)

**Overall finding:** No single published paper or preprint answers Paper I's full crossed design and four hypotheses (**H1–H4**) together. Paper I's specific combination — a balanced $5 \times 5$ crossed **model-seed $\times$ bootstrap-resampling** grid under fixed hyperparameters and a fixed feature encoder, paired with **exact interventional TreeSHAP** (zero explainer noise), **pilot-calibrated fixed-background KernelSHAP (`l1_reg=False`)**, and **declared-contribution LIME** (RCA-005), across **16 real tabular datasets** and **4 model families** (including a verifiable Logistic Regression zero-seed-variance control) with dataset-level inferential testing — remains distinct and publishable.

**However, three 2026 works sit close enough to individual hypotheses (H1, H2, and H3) that they materially constrain how Paper I must frame its novelty and warrant an explicit PI decision before proceeding to WP2:**

1. **Hwang et al. (2026), *Explanation Multiplicity in SHAP* (`hwang2026multiplicity`, accepted at NeurIPS 2026 Evaluations & Datasets Track):** Directly compares *model-induced* vs. *explainer-induced* variability in KernelSHAP and PermutationSHAP across 4 tabular datasets and 5 model families (DT, RF, XGBoost, MLP, FT-Transformer) using a dual-seed protocol and top-$k$ Jaccard / RBO / $\ell_2$.
   - *Direct pressure on **H1**:* Hwang et al. find that model-induced disagreement is generally larger on smaller datasets (*German Credit*, *Diabetes*), whereas **explainer-induced disagreement is larger on larger datasets (*ACS Income*, *GMSC*)** at $K = 100$ and $\le 1{,}024$ coalitions. Paper I cannot claim to be the first comparison of model vs. explainer variability in SHAP.
   - *Exact gap Paper I fills:* Hwang et al. explicitly state that their design is **not a full factorial experiment**, that KernelSHAP's internal coalition seed was uncontrolled (confounding background resampling with coalition noise), and that *"these distributions do not establish formal variance dominance"*. They do **not** include bootstrap data resampling (cannot test **H2**), exact TreeSHAP (cannot test **H3**), LIME (explicitly left to future work), Logistic Regression, or dataset-level inferential tests across a 16-dataset suite (**H1–H4**). Moreover, Paper I holds the background fixed across repeats and calibrates explainer budgets via its pilot, isolating pure coalition/perturbation noise against full seed $\times$ bootstrap retraining.
2. **Caraker, Arnold, & Rhoads (2026), *First-Mover Bias in Gradient Boosting Explanations* (`caraker2026firstmover`):** Runs a **$7 \times 7$ crossed factorial experiment (7 data seeds $\times$ 7 model seeds) with two-way ANOVA variance decomposition** on interventional TreeSHAP for XGBoost on synthetic correlated linear data ($\rho = 0.9$).
   - *Direct pressure on **H2**:* For a hyperparameter-tuned single XGBoost model, Caraker et al. report **model-selection variance (40.6%) slightly exceeding data-sampling variance (37.6%)** — opposite to the direction of Paper I's **H2** (bootstrap > seed).
   - *Exact gap Paper I fills:* Caraker et al.'s ANOVA is for **global** mean $|\phi|$ importance on **one synthetic linear DGP**, **XGBoost only**, and their "model seed" includes **30-model hyperparameter tuning** (`Single Best`), not fixed-hyperparameter seed randomness. Paper I tests **instance-level** fixed-hyperparameter retraining across **16 real tabular datasets**, **RF / XGBoost / MLP / LR**, and **TreeSHAP + KernelSHAP + LIME**. Paper I should cite Caraker et al. directly as a key contrast showing why hyperparameter tuning must be held fixed (Plan Sec. 3).
3. **Pant (2026), *Calibrating Explanation Stability* (`pant2026calibrating`, Zenodo preprint):** Benchmarks exact SHAP stability under **bootstrap retraining across 13 real tabular datasets for RF, XGBoost, and LR**, using retraining as a noise floor against 1–10% input Gaussian perturbations.
   - *Exact gap Paper I fills:* Pant compares *input perturbation noise* vs. *bootstrap retraining* (not *explainer sampling noise* vs. *retraining*, **H1**), does not separate algorithmic seed randomness from bootstrap resampling (**H2**), and omits KernelSHAP, LIME, and MLP (**H1, H4**).

---

## 2. Reference Verification & Age Compliance Summary

Every entry in [references.bib](references.bib) was verified programmatically on **2026-12-22** against both the **`doi.org` Handle API** (`responseCode == 1`, resolving target URL confirmed) and **Crossref REST API** or **DataCite REST API** metadata (title, authors, year, venue, pages/volume). No reference is cited from memory.

| Check | Result | Rule / Target |
| --- | --- | --- |
| Total verified entries in `references.bib` | **29** | All verified against source |
| Resolving DOI handles (`doi.org` code 1) | **29 / 29 (100%)** | 100% required (`.aceconfig`) |
| Crossref / DataCite metadata verified | **29 / 29 (100%)** | 100% required (WP1) |
| Dated 2024 or later (all entries) | **26 / 29 (89.7%)** | $\ge 80\%$ required (`.aceconfig`) |
| Dated 2024 or later (excluding author boundary Papers A, E, F) | **23 / 26 (88.5%)** | $\ge 80\%$ even without self-citations |
| Pre-2024 seminal anchors | **3 / 29 (10.3%)** | Laberge et al. (2023), Müller et al. (2023), Donnelly et al. (2023) |

---

## 3. Hypothesis-by-Hypothesis Coverage Matrix

| Hypothesis | Closest Prior Work | What Prior Work Establishes | What Remains Unanswered (Paper I Contribution) |
| --- | --- | --- | --- |
| **H1** (Retraining beats explainer noise for KernelSHAP & LIME) | `hwang2026multiplicity`, `fataki2026nids`, `pant2026calibrating` | Hwang et al. show explainer variability can exceed model-seed variability in KernelSHAP on 2 large datasets when background sampling varies and coalition seed is uncontrolled; Fataki & Motumbe audit NIDS on 3 cybersecurity datasets; Pant compares input noise vs. bootstrap retraining for exact SHAP. | Formal dataset-level inferential test ($n = 16$) comparing full crossed **seed $\times$ bootstrap** retraining against **fixed-background, pilot-calibrated** explainer repeats for **both KernelSHAP (`l1_reg=False`) and declared-contribution LIME**. |
| **H2** (Bootstrap data share $>$ algorithmic seed share) | `caraker2026firstmover`, `apicella2027stochasticity`, `williams2026bagging`, `xiang2026roshap` | Caraker et al. run a $7 \times 7$ two-way ANOVA on synthetic global tuned-XGBoost TreeSHAP (finding tuned model-selection $\approx$ data); Apicella et al. isolate NN algorithmic stochasticity (init, batch order, dropout) without bootstrap; Williams & Schuler study seed stability of predictions via bagging. | Instance-level crossed $5 \times 5$ **seed $\times$ bootstrap** variance decomposition under **fixed hyperparameters** across **16 real datasets** and **3 stochastic families (RF, XGBoost, MLP)** plus **LR** zero-seed-variance control. |
| **H3** (Exact TreeSHAP still shows top-5 Jaccard $< 0.8$ on $\ge$ half of datasets) | `laberge2023partial`, `lin2025credit`, `zhu2026interval`, `pant2026calibrating` | Laberge et al. extract Rashomon partial orders on 3 use cases; Lin & Wang measure XGBoost seed stability on 1 credit dataset ($W = 0.93$ top-5, $0.34$ mid-tier); Zhu et al. bound tree-leaf Shapley sensitivity analytically without retraining. | Multi-dataset ($n = 16$) prespecified threshold test ($\tau = 0.8$) of **instance-level** exact interventional TreeSHAP agreement (fixed $K=100$ masker) under crossed retraining for both RF and XGBoost. |
| **H4** (Retraining agreement differs across RF, XGBoost, MLP on common KernelSHAP) | `hwang2026multiplicity`, `muller2023empirical`, `spieker2026metamorphic`, `gao2026uncertainty` | Hwang et al. observe neural models often show higher variability on 4 datasets but note this is dataset- and source-dependent without formal cross-family tests; Müller et al. and Spieker et al. compare across Rashomon sets on small dataset pools without a common KernelSHAP ANOVA. | Confounder-free cross-family Friedman + paired Wilcoxon-Holm test over **16 datasets** using one common explainer (**KernelSHAP, `l1_reg=False`**, fixed $K=100$) under matched crossed retraining grids. |

---

## 4. Per-Reference Synthesis and Verification Record

### Group A — Explanation Multiplicity, Retraining Stability, and Variance Decomposition (Closest Works)

1. **`hwang2026multiplicity`** — Hwang, H., Lee, S., Rosenblatt, L., Whang, S. E., & Stoyanovich, J. (2026). *Explanation Multiplicity in SHAP: Characterization and Assessment*. Accepted at NeurIPS 2026 (Evaluations & Datasets Track); arXiv:2601.12654.
   - **What it shows:** Formalizes intra-method *explanation multiplicity* in KernelSHAP and PermutationSHAP using a dual-seed protocol (model seed vs. background-sampling seed) across 4 tabular datasets (*ACS Income*, *German Credit*, *GMSC*, *Diabetes*) and 5 models (DT, RF, XGBoost, MLP, FT-Transformer) with $K=100$ and $\le 1{,}024$ coalitions. Shows $\ell_2$ distance masks severe top-$k$ Jaccard and RBO rank churn, even for high-confidence predictions, and finds model-seed disagreement larger on smaller datasets while explainer-seed disagreement is larger on larger datasets.
   - **How H1–H4 differ:** Explicitly not a full factorial experiment and does not establish formal variance dominance. Omits bootstrap data resampling (H2), exact TreeSHAP (H3), LIME (H1), Logistic Regression, fixed-hyperparameter isolation (models are grid-search tuned per fold), and dataset-level inference across 16 datasets (H1–H4).
   - **Verification:** `https://doi.org/10.48550/arXiv.2601.12654` — `doi.org` handle code 1 (`https://arxiv.org/abs/2601.12654`), DataCite & arXiv API (`2601.12654v3`, updated 2026-10-07) + full HTML text inspected 2026-12-22.

2. **`apicella2027stochasticity`** — Apicella, A., Isgrò, F., Pollastro, A., & Prevete, R. (2027 [online 2026]). *The impact of stochasticity on the Rashomon effect in machine learning*. *Neurocomputing*, 714, 135822.
   - **What it shows:** Independently controls three neural-network training stochasticity sources (weight initialization, mini-batch ordering, dropout) on tabular and image benchmarks, measuring solution-space multiplicity, predictive ambiguity, and decision-basis (XAI attribution) multiplicity. Demonstrates these three dimensions are decoupled: a larger empirical Rashomon set does not imply lower explanation agreement.
   - **How H1–H4 differ:** Restricted to neural networks and algorithmic stochasticity only; omits bootstrap resampling (H2), tree ensembles and linear baselines (H3, H4), and KernelSHAP/LIME explainer sampling noise (H1).
   - **Verification:** `https://doi.org/10.1016/j.neucom.2026.135822` — `doi.org` handle code 1 (`https://linkinghub.elsevier.com/retrieve/pii/S0925231226032200`), Crossref verified (Vol. 714, p. 135822, print date 2027-02; arXiv `2609.32934v2` full HTML inspected 2026-12-22).

3. **`caraker2026firstmover`** — Caraker, D., Arnold, B., & Rhoads, D. (2026). *First-Mover Bias in Gradient Boosting Explanations: Mechanism, Detection, and Resolution*. arXiv:2603.22346.
   - **What it shows:** Identifies sequential residual dependency ("first-mover bias") as a cause of interventional TreeSHAP instability in XGBoost under multicollinearity, and proposes consensus averaging (DASH). Includes a $7 \times 7$ (data seed $\times$ model seed) two-way ANOVA on synthetic linear correlated data ($\rho = 0.9$), showing tuned single-model selection accounts for 40.6% of global importance variance vs. 37.6% from data sampling.
   - **How H1–H4 differ:** Focuses on global importance and XGBoost only (3 real datasets + synthetic), confounding model seeds with 30-model hyperparameter tuning; does not evaluate instance-level top-$k$ agreement across 16 real datasets, does not include MLP/LR or LIME/KernelSHAP, and does not compare retraining against explainer sampling noise (H1, H4).
   - **Verification:** `https://doi.org/10.48550/arXiv.2603.22346` — `doi.org` handle code 1 (`https://arxiv.org/abs/2603.22346`), DataCite & arXiv API (`2603.22346v2`, updated 2026-04-06) + full HTML text inspected 2026-12-22.

4. **`xiang2026roshap`** — Xiang, L., Shi, L., Ye, Y., Jiang, B., Zhou, D., & Guo, F. (2026). *RoSHAP: A Distributional Framework and Robust Metric for Stable Feature Attribution*. arXiv:2605.15154.
   - **What it shows:** Models the distribution of SHAP attributions across bootstrap resamples using kernel density estimation and an asymptotic Gaussian approximation, introducing the RoSHAP ranking criterion to select active, strong, and stable features across simulated and 4 real datasets (Golub, Musk v2, UJIIndoorLoc, CIFAR-10).
   - **How H1–H4 differ:** Proposes a bootstrap-aggregated feature-selection metric rather than decomposing algorithmic seed vs. bootstrap vs. explainer sampling variance (H1, H2) or testing cross-family local attribution stability across 16 tabular classification datasets (H3, H4).
   - **Verification:** `https://doi.org/10.48550/arXiv.2605.15154` — `doi.org` handle code 1 (`https://arxiv.org/abs/2605.15154`), DataCite & arXiv API (`2605.15154v1`, 2026-05-14) + full HTML text inspected 2026-12-22.

5. **`pant2026calibrating`** — Pant, B. R. (2026). *Calibrating Explanation Stability: Input Noise Moves SHAP Rankings Far Less Than Retraining Does*. Zenodo preprint.
   - **What it shows:** Across 13 real tabular datasets and 3 model classes (RF, XGBoost, LR), compares exact SHAP changes under 1–10% Gaussian input noise against bootstrap retraining. Global rankings change far less under 5% input noise (5–7% of retraining shift), whereas local explanations at 10% noise shift comparably to retraining and track prediction flips.
   - **How H1–H4 differ:** Calibrates *input perturbation noise* rather than *explainer sampling noise* (H1), does not separate algorithmic seed from bootstrap resampling (H2), and omits KernelSHAP, LIME, and MLP (H1, H4).
   - **Verification:** `https://doi.org/10.5281/zenodo.23449897` — `doi.org` handle code 1 (`https://zenodo.org/doi/10.5281/zenodo.23449897`), DataCite full metadata & abstract verified 2026-12-22.

6. **`fataki2026nids`** — Fataki, C. A., & Motumbe, P. K. (2026). *How Reliable Are SHAP and LIME Explanations for Network Intrusion Detection? Stability, Faithfulness and Manipulability*. arXiv:2612.24426.
   - **What it shows:** Audits TreeSHAP, KernelSHAP, and LIME on RF, XGBoost, and MLP across 3 NIDS datasets along stability (explainer seed, input jitter, model retraining), faithfulness, and adversarial manipulation, reporting 87–100% LIME top-5 churn across seed reruns.
   - **How H1–H4 differ:** Domain-specific security audit on 3 flow-based NIDS datasets; does not cross model seeds with bootstrap resampling or perform random-effects ANOVA variance decomposition (H2) or dataset-level inferential tests across a general 16-dataset tabular suite (H1–H4).
   - **Verification:** `https://doi.org/10.48550/arXiv.2612.24426` — `doi.org` handle code 1 (`https://arxiv.org/abs/2612.24426`), DataCite & arXiv API (`2612.24426v1`, 2026-12-15) + HTML inspected 2026-12-22.

7. **`lin2025credit`** — Lin, L., & Wang, Y. (2025). *SHAP Stability in Credit Risk Management: A Case Study in Credit Card Default Model*. *Risks*, 13(12), 238.
   - **What it shows:** Trains 100 XGBoost models with different random seeds on the Default of Credit Card dataset (30,000 rows), finding strong SHAP rank stability for the top-5 features (Kendall's $W = 0.93$) but low stability for mid-importance features ($W = 0.34$).
   - **How H1–H4 differ:** Single dataset, single model family (XGBoost), model seeds only (no bootstrap resampling, no KernelSHAP/LIME explainer noise, no cross-family comparison).
   - **Verification:** `https://doi.org/10.3390/risks13120238` — `doi.org` handle code 1 (`https://www.mdpi.com/2227-9091/13/12/238`), Crossref & OpenAlex abstract verified 2026-12-22.

8. **`bensmail2025genepanels`** — Bensmail, C., & Ommane, Y. (2025). *Similar Accuracy, Different Gene Panels: How Shifting the Hyperparameter Grid Changes Averaged Explanations*. arXiv:2512.22240.
   - **What it shows:** Fits 10,000 $L_2$-regularized logistic regression models (100 regularization strengths $\times$ 100 splits) on TCGA pan-cancer data, showing that shifting the hyperparameter grid changes averaged LIME/explanation top-50 gene panels drastically despite 0.06–0.21 pp accuracy differences, and warns that averaged panels include features absent from any single fitted model.
   - **How H1–H4 differ:** Studies hyperparameter-grid multiplicity for regularized LR on one genomics task; reinforces Paper I's decision to hold hyperparameters fixed (Plan Sec. 3) rather than confounding retraining multiplicity with tuning.
   - **Verification:** `https://doi.org/10.48550/arXiv.2512.22240` — `doi.org` handle code 1 (`https://arxiv.org/abs/2512.22240`), DataCite & arXiv API (`2512.22240`, 2025-12-23) verified 2026-12-22.

9. **`gao2026uncertainty`** — Gao, Y., Özyilmaz, Ö., & Valdenegro-Toro, M. (2026). *Explanation Uncertainty in Tabular Data Models*. *Proceedings of ICPRAM 2026*, 435–442.
   - **What it shows:** Combines uncertainty estimation with post-hoc XAI for GBDT and tabular transformers across classification and regression tasks to quantify explanation uncertainty on tabular models.
   - **How H1–H4 differ:** Evaluates uncertainty-quantified architectures rather than crossing model seed $\times$ bootstrap resampling against exact TreeSHAP and repeated KernelSHAP/LIME draws (H1–H4).
   - **Verification:** `https://doi.org/10.5220/0014435900004067` — `doi.org` handle code 1 (`https://www.scitepress.org/DigitalLibrary/Link.aspx?doi=10.5220/0014435900004067`), Crossref & OpenAlex verified 2026-12-22.

### Group B — Rashomon Sets, Consensus Attributions, and Model/Explanation Multiplicity

10. **`laberge2023partial`** — Laberge, G., Pequignot, Y., Mathieu, A., Khomh, F., & Marchand, M. (2023). *Partial Order in Chaos: Consensus on Feature Attributions in the Rashomon Set*. *Journal of Machine Learning Research*, 24(364), 1–50.
    - **What it shows:** Seminal work embracing model under-specification by extracting partial orders of local/global feature attributions that hold across all models in a tractable Rashomon set (additive models, kernel ridge, random forests).
    - **How H1–H4 differ:** Extracts normative consensus partial orders for tractable Rashomon sets; Paper I empirically measures opportunistic *retraining multiplicity* (seed $\times$ bootstrap) across standard black-box tabular families and separates it from explainer sampling noise (H1–H4).
    - **Verification:** `https://doi.org/10.48550/arXiv.2110.13369` (JMLR does not mint Crossref DOIs; arXiv DataCite DOI resolves with `journal_ref: Journal of Machine Learning Research, 2023, vol. 24, no 364, p. 1-50`) — `doi.org` handle code 1, DataCite & arXiv API (`2110.13369v3`) verified 2026-12-22.

11. **`muller2023empirical`** — Müller, S., Toborek, V., Beckh, K., Jakobs, M., Bauckhage, C., & Welke, P. (2023). *An Empirical Evaluation of the Rashomon Effect in Explainable Machine Learning*. *ECML PKDD 2023*, LNCS, 462–478.
    - **What it shows:** Early quantitative empirical evaluation of how the Rashomon effect impacts comparability of explanations across datasets, models, attribution methods, and metrics, noting hyperparameter tuning and metric choice matter.
    - **How H1–H4 differ:** Evaluates cross-model Rashomon disagreement without crossing seed vs. bootstrap retraining or isolating explainer Monte Carlo noise via repeated draws and balanced ANOVA (H1–H4).
    - **Verification:** `https://doi.org/10.1007/978-3-031-43418-1_28` — `doi.org` handle code 1, Crossref & arXiv `2306.15786v2` verified 2026-12-22.

12. **`donnelly2023rid`** — Donnelly, J., Katta, S., Rudin, C., & Browne, E. (2023). *The Rashomon Importance Distribution: Getting RID of Unstable, Single Model-based Variable Importance*. *NeurIPS 2023*, 36, 6267–6279.
    - **What it shows:** Combines Rashomon-set enumeration with bootstrap resampling to produce a distributional variable importance estimate (RID) with consistency guarantees, demonstrating why single-model variable importance is unstable.
    - **How H1–H4 differ:** Estimates global variable importance distributions over enumerated Rashomon sets; Paper I diagnoses local SHAP/LIME attribution variance across crossed seed $\times$ bootstrap retrainings vs. explainer sampling noise (H1–H4).
    - **Verification:** `https://doi.org/10.52202/075280-0274` — `doi.org` handle code 1, Crossref & OpenAlex verified 2026-12-22.

13. **`spieker2026metamorphic`** — Spieker, H., Betten, J. E., & Gotlieb, A. (2026). *Metamorphic Testing with the Rashomon Set: Explanation Faithfulness in Machine Learning*. *2026 IEEE 50th Annual COMPSAC*, 2477–2482.
    - **What it shows:** Proposes five oracle-free metamorphic relations to evaluate SHAP and LIME faithfulness across an $\varepsilon$-Rashomon set (6 model families, 4 seeds each) on 2 tabular regression datasets.
    - **How H1–H4 differ:** Evaluates oracle-free *faithfulness* across heterogeneous Rashomon models on 2 regression datasets; does not decompose seed, bootstrap, and explainer-repeat variance on binary classification benchmarks (H1–H4).
    - **Verification:** `https://doi.org/10.1109/COMPSAC69091.2026.00371` — `doi.org` handle code 1 (`https://ieeexplore.ieee.org/document/11645365/`), Crossref & arXiv `2606.06056v1` HTML inspected 2026-12-22.

14. **`rawal2026disambiguate`** — Rawal, K., Delaney, E., Fu, Z., Wachter, S., & Russell, C. (2026). *Evaluating the Ability of Explanations to Disambiguate Models in a Rashomon Set*. MURE Workshop at AAAI 2026; arXiv:2601.08703.
    - **What it shows:** Shows that ground-truth-based explanation metrics can obscure behavioral differences and miss adversarial fairwashing across Rashomon-set models, whereas AXE distinguishes models relying on protected attributes.
    - **How H1–H4 differ:** Focuses on model disambiguation and fairwashing detection rather than decomposing retraining multiplicity from explainer sampling noise (H1–H4).
    - **Verification:** `https://doi.org/10.48550/arXiv.2601.08703` — `doi.org` handle code 1, DataCite & arXiv API (`2601.08703v1`, 2026-01-13) verified 2026-12-22.

15. **`cavus2026rashomon`** — Cavus, M., van Rijn, J. N., & Biecek, P. (2026). *Quantifying Model Uncertainty with AutoML and Rashomon Partial Dependence Profiles: Enabling Trustworthy and Human-centered XAI*. *Information Systems Frontiers* (published online 2026-02-09).
    - **What it shows:** Introduces Rashomon Partial Dependence Profiles (PDPs) over AutoML Rashomon sets to expose model-multiplicity uncertainty in global feature effects.
    - **How H1–H4 differ:** Global PDP curves across AutoML pipelines rather than local SHAP/LIME variance components under fixed-architecture seed $\times$ bootstrap retraining.
    - **Verification:** `https://doi.org/10.1007/s10796-026-10698-3` — `doi.org` handle code 1, Crossref & OpenAlex verified 2026-12-22.

16. **`kobylinska2024medical`** — Kobylińska, K., Krzyziński, M., Machowicz, R., Adamek, M., & Biecek, P. (2024). *Exploration of the Rashomon Set Assists Trustworthy Explanations for Medical Data*. *IEEE Journal of Biomedical and Health Informatics*, 28(11), 6454–6465.
    - **What it shows:** Demonstrates on clinical data that exploring the Rashomon set reveals explanation variability hidden by single-best-model selection.
    - **How H1–H4 differ:** Clinical single-domain Rashomon exploration; does not decompose algorithmic seed, bootstrap, and explainer noise across 16 benchmark datasets (H1–H4).
    - **Verification:** `https://doi.org/10.1109/JBHI.2024.3443069` — `doi.org` handle code 1, Crossref & OpenAlex verified 2026-12-22.

17. **`gunasekaran2024mamcr`** — Gunasekaran, A., Mistry, P., & Chen, M. (2024). *Which Explanation Should be Selected: A Method Agnostic Model Class Reliance Explanation for Model and Explanation Multiplicity*. *SN Computer Science*, 5(5), 503.
    - **What it shows:** Proposes Method-Agnostic Model Class Reliance (MAMCR) to bound global variable importance across both multiple explainers and multiple near-optimal Rashomon models.
    - **How H1–H4 differ:** Aggregates global importance ranges across methods and models rather than testing variance components of local attributions under crossed retraining vs. explainer repeats (H1–H4).
    - **Verification:** `https://doi.org/10.1007/s42979-024-02810-8` — `doi.org` handle code 1, Crossref (Vol. 5, Issue 5, Article 503) & OpenAlex verified 2026-12-22.

18. **`rudin2024amazing`** — Rudin, C., Zhong, C., Semenova, L., Seltzer, M., Parr, R., Liu, J., Katta, S., Donnelly, J., Chen, H., & Boner, Z. (2024). *Amazing Things Come From Having Many Good Models*. *ICML 2024 (Spotlight)*, PMLR 235.
    - **What it shows:** Authoritative position paper synthesizing how the Rashomon effect shapes tabular modeling, uncertainty in explanations, and reliable variable importance.
    - **How H1–H4 differ:** Conceptual synthesis establishing the theoretical motivation; Paper I provides a prespecified empirical variance decomposition for retraining multiplicity.
    - **Verification:** `https://doi.org/10.48550/arXiv.2407.04846` — `doi.org` handle code 1, DataCite & arXiv API (`2407.04846v2`, `journal_ref: ICML (spotlight), 2024`) verified 2026-12-22.

19. **`biecek2024question`** — Biecek, P., & Samek, W. (2024). *Position: Explain to Question not to Justify*. *ICML 2024*, PMLR 235, 3996–4006.
    - **What it shows:** Distinguishes validation-oriented ("RED") XAI from justification-oriented ("BLUE") XAI, arguing that explanations should serve as rigorous diagnostic probes of model reliability rather than post-hoc rationalizations.
    - **How H1–H4 differ:** Normative framing motivating Paper I's audit perspective (treating attribution shifts under retraining as a diagnostic of fit dependence).
    - **Verification:** `https://doi.org/10.48550/arXiv.2402.13914` — `doi.org` handle code 1, DataCite & arXiv API (`2402.13914v2`, `journal_ref: PMLR 235:3996-4006, 2024`) verified 2026-12-22.

20. **`haghighat2026resolving`** — Haghighat, P., Anahideh, H., & Rudin, C. (2026). *Resolving Predictive Multiplicity for the Rashomon Set*. *Proceedings of the AAAI Conference on Artificial Intelligence*, 40(44), 37435–37442.
    - **What it shows:** Studies predictive multiplicity in the Rashomon set and proposes outlier correction and related methods to reduce prediction disagreement across near-optimal models.
    - **How H1–H4 differ:** Addresses *predictive* disagreement across Rashomon models rather than *feature-attribution* variance under retraining (H1–H4).
    - **Verification:** `https://doi.org/10.1609/aaai.v40i44.41076` — `doi.org` handle code 1, Crossref & OpenAlex verified 2026-12-22.

21. **`donnelly2025universe`** — Donnelly, J., Katta, S., Borgonovo, E., & Rudin, C. (2025). *Doctor Rashomon and the UNIVERSE of Madness: Variable Importance with Unobserved Confounding and the Rashomon Effect*. arXiv:2510.12734.
    - **What it shows:** Extends Rashomon variable importance bounds to settings with unobserved confounding.
    - **How H1–H4 differ:** Addresses causal/confounded variable importance bounds rather than local SHAP/LIME retraining vs. explainer sampling noise.
    - **Verification:** `https://doi.org/10.48550/arXiv.2510.12734` — `doi.org` handle code 1, DataCite verified 2026-12-22.

22. **`li2024guidance`** — Li, S., Barnard, A. S., & Deng, Q. (2024). *Practical Attribution Guidance for Rashomon Sets*. arXiv:2407.18482.
    - **What it shows:** Formulates generalizability and implementation-sparsity axioms for sampling Rashomon sets in XAI and proposes an $\varepsilon$-subgradient sampling method.
    - **How H1–H4 differ:** Proposes a specialized Rashomon-set sampling algorithm rather than diagnosing standard retraining multiplicity across seed $\times$ bootstrap grids.
    - **Verification:** `https://doi.org/10.48550/arXiv.2407.18482` — `doi.org` handle code 1, DataCite & arXiv API (`2407.18482v1`) verified 2026-12-22.

### Group C — Representation Sensitivity, Bagging/Seed Stability, and Tree/Training Mitigations

23. **`hwang2025representation`** — Hwang, H., Bell, A., Fonseca, J., Pliatsika, V., Stoyanovich, J., & Whang, S. E. (2025). *SHAP-based Explanations are Sensitive to Feature Representation*. *Proceedings of ACM FAccT 2025*, 1588–1601.
    - **What it shows:** Demonstrates that routine tabular data-engineering and feature-encoding choices substantially alter SHAP attributions and can manipulate audits.
    - **How H1–H4 differ:** Isolates preprocessing/representation sensitivity; directly supports Paper I's design invariant of fitting the feature encoder **once** on the original training split and reusing it identically across every retraining (Plan Sec. 2).
    - **Verification:** `https://doi.org/10.1145/3715275.3732105` — `doi.org` handle code 1, Crossref & OpenAlex verified 2026-12-22.

24. **`williams2026bagging`** — Williams, N., & Schuler, A. (2026). *Improving reproducibility by controlling random seed stability in machine learning based estimation via bagging*. arXiv:2604.17694.
    - **What it shows:** Formalizes random-seed stability via concentration conditions and proves subbagging / adaptive cross-bagging controls seed dependence in ML-based estimation (nuisance learners and sample splitting).
    - **How H1–H4 differ:** Targets predictive/debiased ML estimation stability rather than local feature attributions (SHAP/LIME), while providing formal theoretical context for why Paper I separates algorithmic seed randomness from data resampling (H2).
    - **Verification:** `https://doi.org/10.48550/arXiv.2604.17694` — `doi.org` handle code 1, DataCite & arXiv API (`2604.17694v1`, 2026-04-20) verified 2026-12-22.

25. **`zhu2026interval`** — Zhu, C., Nguyen, V.-L., Masson, M.-H., & Destercke, S. (2026). *Interval-valued SHAP in Tree-Based Models*. arXiv:2610.11953.
    - **What it shows:** Computes interval-valued Shapley/Banzhaf values for decision trees and random forests via an imprecise Dirichlet model over leaf nodes, quantifying sensitivity to small data perturbations without full retraining.
    - **How H1–H4 differ:** Analytical leaf-perturbation bounds for a fixed tree structure; does not measure empirical retraining multiplicity across rebuilt trees or compare against MLP/LR and LIME/KernelSHAP noise (H1–H4).
    - **Verification:** `https://doi.org/10.48550/arXiv.2610.11953` — `doi.org` handle code 1, DataCite & arXiv API (`2610.11953v1`, 2026-10-08) verified 2026-12-22.

26. **`saadallah2025regularization`** — Saadallah, A. (2025). *SHAP-Guided Regularization in Machine Learning Models*. arXiv:2507.23665.
    - **What it shows:** Incorporates entropy and stability penalties on SHAP values directly into GBDT training objectives (XGBoost, LightGBM, CatBoost) to encourage sparse, sample-stable attributions.
    - **How H1–H4 differ:** Training-time intervention for tree models rather than a multi-family diagnostic benchmark separating seed, bootstrap, and explainer noise.
    - **Verification:** `https://doi.org/10.48550/arXiv.2507.23665` — `doi.org` handle code 1, DataCite verified 2026-12-22.

### Group D — Project Boundary Works (ADR-0025, Point 3; Zero Values Reprinted)

27. **`herrera2026framework`** (Paper A) — Herrera-Vásquez, J., & Herrero-Uceda, M. (2026). *A framework for rigorous evaluation of model-agnostic explainability methods...* *RIMI*, (3).
    - **Boundary rule:** Establishes the overarching multi-metric benchmarking protocol and cites Laberge et al. (2023). No Paper A numeric result is reprinted in Paper I.
    - **Verification:** `https://doi.org/10.69850/rimi.vi3.307` — `doi.org` handle code 1, Crossref verified 2026-12-22.

28. **`herrera2026agreement`** (Paper E) — Herrera-Vásquez, J. (2026). *Do Explainers Agree on Which Features Matter? Instance-Level Agreement between SHAP and LIME*. *Advances in Artificial Intelligence Research*, 6.
    - **Boundary rule:** Explicitly names "refit one model per seed" as future work. Cited in Paper I as motivation; no Paper E agreement values are reprinted.
    - **Verification:** `https://doi.org/10.54569/aair.2067827` — `doi.org` handle code 1, Crossref verified 2026-12-22.

29. **`herrera2026dataset`** (Paper F) — Herrera-Vásquez, J. (2026). *How Dataset-Dependent Are Tabular Explainability Benchmarks?* *Journal of Computer Sciences Institute*, 41 (in press); archive Zenodo v0.15.0.
    - **Boundary rule:** Reports seed-to-seed reproducibility while explicitly noting that a seed changes split, classifier, instances, and explainer draws together and *"does not separate them"* (`paper_f.tex`). Cited as Paper I's primary motivation; no Paper F value is reprinted.
    - **Verification:** `https://doi.org/10.5281/zenodo.23325483` — `doi.org` handle code 1, DataCite verified 2026-12-22.

*Additional unpublished/under-review project boundaries (not added to `references.bib` until published; documented per ADR-0025):*
- **Paper D** (under review at *Tecnología en Marcha*): owns stratification by misclassified instances — Paper I does not stratify by correctness.
- **Paper G** (in review at *Informática y Sistemas*): uses retraining-based faithfulness metric M7 — Paper I states in one sentence how retraining multiplicity differs from M7 and prints no M7 result.
- **Paper H** (not yet submitted; Zenodo archive verified at `https://doi.org/10.5281/zenodo.25207271`): studies compute budget vs. quality on fixed models — Paper I sets its budgets from its own pilot (Plan Sec. 6), not from Paper H.

---

## 5. Excluded, Unverified, or Omitted Candidates

Per WP1 ("Never cite from memory. An entry you cannot verify is left out and listed as unverified"):

- **Wang, T., Ragodos, R., Feng, L., [incomplete author metadata: "Yu", "Hu"] (2024)**, *From Model Explanation to Data Misinterpretation: A Cautionary Analysis of Post Hoc Explainers in Business Research* (`arXiv:2408.16987`, DOI `10.48550/arXiv.2408.16987`): Excluded from `references.bib` because both the arXiv API and DataCite records contain truncated given/family names (`"Yu"`, `"Hu"`). Can be re-verified from the PDF title page if the PI wants it included later.
- **Sinclair, A. (2026)**, *Stability Before Fidelity: A Review of Post-Hoc Attribution Evaluation in Financial and Clinical Models* (surfaced in web search via `jstarpublication.com`): **Unverified — excluded** (no verifiable Crossref/DataCite DOI).
- **Cavus, M., van Rijn, J. N., & Biecek, P. (2025)**, *Beyond the Single-Best Model: Rashomon Partial Dependence Profile for Trustworthy Explanations in AutoML* (`10.1007/978-3-032-05461-6_29`, Discovery Science 2025): Verified, but superseded by its 2026 extended journal version `cavus2026rashomon` (`10.1007/s10796-026-10698-3`), so only the journal article is included to avoid near-duplicate entries.
- **Khan et al. (2026)** (`arXiv:2612.20858`, dry-bean variety classification) and **Balfaqih & Arief (2026)** (`arXiv:2611.15716`, freight mode classification): Scanned and omitted as narrow single-domain case studies that add no methodological contrast beyond `lin2025credit` and `fataki2026nids`.
- **Santos et al. (2026)** (*Rashomon Alignment*, `arXiv:2607.25680`): Verified, focused on geometric functional decision-boundary similarity rather than feature attributions; omitted to keep the bibliography sharply focused on attributions.

---

## 6. Two Methodological Clarifications Flagged for PI Before WP2 (No Plan Edits Made)

Per `AGENT_BRIEF_GEMINI.md` Sec. 0, no edits were made to [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md). Two subtle edge cases noticed while auditing Plan Draft 1 against the literature (especially `caraker2026firstmover`'s ANOVA and `hwang2026multiplicity`'s top-$k$ reporting) are flagged here for PI decision before WP2 implementation:

1. **Per-instance vs. pooled random-effects ANOVA for H2 (Plan Sec. 5):** If feature $j$'s normalized attribution shifts *up* for one test instance and *down* for another across retrainings, a pooled additive ANOVA (seed + bootstrap + seed $\times$ bootstrap + instance + repeat) averages out opposing instance-level shifts and pushes retraining effects into the `instance × model` interaction/residual. Specifying the balanced $S \times R$ ANOVA **per instance** (then weighting by mean $|\phi|$ across features and taking the dataset median across instances, while reporting between-instance variance separately) prevents cancellation and keeps retraining variance inside the `seed` and `bootstrap` shares tested by **H2**.
2. **Top-5 Jaccard ceiling on `phoneme` ($p = 5$, Plan Sec. 5 & 6):** Because `phoneme` has only 5 features, top-5 Jaccard is identically `1.0` for every pair of models and repeats. That trivially satisfies the pilot `0.9` threshold on `phoneme` and produces a guaranteed zero difference in H1 / ceiling tie in H3 and H4. Before WP2, confirm whether to keep fixed `top-5` (explicitly noting `phoneme` as a structural tie and relying on `adult` + Spearman on `phoneme` in the pilot) or adopt $k = \min(5, \lfloor p/2 \rfloor)$ on narrow tables.
