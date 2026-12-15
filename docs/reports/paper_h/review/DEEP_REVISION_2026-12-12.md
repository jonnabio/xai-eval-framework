# Paper H: Deep Revision Review, 2026-12-12

**Document**: *How Many Samples Are Enough? Compute Budget Against Explanation Quality in Post-Hoc
Tabular Explainability* (JCSI, not submitted). **Lane**: `paper-h`, branch `paper/h-budget-quality`.
**Roles**: Scientific Advisor (`scientific-rigor-review`), Scientific Editor (`manuscript-editing`,
`reference-audit`). **Session**: `claude-2026-12-12-paper-h-deep-revision`.

**Grade**: **Major revision: the KernelSHAP arm must be re-run before the manuscript is edited.**
**Mean score**: 3.0 | **Dimensions**: D1=2 D2=4 D3=3 D4=4 D5'=3 D6=2

**Scope reviewed**: `paper_h_template.tex` and rendered `paper_h.tex` (whole), `references.bib`,
`ANALYSIS_PLAN.md` v1.2 with section 6, `RESULTS_REPORT.md`, `VENUE_JCSI.md`, `paper_h_config.toml`,
`scripts/paper_h_lib.py` (explainer calls and metrics), `scripts/paper_h_run.py` (shard loop).
**Prior review**: the ACE review of 2026-12-08 (commit `ca19bb87b`; no report file in `docs/review/`).
Its fixes are confirmed in place: hypotheses printed as prespecified, H2 tested by dataset, H4 split
labelled post hoc, no LIME-against-KernelSHAP error comparison.
**Regression guards**: RCA-001 (every number registered), RCA-005 (estimand alignment).
`verify_claims.py`: `OK: 2832 claims re-derived ... 42 file(s) fully registered`;
`register_paper_h.py --check`: `OK: Paper H, 210 claims`. The verifiers confirm that the paper
prints what the result files hold; F01 is about what the result files measure.

## One-line summary

The paper is well built and honestly reported, but its KernelSHAP arm ran with shap's default
`l1_reg="num_features(10)"`. On 14 of the 16 datasets, KernelSHAP therefore returned at most 10
non-zero attributions at every budget. The reported "saturation at 512", the H1 ordering, the
H3 frontier and the H4 KernelSHAP stabilities all describe that truncation ceiling, not
convergence of the WLS estimator that the paper describes.

## Strengths

- Prespecified hypotheses (commit `acf5a27bc`), printed as written, with plain verdicts, including
  two that are not supported.
- Estimand alignment (H5) found two real silent `shap` defaults and fixed them, with a committed
  re-measurement.
- All 210 printed values are generated from result files and checked in CI; the abstract is 769
  characters (limit 800); self-citations 2 (limit 2); 16 of 20 references from 2024 or later (80%).
- The LIME arm is not affected by F01: with `num_features = p`, LIME's `highest_weights` keeps
  every feature.

## Findings

### F01 [critical] D1, D6: KernelSHAP ran with a top-10 LARS feature selection

- **Where**: `scripts/paper_h_lib.py:423-424`:
  `explainer.shap_values(x.reshape(1, -1), nsamples=int(nsamples), silent=True)`. No `l1_reg`.
- **Evidence**: shap 0.50.0 `KernelExplainer.shap_values` defaults to
  `l1_reg="num_features(10)"`. In `KernelExplainer.solve`, any `l1_reg` other than `"auto"`, `False`
  or `0` runs `lars_path(..., max_iter=10)` and solves the WLS only for the selected features, even
  when the coalition space is enumerated. The other features get exactly zero.
  `scripts/paper_h_l1reg_check.py` re-runs the run's pipeline (seed 42, K = 100, 10 instances) with
  the default and with `l1_reg=False`; output `outputs/analysis/paper_h/l1reg_check.json`:

  | Dataset (p) | Model | B | ρ default | ρ `l1_reg=False` | nMAE default | nMAE `False` | non-zero φ default / False / reference |
  |---|---|---:|---:|---:|---:|---:|---|
  | phoneme (5) | RF, XGB | 512, 2048 | 1.000 | 1.000 | 0.000 | 0.000 | 5 / 5 / 5 |
  | magic_telescope (10) | RF | 2048 | 1.000 | 1.000 | 0.000 | 0.000 | 9.9 / 10 / 10 |
  | qsar_biodeg (41) | RF | 512 | 0.736 | 0.968 | 0.428 | 0.089 | 10 / 41 / 40.1 |
  | qsar_biodeg (41) | RF | 2048 | 0.750 | 0.984 | 0.385 | 0.046 | 10 / 41 / 40.1 |
  | qsar_biodeg (41) | XGB | 2048 | 0.752 | 0.994 | 0.343 | 0.022 | 10 / 41 / 37.0 |
  | adult (84) | RF | 512 | 0.565 | 0.779 | 0.228 | 0.072 | 10 / 62 / 61.8 |
  | adult (84) | RF | 2048 | 0.567 | 0.873 | 0.204 | 0.030 | 10 / 62 / 61.8 |
  | adult (84) | XGB | 2048 | 0.606 | 0.852 | 0.117 | 0.018 | 10 / 62.1 / 40.3 |

  Encoded widths (`h4_feature_type_split.csv`): only `phoneme` (5) and `magic_telescope` (10) have
  p ≤ 10. The other 14 datasets ran under the cap.
- **What it changes**:
  1. **Methods**: "estimates Shapley values by weighted least-squares (WLS) regression" describes
     the estimator; the experiment measured "LARS top-10 selection, then WLS on the selected
     features".
  2. **H1**: the fitted KernelSHAP asymptotes (ρ ≈ 0.82–0.83; 1/(1+nMAE) ≈ 0.82–0.86) are the
     selection ceiling. A consistent estimator tends to ρ = 1 and nMAE = 0. The 512 elbow is
     95% of that ceiling. Without the cap, adult is still improving at 2048 (ρ 0.779 → 0.873), so
     "rank fidelity saturated at 512 coalitions" (abstract) does not hold for the estimator. The
     "reversed ordering" may also be a ceiling effect: top-k overlap and repeat stability are less
     affected by zeroed low-rank features than ρ and nMAE.
  3. **H3**: the K × B frontier, "97–98% of the fidelity of 500 rows" and the 4.5–7.8× speed-up
     are measured on capped estimates. The *ratio* may survive; the absolute levels will not.
  4. **H4**: KernelSHAP repeat stability (Spearman over p features, of which p − 10 are exactly
     zero, ties included) is not the stability of the estimator. Every LIME-against-KernelSHAP
     stability statement, and conclusion 2 ("KernelSHAP was the more stable choice"), must be
     re-derived. The LIME-only feature-type split is unaffected.
  5. **H2**: after selection the WLS has at most 10 unknowns, so "under-determined WLS" for
     `nsamples < p` is not the demonstrated mechanism. The blowup counts are real for the
     default call, but the explanation, and possibly the threshold, must be re-derived.
  6. **H5 and conclusion 3**: the exhaustive check at p = 5 cannot detect this default, because
     the cap does not bind there. It is a third silent default of the kind H5 is about. It
     strengthens H5's message, but conclusion 3 ("should be verified on an exhaustive low-p task")
     is shown to be insufficient by this study's own pipeline.
- **Fix (needs the author's decision; see "Revision plan")**: re-run the KernelSHAP arm with
  `l1_reg=False`, logged as deviation 7 in `ANALYSIS_PLAN.md` section 6. The present data stay
  as a disclosed "library-default" arm. Add a high-budget check at p > 10 to the exactness
  protocol.

### F02 [major] D5', D6: the prespecified absolute elbow is not reported

- **Where**: `ANALYSIS_PLAN.md` section 3.3: "smallest budget reaching ≥ 95% of the asymptotic
  ceiling (**or ρ ≥ 0.95 and normalized L1 ≤ 0.10**)"; `paper_h_config.toml`:
  `elbow_spearman_threshold = 0.95`, `elbow_nmae_threshold = 0.10`. The manuscript reports only
  the relative elbow (Section 2.3, Table 2).
- **Why it matters**: a relative-to-own-ceiling elbow rewards a low ceiling. F01 shows that
  happening: a capped estimator "saturates early". The absolute criterion would have shown that
  no KernelSHAP cell at p > 10 reached ρ ≥ 0.95.
- **Fix**: report both prespecified elbows. Where the absolute threshold is not reached on the
  grid, say so ("not reached by B = 2,048").

### F03 [minor] D3: "reversed" overstates the H1 ordering result

- **Where**: Section 3.1, "The ordering predicted by H1 was not observed; it was reversed."
- **Evidence**: Table 2: XGBoost Top-3 grid elbow 512, the same as ρ; RF Top-3 interval
  [512, 1024]. The ordering is "not observed; for most overlap and stability metrics the elbow
  was one grid step later", not a uniform reversal.
- **Fix**: rephrase after the re-run, using the new values.

### F04 [minor] D4: unit of the 640,000 count

- **Where**: abstract and data statement "640,000 explanations"; Section 2.1 "instance–budget
  records". Each KernelSHAP record holds three repeated explanations, and the LIME anchor five
  50,000-sample draws.
- **Fix**: use "instance–budget records" everywhere, or give the number of explainer calls.

### F05 [minor] D6: curve fits are on pooled means

- **Where**: Section 2.3. The plan says "per dataset and model family"; the fits in Table 2 are on
  the curve averaged over 16 datasets, with a dataset bootstrap for the elbows.
- **Fix**: state that the fit is to the dataset-averaged curve, and log the change in section 6 of
  the analysis plan if it differs from v1.2.

### F06 [minor] D3: the post hoc feature-type split is also a domain split

- The 7 mixed tables are social or business records; 5 of the 9 numeric tables are
  software-defect sets. The width-matched check does not separate encoding from domain.
- **Fix**: add one clause to "Possible sources of error".

### F07 [suggestion] references (`reference-audit`)

- 20 entries, all with DOIs, none orphaned or unused (the template cites all 20). 16 of 20 are
  from 2024 or later: exactly 80%. Removing any recent entry breaks the rule; adding a reference
  for F01 needs a 2024+ source.
- `lundberg2017unified` and `covert2021kernelshap` resolve to arXiv DOIs for papers published at
  NeurIPS and AISTATS (PMLR has no DOIs; acceptable, but keep the venue in the entry, as now).
- No metadata re-lookup was done in this pass; the 2026-12-08 Crossref check stands.

## Dimension rationale

- **D1 = 2**: the central budget claims rest on a measurement that does not measure the stated
  estimator for 14 of 16 datasets (F01).
- **D2 = 4**: hypotheses are prespecified and refutable; the absolute elbow criterion is missing
  from the report (F02).
- **D3 = 3**: practitioner rules ("max(2p, 512)", "K = 50–100") generalise from capped estimates.
- **D4 = 4**: internally consistent; one unit inconsistency (F04).
- **D5' = 3**: deviations are logged with care, but the prespecified absolute elbow is
  unreported (F02).
- **D6 = 2**: an estimator configuration error that changes H1, H3 and H4 (F01).

## Readiness assessment

**Not ready to submit.** The verifiers are green and the layout fits JCSI, but the manuscript
must not be submitted with the present KernelSHAP results. LIME results, the H4 feature-type
split for LIME, and the H5 reference-alignment values stand.

## Revision plan (needs the author's approval before any run)

1. **Deviation 7** in `ANALYSIS_PLAN.md` section 6: shap's default `l1_reg="num_features(10)"`
   found after the run; the KernelSHAP arm is re-run with `l1_reg=False`; the hypotheses are
   unchanged.
2. **Code**: `explain_kernelshap_one(..., l1_reg=False)` as config key
   `budgets.shap.l1_reg = false`, a runtime assertion like `lime_kind_of`, and a test
   (`tests/analysis/test_paper_h_*`) that fails if any attribution is zeroed at p > 10.
3. **Run**: KernelSHAP only (LIME rows are reused unchanged), 160 shards, new commit stamp,
   recorded host. Without the LARS step the cost per call is slightly lower; the previous sweep
   took 173.4 core-hours with LIME included.
4. **Re-analysis**: `paper_h_analyze.py`, `paper_h_hypotheses.py`, figures 1–4, both elbow
   criteria (F02), H2 mechanism re-derived.
5. **Manuscript**: re-render from the template; rewrite the H1, H3, H4 and H5 verdicts and the
   three conclusions from the new values. Add the default-arm result as a reported finding under
   H5 (a third silent default, with its cost: ρ 0.57–0.75 against 0.87–0.99 at B = 2,048 in the
   check). Fix F03–F06.
6. **Archive**: new GitHub release and Zenodo version (0.17.0 holds the capped run). Update the
   DOI in the template.
7. Re-run `register_paper_h.py`, `verify_claims.py`, and the full `.ace/scripts/verify.sh` gate.

## Questions for the author

1. Approve the re-run of the KernelSHAP arm with `l1_reg=False` (step 3), and on which host?
2. Keep the present data as a reported "library-default" arm (recommended: it is an H5-type
   finding), or archive it without reporting it?
3. Read of the reframed H4 (open since 2026-12-12) is best done after the re-run, since H4's
   KernelSHAP side changes.
