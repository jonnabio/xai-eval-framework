# Paper I: instructions for the draft (WP6 step 2)

**For:** the Gemini agent that writes the Paper I manuscript.
**From:** the Principal Investigator (PI), 2026-12-30. Drafting was approved on PR #230.
**Role:** Scientific Editor for the text; Developer for the build script. Do not combine them in one
session. Review is done by another session (Scientific Advisor).

**Binding sources, in this order:** `AGENTS.md`, `.aceconfig`, `docs/context/ACTIVE_CONTEXT.md`,
`docs/rca/regression-guards.yaml`, [ADR-0025](../../adr/0025-paper-i-retraining-stability.md),
[ANALYSIS_PLAN.md](ANALYSIS_PLAN.md), then this file. The plan of the text is
[OUTLINE.md](OUTLINE.md); the journal rules and the build plan are in [VENUE_AIP.md](VENUE_AIP.md);
the numbers and their sources are in [CLAIMS_INVENTORY.md](CLAIMS_INVENTORY.md); the results are in
[RESULTS_FULL.md](RESULTS_FULL.md). If two sources disagree, the higher one wins: stop and tell the PI.

[AGENT_BRIEF_GEMINI.md](AGENT_BRIEF_GEMINI.md), Sec. 1 (session start), Sec. 4 (verification),
Sec. 5 (session end) and Sec. 6 (when to stop) still apply. This file replaces its sentence "The
manuscript, claim registration ... are not part of this brief" for the manuscript and the claim
registration only.

---

## 1. Decisions already made (do not change them)

| Item | Decision |
| --- | --- |
| Title | *The Model or the Explainer? Sources of Variance in Tabular Feature Attributions* (PI, 2026-12-30). Use it word for word. |
| Venue | *Acta Informatica Pragensia* (ADR-0025, point 8). DOCX on the official template `000037.docx`. |
| Structure | IMRaD as in `OUTLINE.md` Sec. 3, three heading levels at most, 4 tables and 4 figures as in `OUTLINE.md` Sec. 4. |
| References | The 22 entries of `VENUE_AIP.md` Sec. 4, and no others: 18 of 22 from 2024 or later (81.8%). Cite KernelSHAP and SHAP to `lundberg2017unified`, LIME to `ribeiro2016why`. Name TreeSHAP, random forest and XGBoost by software and version, with no reference. `donnelly2023rid` and the seven omitted preprints are not cited. A new reference needs the PI's approval. |
| Accuracy wording | "comparable accuracy". Never "same accuracy" or "equal accuracy" as a claim. |
| Public repository | The repository is public. Commit the source, the figures, the DOCX and the arXiv PDF (PI, 2026-12-30). |
| arXiv | Build the arXiv PDF from the same source. **Do not post it.** The PI asks the AIP editor first. |

## 2. What you must not do

- Change the research question, H1 to H4, a threshold or any value of the prespecified plan.
- Run a new analysis. If the text needs a number that is not in `full_summary.json`, `full_cells.csv`,
  `paper_i_config.toml`, the `meta.json` files, `experiments/exp_i/full/HOST.md`, `NPZ_SHA256_MANIFEST.csv` or
  `pilot_summary.json`, stop and ask. An analysis the PI approves later is labelled **post hoc**.
- Print, re-derive or paraphrase a value of Papers A to H (ADR-0025, point 3). Cite Paper F for the
  motivation and Paper E for its future-work statement, in words only.
- Post to arXiv, upload to Zenodo, submit to the journal, or write in `thesis/`.
- Write the author block, the funding text or the final AI statement yourself (Sec. 5).
- Type a number into the text, a caption or a figure script (Sec. 4).

## 3. Files (lane `paper-i`)

Use the paths of `VENUE_AIP.md` Sec. 3.

| Path | Content |
| --- | --- |
| `docs/reports/paper_i/manuscript/paper_i_source.md` | The text, with `<<claim_id>>` placeholders and symbolic labels. Edit this file only. |
| `docs/reports/paper_i/manuscript/front_matter.md` | Author block, declarations and AI statement, as the PI words them (Sec. 5). |
| `docs/reports/paper_i/scripts/build_paper_i.py` | Resolves the placeholders, draws the figures, builds both outputs, runs the gates of Sec. 6. |
| `docs/reports/paper_i/manuscript/paper_i_resolved.md` | Generated text, for reading and diffs. |
| `docs/reports/paper_i/manuscript/generated/claims_paper_i.toml` | Generated: each printed value with its source. |
| `docs/reports/paper_i/figures/` | Generated figures (PNG at 300 DPI or more, and PDF). |
| `docs/reports/paper_i/submission/paper_i_aip.docx` | Generated AIP manuscript. |
| `docs/reports/paper_i/submission/paper_i_arxiv.tex`, `.pdf` | Generated arXiv edition. Not posted. |
| `docs/reports/paper_i/manuscript/README.md` | How to build; what each file is; the result of the last build. |

The template `000037.docx` stays local and is not committed, as for Paper J
(`docs/reports/paper_j/aair/README.md`). Keep it in `docs/reports/paper_i/journal_files/`, add a
`.gitignore` there, and make the build stop if the file is missing or its SHA-256 is not the one in
`VENUE_AIP.md`.

Shared files, on a separate `pubs/*` branch, in their own commit (Sec. 7):
`scripts/pubs/register_paper_i.py`, the `paper_i` resolver in `scripts/pubs/claim_sources.py`, and
the generated block in `pub/claim_registry.toml`.

## 4. Rules for the text

### 4.1 Numbers

- Every result number comes from a placeholder resolved from a committed artifact
  (`CLAIMS_INVENTORY.md`). Counts such as 16 datasets and 1,280 models come from placeholders too.
- State the aggregation level wherever a number could be read at more than one level: "median over
  the 16 datasets", "mean over pairs, then median over instances", "per instance".
- Give p-values with the test, its sidedness and whether they are Holm-adjusted.
- The DOCX and the arXiv PDF come from the same resolved file, so their numbers cannot differ.

### 4.2 Equations, tables and figures

- Every displayed equation, table and figure has a generated number and is cited in the text by a
  generated reference (`VENUE_AIP.md` Sec. 3.1: SEQ and REF fields in the DOCX; `\label` and `\ref`
  in LaTeX). Never type "Figure 2" or "(1)".
- A figure prints only what its generator computes from a result file. Thresholds, counts and
  orders are computed, not typed into the script.
- A caption says what the figure or table shows: the statistic, what the bars or points are, the
  unit of analysis. Check each caption against its figure.
- AIP caption form: "Figure N: Caption. Source: Authors." below the figure; "Table N: Caption.
  Source: Authors." above the table. Tables are Word tables, 8 pt or larger.
- Colours: SHAP methods `#c0392b` (use shades for TreeSHAP and KernelSHAP), LIME `#1b6ca8`
  (`.ace/standards/documentation.md`).

### 4.3 Claims and scope

- State H1 to H4 in plain words, with their thresholds and sidedness, before the results.
- Keep confirmatory and exploratory results apart. Label every exploratory result **exploratory**,
  and say that the 44 exploratory correlations have no multiplicity correction.
- Report every result, also the ones that do not support the story: the three collinearity
  correlations of MLP KernelSHAP, including the negative one; H2 for MLP not significant in the
  sensitivity analysis; H1 Holm-significant in only 3 of 8 arms in the sensitivity analysis.
- Describe Deviation 1 as `ANALYSIS_PLAN.md` does, and the LIME budget shortfall on `adult`.
- Every limitation of `OUTLINE.md` P4.4 is in the Discussion.
- Do not claim more than the data show: the study covers 16 binary OpenML tables, four model
  families, fixed hyperparameters and one background set.

### 4.4 Style

- Voice: impersonal, unless the PI names co-authors. No "we" and no "I".
- English, short sentences, one idea per sentence. Define each term at first use: retraining
  multiplicity, variance share, repeat share, top-k Jaccard.
- Double-blind: nothing in the body identifies the author. Cite Papers E and F in the third person.
  The repository URL is only in the Data Availability statement of the front matter. No commit
  hashes in the body.
- Structured abstract: at most 300 words; Background, Objective, Methods, Results, Conclusion; no
  citations. Keywords: the 7 of `OUTLINE.md` Sec. 2.
- Target length: 12 to 16 pages in the template.

## 5. Front matter: the PI's text

Write proposals for these items in `front_matter.md`, mark each **PROPOSAL**, and **stop for the PI**
before the final build:

- Author names, ORCID, affiliation and the corresponding author's university email.
- Funding, acknowledgements and conflict of interest.
- The AI statement and the Methods paragraph on AI use. Both name Gemini (Antigravity), for the code,
  tests, runs, reports and this draft, and Claude, for the plan review, the analysis rerun, the
  result checks and the review of this draft. The statement replaces the template's sentence that
  no AI tools were used. The PI words the final text (as for Paper J, PR #220).
- Data availability: the 16 OpenML dataset IDs, the repository, and the Zenodo release that will
  hold the raw shards (to be archived before submission).

## 6. Build gates

`build_paper_i.py` must fail, and write no output, if any of these is true:

1. A placeholder, citation key or cross-reference is not resolved.
2. A literal "Figure", "Table" or "Equation" followed by a digit is in `paper_i_source.md`.
3. The title is not the decided title, or is longer than 100 characters.
4. The abstract is longer than 300 words, lacks one of its five parts, or cites a reference.
5. There are fewer than 5 or more than 10 keywords.
6. A heading is deeper than level 3.
7. A listed reference is not cited, a cited key is not in the list of 22, an entry has no DOI, or
   fewer than 80% of the list are from 2024 or later.
8. A figure is below 300 DPI or below 1,000 px.
9. The text contains "same accuracy", "equal accuracy" or a first-person pronoun (we, our, us, and I as a pronoun).
10. The template is missing or its SHA-256 has changed.
11. The resolved values differ from the artifacts (the same check as `register_paper_i.py --check`).

Report the page count of the DOCX (Word or LibreOffice), the word counts and the number of
references in the manuscript README after each build.

## 7. Claim registration (RCA-001)

When the text is stable, add `scripts/pubs/register_paper_i.py` on the pattern of
`scripts/pubs/register_paper_h.py`, and a `paper_i` resolver in `scripts/pubs/claim_sources.py`.
Register every printed number with decimals and every thousands-separated integer, with its
artifact and resolver. Run the cross-paper exclusivity check. `--check` must pass, and CI must run
it. These files are shared: put them on a `pubs/*` branch, in their own commit, and merge it in the
same session.

## 8. Order of work and stop points

1. **Build first.** Write `build_paper_i.py` and a source with headings and placeholders only. Both
   outputs build and every gate runs. Commit, then open a PR.
2. **Tables and figures.** Write the generators from the result files. Check each caption against
   its figure. Commit.
3. **Text.** Write the sections in this order: Methods, Results, Discussion, Introduction,
   Conclusion, Abstract. Build after each section. Commit after each section.
4. **Front matter proposals** (Sec. 5). **STOP:** the PI words the front matter.
5. **Claim registration** (Sec. 7), on a `pubs/*` branch.
6. **Full build and self-check.** Run every gate. Read the resolved text against `RESULTS_FULL.md`
   and the outline. **STOP:** report to the PI, and ask for the Scientific Advisor review of the
   draft.

Also stop at any point of `AGENT_BRIEF_GEMINI.md` Sec. 6.

## 9. Report at each stop

In plain words: what you did; what you verified, with each command and its result; the page count,
the abstract word count and the reference count; what is open; and the decision you need from the
PI.

## Appendix. Kickoff message for the Gemini session

> You are the writing agent for Paper I in `xai-eval-framework`. Read
> `docs/reports/paper_i/DRAFT_INSTRUCTIONS.md` in full and follow it, with Sec. 1, 4, 5 and 6 of
> `docs/reports/paper_i/AGENT_BRIEF_GEMINI.md`. They are subordinate to `AGENTS.md`, `.aceconfig`,
> ADR-0025 and `docs/reports/paper_i/ANALYSIS_PLAN.md`. Start with the session start of the brief,
> then do step 1 of Sec. 8 (build first). Do not post anything to arXiv, Zenodo or the journal. Stop
> at every **STOP** and report in plain words: what you did, what you verified (command and result),
> what is open, and the decision you need from me.
