# 25. Paper I: Attribution Stability under Retraining, and Its Place in the Thesis

Date: 2026-12-20
Status: Accepted by the author (2026-12-20) for points 1 to 4. Point 5 (thesis placement) is
accepted by the author; the tutor's agreement is not yet recorded. Open: point 6.
Point 8 (venue) accepted by the author on 2026-12-30.

## Context

The backlog (`docs/planning/paper_ideas_g2_g6_2026-11-13.md`) ranks RI-002 / G3, attribution
stability under retraining, as priority 1. G2 / RI-006 became Paper H. On 2026-12-20 the author
asked for an assessment of RI-002 as the next study. The assessment found the idea sound but
three claims made for it overstated:

- **It is not free of overlap with earlier papers.** Paper F measures seed-to-seed reproducibility
  with the split, classifier, instances and explainer draws changed together, and says the value
  "does not separate them" (`docs/reports/paper_f/paper_f.tex`, design section). Paper E names "refit one model per seed" as
  future work. Paper G has a retraining-based faithfulness metric (M7).
- **Paper H does not supply safe budgets.** Its B >= 4p bound removes numerical blowups; it does
  not guarantee accuracy (`adult` and `amazon_employee` never meet the absolute criterion). Paper H
  is also not submitted.
- **Retraining samples the Rashomon set; it does not cover it.** The study measures retraining
  multiplicity.

## Decision

1. **Paper I is RI-002 / G3**, lane `paper-i` (`paper/i-*`, main folder), owning
   `docs/reports/paper_i/**`, `experiments/exp_i/**`, `outputs/analysis/paper_i/**`,
   `docs/planning/paper_i_*`, `scripts/paper_i_*` and `tests/analysis/test_paper_i_*`.
2. **Both retraining factors, crossed** (author, 2026-12-20): algorithmic randomness (same training
   data, new model seed) and data resampling (bootstrap of a fixed training set, seed held fixed).
   Logistic regression enters under data resampling only, as its fit is deterministic.
3. **Boundaries.** Paper I prints no value of Papers A to H. It cites Paper F as the motivation
   (joint effect, not separated) and Paper E's future-work statement; it states in one sentence how
   it differs from Paper G's M7; it does not take its explainer budgets from Paper H but sets them
   by its own pilot. It does not stratify by misclassified instances (Paper D).
4. **Process.** An analysis plan with hypotheses, thresholds and the AUC tolerance is committed in
   the lane before any confirmatory run. The run uses the per-replicate refit pattern of Papers F
   and H, never the EXP2 runner (RCA-006). LIME's output representation is declared (RCA-005).
   Pilot and full runs need the author's approval. The venue is decided later; the plan keeps
   the scope compatible with an 8-to-16-page journal.
5. **Thesis** (author, 2026-12-20): Paper I is reported in the follow-up chapter
   (`thesis/estudios-de-seguimiento.qmd`) under the rules of ADR-0023: no new objective,
   hypothesis or proposition; the study declared as later than the plan frozen at FOM-7 gate 1;
   its numbers mirrored from the paper claims by `register_thesis_followup.py`. Proposed study
   name (extends the table of ADR-0012): **Estudio de Estabilidad ante el Reentrenamiento**.
   ADR-0023 was agreed with the tutor for three named studies; the author reports this addition
   to the tutor.
6. **Open: Papers G and H.** The follow-up chapter covers Studies D, E and F and the later
   inter-judge controls; Papers G and H are not in the thesis. The author's rule of 2026-10-12
   is that every paper is reflected in the thesis. Whether G and H enter the chapter with Paper I
   is for the author to decide.

7. **No Sakana module** (author, 2026-12-21). Paper H's two Sakana campaigns (2026-12-04 and
   2026-12-05) produced no valid candidate. A bounded calibration run was proposed and judged not
   worth its cost. Paper I is carried out under ACE only. The interactive Gemini agent works from
   `docs/reports/paper_i/AGENT_BRIEF_GEMINI.md`. ADR-0024 is unchanged for other studies.
8. **Venue: *Acta Informatica Pragensia*** (author, 2026-12-30), Prague University of Economics
   and Business, eISSN 1805-4951. Reasons, from the journal's site on 2026-12-30: no submission
   or publication fee; accepted articles published online with a DOI before the issue; AI tools
   allowed if their use is declared (Methods and an AI statement); no length limit; Scopus and
   Web of Science indexing (the journal states SJR 0.454, Q2, and JIF 1.5, Q2, for 2025; not
   checked on SCImago). Scopus was preferred, not required. Rules that bind the manuscript:
   DOCX template, APA 7, structured abstract of at most 300 words, and a corresponding author
   with a university email address. Candidates assessed and set aside: *Inteligencia
   Artificial* (kept as the alternative), JAIDA (not indexed), *Applied Computer Science*
   (500 EUR fee), RCSI (closed to submissions), *Computer Science* (AGH; generated text not
   allowed), RCTA (no Scopus; preprints only after acceptance). The preprint policy is not
   stated: an arXiv mirror is prepared, and posted only after the editor confirms in writing.

## Consequences

- A new paper enters the thesis after the tutor's note of 2026-10-12 asked for no change; the
  deposit waits for Paper I's results and its chapter section.
- Before deposit, the prior-publication policy of Paper I's journal joins the list in ADR-0023.
- Thesis text for Paper I is written only from registered claims, after the paper's results.

## Alternatives rejected

- **One retraining factor only.** Cannot say whether change comes from the training algorithm or
  from the data, which is the question Paper F left open.
- **Keeping Paper I out of the thesis.** Rejected by the author.
- **Budgets taken from Paper H.** Ties the design to an unsubmitted paper and to a bound that
  guards against blowups, not error.
