# Paper I: attribution stability under retraining (RI-002 / G3)

**Status:** **manuscript complete, registered and archived; not submitted (2026-12-31).** Plan
prespecified 2026-12-28 (commit `030db449e`); confirmatory run PR #228 (H1 to H4 supported);
draft PR #237; claims registered (PRs #240, #241; 542 claims with S1); trimmed to 13 AIP pages
with Supplementary Material S1 ([TRIM_PLAN.md](TRIM_PLAN.md), PRs #242 to #244).
**Archive:** Zenodo 0.20.0, [10.5281/zenodo.25853673](https://doi.org/10.5281/zenodo.25853673)
(release `paper-i-aip-2026-12-31`): code, the 64 full-run shards (committed 2026-12-31, PR #247),
their SHA-256 manifest and S1; printed in Data Availability. Route: [zenodo/RELEASE.md](zenodo/RELEASE.md).
**Venue:** *Acta Informatica Pragensia* (author, 2026-12-30; ADR-0025, point 8).
**Thesis:** reported in the follow-up chapter as *Estudio de Estabilidad ante el Reentrenamiento*
(proposed name; ADR-0025, point 5).

| File | Content |
| --- | --- |
| [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md) | Prespecified analysis plan (2026-12-28): question, design, hypotheses, locked pilot budgets, 7-worker compute projection, change log, and deviation-logging rule |
| [paper_i_config.toml](paper_i_config.toml) | Locked configuration (`split_seed = 20261220`, `S = R = 5`, `K = 100`, `J = 3`, `kernelshap_nsamples = 4096`, `lime_num_samples = 10000`, `--jobs 7`, 16 datasets with `encoded_p` and `top_k`) |
| [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) | Architecture, `SeedSequence` streams, ANOVA formulas, shard layout, and WP2–WP4 decisions |
| [PILOT_REPORT.md](PILOT_REPORT.md) | WP3 pilot report (PR #212): host, timings, semantics check, AUC spreads, budget sweeps, and 7-worker projection |
| [AGENT_BRIEF_GEMINI.md](AGENT_BRIEF_GEMINI.md) | Brief for the Gemini agent: ACE work packages WP1 to WP6 with stop points, and the kickoff message. Sakana is not used for Paper I (PI, 2026-12-21) |
| [DRAFT_INSTRUCTIONS.md](DRAFT_INSTRUCTIONS.md) | Instructions for the draft (WP6 step 2, approved 2026-12-30): decisions, files, rules for the text, build gates, claim registration, stop points, and the kickoff message |
| [REVIEW_FIXES_INSTRUCTIONS.md](REVIEW_FIXES_INSTRUCTIONS.md) | Instructions for the review fixes (round 2, from the Scientific Advisor review on PR #237, 2026-12-31): Phase A build changes, Phase B text fixes 1 to 6, gates, stop point, and two kickoff messages |
| [LITERATURE.md](LITERATURE.md) | WP1 DOI-verified literature review, publication status register, and novelty assessment against H1 to H4 |
| [references.bib](references.bib) | Verified BibTeX bibliography for Paper I (29 entries, 29/29 resolving DOIs, 89.7% dated 2024 or later) |

Decisions: [ADR-0025](../../adr/0025-paper-i-retraining-stability.md). Backlog entry: G3 / RI-002 in
`docs/planning/paper_ideas_g2_g6_2026-11-13.md`.
