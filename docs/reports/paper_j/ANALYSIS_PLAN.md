# Paper J: analysis plan, draft 0 (not prespecified)

**Date:** 2026-12-28. **Status:** draft 0 for the author. Items marked **[decide]** need the author's
choice. The plan becomes binding only when committed as prespecified, before the corpus search starts.
Decisions so far: ADR-0026 (lane, venue).

## 1. Question and claim

**Question.** Which question does each evaluation metric for post-hoc explanations answer, from what
kind of evidence, and what may a study claim from it?

**Claim the paper defends.** Evaluation metrics for post-hoc explanations can be placed on four
axes (evaluation target, evidence source, quality property, task context). Placing them shows
(i) which claim each metric admits, and (ii) which cells the field leaves empty. Three construct gaps
follow: proxy is not construct; human-grounded and application-grounded evidence is missing; semantic
evaluation grows faster than its validation.

## 2. What Paper J adds to Chapter 5

Chapter 5 is the starting point. On its own it is not enough for a journal:

| Chapter 5 | Paper J |
| --- | --- |
| Structured narrative review; explicitly **not** PRISMA (`sec-taxonomia-metodo`) | A reproducible corpus protocol: sources, search strings, dates, inclusion and exclusion rules, flow counts [decide: PRISMA-ScR or a lighter documented protocol] |
| 15 metric constructs, a representative selection | Every metric of the corpus, plus the metrics implemented in Quantus and OpenXAI, each coded on the four axes |
| Coding by one person, ambiguity recorded as construct risk | The same, plus an agreement check (section 5) |
| Mapping of the thesis benchmark | Mapping of the benchmark suites: which cells the field's tools fill and which they leave empty |
| Gap 3 tested by the inter-judge study | Gap 3 stated as a prediction the taxonomy made, with Paper C cited as the test (in words, no number) |
| Corpus with many pre-2024 sources | At least 80% of references from 2024 or later |

The added parts are the contribution a reviewer can check; the four axes themselves are not new
results and are reported as the thesis framework.

## 3. Corpus protocol (to fix before the search)

- **Sources** [decide]: Scopus, Web of Science, IEEE Xplore, ACM Digital Library, arXiv (preprints
  marked as such). Google Scholar only for snowballing.
- **Window** [decide]: 2017 (Doshi-Velez and Kim) to the search date; the 80% rule applies to the
  reference list, not to the corpus.
- **Search string** (draft): (explainab* OR interpretab* OR XAI OR "feature attribution" OR
  counterfactual) AND (evaluat* OR metric* OR benchmark* OR faithfulness OR fidelity OR robustness OR
  stability) AND (taxonomy OR survey OR review OR framework OR benchmark).
- **Inclusion:** the source defines, operationalises or classifies at least one evaluation metric for
  post-hoc explanations. **Exclusion:** no metric; interpretable-by-design models only; no verifiable
  bibliographic record; duplicate versions (the published version kept).
- **Seed set:** the Chapter 5 corpus (127 XAI references, `thesis/references.bib`) and the
  benchmark suites (Quantus, OpenXAI), so that the thesis framework is the declared starting point.
- **Record:** search date, raw hits per source, after deduplication, after screening, included;
  kept as a table in `docs/reports/paper_j/` (corpus files only; no full texts committed unless the
  licence allows).

## 4. Coding

- **Unit:** a metric construct (one operationalisation), not a paper. A paper can contribute several.
- **Codebook:** the four axes and their categories as in Chapter 5 (`sec-taxonomia-ejes`), plus the
  admissible inferential scope; each category with a definition, an inclusion rule and one example.
- **Ambiguity:** a metric with more than one reading (for example fidelity as surrogate agreement vs.
  prediction change under masking) is split into constructs, as in Chapter 5.
- **New categories:** allowed only through a recorded codebook change, dated, with the metrics that
  forced it. Any change is reported in the paper and listed for the thesis (ADR-0026, point 4).

## 5. Agreement check [decide]

A single-author paper still needs evidence that the coding is reproducible. Options:

- **A. Second human coder** on a random subset (for example 20% of constructs), Cohen's kappa per axis.
  Strongest; needs a colleague.
- **B. Re-coding by the author** after a delay (intra-rater agreement). Weaker, but feasible alone.
- **C. LLM coder as a second opinion,** reported as exploratory only. Paper C's result (LLM judges do not
  reach acceptable agreement) argues against relying on it; if used, it is not the agreement evidence.

Proposed: A if a coder is available, otherwise B, and C not used. Agreement threshold [decide]: kappa of
at least 0.60 per axis, with disagreements resolved and the codebook revised before full coding.

## 6. Outputs

1. The taxonomy figure (four axes).
2. The matrix: constructs × axes, with admissible scope (main table; the full matrix in a
   supplementary file on Zenodo).
3. A coverage map: share of constructs and of suite-implemented metrics in each evidence-source and
   task-context cell; the empty cells are the gaps.
4. The three gaps, each tied to the cells that show it.
5. A short guide: from the claim a study wants to make to the metrics that admit it.

AAIR limits (at most 10 figures and tables, 15 pages, 60 references; `VENUE_AAIR.md`) shape this list.

## 7. Boundaries

- No result value of Papers A to I is printed (ADR-0026). Paper C is cited for Gap 3 in words; Paper A is
  cited for FOM-7 at most once; Paper G is related work on metric disagreement and is cited only once it
  is published or with its preprint, as the author decides [decide].
- No explainer is run. If a coverage count needs a tool's metric list, the tool version is pinned and
  recorded.
- The thesis is not edited from this lane (lane `thesis` owns `thesis/**`).

## 8. Work packages

| WP | Work | Stop point |
| --- | --- | --- |
| WP0 | Decide the [decide] items; commit the plan as prespecified | Author approves the plan |
| WP1 | Search, deduplicate, screen; flow table | Author checks the flow counts |
| WP2 | Codebook pilot on about 20 constructs; agreement check | Kappa threshold met, codebook frozen |
| WP3 | Full coding; matrix; coverage map; register counts as claims | Claims registered and verified |
| WP4 | Manuscript in the AAIR template; figures; references verified | Author reads the draft |
| WP5 | Similarity check, cover letter, copyright form; submission by the author | Author submits |

## 9. Open with the author

1. Article type at AAIR: research article or review article (`VENUE_AAIR.md`).
2. Corpus protocol: PRISMA-ScR or a lighter documented protocol; databases and window.
3. Agreement check: who could be the second coder.
4. Working title.
5. Thesis placement (ADR-0026, point 6).
