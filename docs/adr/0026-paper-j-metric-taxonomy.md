# 26. Paper J: The Four-Axis Taxonomy of XAI Evaluation Metrics as a Journal Paper

Date: 2026-12-28
Status: Accepted by the author (2026-12-28) for points 1 and 2. Points 3 to 5 are proposals for the
author. Open: point 6.

## Context

The thesis makes three contributions. Two have peer-reviewed or submitted papers behind them: FOM-7
and the benchmark (Paper A, published; Paper B, revision 1 submitted) and the scope of validity
(Papers C, D, E, F). The third, the four-axis taxonomy of Chapter 5 (`thesis/capitulo-5-taxonomia.qmd`:
evaluation target, evidence source, quality property, task context; a matrix of 15 metrics; three
construct gaps), appears in no paper. Paper A and the CIFIE chapter cite other authors' taxonomies only;
the CIFIE chapter has a taxonomy of research gaps and of failure modes, not the four axes. While
preparing the defense storyline (`docs/planning/defense_storyline_2026-12-20.md`, section 8), the
author asked for a paper that puts the taxonomy through peer review.

Venue assessment (2026-12-27/28, in the session): *Advances in Artificial Intelligence Research*
(AAIR, DergiPark) was chosen over JAIDA (two issues a year), *Journal of AI* (renamed from an
educational-technology journal; no Scopus or ESCI) and ADCAIJ (Scopus and ESCI, continuous; kept as the
alternative). Reasons: continuous publication, no fees, DOAJ, and Paper E's record there (first
submitted 2026-10-22, accepted 2026-12-01 after a major revision, published 2026-12-16).

## Decision

1. **Paper J is the taxonomy paper**, lane `paper-j` (`paper/j-*`, main folder), owning
   `docs/reports/paper_j/**`, `outputs/analysis/paper_j/**`, `docs/planning/paper_j_*`,
   `scripts/paper_j_*` and `tests/analysis/test_paper_j_*`.
2. **Venue: AAIR** (author, 2026-12-28). A second paper in the same journal as Paper E was accepted
   as a minor concern. ADCAIJ is the alternative if AAIR's rules or a university rule on papers per
   journal make it unsuitable.
3. **Scope (proposal).** Paper J must be more than Chapter 5. It adds (a) a reproducible corpus
   protocol (sources, search strings, inclusion and exclusion rules, dates) that satisfies the rule of
   at least 80% of references from 2024 or later; (b) the mapping of the metrics of existing
   benchmark suites (Quantus, OpenXAI) onto the four axes, so that the empty cells are counted across
   the field and not only for this benchmark; (c) the admissible inferential scope of each metric;
   (d) the three construct gaps, with Gap 3 shown as a prediction that Paper C tested.
4. **Boundaries (proposal).** Paper J prints no result value of Papers A to I. It may state in words
   that Paper C tested Gap 3 and cite it. It runs no explainer experiment. If the paper refines an axis,
   a category or a gap, the thesis is not changed without the author's decision and a record here
   or in a new ADR. Reference and claim rules as for every paper: verified DOI URLs, impersonal voice,
   claims registered (RCA-001) where the paper prints counts from its own corpus.
5. **Process (proposal).** A plan (`docs/reports/paper_j/ANALYSIS_PLAN.md`) fixes the corpus protocol,
   the coding procedure and how agreement is checked before any coding starts. The AAIR template and
   limits (research article at most 15 pages; abstract at most 300 words; 3 to 6 keywords) are taken
   from the Paper E record (`docs/reports/paper_e/aair_journal/AAIR_SUBMISSION.md`) and checked against
   the live writing rules before the build.
6. **Open: thesis placement.** The taxonomy is already Chapter 5. Whether the thesis cites Paper J,
   absorbs its extensions, or stays as it is, is for the author (and, where the text changes, the
   tutor) to decide. ADR-0023 rules apply to any thesis text that prints Paper J values.

## Consequences

- The defense can present the taxonomy as submitted for peer review once Paper J is submitted.
- Before thesis deposit, AAIR's prior-publication policy for Paper J joins the list in ADR-0023
  (Paper E is published there under CC BY-NC 4.0).

## Alternatives rejected

- **No paper for the taxonomy.** Leaves the least-validated contribution without peer review.
- **JAIDA, Journal of AI.** Slower (two issues a year) or weaker standing as an AI venue.
