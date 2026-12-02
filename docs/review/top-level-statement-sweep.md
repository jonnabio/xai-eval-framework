# Top-level statement sweep

**Status:** Living checklist. Not a dated report — update it in place.
**Last swept:** 2026-12-01
**Owner role:** Scientific Editor

---

## Why this exists

`scripts/pubs/verify_claims.py` guarantees that a *number* in a manuscript still
matches its artifact. It cannot see a **prose commitment** — an objective, a
hypothesis, a scope qualifier, an abstract sentence — because those carry no
registered value.

Three defects of exactly that shape reached late-stage review, each from the same
cause: a claim was corrected in a chapter body and the top-level framing was never
revisited.

| Found | Defect | Lag |
|---|---|---|
| 2026-09-02 | The Resumen and Abstract asserted LIME instability as `estructuralmente inestables` — the universal framing Ch.6 had explicitly retracted on 2026-08-28 | 5 weeks |
| 2026-09-02 | The objetivo general said `validar`, while Ch.6 concedes *"Ausencia de evaluación human-centered"* | since drafting |
| 2026-08-29 | OE5 promised only an integrative role, leaving OE6 without a legitimate antecedent | since OE6 was formulated |

Two of the three sat in the passages an examiner reads first. The cost of the sweep
is minutes; the cost of missing it is a viva question you cannot answer.

---

## When to run it

Run the whole sweep when **any** of these happens:

- a claim is rescoped, qualified or retracted anywhere in the body
- a value is added to `[[retired]]` in `pub/claim_registry.toml`
- an objective, hypothesis or proposition is added, dropped or reworded
- a rigor review closes a finding that changed what the thesis asserts
- before deposit

For a single localised edit, sweep only the rows whose **Invalidated by** column
names the section you touched.

---

## The map

Each row: a statement that is read as a promise, and the sections whose correction
would falsify it.

| # | Statement | Lives in | Invalidated by a change in |
|---|---|---|---|
| 1 | **Objetivo general** | `capitulo-1` §Objetivo general | Ch.6 `sec-contribuciones`, `sec-limitaciones`, the validity ladder |
| 2 | **OE1** — FOM-7 protocol | `capitulo-1` §Objetivos específicos | Ch.3 §Protocolo FOM-7; Ch.6 contribución metodológica |
| 3 | **OE2** — omnibus multimétrico | ” | Ch.4 Friedman/Nemenyi results |
| 4 | **OE3** — paired LIME–SHAP | ” | Ch.4 Wilcoxon paired analysis |
| 5 | **OE4** — reproducibility profile | ” | Ch.4 CV/dispersion; Ch.6 P1 row |
| 6 | **OE5** — taxonomy + construct gaps | ” | Ch.5 `sec-taxonomia-*`, `sec-taxonomia-brechas` |
| 7 | **OE6** — inter-judge reliability | ” | Ch.3 `sec-exp4-diseno`; Ch.5 `sec-exp4-fiabilidad` |
| 8 | **H1, H2** — global differences | `capitulo-1` §Hipótesis | Ch.4 Friedman |
| 9 | **H3** — quality–cost SHAP vs LIME | ” | Ch.4 Wilcoxon paired |
| 10 | **P1** — protocol reproducibility | ” | Ch.4 CV; Ch.6 P1 row |
| 11 | **P2** — semantic-judge reliability | ” | Ch.5 `sec-exp4-fiabilidad` |
| 12 | **Resumen** | `pub/claims.toml` → `pub/fragments/thesis_resumen_es.qmd` | **any** of the above |
| 13 | **Abstract** | `pub/claims.toml` → `pub/fragments/thesis_abstract_en.qmd` | **any** of the above; must mirror row 12 |
| 14 | **`tbl-estudios`** — study nomenclature | `capitulo-1` | ADR-0012; ADR-0023; any new or renamed study |
| 15 | **Status of the follow-up studies** — later than the plan, no objective or hypothesis added, no outcome of H1–H3, P1, P2 changed | `estudios-de-seguimiento` §`sec-seg-estatuto`; restated in `capitulo-1` under `tbl-estudios` | any edit that presents a follow-up result as confirmatory, or adds an objective |
| 16 | **`tbl-seg-sintesis`** and the conclusions' `sec-concl-seguimiento` — what the follow-up adds to each conclusion | `estudios-de-seguimiento`, `capitulo-6-conclusiones` (renders as Chapter 7) | a revision of a follow-up study's paper that changes a result or its scope; Ch.4 conclusions |

Rows 12 and 13 are the highest-risk: they restate every other row, are read first,
and are the furthest from the evidence.

---

## Checks that can be run

These catch the mechanical half. The judgement half is reading rows 1–14 against
the sections named beside them.

```bash
# Retired wording must not reappear anywhere, abstracts included
python scripts/pubs/verify_claims.py

# ES/EN abstracts must stay wired to the fragments
python scripts/pubs/verify_sync.py

# Abstracts must not drift from the SSOT: regenerate and expect no diff
python scripts/pubs/generate_fragments.py && git diff --exit-code pub/fragments/

# Scope words worth eyeballing after any rescoping
grep -rn "estructural\|universal\|siempre\|garantiza\|valida" thesis/*.qmd pub/claims.toml
```

**A number in an abstract must be registered first.** Reaching for an unregistered
figure turns a prose edit into a resolver-writing exercise. As of 2026-09-02 the
Resumen and Abstract cite only registered values (`d_z` 4.82 / 3.00, 15 blocks,
ICC(1,1) 0.321–0.601), each listed as a site on its claim.

---

## Sweep log

| Date | Trigger | Rows checked | Outcome |
|---|---|---|---|
| 2026-09-02 | Rigor review of the Resumen, then of the objetivo general | 1–14 | Rows 12/13 rewritten (4 major + 3 minor findings); row 1 revised for scope, coverage and an undefined term. Rows 2–11, 14 consistent. |
| 2026-09-27 | Tutor-feedback implementation: H1 follow-up, masking/OOD boundary and EXP4 interpretation | 1–14 | Consistent. H1 remains a global Friedman hypothesis; the new 15-block SHAP–LIME test is labelled review-motivated and does not replace the 75-cell H3 analysis. The Resumen/Abstract already scope results to the benchmark and validity conditions. P2 and OE6 remain negative/exploratory, and the EXP4 gradient does not authorize confirmatory use. Study names remain compliant with ADR-0012. |
| 2026-09-27 | EXP4 cohort 2 (replication with a second judge panel, ADR-0017) added to Ch.3/5/6, Appendix F and the Resumen/Abstract | 1–14 | Consistent after edit. P2 and OE6 stay negative and are now marked replicated; every summary states the primary-condition ICC(1,1) < 0.75 in both cohorts (ADR-0017 amendment to ADR-0016). The Resumen/Abstract add one mirrored sentence on the replication and no new number; the 0.321–0.601 range stays scoped to the original cohort. The EXP4 sample is corrected in Ch.3 to 192 single-explanation cases from EXP2 and EXP3; 147 is the original cohort's complete-case subset. |
| 2026-10-12 | Follow-up chapter added (ADR-0023): three later studies and the later controls of the inter-judge study; conclusions renumbered to Chapter 7 | 1–16 | Consistent after edit. Rows 1–11: no objective, hypothesis or proposition reworded; the general objective's closing clause (scope of validity) is what the follow-up studies answer to. Row 11: P2 stays negative; Ch.3 and Ch.5 now state that the primary condition of cohort 2 did not hide the label effectively, and point to the clean condition. Rows 12/13: one mirrored sentence added, no number, the misclassification result scoped to the primary benchmark because the external check did not reproduce it for SHAP. Row 14: three rows added, marked as follow-up and tied to the general objective. Rows 15/16 added. Every literal chapter number checked in the rendered DOCX; no unresolved reference. ADR-0012 greps clean. |
| 2026-11-23 | Reconciliation audit of Papers A–F against the thesis (`docs/review/thesis-papers-reconciliation-audit_2026-11-23.md`); three qualitative edits on the thesis lane | 1–16 | Consistent. Rows 1–11: no objective, hypothesis, proposition or confirmatory statistic touched (ADR-0023). Rows 12/13: Resumen and Abstract unchanged; nothing they state is affected. Row 15: the one result added to Ch.6 `sec-seg-transferencia` (numeric vs mixed datasets, from Paper F's Reviewer A revision) is labelled *post hoc* and printed without numbers; the reason for the top-five stability set is a design fact fixed in Paper F's plan. Row 16: `tbl-seg-sintesis` and `sec-concl-seguimiento` unchanged. Ch.7 `sec-limitaciones` adds the mechanism of LIME's instability on Adult (Gaussian noise on one-hot columns, LIME's own sampling variance) with no Paper B revision-1 number; the scope statement "property of the pair (configuration, feature space)" is kept. `kadir2023` duplicate removed; Ch.7 spells "Abdul Kadir et al.". Open, not edited: 103 vs 108 encoded columns, EXP2 provenance findings F7/F8 for Ch.3–4, "13 variables categóricas" in `sec-exp3-nota` (audit §4). |
| 2026-11-24 | Gap closure of the 2026-11-23 audit (PR #150): encoded width and EXP2 provenance disclosed in Ch.3; RCA-006 | 1–16 | Consistent. 103 → 108 encoded dimensions in App. C and Ch.7 (seven occurrences); Ch.7 already reads "ocho variables categóricas" (PR #149). Ch.3 now discloses F8 (`sec-muestreo`), F7c (`sec-cobertura`), F7a and F7b (`sec-trazabilidad`) and lists them as internal-validity residual risk in `tbl-validity-threats`. Rows 1–11: these are limits of the primary cohort stated beside the design; no objective, hypothesis, proposition or confirmatory statistic changes, and Ch.4's results are not re-run. Rows 12/13: unchanged. They describe the framework as aimed at "condiciones de benchmarking controladas y reproducibles" / "controlled and reproducible benchmarking conditions": a design aim, which F7a qualifies for the random-forest cells (model not recoverable); Ch.3 now states that limit. Flagged to the author; no rewording made. Rows 14–16: unchanged. Every item of the audit is closed except the external prior-publication check before deposit. RCA-006 guards the disclosures and the 108 / eight wording. |
| 2026-12-01 | Ch.5 "Controles posteriores" now names the Anchors/DiCE format limit that Ch.6 `sec-seg-jueces` already reported (PR #167) | 1–16 | Consistent. Row 11: P2 stays negative; the paragraph still says the controls do not change that result. Rows 7 and 11 are the only rows that depend on the edited section, and neither statement names the format. Rows 1–6, 8–10, 14–16: not touched by the edit. Rows 12/13: Resumen and Abstract unchanged and make no claim about the format. No number added. |
| 2026-12-02 | Resumen and Abstract reworded (`pub/claims.toml`), closing the flag of 2026-11-24 | 1–16 | Consistent. Rows 12/13: the aim now reads "condiciones de benchmarking controladas y trazables" / "controlled and traceable benchmarking conditions"; one sentence added, mirrored in both languages, states that the public artifacts reproduce the results of every model except the random forest, whose model was not kept for part of the runs, and that the paired SHAP–LIME comparison is unaffected (Ch.3 `sec-trazabilidad`, F7a). No number added or changed. Rows 1–11: the research question in Ch.1 and Ch.7 keeps "controladas y reproducibles" as a question, not a result, and is not reworded; P1 (seed reproducibility of the protocol) and the keyword "benchmarking reproducible" are unchanged. Rows 14–16: unchanged. |
