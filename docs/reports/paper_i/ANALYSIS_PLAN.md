# Paper I (RI-002 / G3): analysis plan (prespecified)

**Question.** For a fixed dataset and model family, how much does a feature attribution change
when the model is retrained to the same accuracy, and how much of that change comes from the
training algorithm's randomness, from the training data, from the explainer's own sampling and
from the instance?
**Working title:** *Same accuracy, different explanation? Separating retraining variance from
explainer noise in tabular attributions.*
**Status:** **Prespecified, 2026-12-28** (prespecified at commit `030db449e`). Draft 0 (2026-12-20) proposals were accepted on
2026-12-21 *(author, 2026-12-21)*; Draft 2 revisions *(author, 2026-12-22)*, test sidedness and
variance-split edge-case rules *(author, 2026-12-26)*, and seven WP2 implementation clarifications
*(author, 2026-12-27)* were incorporated before the WP3 pilot (PR #212). Budgets are now locked
from the pilot *(pilot, 2026-12-28; PR #212)*. **Any later change is a documented deviation,
recorded in this plan with its date and reason, and never applied silently.**
**Lane:** `paper-i` (`paper/i-*`), owning `docs/reports/paper_i/**`, `experiments/exp_i/**`,
`outputs/analysis/paper_i/**`, `docs/planning/paper_i_*`, `scripts/paper_i_*`,
`tests/analysis/test_paper_i_*` (`scripts/pubs/lanes.toml`).
**Decisions:** [ADR-0025](../../adr/0025-paper-i-retraining-stability.md) (author, 2026-12-20):
both retraining factors, reported in the thesis, venue later.

---

## 1. Scope and boundaries

An audit explains one fitted model. If models that differ only in a seed or in a resample of the
same training data give different attributions, an explanation describes the fit and not the
task. The study measures **retraining multiplicity**: it samples equally accurate models by
retraining; it does not enumerate the Rashomon set.

| Paper | What it has | Rule for Paper I |
| --- | --- | --- |
| D | Explanation quality on misclassified instances | No stratification by correctness |
| E | Refitting one model per seed named as future work | Cited; its agreement values not reprinted |
| F | Seed-to-seed reproducibility, with split, model, instances and draws changed together | Cited as the motivation; its value not reprinted |
| G | M7, a faithfulness metric that retrains on masked data | One sentence on the difference; no M7 result |
| H | KernelSHAP and LIME budget against quality | Cited at most; budgets set by this study's pilot (Sec. 6) |

No value of Papers A to H is printed. Every run is new: new split seed, new models, new explanations.

## 2. Data

- **Datasets:** the 16 binary tables of the Paper F/H pool, by OpenML id: phoneme 1489,
  qsar_biodeg 1494, ozone_level 1487, magic_telescope 1120, electricity 151, credit_default 42477,
  german_credit 31, churn 40701, compas 42192, adult 1590, bank_marketing 1461,
  amazon_employee 4135, pc4 1049, pc3 1050, jm1 1053, kc1 1067. Loader code is reused; no stored
  split, model or result is.
- **One split per dataset**, 80/20, stratified by label, from a new split seed written into the
  configuration before any model is fitted: `20261220` *(author, 2026-12-21)*.
- **Encoding fitted once** on the original training split and reused by every retraining, so that
  all models share one feature space. A bootstrap sample never refits the encoder.
- **Instances:** 100 test instances per dataset, stratified by **true** label, so that the same
  instances serve every model (stratifying by predicted class would change with the model).

## 3. Retraining design

For each dataset and model family, a **crossed grid** of S model seeds × R bootstrap samples:

- **Seed factor (algorithmic randomness):** the model's `random_state`.
- **Bootstrap factor (data resampling):** a bootstrap sample of the training split, of its size,
  drawn from a bootstrap seed independent of the model seed. No cell is the original training
  split: all R cells are bootstrap samples, so the factor is balanced *(author, 2026-12-21)*.
  The same R = 5 bootstrap samples are used across all four model families on a dataset
  *(author, 2026-12-27)*.
- **Grid size:** S = R = 5, so 25 models per dataset and family, 4 degrees of freedom per main
  effect and 16 for the interaction *(author, 2026-12-21; 6 × 6 not taken)*.

| Family | Seed factor | Bootstrap factor | Note |
| --- | --- | --- | --- |
| Logistic regression | none (deterministic fit) | R = 5 | Seed variance must be 0; checked, not estimated |
| Random forest | yes | yes | Bootstrap of rows and feature draws inside the forest |
| XGBoost | yes, **only with** `subsample < 1` or `colsample_bytree < 1` | yes | With both at 1 the fit is deterministic; `subsample = 0.8`, `colsample_bytree = 0.8` *(author, 2026-12-21)* |
| MLP | yes (initial weights, batch order) | yes | Convergence warnings logged per model |

Hyperparameters are those of the Paper F configuration except the XGBoost sampling above. They are
not tuned: tuning would add a third source of variation.

**Equal accuracy.** Test AUC is recorded for every model. A model is "within tolerance" if its AUC
is within ε of the median of its grid. Excluding models would unbalance the grid, so the primary
analysis uses **all** models and reports the AUC spread; a sensitivity analysis repeats it on
grids where every model is within tolerance. ε = 0.01 *(author, 2026-12-21)*.

## 4. Explainers

| Explainer | Applied to | Role | Repeats J |
| --- | --- | --- | --- |
| Exact interventional TreeSHAP | RF, XGBoost | No sampling noise: any change is retraining | 1 |
| KernelSHAP, `l1_reg=False` | all four families | Common explainer for comparing families (H4); explainer noise | 3 |
| LIME, `discretize_continuous=False`, kernel width 3.0 | all four families | Explainer noise; most-used explainer | 3 |

- **Background:** one fixed set of K rows drawn from the original training split, the same for
  every retraining and every explainer. Passed to TreeSHAP as a masker of its full size, so that no
  row is silently dropped. K = 100 *(author, 2026-12-21)*.
- **Output space** (RCA-005): TreeSHAP and KernelSHAP on the same additive output per family
  (probability for RF; log-odds margin for XGBoost; probability for LR and MLP), declared in a
  semantics table before the pilot. LIME returns slopes fitted on standardized coordinates; for
  sign, rank and variance comparisons the study uses signed contributions relative to LIME's
  training mean, $c_j = w_j (x_j - \mu_j) / s_j$, where $\mu_j$ and $s_j$ are LIME's fitted
  training mean and scale *(author, 2026-12-21; standardized scaling confirmed, author, 2026-12-27)*.
- **Independent explainer seeds** *(author, 2026-12-22)*: every `(dataset, family, model seed,
  bootstrap sample, explainer, repeat)` draws its own explainer seed from a `SeedSequence`. No
  explainer seed is shared across models for the same repeat index. The model-seed and bootstrap
  streams stay independent, as in Draft 1.
- **Budgets:** KernelSHAP `nsamples = 4096` and LIME `num_samples = 10000`, set by the WP3 pilot
  under the Sec. 6 rule *(pilot, 2026-12-28; PR #212)*, not taken from Paper H.

## 5. Outcomes and hypotheses

**Top-k size** *(author, 2026-12-22)*: $k = \min(5, \lfloor p / 2 \rfloor)$, where $p$ is the
encoded feature width of the dataset. This rule applies to top-$k$ Jaccard and sign agreement (over
the union of the two top-$k$ sets) everywhere: the pilot budget rule (Sec. 6), H3, H4 and the
descriptive measures. In particular, `phoneme` ($p = 5$) gets $k = 2$. The table of $k$ per dataset
is computed from the encoded widths and written into the configuration before the pilot.

**Outcomes**, for each instance and each pair of attribution vectors:

- top-$k$ Jaccard; Spearman correlation over all features; sign agreement over the union of the two
  top-$k$ sets with zero-sign tolerance `1e-12` (`sign(0) = 0`) *(author, 2026-12-22; tolerance
  confirmed, author, 2026-12-27)*.
- **Pair aggregation** *(author, 2026-12-27)*: for between-retraining and between-repeat top-$k$
  Jaccard, Spearman and sign agreement, take the **mean** over pairs within each instance, then
  the **median** over instances.
- **Between retrainings:** pairs of models in the same grid, same explainer, same repeat index
  (each repeat slot using its own independent `SeedSequence` explainer seed). Used as a descriptive
  measure alongside H1 and as the primary agreement metric for H3 and H4.
- **Between repeats (explainer noise):** pairs of repeats on the same model (descriptive).
- **Variance components (per-instance split)** *(author, 2026-12-22; replaces Draft 1's pooled
  ANOVA)*: for each dataset, family, explainer, instance and feature, divide each attribution vector
  by its L1 norm and fit a balanced random-effects ANOVA (method of moments) over S = 5 seeds ×
  R = 5 bootstrap samples × J = 3 repeats, with components `seed`, `bootstrap`, `seed × bootstrap`
  and `repeat` (residual within cell). Negative variance estimates are set to 0. Shares are computed
  as `component / total` for that instance and feature.
  - For **TreeSHAP** (J = 1), the residual is `seed × bootstrap` and counts as retraining
    (components `seed`, `bootstrap`, `seed × bootstrap`).
  - For **LR** (bootstrap factor only), the components are `bootstrap` and `repeat`.
  - Shares are averaged over features weighted by the feature's mean $|\text{attribution}|$
    computed on the L1-normalised vectors used by the split *(author, 2026-12-26)*. A feature whose
    total variance at an instance is 0 has an undefined share and is left out of that instance's
    average (its weight is 0) *(author, 2026-12-26)*. If every feature at an instance has zero
    total variance, that instance is left out of the dataset median and the count of valid/excluded
    instances is reported *(author, 2026-12-27)*. On `phoneme` ($p = 5$), KernelSHAP enumerates all
    $2^5 = 32$ coalitions and is therefore exact at every budget, so its `repeat` share is 0 there;
    this is reported, not changed *(author, 2026-12-27)*. The median over the valid instances is
    taken as the dataset value. The between-instance variance is reported separately as a
    descriptive quantity. The design is balanced, so no mixed-model fitting is needed.

**Unit of analysis:** the dataset (n = 16). Instance values are summarised by their median within a
dataset, model and explainer before any test, as in Papers F and G.

**Hypotheses** (thresholds accepted by the author, 2026-12-21; H1 restated and top-$k$ rule set,
2026-12-22; wording fixed at prespecification):

- **H1 (retraining beats explainer noise)** *(author, 2026-12-22; replaces Draft 1's H1)*: for
  KernelSHAP and for LIME at the pilot-set budget, the retraining share (`seed + bootstrap +
  seed × bootstrap`; `bootstrap` only for LR) is larger than the `repeat` share. Instance statistic:
  retraining share minus repeat share; dataset value: median over instances. Test: exact Wilcoxon
  signed-rank over the 16 datasets, **one-sided (`greater`)** *(author, 2026-12-26)*, per family and explainer, Holm over the 2 × 4 tests. Between-retraining and
  between-repeat top-$k$ Jaccard remain as descriptive measures; they are not used to test H1
  because a pair of retrained models also carries explainer noise, so a Jaccard comparison would
  favour H1 by construction.
- **H2 (data over seed).** For RF, XGBoost and MLP, the `bootstrap` share of variance is larger
  than the `seed` share, using the `seed` and `bootstrap` shares from the per-instance variance
  split above *(author, 2026-12-22)*. Test: exact Wilcoxon signed-rank over the 16 datasets,
  **one-sided (`greater`)** *(author, 2026-12-26)*, per family, on
  TreeSHAP for RF and XGBoost and KernelSHAP for MLP; Holm over three tests.
- **H3 (change without explainer noise).** With exact TreeSHAP, the median between-retraining
  top-$k$ Jaccard *(author, 2026-12-22)* is below τ on at least half of the datasets, for RF and for
  XGBoost, with τ = 0.8 *(author, 2026-12-21)*. Reported with a dataset-level bootstrap interval.
  H3 is a count against τ and has no sidedness *(author, 2026-12-26)*.
- **H4 (family matters).** On KernelSHAP (the one explainer applied to all families), the
  between-retraining top-$k$ Jaccard *(author, 2026-12-22)* differs between RF, XGBoost and MLP.
  Test: **two-sided** Friedman over datasets, then **two-sided** paired Wilcoxon with Holm
  *(author, 2026-12-26)*. LR is excluded (bootstrap factor only).

**Secondary measures (all labelled exploratory; the list is closed at prespecification):**

- Relation between the AUC spread of a grid and its attribution agreement (Draft 1).
- Agreement by encoded width p (Draft 1).
- **Prediction-consensus stratification** *(author, 2026-12-22)*: save every model's predicted
  probability (or score) for every instance, plus test AUC; report agreement on instances where all
  models in a grid predict the same class (threshold 0.5) against the rest. Do not stratify by
  correctness against the true label (Paper D boundary).
- **Global importance stability** *(author, 2026-12-22)*: mean $|\text{attribution}|$ over the 100
  instances per model; Spearman correlation between models in a grid; global ANOVA variance shares
  computed with the same L1-normalised balanced random-effects ANOVA and zero-variance/weight rules
  as the per-instance split *(author, 2026-12-27)*.
- **Collinearity per dataset** *(author, 2026-12-22)*: median and maximum pairwise
  $|\text{Spearman } r|$ among encoded training features, and the condition number of the
  standardised encoded training matrix; related descriptively to the `seed` share, especially for
  XGBoost.

**Literature boundaries (closest 2026 works; see [LITERATURE.md](LITERATURE.md))** *(author,
2026-12-22)*:

- **Hwang et al. (2026):** re-draw the background and vary only the training seed; Paper I keeps one
  K = 100 background fixed, repeats only the explainer's own sampling, and crosses seed × bootstrap.
- **Caraker et al. (2026, preprint):** the paper text itself does not state what each model seed
  varies in its 7 × 7 factorial or explicitly name the ANOVA target, but its code
  (`github.com/DrakeCaraker/dash-shap`, `_run_crossed_data_seed`) shows that each model seed re-runs
  the 30-trial tuning (`SingleBestBaseline(n_trials=N_TRIALS_SB, seed=model_seed)`) and stores
  global importance on one synthetic DGP; Paper I uses fixed hyperparameters, local attributions and
  16 real datasets *(code citation added 2026-12-24)*.
- **Pant (2026, preprint):** bootstrap only; compares input noise against retraining.

## 6. Pilot results and locked budgets (PR #212)

- **Datasets:** phoneme (narrow, $p = 5$, $k = 2$) and adult (wide, $p = 84$, $k = 5$); 10 instances;
  full 5 × 5 grid for every family (8/8 shards completed on `JonaAsusROG` in 28 min 25 s at
  `--jobs 7`, 0 failures, 0 convergence warnings, 160/160 models within $\varepsilon = 0.01$ of grid
  median test AUC; full details in [PILOT_REPORT.md](PILOT_REPORT.md)).
- **Semantics check** *(pilot, 2026-12-28; PR #212)*: exact interventional TreeSHAP and KernelSHAP
  (`l1_reg=False`, `nsamples = 2048`) agreed **exactly** on `phoneme` for both RF (`probability`)
  and XGBoost (`log_odds`; `max_abs_diff = 0.0`, `nMAE = 0.0`, median Spearman `1.0`). On `adult`,
  XGBoost agreed closely (`max_abs_diff = 0.0047`, `nMAE = 0.018`, median Spearman `0.93`), and
  the RF gap (median Spearman `0.79`, `max_abs_diff = 0.0106`) is no larger than KernelSHAP's own
  repeat-to-repeat agreement at the same budget (`0.73`), so it reflects sampling noise on near-zero
  one-hot columns, not a semantic mismatch.
- **Budget rule** *(author, 2026-12-21; updated to top-$k$, author, 2026-12-22; family/worker
  rule confirmed, author, 2026-12-27)*: one budget per explainer — the smallest `nsamples` on
  {512, 1024, 2048, 4096} (and `num_samples` on {1000, 2500, 5000, 10000} for LIME) at which **all
  four families** reach the 0.9 between-repeat top-$k$ Jaccard target on **both** pilot datasets
  within the 4-day compute ceiling (projected for **7 workers**, `--jobs 7`, which is also the
  worker count for the pilot and the full run). If no grid value reaches 0.9 within the ceiling,
  the largest value within the ceiling is used and the shortfall is reported. Note: on `phoneme`
  ($p = 5$), KernelSHAP is exact at every budget (all 32 coalitions, repeat share 0), which is
  reported and not changed *(author, 2026-12-27)*.
- **Locked budgets** *(pilot, 2026-12-28; PR #212)*:
  - **KernelSHAP (`l1_reg=False`):** **`nsamples = 4096`** (`shortfall = False`; all 8 pilot cells
    reached `1.000` between-repeat top-$k$ Jaccard; `adult/mlp` was `0.889` at `1024` and `2048`).
  - **LIME (`discretize_continuous=False`, `kernel_width=3.0`):** **`num_samples = 10000`**
    (`shortfall = True`). LIME did not reach the 0.9 repeat target on `adult` for RF, XGBoost and
    MLP at any grid budget (plateauing at about `0.78`, `0.7778`; `adult/lr` reached `1.000` at
    `10000`), so the largest grid budget (`10000`) is used and the shortfall is reported in the
    paper. The budget grid is **not** extended after the pilot.
- Pilot outputs are kept under `experiments/exp_i/pilot/` and never enter the confirmatory analysis.

## 7. Compute and full-run scheduling (pilot projection, PR #212)

- **Fits:** 16 datasets × (3 families × 25 + LR × 5) = 1,280 models.
- **Explanations:** TreeSHAP 16 × 2 × 25 × 100 = 80,000 (exact). KernelSHAP (`nsamples = 4096`)
  1,280 models × 100 instances × 3 repeats = 384,000; LIME (`num_samples = 10000`) 384,000.
- **Time (pilot projection at 7 workers)** *(pilot, 2026-12-28; PR #212)*: **about 16 to 35 hours**
  total wall time at `--jobs 7` (automated unweighted pilot projection `15.7 h`: `13.22 h`
  KernelSHAP + `1.66 h` LIME + fits/TreeSHAP; family-weighted width-scaled 16-dataset estimate
  `~18.3 h`; conservative all-`adult`-rate upper bound `~35.0 h`). The **4-day (96-hour) ceiling
  holds** with a > 2.7× margin.
- **Full-run scheduling** *(author, 2026-12-28)*: run with **`--jobs 7`** (single-threaded
  BLAS/OpenMP per worker), sharded by `dataset × family`, with shards ordered from the **largest
  expected cost first** (widest tables first, RF and MLP first) so heavy shards such as
  `amazon_employee/rf` and `adult/rf` start immediately and avoid tail stragglers.
- **Host:** experiment laptop (`JonaAsusROG`, Windows, AMD Ryzen 5 4600H, 31.4 GiB RAM), as for
  Paper H and the WP3 pilot, run with 7 workers (`--jobs 7`) *(author, 2026-12-27)*; versions and
  commit hash recorded per shard.

## 8. Thesis

Reported in `thesis/estudios-de-seguimiento.qmd` as *Estudio de Estabilidad ante el
Reentrenamiento* (proposed name, ADR-0025): no new objective or hypothesis of the thesis; declared
as later than the plan frozen at FOM-7 gate 1; numbers mirrored from registered paper claims only,
after the results.

## 9. Risks

| Risk | Mitigation |
| --- | --- |
| Seed factor empty for a family (XGBoost without subsampling, LR) | Sampling set in config; LR seed variance checked as 0 |
| Grids not of equal accuracy | All-model primary analysis, within-tolerance sensitivity, AUC spread reported |
| Explainer noise mistaken for retraining | TreeSHAP arm has none; H1 tested on per-instance variance shares (not confounded Jaccard); independent `SeedSequence` explainer seeds |
| Comparison of families confounded by explainer | H4 on KernelSHAP only |
| LIME slopes compared as contributions (RCA-005) | Semantics table and declared reference before the pilot |
| Narrow-dataset top-$k$ ceiling (`phoneme`, $p = 5$) | $k = \min(5, \lfloor p / 2 \rfloor)$ applied everywhere (`phoneme` uses $k = 2$) |
| Overlap with Papers E, F, G | Sec. 1 boundaries; no reprinted value; checked before submission |
| Novelty against existing retraining-variability work | DOI-verified literature search completed in WP1 ([LITERATURE.md](LITERATURE.md), PR #203; $\ge 80\%$ from 2024 or later); preprints rechecked before submission |

## 10. Prespecification checklist (all items complete)

1. ~~The author decides every open design item.~~ Done: all Draft 1 proposals accepted (author,
   2026-12-21); Draft 2 revisions accepted (author, 2026-12-22); test sidedness and variance-split
   zero-variance/weight rules confirmed (author, 2026-12-26); seven WP2 clarifications decided
   (author, 2026-12-27).
2. ~~Literature search, DOI-verified, framing H1 to H4 against prior work on explanation variability
   under retraining and the Rashomon set (Laberge et al., 2023, already cited in Paper A, is a
   starting point).~~ Done: [LITERATURE.md](LITERATURE.md) and [references.bib](references.bib)
   (WP1, PR #203, merged).
3. ~~Code: `scripts/paper_i_*` (runner, semantics table, analysis) with tests, reusing the Paper F/H
   loader and the per-replicate refit pattern; never the EXP2 runner (RCA-006), including the three
   mandatory WP2 invariants and zero-variance/weight checks.~~ Done: `scripts/paper_i_*.py` and
   `tests/analysis/test_paper_i_*.py` (24 tests passing) + end-to-end smoke run (WP2, PR #207,
   merged).
4. ~~Pilot run (author's approval), then the budget and ceiling fixed in this plan.~~ Done: WP3
   pilot on `phoneme` and `adult` (8/8 shards, 28 min 25 s at `--jobs 7`, PR #212, merged;
   [PILOT_REPORT.md](PILOT_REPORT.md)), locking KernelSHAP `nsamples = 4096` and LIME
   `num_samples = 10000` (with LIME shortfall on `adult` RF/XGB/MLP documented) within the 4-day
   ceiling.
5. ~~Plan committed as "prespecified", with its commit recorded, before the confirmatory run.~~
   Done: WP4 prespecification (2026-12-28); prespecification commit hash recorded in the status
   line above and in [README.md](README.md). Any later change is a documented deviation, recorded
   in this plan with its date and reason, and never applied silently.

---

## Deviations (post-prespecification)

### Deviation 1 — Explainer-seed uniqueness check scope (2026-12-29; timing update 2026-12-30)

- **Date & approval:** Approved by the PI on **2026-12-29** *(author, 2026-12-29)*; early stop of `electricity/rf` after `compas/rf` finished approved on **2026-12-30** *(author, 2026-12-30)*. The prespecification stamp (`030db449e`) is unchanged.
- **Reason:** `explainer_seed_for` derives 31-bit integer seeds (`SeedSequence` masked to `0x7FFFFFFF`). Across 15,000 explainer calls per non-LR full-run shard (`25 models × 100 instances × 3 repeats × 2 explainers`), birthday-paradox coincidences across unrelated `(explainer, instance)` pairs are expected (~2.5–4 of 48 shards). The original shard-wide uniqueness assertion in `scripts/paper_i_run.py` was stricter than the prespecified Sec. 4 rule (*no explainer seed shared across models or repeats for the same explainer and instance*).
- **Affected shards and exact colliding calls:** Recomputing all 64 full-run shards' seeds from `paper_i_config.toml` identifies exactly four shards with a single cross-group coincidence each (zero within-`(explainer, instance)` duplicates anywhere in all 64 shards):
  1. `ozone_level/mlp` (**failed** in main run): seed `1945181096` shared by `(s=2, r=1, kernelshap, repeat=2, instance=7)` and `(s=4, r=4, lime, repeat=0, instance=0)`.
  2. `pc4/xgb` (**failed** in main run): seed `783274960` shared by `(s=3, r=4, kernelshap, repeat=2, instance=69)` and `(s=4, r=3, lime, repeat=0, instance=91)`.
  3. `phoneme/xgb` (**failed** in main run): seed `328252347` shared by `(s=2, r=3, lime, repeat=2, instance=66)` and `(s=3, r=3, kernelshap, repeat=1, instance=6)`.
  4. `electricity/rf` (**stopped** in main run after `compas/rf` completed, not failed, saving ~10 hours): seed `1989784175` shared by `(s=0, r=3, lime, repeat=1, instance=1)` and `(s=4, r=1, lime, repeat=0, instance=72)`.
- **Change:** Replaced the shard-wide check in `scripts/paper_i_run.py` with `check_explainer_seed_uniqueness`, grouping by `(explainer, instance)` and still refusing any duplicate seed across `(s, r, repeat)` within a group, while allowing and logging cross-group coincidences in `meta.json` (`explainer_seed_coincidences`). Seed derivation (`explainer_seed_for`) was **not** changed.
- **Effect:** None on any attribution vector, variance component, or hypothesis test. All 60 shards finished during the main run also pass the new rule, and the four shards above pass it on rerun.

---

## Change log: Draft 1 → Draft 2 (2026-12-22)

- **1. Per-instance variance split (Sec. 5):** replaced pooled ANOVA with per-instance, per-feature balanced random-effects ANOVA (method of moments; negative estimates floored at 0; TreeSHAP residual counts as retraining; LR has bootstrap and repeat only; mean-$|\text{attribution}|$-weighted feature average, dataset median over instances; between-instance variance reported separately) *(author, 2026-12-22)*.
- **2. H1 restated on variance shares (Sec. 5):** replaced top-5 Jaccard comparison with retraining share minus repeat share (avoiding explainer-noise confounding in pairwise Jaccard); top-$k$ Jaccard kept descriptive; explicit sidedness added for H1/H2 (one-sided `greater`), H3 (count, no sidedness) and H4 (two-sided) *(author, 2026-12-22; sidedness confirmed, author, 2026-12-26)*.
- **3. Adaptive top-$k$ size (Sec. 5 & 6):** replaced fixed top-5 with $k = \min(5, \lfloor p / 2 \rfloor)$ everywhere (`phoneme` gets $k = 2$; $\tau = 0.8$ unchanged; per-dataset $k$ table written into config before pilot) *(author, 2026-12-22)*.
- **4. Independent explainer seeds (Sec. 4 & 5):** every `(dataset, family, model seed, bootstrap sample, explainer, repeat)` draws an independent `SeedSequence` seed; no seed shared across models *(author, 2026-12-22)*.
- **5. Literature boundary sentences (Sec. 5):** added concise boundaries against Hwang et al. (2026), Caraker et al. (2026, preprint; citing `_run_crossed_data_seed` in `github.com/DrakeCaraker/dash-shap` while noting the paper text omits it), and Pant (2026, preprint) *(author, 2026-12-22; code citation added 2026-12-24)*.
- **6. Exploratory secondary measures (Sec. 5):** added prediction-consensus stratification (saving per-instance predicted probability/score, never stratifying by true-label correctness), global importance stability, and dataset collinearity (median/max pairwise $|\text{Spearman } r|$ and condition number), closed at prespecification *(author, 2026-12-22)*.
- **7. Bookkeeping (Sec. 9, Sec. 10 & README):** updated status to Draft 2, marked WP1 done (PR #203), and added three mandatory WP2 test invariants to Sec. 10 *(author, 2026-12-22)*.
- **8. Variance-split zero-variance & weight rule (Sec. 5):** specified that features with zero total variance at an instance have undefined shares and weight 0 (excluded from that instance's average), and that feature weights (mean $|\text{attribution}|$) are computed on the L1-normalised vectors used by the split *(author, 2026-12-26)*.
- **9. WP2 implementation clarifications (Sec. 3–7):** confirmed LIME contribution scaling $w_j(x_j - \mu_j)/s_j$, exclusion and count reporting of all-zero-variance instances, mean-over-pairs then median-over-instances aggregation for pairwise agreement metrics, `1e-12` zero-sign tolerance, all-four-families-on-both-datasets pilot budget rule projected at 7 workers (`--jobs 7` for pilot and full runs), shared `R = 5` bootstrap samples across families per dataset, identical ANOVA rules for global importance, and documented that KernelSHAP on `phoneme` ($p = 5$) is exact (32 coalitions, repeat share 0; reported, not changed) *(author, 2026-12-27)*.
- **10. Draft 2 → Prespecified (Sec. 4, 6, 7, 10):** locked budgets from WP3 pilot (PR #212) under the 2026-12-27 rule (`kernelshap_nsamples = 4096`, `lime_num_samples = 10000`), documented LIME's shortfall on `adult` RF/XGB/MLP (~0.78; grid not extended), recorded semantics-check findings (exact on `phoneme`; `adult/rf` 0.79 gap within KernelSHAP's own 0.73 repeat agreement), replaced compute estimate with 16–35 h 7-worker pilot projection (4-day ceiling holds) and largest-cost-first shard ordering (widest tables, RF and MLP first), marked Sec. 10 items 3–5 done, and froze the plan as prespecified with deviation-logging rule *(pilot, 2026-12-28; PR #212; author, 2026-12-28)*.
- **11. Deviation 1 (Deviations section & runner):** narrowed the runner's explainer-seed uniqueness check from shard-wide to per-`(explainer, instance)` across `(s, r, repeat)` (matching Sec. 4), logging cross-group 31-bit coincidences in `meta.json` without changing seed derivation; documented the four affected shards (`ozone_level/mlp`, `pc4/xgb`, `phoneme/xgb` failed; `electricity/rf` stopped early after `compas/rf`) and zero effect on values *(author, 2026-12-29; timing update, author, 2026-12-30)*.
