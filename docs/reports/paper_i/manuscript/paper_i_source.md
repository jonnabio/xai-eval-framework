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

Summary of the <<design.n_datasets>> datasets appears in <<ref:tbl:datasets>>.

::: table tbl:datasets
caption: Summary of the <<design.n_datasets>> OpenML binary datasets, encoded feature width p, adaptive top-k size k, and per-family median test AUC, AUC spread (max minus min), and models within +/-<<design.auc_tolerance>> of grid median AUC (asterisk marks grids where all models lie within tolerance).
:::

## Crossed Retraining Design and Equal-Accuracy Protocol

The balanced <<design.n_seeds>> × <<design.n_bootstraps>> grid fits <<design.n_models_total>> models.

## Explainers, Output-Space Semantics, and Pilot-Set Budgets

LIME standardized contributions are defined in <<ref:eq:lime_contrib>>.

::: equation eq:lime_contrib
c_j = w_j \frac{x_j - \mu_j}{s_j}
:::

## Variance Decomposition, Outcomes, and Confirmatory Inference

The adaptive top-k rule is defined in <<ref:eq:topk_rule>>, and the feature-weighted variance share in <<ref:eq:var_share>>.

::: equation eq:topk_rule
k = \min\!\left(5, \left\lfloor \frac{p}{2} \right\rfloor\right)
:::

::: equation eq:var_share
S_{c,i} = \frac{\sum_{f \in \mathcal{F}_i^+} \bar{w}_{i,f} \, \frac{\hat{\sigma}^2_{c,i,f}}{\hat{\sigma}^2_{\mathrm{tot},i,f}}}{\sum_{f \in \mathcal{F}_i^+} \bar{w}_{i,f}}
:::

## Prespecification, Deviation 1, Reproducibility, and AI Tool Disclosure

Placeholder methods governance paragraph.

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
