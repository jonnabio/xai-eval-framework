# Paper ideas G2 to G6 (backlog)

**Status:** Ideas only, recorded 2026-11-13; G7 to G12 added 2026-11-17 from the limitations of Paper G. None of G2 to G12 is started, and none has a lane.
Research ideas RI-001 to RI-020 added 2026-11-30 (last section).
**Update 2026-12-20:** G2 / RI-006 became Paper H (lane `paper-h`; rewritten, not submitted).
G3 / RI-002 is started as Paper I (lane `paper-i`, ADR-0025): both retraining factors, reported in
the thesis, venue to be decided. Boundaries with Papers D to H: ADR-0025, point 3.
**Origin:** Session of 2026-11-13. The author asked for candidates for a seventh paper
(Paper G). G1, agreement between faithfulness metrics, was chosen and is being developed
in `docs/reports/paper_g/`. The other five are kept here for later.
**Venue considered:** *Informática y Sistemas* (Universidad Técnica de Manabí, e-ISSN 2550-6730).
English only from Volume 11 (2027), 8 to 16 pages, no fees, double-blind review, APA 7,
.docx template, at most 10% similarity and at most 30% AI-generated text (Compilatio).

## Rules that apply to every idea

- **No reuse of results.** No idea may print a result already reported in Papers A to F.
  Each one needs its own run. The pipeline, loaders and metric code may be reused.
  Known overlap: the masking-sensitivity results (`exp6_masking_sensitivity`) and the
  LIME kernel-width sweep already appear in Paper B, so they are not available.
- **References.** Every reference has its DOI URL and is checked against the source.
  At least 80% date from 2024 or later.
- **Lane.** An idea that starts gets its own lane in `scripts/pubs/lanes.toml` (ADR-0021)
  and its own folder `docs/reports/paper_<x>/`.

## Complexity scale

1 = analysis of existing infrastructure only. 5 = new methods, new attack models or new
hardware, with a high risk of reviewer objections. The scale counts compute, new code,
methodological risk and the risk of overlap with A to F.

## Summary

| ID | Working title | Complexity | Main risk |
|---|---|---|---|
| G2 | How many samples are enough? Compute budget against explanation quality | 2/5 | Overlap with Paper B's configuration results |
| G3 | Same accuracy, different explanation: attribution stability under retraining | 3/5 | Many model fits |
| G4 | Is an explanation equally good for every group? Group-conditional explanation quality | 3/5 | Small subgroups, multiple comparisons |
| G5 | Do benchmark conclusions transfer to newer tabular models? | 4/5 | GPU, size limits of TabPFN |
| G6 | Can an evaluation protocol detect a manipulated explanation? | 5/5 | New attack code; risk to timeline and reviews |

---

## G2. Compute budget against explanation quality

**Question.** How does the quality of a KernelSHAP or LIME explanation change with the number
of samples and the size of the background set? Where does adding samples stop helping?

**Why it matters.** Practitioners pick `nsamples` and the background size by default or by
habit. A measured "elbow" per model family gives direct guidance, and the cost of reaching
it is reportable.

**Design sketch.**
- Tree models, where exact TreeSHAP gives a true reference for SHAP values.
- Sweep: KernelSHAP `nsamples` on a log scale; background size of 10, 50, 100 and 500;
  LIME `num_samples` on a log scale.
- Outcomes: error against exact TreeSHAP (rank correlation, top-k overlap, L1); stability
  across repeats; wall time.
- Analysis: piecewise or saturation fit of quality against log budget per dataset and model,
  with bootstrap intervals for the elbow.

**Data.** New sweeps on the datasets loaded by the Paper F loader (code only).
**Complexity 2/5.** Simple runs. Defining the boundary with Paper B (configuration sensitivity
of LIME) needs care. G2 must frame the question as budget against an exact reference,
not as kernel-width sensitivity.

---

## G3. Attribution stability under retraining

**Question.** When the same model class is retrained with different seeds or bootstrap
samples and reaches the same accuracy, how much do its explanations change?

**Why it matters.** An audit explains *one* fitted model. If equally accurate models give
different top features, an explanation describes the fit, not the task. This is the
"Rashomon" view applied to attributions.

**Design sketch.**
- For each dataset and model class: 20 to 30 retrainings that differ only in seed or
  bootstrap sample, kept if test AUC is within a tolerance of the reference.
- Same instances explained by every retraining, with SHAP and LIME.
- Outcomes: top-k Jaccard, rank correlation and sign agreement between retrainings. These
  are compared with the within-model stability (input perturbation) as a reference ceiling.
- Analysis: variance components (retraining against explainer sampling against instance).

**Complexity 3/5.** The method is standard. The cost is the number of model fits and
explanations; the experiment laptop can run it in shards.

---

## G4. Group-conditional explanation quality

**Question.** Do faithfulness and stability differ across sensitive subgroups (sex, age band,
race where available)? How much attribution goes to protected attributes or their proxies?

**Why it matters.** It links XAI evaluation to fairness auditing. If explanations are less
faithful for a minority group, the explanations used to audit the model are least reliable
exactly where the audit matters.

**Design sketch.**
- Datasets with documented sensitive attributes (Adult, COMPAS, German Credit, Default of
  credit card clients).
- Same explainers and metrics, computed per subgroup. Subgroup-stratified sampling so that
  small groups have enough instances.
- Analysis: paired differences between groups with bootstrap intervals; Holm correction
  over groups and metrics; minimum-detectable-effect stated in advance.

**Complexity 3/5.** Small subgroups and many comparisons. The sensitive-attribute definitions
need justification and ethical care in the text.

---

## G5. Transfer of benchmark conclusions to newer tabular models

**Question.** Do the explainer orders found for logistic regression, random forest, XGBoost
and MLP hold for newer tabular models (for example TabPFN, or recent tabular deep models)?

**Why it matters.** Benchmarks age quickly. A check of external validity across model
families tells readers whether older conclusions still apply.

**Design sketch.**
- Same protocol and metrics, with the new model family added.
- Model-agnostic explainers only (KernelSHAP, LIME), since TreeSHAP does not apply.
- Analysis: agreement of explainer orders between model families.

**Complexity 4/5.** Needs a GPU or long CPU runs. TabPFN has limits on rows and features,
so the dataset set may shrink. Licence and version of the model must be recorded.
Care is needed so the paper does not re-report Paper F's orders.

---

## G6. Detecting manipulated explanations

**Question.** Can the metrics of the evaluation protocol flag a model built to hide a biased
feature from perturbation-based explainers (scaffolding attacks)?

**Why it matters.** It turns the protocol into a defensive tool. Explanations are used in
audits, and an attacker who knows the explainer can fool it.

**Design sketch.**
- Build scaffolded models that behave in a biased way on real data and in an unbiased way
  on perturbed (out-of-distribution) samples.
- Run the protocol's metrics on honest and scaffolded models; measure detection
  (ROC AUC of each metric as a detector).
- Analysis: which metric, if any, separates honest from manipulated models, and at what
  cost.

**Complexity 5/5.** New attack code, an adversarial threat model to defend in the text, and
a high chance of reviewer objections about the realism of the attack. Highest novelty, and
the highest risk.

---

## G7 to G12: research ideas from the limitations of Paper G (added 2026-11-17)

On 2026-11-17 the author removed the Limitations paragraph from Paper G (section 3.8) and asked
for its items to be kept here as research ideas. Each line names the Paper G limitation it comes
from. The rules above apply: no result of Papers A to G may be reprinted, and each idea needs its
own run.

| ID | Working title | From the Paper G limitation | Complexity |
|---|---|---|---|
| G7 | Faithfulness-metric agreement beyond binary tabular classification | Eight binary datasets and four model families; three explainers make rank statistics coarse | 3/5 |
| G8 | LIME's fitting choices and metric agreement on real data | One LIME configuration; kernel and sampling around the training mean not varied; off-manifold one-hot samples | 3/5 |
| G9 | A common reference point for attributions | SHAP, occlusion and LIME contributions measured from different reference points | 2/5 |
| G10 | Design sensitivity of the faithfulness metrics themselves | Shared masking machinery; one masking fraction (M3, M6); Monte Carlo M5; M4 undefined stored as 0; M7 with four levels and one retraining each | 2/5 |
| G11 | A confirmatory test of the attribution-representation effect | S1 and S3 specified after the original results; H2 inference fixed after the run; dataset check retrospective; variance decomposition omitted | 3/5 |
| G12 | Position-aware agreement and richer ground truth | The 0.5 threshold cannot separate agreement on every position from agreement on the last; ground truth only in a small synthetic setting; the *f(x)* adjustment does not separate explanation from prediction | 4/5 |

**G7.** Repeat the G1 protocol on regression and multiclass tasks and on more datasets, with at
least five studied explainers (for example adding Integrated Gradients for the MLP, a second
SHAP estimator and an on-manifold perturbation method), so that rank correlations are less
coarse than with three. Risk: compute; keep the paired design.

**G8.** On the real datasets, vary LIME's kernel width, sampling (around the instance against
around the training mean) and categorical handling (on-manifold sampling of one-hot groups, for
example POMELO-style perturbations), and measure how metric agreement and LIME's rank change.
Boundary: Paper B already reports a LIME kernel-width sweep, so G8 must be framed as metric
agreement under fitting choices, not as kernel sensitivity.

**G9.** Align the reference point of every explainer (SHAP background equal to the masking
baseline, occlusion and LIME contributions from the same point) and compare metric agreement with
the unaligned setting. Isolates how much disagreement comes from mismatched references rather
than from the metrics.

**G10.** Vary each metric's free parameters: masking fraction for M3 and M6, number of draws for
M5 (with its Monte Carlo variance), handling of undefined M4, removal levels and repeated
retrainings for M7, and add metrics that do not use masking (for example model-parameter
randomisation checks). Report the within-metric variance that each parameter induces.

**G11.** Pre-register, on new datasets, the hypothesis that metric agreement falls when an
explainer's output is represented as contributions instead of slopes, with the H1 and H2
inference, the dataset gate and a fully specified variance decomposition fixed before the run.
Turns Paper G's supplementary finding into a confirmatory test.

**G12.** Define an agreement statistic that weighs every rank position (for example agreement on
the full order after removing blocks where one explainer is at the same extreme under every
metric), and test the metrics against semi-synthetic ground truth on real feature distributions
(known functions fitted to real data), including a design that separates the explanation's
contribution from the prediction *f(x)*.

## Recommended order after G1

G3 (strongest result for its cost), then G4, then G2. G5 and G6 only if a GPU or a longer
time frame is available.

---

## Research ideas RI-001 to RI-020 (added 2026-11-30)

The author records these ideas here because they belong to the same doctoral study as G1 to G12.
Scope: research ideas after Paper F and open directions from Papers C-G and the thesis.

This section is the full version of the list. It was transcribed on 2026-11-30 from
`docs/planning/research_ideas.md` (last updated 2026-11-26), which now only points here. Corrected
on 2026-12-01: the sources of RI-004, RI-005, RI-009 and RI-010 in the source map, and RI-017,
RI-019 and RI-020 added to the priority sequence (places confirmed by the author the same day).

### Correspondence with G1 to G12

| RI | G | Topic |
|---|---|---|
| RI-001 | G1 (Paper G) | Faithfulness-metric agreement |
| RI-002 | G3 | Attribution stability under retraining |
| RI-003 | G4 | Group-conditional explanation quality |
| RI-006 | G2 | Compute budget against explanation quality |
| RI-009 | G5 | Transfer to newer tabular models |
| RI-010 | G6 | Detecting manipulated explanations |
| RI-011 | G7 | Metric agreement beyond binary tabular classification |
| RI-012 | G8 | LIME fitting choices and metric agreement |
| RI-013 | G9 | Common reference point for attributions |
| RI-014 | G10 | Sensitivity of faithfulness-metric design |
| RI-015 | G11 | Confirmatory attribution-representation test |
| RI-016 | G12 | Position-aware agreement and richer ground truth |

RI-004, RI-005, RI-007, RI-008 and RI-017 to RI-020 have no entry of their own in G1 to G12.
RI-005 overlaps with G8 in its on-manifold perturbations.

### Project rules

- No reuse of results already reported in Papers A-G. Each started idea needs a new run
  unless it is explicitly a replication or remediation of an existing infrastructure gap.
- A new result must use a declared protocol, preregistration or prespecified analysis as
  appropriate, and a lane in `scripts/pubs/lanes.toml`.
- References require verified DOI URLs when publication is contemplated.
- Avoid overlap with completed analyses, especially Paper B's LIME kernel-width and
  masking-sensitivity results.
- Submitted work is not rebuilt or reanalysed except at the journal's revision request.

### Status summary

| Status | Meaning |
|---|---|
| Submitted | The work is complete and awaiting a journal decision |
| Deferred | Valid idea, but not currently started |
| Gap | Infrastructure or implementation work is needed before a study can answer the question |
| Future validation | A follow-up that depends on new evidence or a completed paper |

### Submitted work

| ID | Working title | Status | Question |
|---|---|---|---|
| RI-001 | Faithfulness-metric agreement | Submitted to *Informática y Sistemas* 2026-11-17 | Do faithfulness metrics agree on the ranking of post-hoc explanations? |

### High-priority ideas

| ID | Working title | Priority | Complexity | Primary question |
|---|---|---|---|---|
| RI-002 | Attribution stability under retraining | 1 | 3/5 | How much do explanations change when equally accurate models are retrained? |
| RI-003 | Group-conditional explanation quality | 2 | 3/5 | Do faithfulness and stability differ across sensitive subgroups? |
| RI-004 | Human calibration and human-centered validation | 2 | 3/5 | Do expert human judgments support reliable bounded use of semantic or automatic evaluators? |
| RI-005 | Distribution-aware faithfulness | 2 | 3/5 | How much does out-of-distribution masking bias faithfulness conclusions? |
| RI-006 | Compute budget against explanation quality | 3 | 2/5 | Where does increasing SHAP or LIME sample and background budgets stop improving quality? |
| RI-007 | Complete SHAP-LIME cross-dataset stability | 3 | 3/5 | Does the paired SHAP-LIME stability contrast persist outside Adult? |
| RI-008 | Recover skipped SVM, MLP, Anchors and DiCE configurations | 3 | 3/5 | Can the skipped experiments be made computationally or algorithmically feasible? |

### Idea register

#### RI-002. Attribution stability under retraining

When the same model class is retrained with different seeds or bootstrap samples and
retains similar accuracy, how much do its explanations change?

- Use 20-30 retrainings kept within a declared test-AUC tolerance.
- Compare SHAP and LIME explanations on the same instances.
- Outcomes: top-k Jaccard, rank correlation, sign agreement and variance components.
- Compare retraining variance with within-model explainer sampling as a reference.
- Complexity: 3/5.
- Main risk: large model-fit and explanation cost.

#### RI-003. Group-conditional explanation quality

Measure whether faithfulness and stability differ across sex, age band, race where available,
or other justified sensitive attributes.

- Use documented sensitive attributes and enough instances per subgroup.
- Apply paired differences with bootstrap intervals and a predeclared minimum detectable effect.
- Correct over groups and metrics with an appropriate multiplicity procedure.
- Address ethical and methodological risks in subgroup definition and small-sample reporting.
- Complexity: 3/5.

#### RI-004. Human calibration and human-centered validation

Determine whether semantic evaluators can reach a prespecified, bounded reliability threshold
against expert-human ratings.

- Prepare an explicit rubric with stakeholder specification, verifiable correctness criteria,
  separated desiderata and anchored examples.
- Stratify calibration by dimension and judge panel.
- Define the target population and task before rating begins.
- The 56-case Paper C human subset and its rating sheets are a candidate starting point.
- Never recommend operational use from an ICC or correlation result alone.
- Complexity: 3/5.

#### RI-005. Distribution-aware faithfulness

Test whether on-manifold perturbations produce meaningfully different masking-faithfulness
conclusions from the current off-manifold protocol.

- Candidate methods include POMELO-style sampling and density-aware perturbations.
- Compare explanations and metric rankings before and after the reference/perturbation change.
- Quantify rather than merely disclose the possible out-of-distribution bias.
- Complexity: 3/5.

#### RI-006. Compute budget against explanation quality

Measure how KernelSHAP and LIME quality changes with sample count and background size.

- Sweep KernelSHAP `nsamples` and background sizes on a log scale.
- Sweep LIME `num_samples` and report wall time.
- Use exact TreeSHAP as a reference for tree models.
- Outcomes: rank correlation, top-k overlap, L1 error, stability and cost.
- Fit saturation or piecewise quality-versus-budget curves with intervals.
- Complexity: 2/5.
- Boundary: frame this as a budget study, not a duplicate of Paper B's kernel-width study.

#### RI-007. Complete SHAP-LIME cross-dataset stability

Complete the paired cross-dataset comparison of SHAP and LIME stability, then extend it to
more datasets and model families.

- Complete SHAP stability for Breast Cancer and German Credit.
- Repeat the paired SHAP-LIME design across at least 16 or a prespecified new dataset set.
- Include model and dataset interaction, coverage and cost.
- Complexity: 3/5.

#### RI-008. Recover skipped SVM, MLP, Anchors and DiCE configurations

This is an infrastructure gap rather than a new paper.

- KernelSHAP for SVM and MLP: use `shap.kmeans(X_train, k=10)` or another bounded
  background summarization and validate the approximation.
- Anchors: enforce categorical data types, isolate wrapper failures and test threshold/budget behavior.
- DiCE: use a lite 20-instance mode and report coverage and missing-not-at-random risks.
- Complexity: 3/5.
- Source: `docs/context/skipped_experiments_analysis.md`.

#### RI-009. Transfer to newer tabular models

Test whether explainer rankings found for logistic regression, random forest, XGBoost and MLP
transfer to TabPFN or recent tabular deep models.

- Use model-agnostic explainers only unless TreeSHAP is shown to be valid.
- Record model version, licence, GPU/CPU cost and row or feature limits.
- Complexity: 4/5.
- Main risk: compute cost and high sensitivity to model-size constraints.

#### RI-010. Detect manipulated explanations

Build scaffolded models that act in a biased way on real inputs and differently on
out-of-distribution perturbations, then test whether evaluation metrics detect them.

- Measure detection ROC AUC for each candidate metric.
- Report detection cost and false-positive behavior.
- Define the adversarial threat model explicitly.
- Complexity: 5/5.

#### RI-011. Faithfulness-metric agreement beyond binary tabular classification

Repeat the metric-agreement protocol on regression and multiclass tasks and on more datasets,
with at least five explainers.

- Candidate additions: Integrated Gradients for MLP, a second SHAP estimator and an on-manifold
  perturbation method.
- Preserve the paired design and dataset-level unit of analysis.
- Complexity: 3/5.

#### RI-012. LIME fitting choices and metric agreement

Vary LIME kernel width, sampling origin, sample count and categorical handling, and measure
their effect on metric agreement and rankings.

- Compare instance-centred and training-mean sampling.
- Test on-manifold categorical perturbations.
- Keep this distinct from a pure kernel-width sensitivity study already covered in Paper B.
- Complexity: 3/5.

#### RI-013. Common reference point for attributions

Align SHAP, occlusion and LIME reference points and compare agreement with the mismatched setting.

- Use the masking baseline as a shared reference where definitions permit.
- Treat changes in the value function and in the explainer output as separate factors.
- Complexity: 2/5.

#### RI-014. Sensitivity of faithfulness-metric design

Vary the free parameters of removal and faithfulness metrics.

- Masking fraction for M3/M6.
- Monte Carlo draw count for M5.
- Undefined-subset handling for M4.
- Removal levels and repeated retrainings for M7.
- Add model-randomisation and other metrics that do not use masking.
- Report within-metric variance induced by each parameter.
- Complexity: 2/5.

#### RI-015. Confirmatory attribution-representation test

Pre-register a new-dataset test of whether metric agreement falls when outputs are represented
as contributions instead of slopes.

- Fix H1, H2, the dataset gate and variance decomposition before running.
- Turn the Paper G post hoc representation finding into confirmatory evidence.
- Complexity: 3/5.

#### RI-016. Position-aware agreement and richer ground truth

Create an agreement statistic that evaluates every rank position rather than treating a 0.5
threshold as sufficient.

- Test against semi-synthetic ground truth on real feature distributions.
- Separate the explanation contribution from the model prediction \(f(x)\).
- Complexity: 4/5.

#### RI-017. Rubric formalization for LLM judges

Decompose broad rubric dimensions into observable, stake-contextual criteria and anchored examples.

- Calibrate against expert-human ratings.
- Prioritize human review for stakeholder-dependent and task-dependent dimensions.
- Replicate with revised rubrics and prespecified acceptance criteria.
- Complexity: 3/5.

#### RI-018. Extend XAI evaluation beyond tabular binary classification

Evaluate regression, multiclass, image, text and time-series tasks.

- Replace or supplement generic masking with domain-specific perturbations.
- Use explanation stability and fidelity definitions appropriate to the output and domain.
- Complexity: 4/5.

#### RI-019. Hyperparameter sensitivity for SVM and MLP

Extend sensitivity analysis to models that use KernelSHAP.

- Study SHAP background-set size beyond 25-100 rows.
- Study the interaction of LIME `kernel_width` and `num_samples` by encoded dimensionality.
- Report cost, stability and coverage together.
- Complexity: 3/5.

#### RI-020. Credit-card-fraud benchmark

Add a new financial-risk domain, if the existing placeholder is developed into a complete experiment.

- Specify data provenance, class imbalance, cost-sensitive outcomes and sensitive attributes.
- Use a new run; do not print older benchmark values.
- Complexity: 3/5.

### Priority sequence

1. RI-002: retraining stability.
2. RI-003: group-conditional explanation quality.
3. RI-004: human calibration, with RI-017 (rubric formalization) as its first phase.
4. RI-005: distribution-aware faithfulness.
5. RI-006: SHAP/LIME compute budget.
6. RI-007: complete cross-dataset stability.
7. RI-008: recover infrastructure gaps; then RI-019 (SVM and MLP hyperparameter sensitivity).
8. RI-011-RI-016: confirmatory and methodological extensions from Paper G.
9. RI-009 and RI-018: broader model and domain transfer when resources allow.
10. RI-010: adversarial detection, as a high-risk/high-complexity study.
11. RI-020: credit-card-fraud benchmark, once its placeholder has an experiment design.

### Source map

| Idea range | Source |
|---|---|
| RI-001 | `docs/context/ACTIVE_CONTEXT.md` |
| RI-002, RI-003, RI-006 | G3, G4 and G2 of this document |
| RI-009, RI-010 | G5 and G6 of this document |
| RI-011-RI-016 | G7 to G12 of this document |
| RI-004, RI-017 | `docs/reports/paper_c/README.md`, `docs/adr/0016-exp4-dimensional-reliability-interpretation.md` |
| RI-008 | `docs/context/skipped_experiments_analysis.md` |
| RI-005, RI-012-RI-013 | `docs/reports/paper_g/` and `docs/adr/0015-masking-fidelity-ood-validity-boundary.md` |
| RI-007, RI-018-RI-019 | `thesis/capitulo-6-conclusiones.qmd`, `docs/experiments/EXP3_CROSS_DATASET_VALIDATION.md` |
| RI-020 | `docs/future_work_exp2.md` |
