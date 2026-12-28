# Paper J: inventory of benchmark-suite metrics (Quantus, OpenXAI)

**Date:** 2026-12-28. **Status:** inventory complete; draft coding (AI-assisted) **checked by the author on 2026-12-28**
(review sheet `review/paper_j_coding_review.xlsx`: 48 rows accepted, 2 changed; changes in
`review/review_changes.csv`; result `suite_metrics_coded_checked.csv`, which the manuscript build
reads). Before that review it was It is the codebook pilot of WP2 (`../ANALYSIS_PLAN.md`), not agreement evidence
and not a result for the manuscript. No count below is registered as a claim yet (RCA-001).

## Sources, pinned

| Suite | Version | Where from | Fingerprint |
| --- | --- | --- | --- |
| Quantus | 0.6.0 (latest on PyPI on 2026-12-28) | `pip download quantus --no-deps` | wheel sha256 `86d9763901ac8d192474d6eccbcdfa0a97d4ce667f8266e92452fe03fd563c78` |
| OpenXAI | `main` at commit `a18288620464` (2024-03-30) | `github.com/AI4LIFE-GROUP/OpenXAI` | full commit `a18288620464250856b55234266a6d1dabb64656` |

The sources were read with `scripts/paper_j_inventory.py`, which parses them (AST) without importing or
running them. Rebuild:

```
python -I scripts/paper_j_inventory.py --quantus-wheel quantus-0.6.0-py3-none-any.whl \
    --openxai-repo OpenXAI --out docs/reports/paper_j/inventory/suite_metrics_raw.csv
```

## Files

| File | Content |
| --- | --- |
| `suite_metrics_raw.csv` | Generated: 49 implementations (Quantus 38 metric classes, OpenXAI 11 metric names), category, source file, docstring summary and references |
| `suite_metrics_coded_checked.csv` | The coding after the author's review (`python scripts/paper_j_review_sheet.py apply`); used by the manuscript |
| `suite_metrics_coded_draft.csv` | Hand-coded draft on the codebook (`../CODEBOOK.md`): target, evidence, modifier, property, scope, object, model access, modality, ambiguity |

## From 49 implementations to 45 constructs

- Quantus `BatchSufficiency` is a batched implementation of `Sufficiency`: one construct.
- OpenXAI `RIS`, `RRS`, `ROS` are the constructs of Quantus `RelativeInputStability`,
  `RelativeRepresentationStability`, `RelativeOutputStability`: three merged.
- OpenXAI's README speaks of 22 metrics: the 11 base metrics and their fairness variants (absolute
  difference between majority and minority subgroups). The code has no separate fairness function; the
  variants are coded as modifier S, not as constructs.

## What the draft coding shows (45 constructs; provisional)

| Axis | Filled | Empty |
| --- | --- | --- |
| Target | T1 6, T2 8, T3 3, T4 8, T6 13, T7 4, T8 3 | **T5 efficiency, T9 human reception, T10 recourse** |
| Evidence | E1 15, E2 8, E3 13, E5 3, E7 4; 2 uncodable | **E4 user study, E6 resource, E8 automated judge** |
| Property | P1 15, P2 9, P3 3, P4 1, P7 13, P8 4 | **P5 efficiency, P9 to P13** (plausibility, usefulness, counterfactual validity, actionability, causal alignment) |
| Object | Attribution: all 45 | **Rules, counterfactuals, examples, concepts** |

Provisional observations for the paper, to be confirmed after the author's check and the corpus coding:

1. **Gap 2 holds for the field's tools, not only for the thesis benchmark.** Neither suite implements a
   human-grounded metric (E4) or a recourse metric (T10).
2. **Nothing in either suite measures cost (T5, E6).** The thesis treats cost as a primary metric; the
   suites leave it out.
3. **Both suites evaluate feature attributions only.** Rule-based (Anchors) and counterfactual (DiCE)
   explanations have no suite metric. This matches the thesis finding that attribution metrics do not
   measure what rules and counterfactuals optimise.
4. **Quantus is image-first.** 13 of its constructs are built around image structure (segments,
   patches, translations, reference masks); OpenXAI's 8 are tabular.
5. **Two constructs fit no evidence category of the draft codebook** (`Sufficiency`, `Consistency`: cross-instance
   comparison). The author's review adopted E9, cross-instance comparison, and recoded `Consistency` to target T1.
6. **Folders are not constructs.** Quantus lists `Consistency` under robustness and `InputInvariance`
   under axiomatic; the codebook codes from the definition, and one docstring (`InputInvariance`) even
   names the wrong test ("Completeness test by Kindermans et al.").

## To do before these counts enter the paper

- The author checks every row of the draft coding (or a second coder codes a random subset).
- Axis 4 (context) is coded from each metric's original paper, not from the suite (WP3).
- Each count used in the manuscript is registered as a claim with this file as its source.
