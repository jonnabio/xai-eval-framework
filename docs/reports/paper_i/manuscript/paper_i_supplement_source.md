% Single-source Supplementary Material S1 for Paper I (generated from the same artifacts as paper_i_source.md).
@title: Supplementary Material S1: The Model or the Explainer? Sources of Variance in Tabular Feature Attributions

This supplementary document accompanies *The Model or the Explainer? Sources of Variance in Tabular Feature Attributions*. Every numerical value, table, and figure is generated directly from the committed analysis artifacts: <<ref:tbl:sensitivity>> reports the within-tolerance AUC sensitivity analysis, <<ref:tbl:exploratory>> and <<ref:fig:exploratory>> report the prespecified exploratory secondary analyses, and <<ref:tbl:auc_diagnostics>> reports per-dataset and per-family predictive stability across all <<design.n_grids>> grids.

# Within-Tolerance AUC Sensitivity Analysis

<<ref:tbl:sensitivity>> restricts confirmatory inference for H1 to H4 strictly to dataset-by-family grids in which every fitted model lies within ±<<design.auc_tolerance>> of its grid median test AUC.

::: table tbl:sensitivity
caption: Within-tolerance (±<<design.auc_tolerance>> AUC) sensitivity analysis for H1 to H4 across retained grids (n), showing effects, statistics, raw p-values, and Holm-adjusted p-values.
:::

# Exploratory Secondary Analyses

All secondary analyses in <<ref:tbl:exploratory>> and <<ref:fig:exploratory>> are **exploratory**; none of the <<design.n_corr_exploratory>> cross-dataset Spearman correlations carry multiplicity adjustment.

::: table tbl:exploratory
caption: Exploratory secondary measures across n = <<design.n_datasets>> datasets (unadjusted p-values across <<design.n_corr_exploratory>> correlations): consensus Jaccard, global stability, and cross-dataset correlations.
:::

::: figure fig:exploratory
caption: Exploratory diagnostics across <<design.n_datasets>> datasets (unadjusted p-values): grid AUC spread vs. Jaccard (A), local vs. global Spearman (B1), and consensus vs. non-consensus Jaccard (B2).
:::

# Per-Dataset Model Predictive Stability

Across all <<design.n_grids>> dataset-by-family grids, <<run.n_within_tol_models>> of <<design.n_models_total>> fitted models (<<run.pct_within_tol_models>>%) lie within ±<<design.auc_tolerance>> of their grid median test AUC (<<ref:tbl:auc_diagnostics>>).

::: table tbl:auc_diagnostics
caption: Per-family median test AUC, AUC spread (max minus min), and models within ±<<design.auc_tolerance>> of grid median AUC across <<design.n_datasets>> datasets (asterisk: all models within tolerance).
:::
