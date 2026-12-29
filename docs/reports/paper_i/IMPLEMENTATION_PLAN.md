# Paper I (RI-002 / G3): WP2 Implementation Plan

**Date:** 2026-12-27
**Role:** Architect (plan) -> Developer (implementation and tests)
**Lane:** `paper-i` (`paper/i-wp2-code`)
**Governing specification:** [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md) (**Prespecified, 2026-12-28**; Draft 2 approved 2026-12-22; sidedness and zero-variance/weight rules confirmed 2026-12-26; seven WP2 decisions confirmed 2026-12-27; WP3 pilot budgets locked 2026-12-28 from PR #212) and [AGENT_BRIEF_GEMINI.md](AGENT_BRIEF_GEMINI.md) Sec. 3. Where the brief and the prespecified plan differ, the prespecified plan governs. Sakana is not used. `src/experiment/runner.py` (EXP2 runner, RCA-006) is never imported or reused.

---

## 1. Deliverables (all inside `paper-i` lane)

| File | Responsibility |
| --- | --- |
| `docs/reports/paper_i/IMPLEMENTATION_PLAN.md` | This plan |
| `docs/reports/paper_i/paper_i_config.toml` | Single source of truth for all Plan Draft 2 parameters, 16 datasets with precomputed encoded widths `p` and `k = min(5, floor(p/2))`, model hyperparameters (Paper F + XGBoost `0.8/0.8`), explainer settings, RCA-005 semantics, pilot grids, and smoke config |
| `scripts/paper_i_semantics.py` | RCA-005 semantic contract: declared output space per family (`probability` for RF/LR/MLP; `log_odds` for XGBoost), LIME runtime check (`discretize_continuous=False`), LIME slope-to-contribution conversion (`w_j * (x_j - mu_j) / s_j` in LIME's standardized coordinates, relative to LIME's training mean), and TreeSHAP/KernelSHAP parity checker |
| `scripts/paper_i_lib.py` | Dataset loading (reusing `scripts/paper_f_lib.py` OpenML fetch/load_frame only), single-fit encoder on original 80/20 stratified training split (`split_seed = 20261220`), 100 test instances stratified by true label, fixed `K = 100` stratified background, deterministic independent `SeedSequence` stream derivation (`model_seed`, `bootstrap_seed`, per-call `explainer_seed`), model builders, explainers (exact interventional TreeSHAP with `shap.maskers.Independent(B, max_samples=len(B))`, KernelSHAP `l1_reg=False`, LIME contributions), top-$k$ / Spearman / sign agreement, balanced per-instance random-effects ANOVA (method of moments), and secondary measures (prediction consensus, global importance/ANOVA, dataset collinearity) |
| `scripts/paper_i_run.py` | Resumable sharded CLI (`--stage smoke|pilot|full`, sharded by `dataset × family`, atomic `.npz` + `.json` + `.done` + `.failed` + per-shard logs + heartbeat). Every shard stamps `git_commit`, `host`, OS, Python and library versions. Smoke stage runs a tiny grid on offline/cached data; pilot and full stages require explicit PI approval before invocation |
| `scripts/paper_i_analyze.py` | Consumes shard artifacts (`experiments/exp_i/<stage>/`) and computes: (a) pilot summary (`--stage pilot`: timing, semantics parity check, AUC spread, budget selection rule, 4-day projection) and (b) confirmatory/smoke analysis (`--stage full|smoke`: H1–H4 exact Wilcoxon/Friedman + Holm with confirmed sidedness, descriptive top-$k$ Jaccard/Spearman/sign agreement, between-instance variance, and all 5 exploratory secondary measures) |
| `tests/analysis/test_paper_i_semantics.py`, `tests/analysis/test_paper_i_anova.py`, `tests/analysis/test_paper_i_pipeline.py` | Unit and integration tests covering all 6 brief invariants, all 3 Plan Sec. 10 invariants, and the zero-variance/weight rule |
| `experiments/exp_i/smoke/` | End-to-end smoke outputs only (tiny grid, few instances) |

---

## 2. Seed Architecture (Independent `SeedSequence` Streams)

All random streams are derived deterministically from `split_seed = 20261220` via `numpy.random.SeedSequence`:
- **Dataset split & instance selection & background:** keyed by `(split_seed, dataset_id, stream_tag)`.
- **Model-seed stream:** `SeedSequence([split_seed, dataset_id, family_id, 1, s])` for `s in 0..S-1`.
- **Bootstrap stream:** `SeedSequence([split_seed, dataset_id, 0, 2, r])` for `r in 0..R-1`, independent of `s` and shared across all four model families on a dataset *(author, 2026-12-27)* (all `R` cells are bootstrap resamples of the original training split of size `n_train`; no cell is the original unresampled split).
- **Explainer-seed stream:** `SeedSequence([split_seed, dataset_id, family_id, 3, s, r, explainer_id, repeat_idx, budget_val, inst_pos])` -> spawns a unique 32-bit integer seed per call. No explainer seed is ever shared across `(s, r)` models, across repeat indices, or across instances.

---

## 3. Per-Instance Balanced Random-Effects ANOVA (Sec. 5)

For each `(dataset, family, explainer, instance i, feature f)`:
1. L1-normalise each attribution vector $a_{srj}$: $Y_{srj} = a_{srj} / \|a_{srj}\|_1$ (all-zero vector stays zero).
2. Compute method-of-moments variance components, flooring negative estimates at `0.0`:
   - **3-way (`S × R × J`, `J >= 2`; KernelSHAP & LIME on RF/XGB/MLP):**
     $\hat{\sigma}^2_{\text{repeat}} = \max(0, MS_E)$,
     $\hat{\sigma}^2_{\text{seed}\times\text{boot}} = \max(0, (MS_{SR} - MS_E) / J)$,
     $\hat{\sigma}^2_{\text{seed}} = \max(0, (MS_S - MS_{SR}) / (R J))$,
     $\hat{\sigma}^2_{\text{boot}} = \max(0, (MS_R - MS_{SR}) / (S J))$.
   - **2-way (`S × R`, `J = 1`; TreeSHAP on RF/XGB):**
     $\hat{\sigma}^2_{\text{repeat}} = 0$,
     $\hat{\sigma}^2_{\text{seed}\times\text{boot}} = \max(0, MS_{SR})$ (counts as retraining),
     $\hat{\sigma}^2_{\text{seed}} = \max(0, (MS_S - MS_{SR}) / R)$,
     $\hat{\sigma}^2_{\text{boot}} = \max(0, (MS_R - MS_{SR}) / S)$.
   - **1-way (`R × J`, `J >= 2`; LR on KernelSHAP & LIME):**
     $\hat{\sigma}^2_{\text{repeat}} = \max(0, MS_E)$,
     $\hat{\sigma}^2_{\text{boot}} = \max(0, (MS_R - MS_E) / J)$,
     $\hat{\sigma}^2_{\text{seed}} = \hat{\sigma}^2_{\text{seed}\times\text{boot}} = 0$.
3. Feature share: `share[c, i, f] = var[c, i, f] / total[i, f]`. If `total[i, f] <= 1e-18`, feature `f` has an undefined share and weight `0.0` (excluded from instance `i`'s weighted average).
4. Feature weight: `w[i, f] = mean_{s,r,j} |Y[i, s, r, j, f]|` computed on the L1-normalised vectors used by the split.
5. Instance share: weighted mean over features with positive total variance; an instance whose features all have zero total variance is left out of the dataset median and its count is reported (`n_valid_instances` / `n_excluded_zero_var_instances`) *(author, 2026-12-27)*. Dataset value: median over valid instances. Between-instance variance is computed separately on instance mean L1-normalised attributions across instances.
6. **Global importance ANOVA (Secondary 6(b)):** uses the exact same L1-normalised balanced random-effects ANOVA and zero-variance/weight rules *(author, 2026-12-27)*.
7. **Pairwise agreement & sign tolerance:** between-retraining and between-repeat top-$k$ Jaccard, Spearman, and sign agreement (`zero_sign_tol = 1e-12`, `sign(0) = 0`) take the **mean** over pairs within each instance (`per_instance_mean_*`), then the **median** over instances (`median_*`) *(author, 2026-12-27)*.
8. **LIME contributions:** `c_j = w_j * (x_j - mu_j) / s_j` using LIME's fitted scaler mean/scale *(author, 2026-12-27)*.
9. **Pilot budget rule, locked budgets & full-run scheduling:** one budget per explainer — smallest grid value where all four families reach 0.9 between-repeat top-$k$ Jaccard on both pilot datasets within the 4-day ceiling projected at **7 workers** (`--jobs 7`, default worker count for `--stage pilot` and `--stage full`); otherwise largest grid value within the ceiling with shortfall reported *(author, 2026-12-27)*. From the WP3 pilot (PR #212), locked budgets are **`kernelshap_nsamples = 4096`** (all 8 pilot cells reach `1.000`) and **`lime_num_samples = 10000`** (LIME shortfall on `adult` RF/XGB/MLP at ~0.78 reported; grid not extended), projecting **~16–35 hours** at `--jobs 7` (inside the 96-hour ceiling). In `paper_i_run.py`, `build_shards("full", ...)` sorts the 64 full-run shards deterministically by **descending `encoded_p`**, then family priority **`rf -> mlp -> xgb -> lr`**, breaking ties by **dataset name** (order only — no change to shard contents, seeds, budgets, or outputs; applied to `"full"` only, leaving `smoke` and `pilot` in config order) *(pilot, 2026-12-28; PR #212; author, 2026-12-28)*.
10. **`phoneme` exactness note:** on `phoneme` ($p = 5$), KernelSHAP enumerates all $2^5 = 32$ coalitions and is exact at every budget (repeat share 0); this is reported and not changed *(author, 2026-12-27)*.

---

## 4. Shard Storage Format

Each `(dataset, family)` shard writes atomically to `experiments/exp_i/<stage>/<dataset>/<family>/`:
- `shard.npz`: compressed numeric arrays (`attributions_<explainer>` with shape `(S_eff, R, J, N_inst, p)`, `pred_proba` with shape `(S_eff, R, N_inst)`, `test_auc` with shape `(S_eff, R)`, `y_explain`, `explained_orig_indices`, `X_train_collinearity_stats`, plus pilot budget sweep arrays when `--stage pilot`).
- `meta.json`: full provenance (`stage`, `dataset`, `openml_id`, `family`, `p`, `k`, `split_seed`, `S`, `R`, `K`, `n_instances`, `test_auc`, `within_tolerance_flags`, `convergence_warnings`, `wall_seconds` per component, `explainer_seeds_sha256`, `git_commit`, `host`, library versions, timestamp).
- `shard.done` (written last, only after `shard.npz` and `meta.json` succeed) or `shard.failed` on error.

---

## 5. Verification Plan (WP2 Exit Criteria)

1. `pytest tests/analysis/test_paper_i_*.py` passes all 10 required invariant tests:
   - Brief invariants 1–6 (single-fit encoder, fixed 100 true-label-stratified test instances, fixed K=100 background & full TreeSHAP masker, independent seed/bootstrap streams with LR seed variance == 0 and XGB subsampling seed variance > 0, RCA-005 output spaces & TreeSHAP/KernelSHAP parity & LIME contribution conversion, balanced grid with AUC flag-only).
   - Plan Sec. 10 invariants (i) per-instance ANOVA recovers known components on simulated balanced data, (ii) no explainer seed shared across models, (iii) `k = min(5, floor(p/2))` verified across all 16 datasets (`phoneme` -> 2, others -> 5).
   - Zero-variance feature rule (weight 0, excluded from instance average) and L1-normalised weight check.
2. Smoke run (`python scripts/paper_i_run.py --stage smoke` + `python scripts/paper_i_analyze.py --stage smoke`) succeeds end to end in minutes on a tiny grid (`S=2, R=2, J=2`, `4` instances, `phoneme` + offline `breast_cancer_smoke`).
3. ACE gates pass: `check_lane.py --staged`, `verify_claims.py`, `verify_sync.py`, `verify_exp4_reconstruction.py`.
4. Commit, push `paper/i-wp2-code`, open PR, confirm CI checks pass, release lane, and STOP to request PI approval for the pilot.
