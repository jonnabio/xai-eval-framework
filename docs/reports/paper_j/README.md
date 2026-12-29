# Paper J: a four-axis taxonomy of XAI evaluation metrics

**Status:** **manuscript complete, not submitted** (2026-12-29). AAIR edition in [aair/](aair/README.md), 13 pages,
archived as Zenodo 0.19.0 (10.5281/zenodo.25737870). The codes of the 45 Quantus/OpenXAI constructs are derived from
the questions of [CODEBOOK.md](CODEBOOK.md), on all four axes. No corpus search; [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md)
stayed at draft 0 and was not prespecified.
**Venue:** *Advances in Artificial Intelligence Research* (AAIR, DergiPark), chosen by the author on
2026-12-28 (ADR-0026). Alternative: ADCAIJ. Venue rules: [VENUE_AAIR.md](VENUE_AAIR.md).
**Lane:** `paper-j`, branches `paper/j-*`, main folder (`scripts/pubs/lanes.toml`).
**Thesis:** the taxonomy is Chapter 5 (`thesis/capitulo-5-taxonomia.qmd`). How the thesis relates to
Paper J is open (ADR-0026, point 6).

Working title (to decide): *Which evaluation metric answers which question? A four-axis taxonomy of
evaluation metrics for post-hoc explanations*.

## Why this paper

The thesis has three contributions. FOM-7 and the benchmark are in Papers A and B; the scope of
validity is in Papers C to F. The taxonomy is the only one with no paper and no peer review
(`docs/planning/defense_storyline_2026-12-20.md`, section 8).

## Files

| File | Content |
| --- | --- |
| [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md) | Question, contribution beyond Chapter 5, corpus protocol, coding, agreement check, outputs, boundaries; items marked [decide] for the author |
| [CODEBOOK.md](CODEBOOK.md) | Codebook draft 0: categories for the four axes (thesis and proposed), decision rules, admissible scope, auxiliary attributes |
| [inventory/](inventory/README.md) | Metrics of Quantus 0.6.0 and OpenXAI (pinned), raw list, draft coding and the coding checked by the author (codebook pilot) |
| [VENUE_AAIR.md](VENUE_AAIR.md) | AAIR rules as recorded for Paper E, to check against the live writing rules before the build |

Decisions: [ADR-0026](../../adr/0026-paper-j-metric-taxonomy.md).

## Rules

- Paper J prints no result value of Papers A to I (ADR-0026, point 4).
- References: verified DOI URL for each; at least 80% dated 2024 or later (`.aceconfig`).
- Single author: impersonal voice.
- Counts taken from the paper's own corpus (number of metrics, cells filled) are registered as
  claims (RCA-001) before they appear in the manuscript.
- A change to an axis, category or gap is not carried into the thesis without the author's decision.
