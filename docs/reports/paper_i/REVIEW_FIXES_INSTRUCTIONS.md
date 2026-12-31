# Paper I: Instructions for the Review Fixes (WP6 Step 2, Round 2)

**For:** the Gemini agent that wrote the Paper I draft.
**Source review:** Scientific Advisor review on PR #237, 2026-12-31
(https://github.com/jonnabio/xai-eval-framework/pull/237#issuecomment-8255120170).
**Branch:** `paper/i-wp6-draft` (PR #237). **Lane:** `paper-i`.

These instructions are subordinate to `AGENTS.md`, `.aceconfig`, `docs/rca/regression-guards.yaml`,
ADR-0025, `ANALYSIS_PLAN.md` and `DRAFT_INSTRUCTIONS.md`. All rules of `DRAFT_INSTRUCTIONS.md` still
apply: no new analysis, no change to hypotheses or tests, no typed numbers, no posting to arXiv,
Zenodo or the journal.

---

## 1. Session rules

1. Start on `main`, then check out `paper/i-wp6-draft` and pull it. Take `main` into the branch
   (`git merge main`). Claim the lane (`check_lane.py claim --owner gemini-<date>-paper-i-fixes`).
   If the claim fails, stop and tell the author.
2. Do not edit `front_matter.md`. The author worded it on 2026-12-31 (`8065ce041`, `b0932e6a0`).
3. **Roles.** `roles.md` does not allow two roles in one session. Do the work in two phases:
   - **Phase A, Developer:** changes in `scripts/` (claims, tables, figures, README template).
   - **Phase B, Scientific Editor:** changes in `manuscript/paper_i_source.md`.
   Use a new session for Phase B, unless the author tells you that one session is allowed. Make
   separate commits for each phase, and name the role in each commit message.
4. Every new number in the text comes from a new placeholder in `claims_paper_i.py`. That
   placeholder reads a committed artifact (`full_cells.csv` or `full_summary.json`). This also
   applies to lists of dataset names: generate them, do not type them.

---

## 2. Phase A: build changes (Developer)

### A1. New claims for the exceptions (needed by fixes 1 and 2)

Add these to `claims_paper_i.py`. All come from `outputs/analysis/paper_i/full/full_cells.csv`.
"Within tolerance" means `all_within_auc_tolerance == True`.

| Claim | Rule | Value now (for your check only) |
| --- | --- | --- |
| H1 exception list, full set | per KernelSHAP/LIME arm, datasets with `h1_diff <= 0` | LIME/RF: `adult`, `amazon_employee`; LIME/XGB: `adult`; all other arms: none |
| Repeat share of each H1 exception | `repeat_share` of that row | LIME/XGB `adult` 0.747; LIME/RF `adult` 0.516; LIME/RF `amazon_employee` 0.589 |
| Number of H1 arms with no exception | count of arms with an empty list | 6 of 8 |
| H2 exception list, full set | per H2 arm, datasets with `h2_diff <= 0` | KernelSHAP/MLP: `adult`, `bank_marketing`, `electricity`; TreeSHAP RF and XGB: none |
| H1 exception list, within tolerance | same rule, within-tolerance rows only | LIME/RF: `adult`; LIME/XGB: `adult` |
| H1 arms with all datasets positive and n <= 6, within tolerance | arms with no exception and n <= 6 | KernelSHAP/RF (n = 6), KernelSHAP/MLP (n = 5), LIME/MLP (n = 5) |
| Smallest one-sided exact Wilcoxon p at n = 5 and n = 6 | 2^-n | 0.03125 and 0.015625 (already in the text; keep as claims) |

If a value that you compute differs from this table, stop and report it. Do not change the text to
match the table.

### A2. Number formats

1. `fmt_pval` and `fmt_pval_sci_plain`: in the text and in the DOCX, write small p-values as
   `4.58 × 10⁻⁵` (Markdown and DOCX) and `4.58 \times 10^{-5}` (LaTeX), not `4.58e−05`. Apply the
   same format in Tables 2 and 3.
2. `tables_paper_i.py`: write `χ²` for `chi2` (Tables 2 and 3), and `ρ` for `rho` in the Table 4
   header.

### A3. Figures (`figures_paper_i.py`)

1. **One colour, one meaning.** Orange (`#e67e22`) means XGBoost in Figure 2, and orange
   (`COLOR_SEED`, `#d35400`) means model seed in Figure 1B. Change one of them so that no colour
   has two meanings across the four figures. Keep the method colours (SHAP `#c0392b`, TreeSHAP
   `#922b21`, LIME `#1b6ca8`) and the marker shapes.
2. **Figure 1A:** explain the dotted line at 0.5 in the legend or the caption, or remove it.
3. **Figure 2:** add the two vertical median lines (RF dotted, XGB dash-dot) to the legend.
4. **Figure 4A:**
   - move the legend so that it covers no data point (for example, outside the axes);
   - make the box text match the arms in the panel. The panel shows the KernelSHAP and LIME arms
     only, but the box says "all 10 arms". Either plot all 10 arms, or give the range for the
     plotted arms, computed from the artifact;
   - explain the dotted line at AUC spread 0.02 in the legend or the caption, or remove it.
5. Look at each new PNG before you commit, and confirm that nothing overlaps.

### A4. README template

In `write_manuscript_readme()` of `build_paper_i.py`, change open item 4 to: "Scientific Advisor
re-review of the round-2 fixes on PR #237." Leave the other open items as they are.

### A5. Gates and commit for Phase A

Run the build, the tests and the gates of Sec. 4. Commit: `fix(paper-i): Developer - review
round 2 build changes (claims, formats, figures)`.

---

## 3. Phase B: text changes (Scientific Editor)

Change only `manuscript/paper_i_source.md`. The quoted text below is from `paper_i_resolved.md` at
`b0932e6a0`. Put the new values in as placeholders from Phase A.

### Fix 1. Report the H1 and H2 exceptions

- **Results, H1:** after the LIME sentence that ends "...of per-instance attribution variance",
  add one or two sentences. They say that 6 of 8 arms have a positive difference on every dataset,
  and they name the exceptions with their repeat shares (LIME/XGB and LIME/RF on `adult`, LIME/RF
  on `amazon_employee`). Link them to the LIME budget shortfall on `adult` that Methods reports.
- **Results, H2:** add one sentence. It names the 3 datasets where the KernelSHAP/MLP difference
  is not positive (`adult`, `bank_marketing`, `electricity`).
- **Discussion, Synthesis:** "Across all 16 OpenML benchmarks and all four model families,
  retraining accounts for 0.86 to 1.00 of per-instance variance (H1)". Change it to say that this
  is the range of the cross-dataset medians, and that LIME has exceptions on 2 datasets.
- **Conclusion:** "retraining accounts for 0.86 to 1.00 of per-instance attribution variance
  across KernelSHAP and LIME". Add "median", and add a short clause about the LIME exceptions.
- **Limitations, item 3:** add that the LIME shortfall on `adult` makes repeat noise larger than
  retraining for RF and XGBoost on that dataset.

### Fix 2. Correct the power-ceiling sentence (sensitivity analysis)

Replace "This loss of Holm significance reflects a hard exact-test power ceiling rather than a sign
reversal: ... even when every dataset is positive." The new text must say three things:

1. For the 3 arms where every retained dataset is positive and n <= 6 (KernelSHAP/RF,
   KernelSHAP/MLP, LIME/MLP), the smallest possible exact p (1/32 at n = 5, 1/64 at n = 6) cannot
   pass Holm at 0.05, given that three arms have a smaller p and rank before them.
2. LIME/RF and LIME/XGB have one negative dataset (`adult`). Power alone does not explain these
   two arms. LIME/XGB has n = 9, so it is not limited by power.
3. Remove "algebraically unattainable". The limit comes from the Holm order of these results, not
   from algebra in general.

Keep the H4 sentence about n = 4 (smallest two-sided p 0.125). It is correct.

### Fix 3. Abstract, Conclusion part

Replace "Retraining—primarily data resampling—dominates tabular attribution variance over
explainer noise even under exact TreeSHAP; ...". Proposed text, adjust as needed:

> At calibrated explainer budgets, retraining dominates explainer noise in the cross-dataset
> medians, and data resampling is its largest single component; under exact TreeSHAP, top-k
> feature sets still change across retrained models. Explanation audits should report retraining
> stability alongside predictive accuracy.

Keep the abstract at 300 words or fewer, with no citations.

### Fix 4. Remove the untested cause (Discussion, comparison with Caraker)

Replace "suggesting that hyperparameter selection amplifies first-mover bias beyond subsampling
randomness" with a sentence that says this study did not test whether hyperparameter re-tuning
explains the difference, and that this is a question for future work.

### Fix 5. Correct the Apicella citation (Discussion, comparison)

Replace "aligns with neural-network stochasticity analyses showing higher attribution multiplicity
in MLPs [@apicella2027stochasticity]". Apicella studies neural networks only. Proposed text:
"agrees with evidence that training stochasticity alone produces explanation multiplicity in
neural networks [@apicella2027stochasticity]".

### Fix 6. Weaken the practical advice (Practical Implications)

1. "exact TreeSHAP proves that zero explainer variance still leaves median top-k Jaccard near
   0.51–0.53": change "proves" to "shows".
2. "consider tree ensembles or stability-regularized pipelines over standard MLPs when explanation
   reproducibility is an explicit requirement". Give the size of the H4 difference (+0.05 to +0.06
   Jaccard), and say that the pairwise differences are not significant in the sensitivity
   analysis. Remove the advice to choose tree ensembles, or make it conditional on these facts.

### Small fix. LR reference sentence (Results, H4)

In "For reference, bootstrap-only LR achieves a cross-dataset median KernelSHAP top-k Jaccard of
0.5479, consistent with its deterministic convex fit", remove "consistent with its deterministic
convex fit". If you keep the value, add that LR has 10 model pairs per instance and the other
families have 300, so the values are not directly comparable.

### Do not do

- Do not shorten the paper. The author has not decided the length yet (19 pages now).
- Do not change any other claim, figure or table, or the front matter.

### Gates and commit for Phase B

Run the build, the tests and the gates of Sec. 4. Commit: `docs(paper-i): Scientific Editor -
review round 2 text fixes 1 to 6`.

---

## 4. Gates (both phases)

| Check | Pass |
| --- | --- |
| `.venv\Scripts\python.exe docs/reports/paper_i/scripts/build_paper_i.py` | exit 0, all build gates |
| `.venv\Scripts\python.exe -m pytest tests/analysis/test_paper_i_*.py -q` | all pass |
| `scripts/pubs/verify_claims.py`, `verify_sync.py`, `verify_exp4_reconstruction.py` | exit 0 |
| `scripts/pubs/check_lane.py --staged` before each commit | exit 0 |
| `grep -n "PROPOSAL" docs/reports/paper_i/manuscript/paper_i_resolved.md` | no match |
| Abstract | 300 words or fewer, 5 parts, 0 citations |

Do not commit the rebuilt figure PDFs if only their metadata changed.

---

## 5. STOP and report

Push to `paper/i-wp6-draft`, release the lane, and stop. Do not merge PR #237. Report in plain words:

1. For each fix (1 to 6, small fixes, A1 to A4): what you changed, and where (section and sentence).
2. The values of the new claims, and whether they match the table in A1.
3. The gates you ran, with the command and the result.
4. The new page counts (AIP DOCX and arXiv PDF).
5. Anything that you could not do, and why.

The next step is a Scientific Advisor re-review by Claude.

---

## Appendix: kickoff messages

**Phase A (Developer session):**

> You are the Developer for Paper I in `xai-eval-framework`. Read
> `docs/reports/paper_i/REVIEW_FIXES_INSTRUCTIONS.md` in full and follow it. It is subordinate to
> `AGENTS.md`, `.aceconfig`, ADR-0025, `ANALYSIS_PLAN.md` and `DRAFT_INSTRUCTIONS.md`. Do Sec. 1 and
> Phase A (Sec. 2) only, then run the gates of Sec. 4, commit, push to `paper/i-wp6-draft` and
> release the lane. Do not edit `paper_i_source.md` or `front_matter.md`. Stop and report: what you
> did, what you verified (command and result), the new claim values, and what is open.

**Phase B (Scientific Editor session):**

> You are the Scientific Editor for Paper I in `xai-eval-framework`. Read
> `docs/reports/paper_i/REVIEW_FIXES_INSTRUCTIONS.md` in full and follow it. It is subordinate to
> `AGENTS.md`, `.aceconfig`, ADR-0025, `ANALYSIS_PLAN.md` and `DRAFT_INSTRUCTIONS.md`. Phase A is
> done. Do Sec. 1 and Phase B (Sec. 3) only, then run the gates of Sec. 4, commit, push to
> `paper/i-wp6-draft` and release the lane. Change only `paper_i_source.md`. Do not shorten the
> paper and do not post anything. Stop at Sec. 5 and report as it says.
