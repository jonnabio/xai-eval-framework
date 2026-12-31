% Step 1 (Build first): headings, placeholders, tables, figures, equations, and 22 allowed citation keys.
@title: The Model or the Explainer? Sources of Variance in Tabular Feature Attributions
@keywords: Explainable Artificial Intelligence; Retraining Multiplicity; Feature Attribution Stability; SHAP; LIME; Variance Decomposition; Tabular Classification.

@abstract
**Background:** Post-hoc tabular feature attributions are typically audited on a single fitted model, leaving retraining multiplicity across models of comparable accuracy unmeasured.

**Objective:** Separate and quantify feature-attribution variance from model retraining against explainer sampling noise across model families and tabular datasets.

**Methods:** A balanced <<design.n_seeds>> × <<design.n_bootstraps>> crossed retraining design across <<design.n_datasets>> OpenML binary datasets and <<design.n_families>> model families (<<design.n_models_total>> models) pairs exact interventional TreeSHAP with <<design.kernelshap_repeats>>-repeat KernelSHAP and LIME.

**Results:** Retraining dominates explainer noise in <<h1.n_sig>> of <<h1.n_total>> arms, bootstrap resampling exceeds model-seed variance in <<h2.n_sig>> of <<h2.n_total>> families, exact TreeSHAP top-k Jaccard falls below <<design.h3_tau>> on <<h3.rf.treeshap.n_below_tau>> of <<design.n_datasets>> datasets for random forests and <<h3.xgb.treeshap.n_below_tau>> of <<design.n_datasets>> for XGBoost, and model families differ on KernelSHAP (Friedman p = <<h4.friedman.p_value>>).

**Conclusion:** Retraining dominates tabular feature-attribution variance over explainer sampling noise, requiring retraining stability reporting alongside predictive accuracy.
@end

# Introduction

Placeholder introduction text citing peer-reviewed Rashomon and multiplicity literature [@laberge2023partial; @muller2023empirical; @rudin2024amazing; @biecek2024question; @kobylinska2024medical; @gunasekaran2024mamcr; @hwang2025representation; @lin2025credit; @saadallah2025regularization; @spieker2026metamorphic; @donnelly2026universe; @gao2026uncertainty; @cavus2026rashomon; @haghighat2026resolving; @hwang2026multiplicity; @apicella2027stochasticity], foundational explainers [@lundberg2017unified; @ribeiro2016why], project boundaries [@herrera2026agreement; @herrera2026dataset], and concurrent preprints [@caraker2026firstmover; @pant2026calibrating].

## Related Work

Placeholder related work section.

# Methods

## Datasets, Preprocessing, and Fixed Evaluation Protocol

The experimental pool consists of <<design.n_datasets>> public binary classification datasets from OpenML, reusing the tabular benchmark pool documented by @herrera2026dataset without reprinting any metric from earlier benchmarks. The pool spans five structural strata (numeric-small, numeric-large, mixed-small, mixed-large, and categorical-large) and ranges in encoded feature width from $p = <<design.min_p>>$ (`phoneme`) to $p = <<design.max_p>>$ (`amazon_employee`), as summarized in <<ref:tbl:datasets>>. Each dataset undergoes a single stratified <<design.train_pct>>/<<design.test_pct>> train-test partition generated from a fresh split seed (`<<design.split_seed>>`) fixed in the configuration prior to model training.

To prevent preprocessing shifts from confounding retraining variance [@hwang2025representation], the feature encoder is fitted once on the original training split and reused unchanged across every retrained model and explainer. Numerical columns are standardized after median imputation, and categorical columns are one-hot encoded with a cap of <<design.max_categories>> categories per column. Bootstrap samples never refit the encoder, ensuring that every retrained model operates in an identical $p$-dimensional feature space. For explanation evaluation, <<design.n_instances>> test instances per dataset are sampled once from the held-out split, stratified by the **true** class label. Stratifying by true labels rather than predicted labels keeps the explained instance set fixed across all retrainings; outcomes are never stratified by prediction correctness against ground truth. A single background sample of $K = <<design.background_size>>$ rows is drawn once from the original training split and held identical across every retraining and explainer.

::: table tbl:datasets
caption: Summary of the <<design.n_datasets>> OpenML binary datasets, encoded feature width p, adaptive top-k size k, and per-family median test AUC, AUC spread (max minus min), and models within ±<<design.auc_tolerance>> of grid median AUC (asterisk marks grids where all models lie within tolerance).
:::

## Crossed Retraining Design and Equal-Accuracy Protocol

For each dataset and stochastic model family, a balanced $S \times R$ crossed factorial retraining grid pairs $S = <<design.n_seeds>>$ model random seeds with $R = <<design.n_bootstraps>>$ bootstrap resamples of the original training split, yielding <<design.n_models_grid>> models per grid (<<design.df_main>> degrees of freedom per main effect and <<design.df_inter>> for the interaction). The seed factor varies algorithmic randomness (`random_state`) on identical data, whereas the bootstrap factor resamples the training split with replacement to its original size from an independent seed stream. Every cell uses a bootstrap sample (no cell retains the unresampled training split) so the bootstrap factor stays balanced, and the same <<design.n_bootstraps>> bootstrap samples serve all <<design.n_families>> model families on each dataset.

Four tabular model families are evaluated in Python <<ver.python>> using `scikit-learn` <<ver.sklearn>> and `xgboost` <<ver.xgboost>>: logistic regression (LR; `lbfgs` solver, $C = <<design.lr_C>>$, `max_iter` = <<design.lr_max_iter>>), random forest (RF; `n_estimators` = <<design.rf_n_estimators>>), gradient-boosted trees (XGBoost; `n_estimators` = <<design.xgb_n_estimators>>, `max_depth` = <<design.xgb_max_depth>>, learning rate <<design.xgb_lr>>, `subsample` = <<design.xgb_subsample>>, `colsample_bytree` = <<design.xgb_colsample>>), and a single-hidden-layer multilayer perceptron (MLP; <<design.mlp_hidden>> hidden units, `max_iter` = <<design.mlp_max_iter>>). Because LR is convex and deterministic under `lbfgs`, it enters under the <<design.n_bootstraps>> bootstrap samples only, serving as a verifiable zero-seed-variance control (verified to yield exact zero seed variance in unit tests). Setting both row and column subsampling below unity in XGBoost guarantees a non-empty seed factor, because fully deterministic XGBoost trees would otherwise collapse seed variance to zero. Hyperparameters are held fixed without per-resample tuning so that tuning variance is not conflated with retraining variance. Across all <<design.n_datasets>> datasets, the study fits <<design.n_models_total>> models across <<design.n_grids>> dataset-by-family grids, logging any optimizer convergence warning per model.

Test-set receiver operating characteristic area under the curve (test AUC) is recorded for every fitted model. A model is flagged as meeting the comparable-accuracy criterion if its test AUC lies within $\varepsilon = \pm <<design.auc_tolerance>>$ of its grid median test AUC. Because dropping outlier models would unbalance the factorial ANOVA, the primary confirmatory analysis retains all <<design.n_models_total>> models and reports grid AUC spreads transparently; a prespecified sensitivity analysis repeats all hypothesis tests strictly on grids where every model falls within $\pm <<design.auc_tolerance>>$ of its grid median AUC.

## Explainers, Output-Space Semantics, and Pilot-Set Budgets

Three post-hoc attribution methods are evaluated using `shap` <<ver.shap>> and `lime` <<ver.lime>>: exact interventional TreeSHAP ($J = <<design.treeshap_repeats>>$ repeat; deterministic, zero explainer sampling noise) for RF and XGBoost; KernelSHAP [@lundberg2017unified] with `l1_reg=False` ($J = <<design.kernelshap_repeats>>$ independent repeats) for all <<design.n_families>> families; and LIME [@ribeiro2016why] with `discretize_continuous=False` and kernel width <<design.lime_kernel_width>> ($J = <<design.lime_repeats>>$ independent repeats) for all <<design.n_families>> families. Passing the full $K = <<design.background_size>>$ background set to TreeSHAP via `shap.maskers.Independent` with `max_samples` equal to $K$ prevents silent background subsampling. Disabling L1 regularization in KernelSHAP avoids sparse feature truncation across all $p$ encoded columns.

To enforce consistent output-space semantics across explainers, TreeSHAP and KernelSHAP operate on the identical additive output space per model family: positive-class probability for RF, LR, and MLP, and raw log-odds margin for XGBoost. Because LIME with continuous features returns local linear slopes $w_j$ on standardized coordinates rather than additive feature contributions, every LIME explanation is converted prior to rank, sign, or variance comparisons into signed contributions relative to LIME's fitted training mean $\mu_j$ and scale $s_j$, as defined in <<ref:eq:lime_contrib>>.

::: equation eq:lime_contrib
c_j = w_j \frac{x_j - \mu_j}{s_j}
:::

Every explainer call draws its own random seed from a deterministic `SeedSequence` stream indexed by dataset, family, model seed, bootstrap index, explainer, repeat index, and instance, ensuring that explainer seeds are never shared across retrained models or repeats.

Explainer sampling budgets were calibrated in a separate <<design.pilot_n_datasets>>-dataset pilot (`phoneme`, $p = <<design.phoneme_p>>$; `adult`, $p = <<design.adult_p>>$; <<pilot.n_instances>> test instances; <<design.pilot_n_shards>> shards; <<pilot.n_models>> models, all <<pilot.n_within_tol>> within $\pm <<design.auc_tolerance>>$ AUC) whose outputs never enter the confirmatory analysis. The prespecified selection rule chose the smallest budget on the candidate grids (`nsamples` $\in \{512, 1{,}024, 2{,}048, 4{,}096\}$ for KernelSHAP; `num_samples` $\in \{1{,}000, 2{,}500, 5{,}000, 10{,}000\}$ for LIME) at which all <<design.n_families>> families reached a median between-repeat top-$k$ Jaccard of at least <<pilot.target_jaccard>> on both pilot datasets within a <<design.ceiling_days>>-day (<<design.ceiling_hours>>-hour) compute ceiling projected for <<design.workers>> parallel workers, or the largest budget within the ceiling with any shortfall reported. On the pilot, KernelSHAP locked at `nsamples` = <<design.kernelshap_nsamples>> (minimum cell repeat Jaccard <<pilot.ks4096.min_jaccard>>; automated <<design.workers>>-worker projection <<pilot.ks4096.proj_7jobs_h>> h, whereas `adult` MLP reached <<pilot.adult_mlp_ks2048.rep_jaccard>> at `<<pilot.sem_nsamples>>`). LIME locked at `num_samples` = <<design.lime_num_samples>> (automated projection <<pilot.lime10000.proj_7jobs_h>> h) with a documented budget shortfall: on `adult`, LR reached <<pilot.adult_lr_lime10000.rep_jaccard>>, whereas RF, XGBoost, and MLP plateaued at <<pilot.lime10000.min_jaccard>> (below the <<pilot.target_jaccard>> target); per the prespecified protocol, the candidate grid was not extended post-pilot. The pilot also verified TreeSHAP–KernelSHAP semantic parity at `nsamples` = <<pilot.sem_nsamples>>: agreement on `phoneme` was exact (`max_abs_diff` = <<pilot.sem.phoneme.rf.max_abs_diff>>, Spearman = <<pilot.sem.phoneme.rf.spearman>> for both RF and XGBoost), and on `adult` XGBoost agreed closely (`max_abs_diff` = <<pilot.sem.adult.xgb.max_abs_diff>>, normalized MAE = <<pilot.sem.adult.xgb.nmae>>, median Spearman = <<pilot.sem.adult.xgb.spearman>>), while the RF gap (`max_abs_diff` = <<pilot.sem.adult.rf.max_abs_diff>>, median Spearman = <<pilot.sem.adult.rf.spearman_2d>>) fell within KernelSHAP's own repeat-to-repeat Spearman agreement at that budget (<<pilot.adult_rf_ks2048.rep_spearman>>), reflecting Monte Carlo tail noise on near-zero one-hot columns rather than a semantic mismatch. On `phoneme` ($p = <<design.phoneme_p>>$), KernelSHAP enumerates all $2^5 = <<design.phoneme_coalitions>>$ coalitions exhaustively at `nsamples` = <<design.kernelshap_nsamples>>, making its repeat share zero to machine precision; this exactness is reported rather than altered. Across the confirmatory run, the protocol generates <<design.n_treeshap_total>> exact TreeSHAP, <<design.n_kernelshap_total>> KernelSHAP, and <<design.n_lime_total>> LIME explanations.

## Variance Decomposition, Outcomes, and Confirmatory Inference

To prevent narrow datasets from saturating top-feature sets, the top-$k$ set size adapts to the encoded feature width $p$ according to <<ref:eq:topk_rule>>, giving $k = <<design.phoneme_k>>$ for `phoneme` and $k = <<design.default_k>>$ for all remaining datasets.

::: equation eq:topk_rule
k = \min\!\left(5, \left\lfloor \frac{p}{2} \right\rfloor\right)
:::

Pairwise explanation agreement is measured by three metrics on every pair of attribution vectors at a test instance: top-$k$ Jaccard similarity (intersection divided by union of the two top-$k$ sets by absolute attribution magnitude), full-vector Spearman rank correlation across all $p$ features, and sign agreement over the union of the two top-$k$ sets using a zero-sign tolerance of $10^{-12}$ ($\operatorname{sign}(0) = 0$). Between-retraining agreement compares pairs of models within the same grid at matching repeat indices; between-repeat agreement compares pairs of explainer repeats on the same model. Within each instance, pairwise values are aggregated by their **mean** over pairs, and dataset summaries take the **median** across the <<design.n_instances>> test instances.

To isolate variance sources without confounding pairwise metrics by explainer noise, each attribution vector $a_{s,r,j}^{(i)}$ at instance $i$ is L1-normalized ($Y_{s,r,j}^{(i)} = a_{s,r,j}^{(i)} / \|a_{s,r,j}^{(i)}\|_1$, leaving all-zero vectors at zero). For each dataset, model family, explainer, instance $i$, and feature $f$, a balanced random-effects ANOVA (method of moments, flooring negative variance estimates at zero) decomposes total attribution variance $\hat{\sigma}^2_{\mathrm{tot},i,f}$ into four components: model seed ($\hat{\sigma}^2_{\mathrm{seed}}$), bootstrap resampling ($\hat{\sigma}^2_{\mathrm{boot}}$), seed-by-bootstrap interaction ($\hat{\sigma}^2_{\mathrm{seed}\times\mathrm{boot}}$), and within-cell explainer repeat residual ($\hat{\sigma}^2_{\mathrm{repeat}}$). For exact TreeSHAP ($J = <<design.treeshap_repeats>>$), the repeat component is identically zero and the cell residual constitutes $\hat{\sigma}^2_{\mathrm{seed}\times\mathrm{boot}}$, which counts toward retraining. For deterministic LR, the seed and interaction components are structurally zero, leaving bootstrap and repeat only. The **retraining share** sums the seed, bootstrap, and interaction shares (bootstrap only for LR); the **repeat share** is the within-cell explainer share, so retraining share plus repeat share equals unity whenever total variance is positive. For each component $c$ at instance $i$, feature-level shares are aggregated over the set $\mathcal{F}_i^+$ of features with positive total variance ($\hat{\sigma}^2_{\mathrm{tot},i,f} > 10^{-18}$) weighted by each feature's mean absolute L1-normalized attribution $\bar{w}_{i,f}$, as defined in <<ref:eq:var_share>>.

::: equation eq:var_share
S_{c,i} = \frac{\sum_{f \in \mathcal{F}_i^+} \bar{w}_{i,f} \, \frac{\hat{\sigma}^2_{c,i,f}}{\hat{\sigma}^2_{\mathrm{tot},i,f}}}{\sum_{f \in \mathcal{F}_i^+} \bar{w}_{i,f}}
:::

Features with zero total variance carry weight zero and are excluded from the instance average; any instance whose features all have zero total variance is excluded from the dataset median and counted explicitly. Dataset-level variance shares take the median of $S_{c,i}$ across valid instances, while between-instance attribution variance is tracked separately as a descriptive quantity.

The dataset ($n = <<design.n_datasets>>$) is the sole inferential unit of analysis, avoiding pseudo-replication across correlated test instances. Four prespecified confirmatory hypotheses are tested at $\alpha = 0.05$:

- **H1 (Retraining exceeds explainer noise):** For KernelSHAP and LIME at their pilot-calibrated budgets, the retraining variance share exceeds the repeat variance share ($\text{retraining share} - \text{repeat share} > 0$, median across valid instances per dataset). Tested via exact **one-sided (`greater`)** Wilcoxon signed-rank tests across the <<design.n_datasets>> datasets per explainer-by-family arm, with Holm adjustment across all <<design.h1_n_tests>> tests.
- **H2 (Data resampling exceeds algorithmic randomness):** For RF (TreeSHAP), XGBoost (TreeSHAP), and MLP (KernelSHAP), the bootstrap variance share exceeds the model-seed variance share ($\text{bootstrap share} - \text{seed share} > 0$). Tested via exact **one-sided (`greater`)** Wilcoxon signed-rank tests across the <<design.n_datasets>> datasets, with Holm adjustment across <<design.h2_n_tests>> tests.
- **H3 (Attribution shifts persist without explainer noise):** Under noise-free exact TreeSHAP, dataset median between-retraining top-$k$ Jaccard falls below $\tau = <<design.h3_tau>>$ on at least half ($\ge 8 / <<design.n_datasets>>$) of the datasets for both RF and XGBoost. Evaluated as a direct count against $\tau$ (no sidedness), accompanied by a <<design.bootstrap_resamples>>-resample dataset-level bootstrap 95% confidence interval for the cross-dataset median.
- **H4 (Model family matters on a common explainer):** On KernelSHAP, dataset median between-retraining top-$k$ Jaccard differs among RF, XGBoost, and MLP (LR is excluded because it has no seed factor). Tested via a **two-sided** Friedman test over the <<design.n_datasets>> datasets, followed by **two-sided** exact paired Wilcoxon signed-rank post-hoc tests with Holm adjustment across the <<design.h4_n_pairs>> family pairs.

Five secondary measures were closed at prespecification and are reported strictly as **exploratory** (with **no** multiplicity correction across the <<design.n_corr_exploratory>> exploratory cross-dataset Spearman correlations): (1) correlation between grid AUC spread and between-retraining top-$k$ Jaccard; (2) correlation between encoded feature width $p$ and between-retraining top-$k$ Jaccard; (3) prediction-consensus stratification comparing between-retraining top-$k$ Jaccard on instances where all models in a grid predict the same class at probability threshold 0.5 versus instances with at least one prediction flip; (4) global importance stability (Spearman rank correlation and global variance shares of mean $|\text{attribution}|$ across the <<design.n_instances>> instances, applying the identical L1-normalized ANOVA rules); and (5) cross-dataset correlations between training-feature collinearity (median pairwise $|\text{Spearman } r|$, maximum pairwise $|\text{Spearman } r|$, and standardized matrix condition number) and model-seed variance share.

## Prespecification, Deviation 1, Reproducibility, and AI Tool Disclosure

The complete analysis plan, including locked pilot budgets, test sidedness, edge-case variance rules, and the closed list of exploratory measures, was prespecified on 2026-12-28 before executing the confirmatory run. The confirmatory experiment ran across <<design.workers>> parallel single-threaded workers (`OMP_NUM_THREADS` = `OPENBLAS_NUM_THREADS` = `MKL_NUM_THREADS` = 1) using deterministic largest-cost-first shard scheduling (widest datasets first; RF and MLP prioritized).

One post-prespecification deviation (**Deviation 1**) was logged and approved during execution (2026-12-29, with an early-stop timing decision on 2026-12-30). Because `SeedSequence` integer seeds are masked to 31 bits and each non-LR shard executes 15,000 explainer calls, birthday-paradox coincidences across unrelated `(explainer, instance)` pairs are statistically expected. An overly strict shard-wide uniqueness check caused <<design.n_rerun_failed>> shards (`ozone_level` MLP, `pc4` XGBoost, `phoneme` XGBoost) to fail during the main run despite having zero duplicates within any `(explainer, instance)` group, and motivated stopping <<design.n_rerun_stopped>> remaining shard (`electricity` RF) early once pre-audit confirmed an identical cross-group coincidence. Narrowing the runtime assertion to per-`(explainer, instance)` uniqueness across `(s, r, repeat)`—matching the prespecified protocol—while logging cross-group coincidences in shard metadata left seed derivation unchanged and had zero effect on any attribution vector, variance component, or statistical test. All <<run.n_shards_done>> shards (`<<run.n_shards_main>>` main run plus `<<run.n_shards_rerun>>` rerun) completed in <<run.active_wall_hours>> h of active wall time (<<run.main_wall_hours>> h main run plus <<run.rerun_wall_hours>> h rerun; <<run.ceiling_pct>>% of the <<design.ceiling_hours>>-hour ceiling; <<run.total_cpu_hours>> cumulative CPU-hours). Every numeric value printed in this manuscript is injected programmatically from committed analysis artifacts; full software provenance, SHA-256 checksums for all <<run.n_shards_done>> raw shard archives (<<run.npz_total_mib>> MiB), and code pointers are provided in the Data Availability statement.

In accordance with journal ethics guidelines on generative artificial intelligence, two AI assistants were used as software tools under continuous human direction and governance: Antigravity / Gemini was used for experiment runner and analysis scripting, invariant unit tests, run orchestration, pilot and full run documentation, and initial manuscript drafting and formatting; Claude was used for independent analysis-plan review, independent analysis rerun, result verification, and scientific rigor review of the manuscript draft. Neither tool meets authorship criteria. All research questions, prespecified hypotheses, statistical outputs, citations, and final claims were independently verified by the human author, who retains full responsibility for the work.

# Results

## Run Integrity and Equal-Accuracy Diagnostics

All <<run.n_shards_done>> shards completed with <<run.total_conv_warnings>> convergence warnings; <<run.n_within_tol_models>> of <<design.n_models_total>> models (<<run.pct_within_tol_models>>%) fell within +/-<<design.auc_tolerance>> AUC.

## Retraining Variance Dominates Explainer Noise (H1)

Primary confirmatory results appear in <<ref:tbl:primary>> and <<ref:fig:variance>>.

::: table tbl:primary
caption: Primary confirmatory hypothesis test results across all n = <<design.n_datasets>> datasets for H1 (one-sided exact Wilcoxon, Holm over 8 tests), H2 (one-sided exact Wilcoxon, Holm over 3 tests), H3 (count below tau = <<design.h3_tau>> with <<design.bootstrap_resamples>>-resample 95% bootstrap CI), and H4 (two-sided Friedman and Holm-adjusted paired Wilcoxon over 3 pairs).
:::

::: figure fig:variance
caption: Median per-instance variance-share decomposition across <<design.n_datasets>> datasets for all 10 explainer-by-family arms. Panel A stacks exact complementary retraining versus repeat shares (H1; asterisk denotes Holm p < 0.05). Panel B plots unstacked component medians and interquartile ranges for bootstrap, seed-by-bootstrap interaction, and model seed (H2 arms annotated with median bootstrap minus seed difference).
:::

## Data Resampling Dominates Algorithmic Randomness (H2)

Placeholder H2 prose referencing <<ref:fig:variance>>.

## Attribution Shifts Persist Without Explainer Noise (H3) and Vary by Model Family (H4)

Exact TreeSHAP stability across datasets is shown in <<ref:fig:h3_treeshap>>, and model-family comparisons on KernelSHAP in <<ref:fig:h4_families>>.

::: figure fig:h3_treeshap
caption: Per-dataset median between-retraining top-k Jaccard for exact interventional TreeSHAP across <<design.n_datasets>> datasets for random forest (circles) and XGBoost (squares) relative to threshold tau = <<design.h3_tau>> (dashed line). Filled markers denote grids where all models lie within +/-<<design.auc_tolerance>> test AUC; open markers denote grids exceeding tolerance.
:::

::: figure fig:h4_families
caption: Paired dataset comparison of KernelSHAP between-retraining top-k Jaccard across logistic regression (bootstrap-only reference), random forest, XGBoost, and MLP (n = <<design.n_datasets>> datasets). Thin lines connect identical datasets across the three H4 families; vertical bars show interquartile ranges and horizontal bars mark dataset medians.
:::

## Within-Tolerance AUC Sensitivity Analysis

Sensitivity results on grids where all models lie within +/-<<design.auc_tolerance>> AUC appear in <<ref:tbl:sensitivity>>.

::: table tbl:sensitivity
caption: Sensitivity analysis restricted to grids where all models lie within +/-<<design.auc_tolerance>> of their grid median test AUC, showing retained dataset counts n, effects or counts, test statistics, raw p-values, and Holm-adjusted p-values for H1 to H4.
:::

## Exploratory Secondary Analyses

Exploratory secondary results appear in <<ref:tbl:exploratory>> and <<ref:fig:exploratory>>.

::: table tbl:exploratory
caption: Exploratory secondary measures across n = <<design.n_datasets>> datasets (unadjusted p-values across <<design.n_corr_exploratory>> exploratory cross-dataset Spearman correlations; no multiplicity correction applied), summarizing prediction-consensus versus non-consensus top-k Jaccard, global importance rank stability and retraining share, and cross-dataset correlations with grid AUC spread, encoded width p, and three training-feature collinearity metrics.
:::

::: figure fig:exploratory
caption: Exploratory secondary diagnostics across <<design.n_datasets>> datasets (unadjusted p-values). Panel A plots grid test AUC spread against dataset median between-retraining top-k Jaccard for KernelSHAP and LIME. Panel B1 compares median local versus global retraining Spearman rank correlation; Panel B2 compares median top-k Jaccard on prediction-consensus versus non-consensus instances across all 10 arms.
:::

# Discussion

Placeholder discussion prose.

# Conclusion

Placeholder conclusion prose.
