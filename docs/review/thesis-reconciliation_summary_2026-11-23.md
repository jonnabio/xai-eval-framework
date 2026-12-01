# Thesis Reconciliation: Executive Summary (1 Page)

> **Superseded, kept as a dated record. Do not execute.** Replaced by the closed audit
> `docs/review/thesis-papers-reconciliation-audit_2026-11-23.md` and PRs #148 to #151.
> Known errors across these five planning files: every thesis chapter was already under coverage;
> Paper E's overlap range is 0.387 to 0.714; SHAP ranks first on 13 of 16 datasets for the
> fidelity gap and 14 of 16 for stability, not 16 of 16; Paper C is submitted, not published;
> `check_equations.py` has no `--coverage-report`; the `sec-estudio-*` anchors are frozen and stay;
> the files were not committed until 2026-12-01.

**Date**: 2026-11-23 | **Status**: PLANNING Mode | **Role**: Architect

---

## Current State

| Aspect | Status | Evidence | Action |
|---|---|---|---|
| **Artifact Traceability** | ✅ Protected | RCA-001; `verify_claims.py` enforced | Verifier run on every push |
| **Top-Level Coherence** | ✅ Verified | Sweep 2026-10-12; rows 1–16 consistent | Reconfirm before viva |
| **Figure Coverage** | ✅ Complete | 29 figures, 45 tables, 19 equations; all numbered/cited | Sample audit recommended |
| **Ch.1–4 Numerical Claims** | ⚠️ Partial | Ch.4 swept (138 claims); Ch.1–3 unswept (~50–60 expected) | Sweep priority: HIGH |
| **Ch.5–7 Numerical Claims** | ⚠️ Partial | 79 claims registered for Ch.6; Ch.5 & 7 unswept (~30–50 expected) | Sweep priority: MEDIUM |
| **Scope Wording** | ⚠️ Manual | Key passages need re-read for generalization bounds | Reword 3–5 key sections |
| **Prior-Publication Risk** | ⚠️ Pending | Papers B–F under review; thesis contains their results | Author confirms venue policies |

---

## Papers A–F: Thesis Integration Map

```
Paper A (Published, RIMI)
├─ Ch.1: Framework overview
├─ Ch.2: Conceptual diagrams (8 figures)
└─ Ch.4: Baseline results (EXP1, EXP2)

Paper B (Revision 1, C&I 2026-11-12)
├─ Ch.4: Paired SHAP–LIME benchmark
└─ Ch.5: Inter-method comparison

Paper C (Submitted, Tecnología 2026-10-06)
├─ Ch.5: Inter-judge reliability (ICC 0.321–0.601)
└─ Ch.6: Post-hoc controls on masking, format issues

Paper D (Submitted, Tecnología 2026-10-03)
└─ Ch.6: Stability under misclassification (d_z –1.36)

Paper E (Submitted, AAIR 2026-10-22)
└─ Ch.6: SHAP–LIME agreement (Jaccard 0.393–0.714)

Paper F (Accepted, JCSI 2026-10-25, pub 2027-03-30)
└─ Ch.6: Cross-dataset transfer (Spearman ρ 0.67–0.88)
```

---

## 4 Tasks: What Needs to be Done

| # | Task | Owner | Time | Deliverable |
|---|---|---|---|---|
| **1** | Audit thesis–paper coverage map | Scientific Advisor | 3–4 hrs | Mapping matrix; orphan check |
| **2** | Reconcile major findings with dissertation | Data Scientist / Editor | 6–8 hrs | Consistency report; verifier output |
| **3** | Determine & revise high-priority sections | Scientific Editor | 4–6 hrs | Prioritized revision list (Categories A–D) |
| **4** | Update issue register & verify consistency | QA Engineer | 2–3 hrs | Issue registry (if defects found); verification checklist |

**Total**: 15–21 hours (no defects); 21–37 hours (with RCAs)

---

## Critical Vulnerabilities (Resolve Before Deposit)

### Category A: Automated, Highest Confidence
- **Unswept files**: Ch.1, 2, 3, 5, 6, 7, appendices (7 files)
- **Expected yield**: 10–15 unregistered items
- **Fix time**: 2–3 hours total
- **Trigger**: `verify_claims.py` will fail if any unregistered number is found

### Category B: Editorial, High Confidence
- **Abstracts**: Re-read against Ch.1–7 (Resumen/Abstract in `pub/claims.toml`)
- **Top-level statements**: Reconfirm rows 1–16 (objectives, hypotheses, propositions)
- **Study names**: Grep for letter-based names (ADR-0012, ADR-0023 compliance)
- **Fix time**: 1–2 hours total

### Category C: Semantic Drift, Requires Domain Expertise
- **Scope qualifiers**: "Primary benchmark", "16 datasets, fixed protocol", "external check non-reproduction"
- **High-risk items**: SHAP stability drop under misclassification; Anchors/DiCE format issue; ICC non-confirmation
- **Fix time**: 1–2 hours (reword key passages)

### Category D: Publication Conflict (Author Task)
- **Prior-publication policies**: Venues with Papers B–F under review
- **Zenodo timing**: Confirm publication licence compatibility with book chapter
- **Fix time**: 2 hours (author inquiry); may extend deposit timeline

---

## Success Criteria at End of Plan

✅ All 2,083 claims verified against artifacts  
✅ Resumen and Abstract wired to fragments  
✅ All 29 figures, 45 tables, 19 equations numbered and cited  
✅ Zero unregistered numeric claims in covered sections  
✅ Top-level statements coherent with body  
✅ All papers A–F reconciled with chapters; no orphans  
✅ Scope limitations clearly stated and bounded  
✅ Candidate can defend every table, figure, equation within 2 minutes of source  

---

## Verifier Checklist (CI)

```bash
# Must all pass:
python scripts/pubs/verify_claims.py          # Artifact traceability
python scripts/pubs/verify_sync.py            # Fragment consistency
python scripts/pubs/verify_exp4_reconstruction.py  # EXP4 sources
pytest tests/analysis/test_*.py -v            # Regression tests
```

---

## Recommended Next Steps

**Immediate (this week)**:
1. Run verifiers → Fix any failures (incident response if needed)
2. Sweep unswept files → Triage findings → Register or retire claims
3. Reword scope passages in Ch.4–7 → Reconfirm top-level statements

**Before Viva**:
4. Figure sample audit → Verify caption–data match and citations
5. Study nomenclature grep → Confirm no letter-based names
6. Retired value scan → Ensure no regression

**Before Deposit**:
7. Author confirms prior-publication policies
8. Render thesis to Word → Verify all crossrefs resolved

---

**Documents Prepared**:
1. `docs/planning/thesis_reconciliation_plan_2026-11-23.md` (16 KB, full plan)
2. `docs/review/thesis-reconciliation_analysis_2026-11-23.md` (17 KB, detailed context & findings)
3. `docs/review/thesis-reconciliation_summary_2026-11-23.md` (this file, 1-pager)

**Ready for**: PLANNING → EXECUTION mode transition (developer role); author sign-off on task prioritization.
