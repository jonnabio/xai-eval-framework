# Thesis Reconciliation: Context Analysis & Findings

> **Superseded, kept as a dated record. Do not execute.** Replaced by the closed audit
> `docs/review/thesis-papers-reconciliation-audit_2026-11-23.md` and PRs #148 to #151.
> Known errors across these five planning files: every thesis chapter was already under coverage;
> Paper E's overlap range is 0.387 to 0.714; SHAP ranks first on 13 of 16 datasets for the
> fidelity gap and 14 of 16 for stability, not 16 of 16; Paper C is submitted, not published;
> `check_equations.py` has no `--coverage-report`; the `sec-estudio-*` anchors are frozen and stay;
> the files were not committed until 2026-12-01.

**Date**: 2026-11-23  
**Analyst**: Architect (Claude)  
**Mode**: PLANNING

---

## Overview: What Changed Since Papers A–F

The thesis has undergone two major structural expansions since papers were submitted:

### Expansion 1: Ch.6 Addition (October 2026)
- **Four follow-up studies added** to new Chapter 6 (*Estudios de Seguimiento*)
  - Paper D: Reliability under misclassification (Tecnología en Marcha, submitted 2026-10-03)
  - Paper E: Inter-explainer agreement (AAIR, submitted 2026-10-22)
  - Paper F: Cross-dataset transfer (JCSI, accepted 2026-10-25, published target 2027-03-30)
  - Paper C post-hoc controls: Extended inter-judge reliability exploration
- **Result**: Thesis now has 7 chapters instead of 6; conclusions moved to Ch.7
- **Governance**: ADR-0023 freezes the design (no new objectives or hypotheses; all post-plan exploratory)

### Expansion 2: Figure & Table Coverage (October 2026)
- **29 figures total** (was ~8): 5 new in Ch.6, 17 added to Ch.1–5, 7 to improve pedagogical clarity
- **45 tables total** (all now numbered and cited)
- **19 equations total** (now numbered and cited in text)
- **Impact**: Thesis went from mostly-text to visually grounded; all figures generated from code, all captions machine-verified

---

## Thesis Structure & Paper Coverage

### By Chapter:

| Chapter | Title | Key Papers | Status | Notes |
|---|---|---|---|---|
| **1** | Marco Teórico | A | Published | 1 concept map added |
| **2** | Fundamentos | A | Published | 8 conceptual diagrams (illustrative, from author's book chapter) |
| **3** | Diseño Experimental | (all) | Mixed | FOM-7 protocol, EXP4 inter-judge design; 3 new diagrams |
| **4** | Resultados | A, B/C | Submitted | 7 figures (all regenerated 2026-10-12; all colors unified) |
| **5** | Taxonomía | B/C | Submitted | Inter-judge reliability results (ICC(1,1) 0.321–0.601); 2 new diagrams |
| **6** | Estudios de Seguimiento | D, E, F, C (controls) | Mixed: D,E submitted; F accepted; C published | 5 new figures; 4 studies summarized |
| **7** | Conclusiones (renamed from Ch.6) | (all) | Mixed | New section: contributions of follow-up studies |

### By Paper Status:

| Paper | Title | Venue | Status | Thesis Chapters | Submission Date | Notes |
|---|---|---|---|---|---|---|
| **A** | Framework for Rigorous Evaluation | RIMI | ✅ Published | 1, 2, 4 | Pub'd 2026 | DOI [10.69850/rimi.vi3.307](https://doi.org/10.69850/rimi.vi3.307); PDF tracked |
| **B** | SHAP vs LIME Paired Benchmark | C&I | Revision 1 submitted | 4, 5 | 2026-11-12 | Submission 2067810 (DergiPark); pending review; 15+52 pp |
| **C** | LLM Judge Reliability Study | Tecnología en Marcha | Submitted | 5, 6 | 2026-10-06 | AI special issue; ICC data; exploratory role declared |
| **D** | Stability Under Misclassification | Tecnología en Marcha | **Submitted 2026-10-03** | 6 | 2026-10-03 | AI special issue; d_z findings for 4 explainers |
| **E** | Explainer Agreement (SHAP–LIME) | AAIR | **Submitted 2026-10-22** | 6 | 2026-10-22 | Jaccard overlap 0.393–0.714 by dataset |
| **F** | Dataset Dependence of Benchmarks | JCSI | ✅ **Accepted 2026-10-25** | 6 | 2026-10-12 | Published target 2027-03-30; submission 10503 |
| **G** | Faithfulness Metrics Agreement | Informática y Sistemas | **Submitted 2026-11-17** | — | 2026-11-17 | Submission 8895; not reflected in thesis (outside thesis scope per author) |

---

## Critical Findings: Status as of 2026-11-23

### ✅ What is Well-Established

1. **Artifact Traceability** (RCA-001 prevention in place):
   - `verify_claims.py` now enforces that every published number matches its source
   - 2,083 claims registered in `pub/claim_registry.toml` with resolvers
   - Verifier runs on every push (CI: `pubs-sync.yml`)
   - **Coverage**: Ch.4 fully swept (0 defects after 2026-08-23 audit); Ch.1–3, 5–7, appendices unswept

2. **Coherence of Top-Level Statements** (last sweep 2026-10-12):
   - Objectives (OE1–6): Unchanged, still supported by results
   - Hypotheses (H1–3) and Propositions (P1–2): Unchanged, still resolved as originally reported
   - Resumen/Abstract: Rewritten 2026-09-02 for scope; follow-up chapter sentence added 2026-10-12 (no new numbers)
   - **Result**: Zero scope drift between abstracts and body

3. **Figure & Table Coverage** (audit completed 2026-10-13):
   - 22 new figures added; 5 cited in text, 17 not previously cited (now cited)
   - 44 of 45 tables already numbered/cited; 1 appendix table fixed
   - 19 equations regenerated; all numbers checked
   - **Result**: 100% citation rate; all colors unified (SHAP=red, LIME=blue, Anchors=green, DiCE=purple)

4. **Follow-Up Studies Governance** (ADR-0023, tutor-approved 2026-10-12):
   - Ch.6 declares: "Post-plan exploratory; no new objectives/hypotheses; H1–3, P1, P2 unchanged"
   - Each study has committed analysis plan (pre-registered in repo before results computed)
   - Post-hoc analyses marked as such
   - **Result**: Defensible as extended validity exploration, not confirmatory reanalysis

### ⚠️ What Requires Attention

1. **Coverage Gap** (identified in readiness-status_thesis_2026-08-28.md):
   - Only Ch.4 is under mechanical coverage sweep
   - **Unswept files**: Ch.1, 2, 3, 5, 6, 7, appendices (7 files, ~400 total pages)
   - **Prior yield**: Ch.4 audit found 2 defects in one file; expected rate suggests 10–15 unregistered items across 7 files
   - **Action required**: Run `python scripts/pubs/check_equations.py --coverage-report` on each file; triage findings

2. **Paper D External Validation Mismatch**:
   - **Claim**: SHAP stability drops d_z = –1.36 on misclassified instances (Primary benchmark: Adult)
   - **Finding**: External check (German Credit) did not reproduce the SHAP deficit
   - **Thesis scope**: Ch.6 states "primary benchmark" explicitly; mentions external check
   - **Risk**: Low (scope is stated), but wording must be re-read to ensure "not universal" is clear

3. **Paper E Complexity**:
   - **Finding**: SHAP–LIME Jaccard overlap ranges 0.393–0.714 depending on dataset
   - **Implication**: "Agreement" is dataset-dependent, not intrinsic
   - **Thesis statement**: Ch.6 says "overlap 0.393–0.714 on three datasets"; cites only three, not all analysis
   - **Action**: Verify Ch.6 does not over-generalize to unseen datasets

4. **Paper F Boundaries**:
   - **Finding**: SHAP ranking stable across 16 tabular datasets (Spearman ρ 0.67 for Gap, 0.88 for Stability)
   - **Scope**: 16 specific datasets; fixed evaluation protocol
   - **Thesis risk**: Wording must distinguish "these 16 under this protocol" from "all tabular data"
   - **Status**: Ch.6 uses "16 conjuntos de datos" and "protocolo fijo" – needs re-read to confirm generalization is bounded

5. **Prior-Publication Policy Uncertainty**:
   - Papers B, C, D, E are under review; F accepted but not published
   - Thesis contains their results (via Ch.6)
   - Venues' prior-publication policies not yet confirmed
   - **Action**: Author confirms each venue allows pre-deposit of thesis with their submitted results

6. **Inter-Judge Reliability Post-Hoc Controls**:
   - **New finding**: Masking condition did not hide label effectively (control added to verify)
   - **Implication**: Primary ICC(1,1) = 0.321–0.601 may reflect label bias, not judge quality
   - **Thesis update**: Ch.6 notes the issue; Ch.5 retroactively declares "primary condition" and points to clean condition
   - **Risk**: Readers may misread Ch.5 as changed; it was not (control results go in Ch.6 only)
   - **Status**: Sweep log 2026-10-12 says "consistent after edit" but requires re-read given the sensitive interpretation

7. **Anchors & DiCE Format Issue**:
   - **Discovery**: Anchors and DiCE scored in incorrect format (no thresholds/directions)
   - **Implication**: Paper C inter-judge analysis of those two methods is invalid
   - **Thesis scope**: Ch.5 reports all four methods; Ch.6 controls restrict follow-up to SHAP/LIME only
   - **Text update needed**: Ch.5 should note that Anchors/DiCE reliability analysis is exploratory due to format; defer full evaluation
   - **Status**: Not yet updated in thesis; added to tutor's record (tesis_cambios_para_tutor_2026-10-12.md, "Dos precisiones")

---

## Operational Vulnerabilities

### High Priority (resolve before deposit):

1. **Unswept Coverage** (7 files):
   - Run: `python scripts/pubs/check_equations.py --coverage-report` per file
   - Triage each finding: register, retire, or mark `[[unbacked]]`
   - Expected time: 2–3 hours total
   - **Why critical**: Verifier will fail if any unregistered number is found in covered sections

2. **Scope Wording** (manual):
   - Re-read Ch.4 conclusion: Confirm LIME instability is scoped to "Adult dataset, this configuration"
   - Re-read Ch.6, Paper D section: Confirm German Credit non-reproduction is noted
   - Re-read Ch.6, Paper E section: Confirm overlap values are scoped to "three datasets"
   - Re-read Ch.6, Paper F section: Confirm ranking stability is "16 datasets, fixed protocol"
   - Expected time: 1–2 hours
   - **Why critical**: Examiners will probe generalization boundaries; vague wording invites questions

3. **Ch.5 Anchors/DiCE Disclaimer** (editorial):
   - Add a note to Ch.5 inter-judge section: "Anchors and DiCE results are exploratory due to format issues; see Ch.6 for details"
   - Expected time: 15 min
   - **Why critical**: Prevents misreading of exploratory results as confirmed

### Medium Priority (resolve before viva):

4. **Figure Sample Audit** (visual):
   - Spot-check 10–15 figures: Verify caption matches figure data, citation exists in text
   - Sample: 5 from Ch.4, 2 from Ch.6, 1 from each of Ch.1–3, 5, 7
   - Expected time: 1–2 hours
   - **Why**: Prior audits found mismatches (e.g., cost scales inverted, mean/median labels wrong)

5. **Study Nomenclature Grep** (automated):
   - Confirm no "Estudio A", "Estudio B", "Estudio C" appear (should be functional names)
   - Confirm anchors `sec-estudio-*`, `sec-exp4-fiabilidad` exist and are not moved
   - Expected time: 15 min
   - **Why**: ADR-0012/0023 compliance

### Low Priority (nice-to-have):

6. **Retired Value Scan** (grep):
   - Confirm values in `[[retired]]` section of `pub/claim_registry.toml` do not reappear
   - Expected time: 10 min
   - **Why**: Regression prevention (RCA-001)

---

## Specific Checks: What to Look For

### Ch.1 (Marco Teórico):
- Concept map added; verify figure caption and citation
- Scan for unregistered percentages or counts (e.g., "X papers in literature")
- Expected claims: ~5–10 (mostly structural, not numeric)

### Ch.2 (Fundamentos):
- 8 conceptual diagrams added (illustrative, from book chapter)
- Scan for unregistered XAI method descriptions or definitions
- Verify no numeric examples are used without registration
- Expected claims: ~0 numeric (mostly definitions)

### Ch.3 (Diseño Experimental):
- **Coverage gap**: FOM-7 protocol numbers, EXP4 sample sizes, ICC thresholds
- Scan for: "N = ...", "α = ...", "ICC > ...", "p < ..."
- **High-risk items**: Population sizes, decision thresholds, statistical parameters
- Expected claims: ~20–30 (mostly structural parameters)

### Ch.4 (Resultados):
- **Already swept** (2026-08-23): 138 claims verified
- Recheck sample: 2026-10-12 regeneration found all colors match, all values match
- Confidence: **High**

### Ch.5 (Taxonomía):
- **Coverage gap**: Taxonomy axis definitions, ICC(1,1) thresholds
- **High-risk items**: "ICC(1,1) = 0.321–0.601", "three dimensions", "Anchors and DiCE exploratory"
- Scan for unregistered ICC values or disagreement thresholds
- Expected claims: ~25–35 (mixed numeric and structural)

### Ch.6 (Estudios de Seguimiento):
- **Coverage gap but tight scope**: 79 claims registered in `pub/thesis_followup_claims.toml`
- **High-risk wording**:
  - Paper D: "SHAP d_z = –1.36 on misclassified instances; external check did not reproduce"
  - Paper E: "Overlap 0.393–0.714 on [three datasets]"
  - Paper F: "Method rankings preserved on 16 datasets under fixed protocol"
  - Paper C: "Post-hoc controls; Anchors/DiCE restricted to exploratory role"
- Expected claims: 79 (all in registry)

### Ch.7 (Conclusiones):
- **Coverage gap**: Synthesis of all findings; new section on follow-up contributions
- Scan for: Overgeneralizations of follow-up results, scope drift from H1–3/P1–2
- Expected claims: ~15–25 (mostly conclusions, not new data)

### Appendices:
- **Coverage gap**: Supplementary tables, protocol appendices
- Scan for: Table values, parameter tables, code listings (should not have numeric examples)
- Expected claims: ~20–40 (mostly structural)

---

## Risk Matrix: Likelihood × Impact

| Risk | Likelihood | Impact | Effort to Fix | Recommended Action |
|---|---|---|---|---|
| Unregistered claim in unswept file fails verifier | **High** | Blocks deposit | 1 hr per claim | Sweep all 7 files before publication |
| Scope wording ambiguous at viva | **Medium** | Examiners' challenge; not defect | 2 hrs | Reword 3–5 key passages before defense |
| Anchors/DiCE format issue misread as confirmed | **Medium** | Questions about inter-judge analysis | 30 min | Add disclaimer to Ch.5 |
| Figure regeneration produces new number | **Low** | Artifact mismatch | 1 hr per figure | Re-run generators; diff against prior |
| Prior-publication conflict with venue | **Medium** | Journal rejection; delays deposit | 2 hrs (author task) | Confirm policies before deposit |
| Retired value reappears silently | **Low** | Verifier catches it | 1 min | Run grep scan |
| Study nomenclature leaked (letter names) | **Low** | ADR violation | 30 min | Grep `sec-estudio-[a-z]` |

---

## Recommended Sequence

### For Immediate Readiness (Next 48 hours):
1. **Run verifiers** (5 min):
   ```bash
   python scripts/pubs/verify_claims.py
   python scripts/pubs/verify_sync.py
   python scripts/pubs/verify_exp4_reconstruction.py
   ```
   - If all pass: Proceed to sweeps
   - If any fail: Incident response (fix + RCA)

2. **Sweep unswept files** (2–3 hours):
   ```bash
   for file in thesis/ch{1,2,3,5,6,7}.qmd thesis/apendices.qmd; do
     python scripts/pubs/check_equations.py --coverage-report --file "$file"
   done
   ```
   - Triage each finding
   - Register new claims if warranted
   - Re-run verifier until pass

3. **Reword scope passages** (1–2 hours):
   - Ch.4 conclusion: Confirm "this configuration, Adult"
   - Ch.6, Paper D: Confirm "primary benchmark, German Credit non-reproduction"
   - Ch.6, Paper E: Confirm "three datasets"
   - Ch.6, Paper F: Confirm "16 datasets, fixed protocol"

4. **Add Ch.5 Anchors/DiCE disclaimer** (15 min):
   - Single paragraph noting format issue, deferral to Ch.6

### For Defense Readiness (1 week before viva):
5. **Figure sample audit** (1–2 hours):
   - Spot-check 10–15 figures for caption–data match and in-text citation

6. **Study nomenclature grep** (15 min):
   - Confirm no letter-based study names

7. **Retired value scan** (10 min):
   - Grep `[[retired]]` values to ensure none reappear

### For Deposit:
8. **Author confirms prior-publication policies** (2 hours):
   - Query C&I (Paper B), Tecnología en Marcha (C, D), AAIR (E) on prior-publication
   - Confirm thesis can be deposited before journal decisions

---

## Success Indicators

By end of execution, these should be true:

✅ All verifiers pass (`verify_claims.py`, `verify_sync.py`, `verify_exp4_reconstruction.py`)  
✅ Zero unregistered numeric claims in covered files  
✅ Top-level statements sweep (rows 1–16) reconfirmed as consistent  
✅ Scope qualifiers present and unambiguous in Ch.4–7  
✅ All 29 figures, 45 tables, 19 equations cited in text  
✅ Study names are functional (no letters)  
✅ Prior-publication policies confirmed  
✅ Candidate can defend every table, figure, equation within 2 minutes of its source

---

## Open Questions for Author

1. **Priority Order**: Which tasks from the plan should be executed first? (Recommended: Tasks 1 → 2 → 3 → 4 in sequence)
2. **Mode**: Should the developer execute all 4 tasks in parallel, or sequentially? (Recommended: Sequential, as tasks build on each other)
3. **Scope**: Should Category D (prior-publication conflict detection) be part of this plan, or handled separately? (Recommended: Noted as author responsibility, not in developer scope)
4. **Timeline**: Should this be completed before or after journal decisions on Papers B–F? (Recommended: Independently; deposit can wait for decisions, but thesis should be ready)

---

**Prepared by**: Architect (Claude), 2026-11-23  
**Next Step**: Author reviews plan and confirms priorities → Transition to EXECUTION mode (Developer role) → Task queue generation
