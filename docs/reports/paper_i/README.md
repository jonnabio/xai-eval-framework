# Paper I: attribution stability under retraining (RI-002 / G3)

**Status:** planning. Analysis plan **draft 2** (2026-12-22): Draft 1 design proposals (2026-12-21),
Draft 2 revisions (2026-12-22), and test sidedness and variance-split zero-variance/weight rules
(author, 2026-12-26) and WP2 clarifications (author, 2026-12-27) accepted by the author; **not
prespecified**. WP1 literature review (PR #203), WP2 code, tests and smoke run (PR #207) and WP3 pilot
(PR #212, 2026-12-28) complete. Next: WP4, the author fixes the explainer budgets and the plan is
prespecified. No confirmatory run.
**Venue:** to be decided (author, 2026-12-20). Scope kept compatible with 8 to 16 pages.
**Thesis:** reported in the follow-up chapter as *Estudio de Estabilidad ante el Reentrenamiento*
(proposed name; ADR-0025, point 5).

| File | Content |
| --- | --- |
| [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md) | Question, design, hypotheses, pilot, compute; Draft 1 → Draft 2 change log; what remains before prespecification (Sec. 10) |
| [AGENT_BRIEF_GEMINI.md](AGENT_BRIEF_GEMINI.md) | Brief for the Gemini agent: ACE work packages WP1 to WP6 with stop points, and the kickoff message. Sakana is not used for Paper I (PI, 2026-12-21) |
| [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) | WP2 implementation plan |
| [paper_i_config.toml](paper_i_config.toml) | Run configuration read by `scripts/paper_i_*` |
| [PILOT_REPORT.md](PILOT_REPORT.md) | WP3 pilot: timing, semantics check, budget sweep and projected compute. Its values set budgets only and enter no manuscript |
| [LITERATURE.md](LITERATURE.md) | WP1 DOI-verified literature review, publication status register, and novelty assessment against H1 to H4 |
| [references.bib](references.bib) | Verified BibTeX bibliography for Paper I (29 entries, 29/29 resolving DOIs, 89.7% dated 2024 or later) |

Decisions: [ADR-0025](../../adr/0025-paper-i-retraining-stability.md). Backlog entry: G3 / RI-002 in
`docs/planning/paper_ideas_g2_g6_2026-11-13.md`.
