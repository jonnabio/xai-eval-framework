# Paper I (RI-002 / G3): analysis plan, draft 1

**Question.** For a fixed dataset and model family, how much does a feature attribution change
when the model is retrained to the same accuracy, and how much of that change comes from the
training algorithm's randomness, from the training data, from the explainer's own sampling and
from the instance?
**Working title:** *Same accuracy, different explanation? Separating retraining variance from
explainer noise in tabular attributions.*
**Status:** Draft 1, 2026-12-21. **Not prespecified.** Draft 0 of 2026-12-20 left ten design items
open; the author accepted every proposal on 2026-12-21, and each is now marked *(author,
2026-12-21)*. Still open before the plan is prespecified: Sec. 10, items 2 to 5. The plan becomes
binding only when it is committed with status "prespecified", before the pilot ends and before any
confirmatory run.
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
  semantics table before the pilot. LIME returns slopes; for sign and rank comparisons the
  study uses contributions, slope × (x − reference), with the reference declared: LIME's
  training mean, the point its sampling is centred on *(author, 2026-12-21)*.
- **Budgets:** KernelSHAP `nsamples` and LIME `num_samples` are set by the pilot (Sec. 6), not taken
  from Paper H.

## 5. Outcomes and hypotheses

**Outcomes**, for each instance and each pair of attribution vectors:

- top-5 Jaccard; Spearman correlation over all features; sign agreement over the union of the two
  top-5 sets.
- **Between retrainings:** pairs of models in the same grid, same explainer, same repeat index.
- **Between repeats (explainer noise):** pairs of repeats on the same model.
- **Variance components:** each attribution vector is divided by its L1 norm; for each feature,
  a balanced random-effects ANOVA (method of moments) gives the shares of seed, bootstrap,
  seed × bootstrap, repeat (residual) and instance; shares are averaged over features weighted by
  mean absolute attribution. The design is balanced, so no mixed-model fitting is needed.

**Unit of analysis:** the dataset (n = 16). Instance values are summarised by their median within a
dataset, model and explainer before any test, as in Papers F and G.

**Hypotheses** (thresholds accepted by the author, 2026-12-21; wording fixed at prespecification):

- **H1 (retraining beats explainer noise).** For KernelSHAP and for LIME at the pilot-set budget,
  the between-retraining top-5 Jaccard is lower than the between-repeat top-5 Jaccard. Test: exact
  Wilcoxon signed-rank over datasets, per family and explainer, Holm over the 2 × 4 tests.
- **H2 (data over seed).** For RF, XGBoost and MLP, the bootstrap share of variance is larger than
  the seed share. Test: exact Wilcoxon over datasets, per family, on TreeSHAP for RF and XGBoost and
  KernelSHAP for MLP; Holm over three tests.
- **H3 (change without explainer noise).** With exact TreeSHAP, the median between-retraining top-5
  Jaccard is below τ on at least half of the datasets, for RF and for XGBoost, with τ = 0.8
  *(author, 2026-12-21)*. Reported with a dataset-level bootstrap interval.
- **H4 (family matters).** On KernelSHAP (the one explainer applied to all families), the
  between-retraining top-5 Jaccard differs between RF, XGBoost and MLP. Test: Friedman over
  datasets, then paired Wilcoxon with Holm. LR is excluded (bootstrap factor only).

**Secondary, descriptive:** relation between the AUC spread of a grid and its attribution
agreement; agreement by encoded width p. Labelled exploratory.

## 6. Pilot (before the plan is prespecified)

- **Datasets:** phoneme (narrow) and adult (wide); 10 instances; full 5 × 5 grid for every family.
- **Purpose:** timing; the semantics check of Sec. 4 (TreeSHAP against KernelSHAP at a large
  budget, same output); the AUC spread per grid; the budget choice below.
- **Budget rule** *(author, 2026-12-21)*: the smallest `nsamples` on the grid {512, 1024, 2048, 4096} (and
  `num_samples` on {1000, 2500, 5000, 10000} for LIME) at which the between-repeat top-5 Jaccard
  on one model reaches 0.9 on both pilot datasets, capped by the compute ceiling below. If no grid
  value reaches 0.9 within the ceiling, the largest value within it is used and the shortfall is
  reported (clarification added with draft 1; the rule was otherwise undefined).
- Pilot outputs are kept under `experiments/exp_i/pilot/` and never enter the confirmatory analysis.

## 7. Compute (estimate, to be replaced by the pilot)

- **Fits:** 16 datasets × (3 families × 25 + LR × 5) = 1,280 models. The MLP on the largest
  tables (adult, credit_default, electricity, amazon_employee) is the main cost.
- **Explanations:** TreeSHAP 16 × 2 × 25 × 100 = 80,000 (exact, cheap). KernelSHAP
  1,280 models × 100 instances × 3 repeats = 384,000; LIME the same.
- **Time:** at Paper H's measured speed on the experiment laptop (about 0.15 s per KernelSHAP
  explanation with K = 50 and 512 coalitions, 7 jobs), KernelSHAP alone is roughly 3 to 10 hours
  depending on the budget and K the pilot selects; LIME of the same order. Expected total: one to
  three days, sharded by dataset × family. Ceiling: 4 days of estimated run time, beyond which the
  grid or the instance count is reduced before the run *(author, 2026-12-21)*.
- **Host:** experiment laptop (Windows, Ryzen 5 4600H), as for Paper H; versions recorded per row.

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
| Explainer noise mistaken for retraining | TreeSHAP arm has none; repeats J = 3 for the others |
| Comparison of families confounded by explainer | H4 on KernelSHAP only |
| LIME slopes compared as contributions (RCA-005) | Semantics table and declared reference before the pilot |
| Overlap with Papers E, F, G | Sec. 1 boundaries; no reprinted value; checked before submission |
| Novelty against existing retraining-variability work | DOI-verified literature search before the plan is prespecified (≥ 80% from 2024 or later) |

## 10. Before this plan is prespecified

1. ~~The author decides every open design item.~~ Done: all proposals accepted (author, 2026-12-21).
2. Literature search, DOI-verified, framing H1 to H4 against prior work on explanation variability
   under retraining and the Rashomon set (Laberge et al., 2023, already cited in Paper A, is a
   starting point).
3. Code: `scripts/paper_i_*` (runner, semantics table, analysis) with tests, reusing the Paper F/H
   loader and the per-replicate refit pattern; never the EXP2 runner (RCA-006).
4. Pilot run (author's approval), then the budget and ceiling fixed in this plan.
5. Plan committed as "prespecified", with its commit recorded, before the confirmatory run.
