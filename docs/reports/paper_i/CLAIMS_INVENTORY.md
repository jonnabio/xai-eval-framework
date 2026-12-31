# Paper I (RI-002 / G3) — Manuscript Claims Inventory (Ready for `register_paper_i.py`)

**Status:** WP6 Step 1 inventory (no changes made to `pub/` or `scripts/pubs/` in this step).  
**Pattern:** Mirrors `scripts/pubs/register_paper_h.py` — every decimal number and thousands-separated integer printed in the Paper I manuscript (`paper_i_resolved.md` → `paper_i_aip.docx` and `paper_i_arxiv.pdf`) will be injected from a single committed source file and re-derived by a `paper_i` resolver in `scripts/pubs/claim_sources.py` (RCA-001).

**Primary artifact paths:**
- `S` = `outputs/analysis/paper_i/full/full_summary.json`
- `C` = `outputs/analysis/paper_i/full/full_cells.csv`
- `P` = `experiments/exp_i/pilot/analysis/pilot_summary.json` (cited only in Methods Sec. 2.3 for budget lock & semantics check — never as confirmatory results)
- `K` = `docs/reports/paper_i/paper_i_config.toml`
- `M` = `experiments/exp_i/full/*/*/meta.json` (aggregated run facts)

---

## 1. Structural Design & Run Provenance Claims

| Claim ID (`paper_i.*`) | Printed Value | Format | Source File & Key / Expression |
| --- | ---: | --- | --- |
| `paper_i.design.n_datasets` | `16` | `int` | `K`: `len(cfg["dataset"])` |
| `paper_i.design.n_models_total` | `1,280` | `mint` | `M`: `sum(m["n_models"])` |
| `paper_i.design.n_treeshap_total` | `80,000` | `mint` | `K`: `16 * 2 * 25 * 100` |
| `paper_i.design.n_kernelshap_total` | `384,000` | `mint` | `K`: `1,280 * 100 * 3` |
| `paper_i.design.n_lime_total` | `384,000` | `mint` | `K`: `1,280 * 100 * 3` |
| `paper_i.design.kernelshap_nsamples` | `4,096` | `mint` | `K`: `explainers.kernelshap_nsamples` |
| `paper_i.design.lime_num_samples` | `10,000` | `mint` | `K`: `explainers.lime_num_samples` |
| `paper_i.design.auc_tolerance` | `0.01` | `f2` | `K`: `grid.auc_tolerance` |
| `paper_i.design.h3_tau` | `0.8` | `f1` | `K`: `hypotheses.h3_tau` |
| `paper_i.run.n_within_tol_models` | `1,052` | `mint` | `M`: `sum(m["n_within_tolerance"])` |
| `paper_i.run.pct_within_tol_models` | `82.2` | `f1` | `M`: `100 * sum(n_within_tolerance) / sum(n_models)` |
| `paper_i.run.n_all_within_tol_grids` | `32` | `int` | `M`: `sum(n_within_tolerance == n_models)` |
| `paper_i.run.total_conv_warnings` | `0` | `int` | `M`: `sum(m["n_convergence_warnings"])` |
| `paper_i.run.excluded_zero_var_instances` | `12` | `int` | `C`: `sum(n_excluded_zero_var_instances)` |
| `paper_i.run.active_wall_hours` | `45.4` | `f1` | `experiments/exp_i/full/HOST.md`: `(134613 + 28748) / 3600` |
| `paper_i.run.total_cpu_hours` | `249.1` | `f1` | `M`: `sum(timings.total_wall_seconds) / 3600` |
| `paper_i.run.npz_total_mib` | `254.31` | `f2` | `NPZ_SHA256_MANIFEST.csv`: `sum(bytes) / 1024**2` |

---

## 2. Primary Confirmatory Claims — H1 (`S: primary_hypotheses.H1`)

| Claim ID | Family / Explainer | Printed Fields (`median_diff`, `statistic`, `p_value`, `p_holm`) | Exact JSON Source Path in `full_summary.json` |
| --- | --- | --- | --- |
| `paper_i.h1.kernelshap.lr.*` | `lr` / `kernelshap` | `0.9852`, `136.0`, `1.53e-5`, `0.00012` | `primary_hypotheses.H1[0].{median_diff,statistic,p_value,p_holm}` |
| `paper_i.h1.kernelshap.rf.*` | `rf` / `kernelshap` | `0.9732`, `136.0`, `1.53e-5`, `0.00012` | `primary_hypotheses.H1[1].{median_diff,statistic,p_value,p_holm}` |
| `paper_i.h1.kernelshap.xgb.*` | `xgb` / `kernelshap` | `0.9959`, `136.0`, `1.53e-5`, `0.00012` | `primary_hypotheses.H1[2].{median_diff,statistic,p_value,p_holm}` |
| `paper_i.h1.kernelshap.mlp.*` | `mlp` / `kernelshap` | `0.9570`, `136.0`, `1.53e-5`, `0.00012` | `primary_hypotheses.H1[3].{median_diff,statistic,p_value,p_holm}` |
| `paper_i.h1.lime.lr.*` | `lr` / `lime` | `0.9585`, `136.0`, `1.53e-5`, `0.00012` | `primary_hypotheses.H1[4].{median_diff,statistic,p_value,p_holm}` |
| `paper_i.h1.lime.rf.*` | `rf` / `lime` | `0.7221`, `133.0`, `7.63e-5`, `0.00015` | `primary_hypotheses.H1[5].{median_diff,statistic,p_value,p_holm}` |
| `paper_i.h1.lime.xgb.*` | `xgb` / `lime` | `0.7594`, `132.0`, `0.00011`, `0.00015` | `primary_hypotheses.H1[6].{median_diff,statistic,p_value,p_holm}` |
| `paper_i.h1.lime.mlp.*` | `mlp` / `lime` | `0.9033`, `136.0`, `1.53e-5`, `0.00012` | `primary_hypotheses.H1[7].{median_diff,statistic,p_value,p_holm}` |

---

## 3. Primary Confirmatory Claims — H2 (`S: primary_hypotheses.H2`)

| Claim ID | Family / Explainer | Printed Fields (`median_diff`, `statistic`, `p_value`, `p_holm`) | Exact JSON Source Path in `full_summary.json` |
| --- | --- | --- | --- |
| `paper_i.h2.rf.treeshap.*` | `rf` / `treeshap` | `0.4348`, `136.0`, `1.53e-5`, `4.58e-5` | `primary_hypotheses.H2[0].{median_diff,statistic,p_value,p_holm}` |
| `paper_i.h2.xgb.treeshap.*` | `xgb` / `treeshap` | `0.5456`, `136.0`, `1.53e-5`, `4.58e-5` | `primary_hypotheses.H2[1].{median_diff,statistic,p_value,p_holm}` |
| `paper_i.h2.mlp.kernelshap.*` | `mlp` / `kernelshap` | `0.3203`, `125.0`, `0.00084`, `0.00084` | `primary_hypotheses.H2[2].{median_diff,statistic,p_value,p_holm}` |

---

## 4. Primary Confirmatory Claims — H3 (`S: primary_hypotheses.H3`)

| Claim ID | Family / Explainer | Printed Fields (`n_below_tau`, `share_below_tau`, `median`, `ci95_low`, `ci95_high`) | Exact JSON Source Path in `full_summary.json` |
| --- | --- | --- | --- |
| `paper_i.h3.rf.treeshap.*` | `rf` / `treeshap` | `15`, `93.75%`, `0.5285`, `0.5020`, `0.6541` | `primary_hypotheses.H3[0].{n_below_tau,share_below_tau,median_across_datasets,bootstrap_ci95_low,bootstrap_ci95_high}` |
| `paper_i.h3.xgb.treeshap.*` | `xgb` / `treeshap` | `16`, `100.0%`, `0.5120`, `0.4527`, `0.6920` | `primary_hypotheses.H3[1].{n_below_tau,share_below_tau,median_across_datasets,bootstrap_ci95_low,bootstrap_ci95_high}` |
| `paper_i.h3.rf.phoneme_jaccard` | `rf` / `treeshap` (`phoneme`) | `0.8133` | `cell_summary[dataset=="phoneme" & family=="rf" & explainer=="treeshap"].retraining_jaccard` |

---

## 5. Primary Confirmatory Claims — H4 (`S: primary_hypotheses.H4`)

| Claim ID | Component | Printed Fields | Exact JSON Source Path in `full_summary.json` |
| --- | --- | --- | --- |
| `paper_i.h4.friedman.*` | Omnibus Friedman (`n=16`) | `7.875`, `0.0195` | `primary_hypotheses.H4.friedman.{statistic,p_value}` |
| `paper_i.h4.pair.rf_vs_xgb.*` | `rf_vs_xgb` | `+0.0101`, `58.0`, `0.6322`, `0.6322` | `primary_hypotheses.H4.pairwise[0].{median_diff,statistic,p_value,p_holm}` |
| `paper_i.h4.pair.rf_vs_mlp.*` | `rf_vs_mlp` | `+0.0642`, `15.0`, `0.0042`, `0.0125` | `primary_hypotheses.H4.pairwise[1].{median_diff,statistic,p_value,p_holm}` |
| `paper_i.h4.pair.xgb_vs_mlp.*` | `xgb_vs_mlp` | `+0.0526`, `25.0`, `0.0250`, `0.0499` | `primary_hypotheses.H4.pairwise[2].{median_diff,statistic,p_value,p_holm}` |

---

## 6. Within-Tolerance Sensitivity Claims (`S: sensitivity_within_auc_tolerance`)

| Claim Group | Exact JSON Source Paths in `full_summary.json` | Key Printed Values |
| --- | --- | --- |
| `paper_i.sens.h1.*` | `sensitivity_within_auc_tolerance.H1[0..7].{n,median_diff,statistic,p_value,p_holm}` | `n` = `12` (LR), `6` (RF), `9` (XGB), `5` (MLP); `median_diff` `+0.5593` to `+0.9978`; `p_holm` `0.00195` (LR), `0.01172` (XGB KS), `0.06836`–`0.09375` (RF/MLP/XGB LIME) |
| `paper_i.sens.h2.*` | `sensitivity_within_auc_tolerance.H2[0..2].{n,median_diff,statistic,p_value,p_holm}` | RF (`n=6`, `+0.4242`, `p_holm=0.0313`), XGB (`n=9`, `+0.4906`, `p_holm=0.0059`), MLP (`n=5`, `+0.0681`, `p_holm=0.2188`) |
| `paper_i.sens.h3.*` | `sensitivity_within_auc_tolerance.H3[0..1].{n_datasets,n_below_tau,share_below_tau,median_across_datasets,bootstrap_ci95_low,bootstrap_ci95_high}` | RF `5/6` (`83.3%`, med `0.7834`, CI `[0.5403, 0.8031]`), XGB `9/9` (`100.0%`, med `0.6920`, CI `[0.4817, 0.7712]`) |
| `paper_i.sens.h4.*` | `sensitivity_within_auc_tolerance.H4.{friedman,pairwise[0..2]}` | `n = 4`; Friedman `6.500`, `p = 0.0388`; pairwise `rf_vs_mlp` `+0.1764` (`p=0.125`, `p_holm=0.375`), `xgb_vs_mlp` `+0.1081` (`p=0.125`, `p_holm=0.375`), `rf_vs_xgb` `+0.0344` (`p=0.375`) |

---

## 7. Descriptive Medians & Exploratory Secondary Claims (`S: cell_summary`, `exploratory_secondary`)

| Claim Group | Source Expression (`full_summary.json` / `full_cells.csv`) | Scope in Manuscript |
| --- | --- | --- |
| `paper_i.desc.<explainer>.<family>.<metric>` | Median over 16 datasets in `cell_summary` grouped by `(explainer, family)` for `seed_share`, `bootstrap_share`, `seed_x_bootstrap_share`, `repeat_share`, `retraining_share`, `retraining_jaccard`, `retraining_spearman`, `retraining_sign`, `repeat_jaccard`, `repeat_spearman`, `repeat_sign`, `between_instance_var_weighted` | Sec. 3.2–3.4 prose + Figure 1 / Figure 3 |
| `paper_i.table1.<dataset>.<family>.{auc,spread,within}` | `cell_summary` (deduplicated by `dataset, family`) + `meta.json` (`n_within_tolerance`, `n_models`) | Table 1 (64 grids) |
| `paper_i.expl.consensus.<explainer>.<family>.*` | Median over 16 datasets in `exploratory_secondary.prediction_consensus` (`n_consensus`, `n_non_consensus`, `consensus_median_jaccard`, `non_consensus_median_jaccard`) | Sec. 3.6 + Table 4 (labelled **Exploratory**) |
| `paper_i.expl.global.<explainer>.<family>.*` | Median over 16 datasets in `exploratory_secondary.global_importance` (`global_median_spearman`, `global_seed_share`, `global_bootstrap_share`, `global_repeat_share`, `global_retraining_share`) | Sec. 3.6 + Table 4 + Figure 4B (labelled **Exploratory**) |
| `paper_i.expl.corr.<relation>.<family>.<explainer>.*` | Exact entries in `exploratory_secondary.cross_dataset_correlations` (`spearman_rho`, `p_value`) for `auc_spread_vs_retraining_jaccard`, `encoded_p_vs_retraining_jaccard`, and the three collinearity relations | Sec. 3.6 + Table 4 + Figure 4A (labelled **Exploratory**) |
| `paper_i.pilot.<item>` | `experiments/exp_i/pilot/analysis/pilot_summary.json` (`semantics_check` Spearman `0.787` / `0.930` / `1.000`; `budget_sweep` `adult/rf` KS `2048` repeat Spearman `0.725`; LIME `10000` min repeat Jaccard `0.778`; automated 7-worker projection `13.22 h` KS + `1.66 h` LIME) | Sec. 2.3 Methods only (never confirmatory results) |

---

## 8. Resolver Design Note for WP6 Step 2 (`register_paper_i.py`)

When WP6 drafting begins:
1. Add a lightweight `paper_i` resolver to `scripts/pubs/claim_sources.py` (reading `outputs/analysis/paper_i/full/full_summary.json`, `full_cells.csv`, `docs/reports/paper_i/paper_i_config.toml`, and `experiments/exp_i/pilot/analysis/pilot_summary.json` — strictly read-only, deterministic).
2. Add `scripts/pubs/register_paper_i.py` on the exact `register_paper_h.py` pattern: reads all placeholders rendered by `docs/reports/paper_i/scripts/build_paper_i.py` into `paper_i_resolved.md`, writes the generated `# >>> paper_i generated ... >>>` block in `pub/claim_registry.toml`, runs the cross-paper exclusivity collision guard, and supports `--check` for CI verification.
3. No changes to `pub/` or `scripts/pubs/` were made in WP6 Step 1.
