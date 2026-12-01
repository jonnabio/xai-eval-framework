# Thesis Reconciliation Plan: Papers A–F Integration

> **Superseded, kept as a dated record. Do not execute.** Replaced by the closed audit
> `docs/review/thesis-papers-reconciliation-audit_2026-11-23.md` and PRs #148 to #151.
> Known errors across these five planning files: every thesis chapter was already under coverage;
> Paper E's overlap range is 0.387 to 0.714; SHAP ranks first on 13 of 16 datasets for the
> fidelity gap and 14 of 16 for stability, not 16 of 16; Paper C is submitted, not published;
> `check_equations.py` has no `--coverage-report`; the `sec-estudio-*` anchors are frozen and stay;
> the files were not committed until 2026-12-01.

**Date**: 2026-11-23  
**Mode**: PLANNING (Architect Role)  
**Objective**: Audit thesis reconciliation status for Papers A–F, reconcile major findings with dissertation, determine high-priority revisions, and verify scientific consistency.

---

## Executive Summary

The thesis has undergone significant structural changes since Papers A–F were submitted:
- **Chapter 6 added** (estudios-de-seguimiento): Reports Papers D, E, F follow-up findings with no new objectives or hypotheses
- **Manuscript numbers protected**: RCA-001 guard enforces artifact-to-manuscript traceability via `verify_claims.py`
- **Coverage gap**: Only Chapter 4 is under mechanical coverage sweep; Ch.1, 2, 3, 5, 6, 7, and appendices remain unswept
- **Paper A not in thesis coverage**: Published in RIMI; figures embedded in Chapter 2 conceptual diagrams (illustrative, not analytic)
- **Top-level statements audited**: Objectives, hypotheses, propositions, Resumen, and Abstract verified as coherent as of 2026-10-12

**Current Status**: Defensible but incomplete. Seven files remain unswept for unregistered numbers. Ready for publication with residual verification risk.

---

## Task Breakdown

### Task 1: Audit Thesis–Paper Coverage Map
**Owner**: Scientific Advisor | **Input**: Manuscript status table, thesis chapters  
**Output**: Coverage matrix by chapter and paper  

**What it covers**:
- Which papers (A–F) contribute results to each thesis chapter
- Which chapters depend on which papers' findings  
- Identification of orphaned or under-cited results
- Status of claimed results (submitted, accepted, revision pending)

**Checklist**:
- [ ] Map all results in thesis back to paper source (Paper A: published; B–F: submitted with known submission dates/venues)
- [ ] Identify every numeric claim in each chapter and its registration status
- [ ] Flag results claimed in abstracts/conclusions not yet backed by paper publication (prior-publication conflict)
- [ ] Cross-check study nomenclature (ADR-0012, ADR-0023): functional names, no letters
- [ ] Verify all 29 figures, 45 tables, 19 equations are numbered and cited

**Success Criteria**:
- Complete matrix showing thesis → papers mapping
- Zero orphaned numeric claims
- All study names consistent with ADR-0012/0023

---

### Task 2: Reconcile Major Findings with Dissertation
**Owner**: Data Scientist / AI Expert (review) + Scientific Editor (edit)  
**Input**: Published papers A–F, thesis chapters, claim registry  
**Output**: Reconciliation report with inconsistencies flagged  

**What it covers**:
1. **Fidelity and Stability Findings**:
   - Paper A (baseline): SHAP d_z = 4.82 (fidelity), d_z = 3.00 (stability)
   - Paper B (paired LIME–SHAP): Consistent results on Adult dataset
   - Thesis Ch.4: Replicates the same numbers; now protected by RCA-001

2. **Follow-up Studies**:
   - Paper D (reliability under misclassification): Stability reduced for all explainers when model errs
   - Paper E (inter-explainer agreement): SHAP–LIME overlap 0.393–0.714 depending on dataset
   - Paper F (cross-dataset transfer): Method rankings preserved on 16 datasets; transfer rate Spearman ρ 0.67–0.88
   - **Thesis Ch.6**: Summarizes all four; declares no new objectives or hypotheses

3. **Inter-judge Reliability**:
   - Paper C (primary): ICC(1,1) 0.321–0.601 (exploratory, not confirmatory)
   - **Thesis Ch.5**: Reports same numbers; Ch.6 adds post-hoc controls showing limits of masking

4. **Scope and Validity**:
   - Thesis objective: Explicitly bounds findings to benchmark protocol and dataset(s)
   - Follow-up studies: Extend scope (new datasets, error conditions) but do not change H1–H3, P1, P2
   - Abstracts: Must accurately reflect scope; sweep log confirms 2026-10-12 sweep passed

**Checklist**:
- [ ] Extract all numbers from Ch.4 and verify against `claim_registry.toml` (use `verify_claims.py`)
- [ ] Extract all numbers from Ch.5–6 and verify against registry (scope to `[coverage]` marked files)
- [ ] Run `python scripts/pubs/verify_claims.py` and `verify_sync.py` without failure
- [ ] Check top-level statements sweep log (last 2026-10-12): confirm objectives and hypotheses unchanged
- [ ] Scan for scope-qualifier drift: "estructural", "universal", "siempre", "garantiza", "valida" (Grep list in top-level-statement-sweep.md)
- [ ] Verify Resumen and Abstract cite only registered values from `pub/claims.toml`
- [ ] Cross-reference follow-up chapter results with their papers (D, E, F) to confirm values match submitted versions

**Success Criteria**:
- Zero mismatches between thesis numbers and paper sources
- Zero unregistered numeric claims in covered sections
- All scope qualifiers present and accurate
- Resumen/Abstract cite only 5 registered thesis-level values

---

### Task 3: Determine and Revise High-Priority Sections
**Owner**: Scientific Editor (decisions) + Developer (implementation)  
**Input**: Reconciliation report, unswept file list, verifier output  
**Output**: Prioritized revision list with implementation tasks  

**What it covers**:

**Category A: Mechanical Coverage Gaps** (automated, highest certainty):
- **Files unswept**: Ch.1, 2, 3, 5, 6, 7, appendices (7 files)
- **Action**: Run `python scripts/pubs/check_equations.py --coverage-report` on each
- **Expected yield**: Prior sweep of Ch.4 found 2 defects in one file; 7 files may contain 10–15 unregistered items
- **Timeline**: Each file ~15 min to triage

**Category B: Structural Coherence** (high-confidence, editorial):
1. **Abstracts (Resumen/Abstract in `pub/claims.toml`)**:
   - Last audit 2026-09-02: Rewritten for scope and consistency
   - Follow-up chapter sentence added 2026-10-12 (no new numbers)
   - Action: Re-read against Ch.1–7 and verify no scope drift
   
2. **Top-Level Statements** (objectives, hypotheses, propositions):
   - Last sweep 2026-10-12: Rows 1–16 all consistent
   - No change to objectives or hypotheses
   - Action: 15-min visual sweep of each statement against its linked chapters (map in top-level-statement-sweep.md rows 1–11, 14–16)

3. **Study Nomenclature** (ADR-0012, ADR-0023):
   - Functional names required (not letters)
   - Four follow-up studies added as new rows in table but no paper names
   - Action: Grep `sec-estudio-a`, `sec-estudio-b`, `sec-exp4-fiabilidad` anchors; verify they exist and are stable
   
4. **Figure Consistency** (new: 29 total, 5 in Ch.6, 17 added in other chapters):
   - Every figure must have caption, number, and in-text citation
   - Ch.4 figures: Regenerated 2026-10-12; all colors use unified convention (SHAP=red, LIME=blue, Anchors=green, DiCE=purple)
   - Action: Check Ch.6 figures for captions, citations, color consistency; spot-check a sample of 10+ figures from Ch.1–5, 7

**Category C: Semantic Drift** (requires domain expertise, lower certainty):
1. **Inter-judge Reliability Interpretation**:
   - Thesis reports ICC(1,1) 0.321–0.601 as exploratory (correctly scoped)
   - Two post-hoc discoveries added to Ch.6:
     - Masking condition did not hide label effectively (control added to show the issue)
     - Anchors/DiCE scored in incorrect format (follow-up controls restricted to SHAP/LIME)
   - Action: Verify Ch.5 statements about "judges cannot evaluate explanation correctness" remain true; check Ch.6 control results match Paper C submitted version

2. **Stability Under Misclassification**:
   - Paper D new finding: SHAP stability drops d_z = –1.36 on misclassified instances
   - Thesis original claim (Ch.4): SHAP is universally most stable
   - Interaction: Ch.6 notes external check (German Credit) did not reproduce the SHAP deficit
   - Action: Verify Ch.6 scope statement says "primary benchmark" and "external check did not reproduce"; confirm German Credit is named

3. **Method Rankings Across Datasets**:
   - Paper F: SHAP order preserved on 16/16 datasets for fidelity; Spearman ρ 0.67–0.88 for other metrics
   - Thesis Ch.4: Findings limited to Adult + two-dataset extension (not 16-dataset scale)
   - Ch.6 adds: "Transfer holds for most of 16 datasets under fixed protocol"
   - Action: Confirm Ch.6 says "fixed protocol", not "all datasets" or "general principle"

**Category D: Publication-Conflict Detection** (legal, highest risk):
1. **Prior-Publication Policy Check**:
   - Papers B, C, D, E, F under review or submitted; no prior-publication data yet
   - Thesis contains their results (now that Ch.6 is added)
   - Action (not in this plan, but identified): Author to query each venue's prior-publication policy before thesis deposit
   
2. **Zenodo Timing**:
   - Papers A–F each have Zenodo releases (some pre-submission, some post)
   - Thesis has not been deposited
   - Action (noted in ACTIVE_CONTEXT.md): Author confirms publication licence compatibility of figures shared between thesis and book chapter

---

### Task 4: Update Issue Register and Verify Scientific Consistency
**Owner**: Incident Responder (if defects found) or QA Engineer (validation)  
**Input**: Coverage reports, top-level-statement sweep, verifier output  
**Output**: Updated `docs/review/issue-register_thesis-reconciliation_2026-11-23.md` with findings and RCA assignments  

**What it covers**:

**Verifier Commands** (automated):
```bash
# Run these in order; all must pass for consistency:
python scripts/pubs/verify_claims.py          # Artifact traceability
python scripts/pubs/verify_sync.py            # Fragment consistency (Resumen/Abstract)
python scripts/pubs/verify_exp4_reconstruction.py  # EXP4 sources (if modified)
pytest tests/analysis/test_*.py -v            # Regression tests for guarded files
```

**Manual Checks** (requires domain expertise):
1. **Top-Level Statement Sweep**:
   - Rerun logic from `docs/review/top-level-statement-sweep.md` rows 1–16
   - Special attention to rows 12–13 (Resumen/Abstract) as highest-risk
   - Trigger: If any objective, hypothesis, proposition, scope qualifier or value changed

2. **Figure Caption Consistency**:
   - Every figure must cite its source (artifact/paper/computation)
   - Every figure caption must match the figure's data
   - Check a sample: 5 from Ch.4, 2 from Ch.6, 1 from each other chapter

3. **Study Nomenclature Validation**:
   - Grep for "Estudio A", "Estudio B", "Estudio C" (should be functional names)
   - Confirm anchors `sec-estudio-*` match table row names
   - Confirm ADR-0012 and ADR-0023 decisions preserved

4. **Retired Value Reintroduction**:
   - Run grep for values in `[[retired]]` section of `pub/claim_registry.toml`
   - Confirm none appear in thesis or papers

**Issue Registry Format** (new file, if defects found):
```markdown
# Issue Register: Thesis Reconciliation – 2026-11-23

| Issue ID | File | Line | Type | Severity | Description | RCA | Action |
|---|---|---|---|---|---|---|---|
| TR-001 | thesis/ch4.qmd | 240 | Unregistered | Medium | "SHAP fidelity 0.922" unregistered | To assess | Register in claim_registry.toml |
| ... | ... | ... | ... | ... | ... | ... | ... |
```

**Success Criteria**:
- Zero verifier failures (`verify_claims.py`, `verify_sync.py`)
- Top-level statements sweep rows 1–16 all consistent
- Zero retired values reappear
- If defects found: each has an RCA and regression guard (if high-severity)
- Figure sample audit shows 100% caption–data match

---

## Schedule & Dependencies

| Phase | Task | Owner | Estimated Time | Blocker |
|---|---|---|---|---|
| **Phase 1: Discovery** | Audit thesis–paper coverage map (Task 1) | Scientific Advisor | 3–4 hours | None |
| **Phase 2: Analysis** | Reconcile major findings (Task 2) | Data Scientist + Editor | 6–8 hours | Task 1 complete |
| **Phase 3: Planning** | Determine revisions (Task 3) | Scientific Editor | 4–6 hours | Task 2 complete |
| **Phase 4: Execution** | (If defects found) RCA + fixes | Developer + QA | 2–4 hours/defect | Task 3 findings |
| **Phase 5: Verification** | Update issue register (Task 4) | QA Engineer | 2–3 hours | All tasks complete |

**Total (no major defects)**: 15–21 hours  
**Total (with RCAs for 3–5 defects)**: 21–37 hours

---

## Success Criteria (End-State)

### For Publication Readiness:
1. ✅ All 2,083 claims verified against artifacts (verify_claims.py pass)
2. ✅ Resumen and Abstract wired to fragments (verify_sync.py pass)
3. ✅ All 29 figures, 45 tables, 19 equations numbered and cited (check_equations.py pass)
4. ✅ Top-level statements (objectives, hypotheses, propositions, abstracts) coherent with body (sweep rows 1–16 consistent)
5. ✅ Zero unregistered numeric claims in covered files
6. ✅ All papers A–F reconciled with thesis chapters (mapping complete, no orphans)
7. ✅ Scientific consistency verified (no scope drift, retired values absent, study names stable)

### For Defense Readiness:
- ✅ Candidate can defend every table, figure, equation, and major finding with its source
- ✅ Scope limitations clearly stated in introduction, results, and conclusions
- ✅ Follow-up studies correctly positioned as post-plan explorations that do not change H1–H3, P1, P2
- ✅ Examiners can trace any numerical claim back to its artifact within 2 minutes

---

## Risks & Mitigations

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|---|
| Unregistered claims in unswept files (Ch.1, 2, 3, 5–7) | Verifier failure at deposit | High | Sweep all 7 files before publication; `--coverage-report` on each |
| Scope drift between paper and thesis versions (follow-up studies) | Charge of partial results misrepresentation | Medium | Manual sweep of rows 1–16 and Resumen/Abstract; re-run on each edit |
| Prior-publication conflict (papers B–F still in review) | Journal rejection for reuse of results | Medium | Author queries each venue's policy; delays deposit until decisions received |
| Figure regeneration produces new numbers | Artifact mismatch after last audit | Low | Re-run all figure generators; diff against prior versions |
| Study nomenclature inconsistency (letter names leak in) | ADR violation flagged at viva | Low | Grep for `sec-estudio-[a-z]` pattern; CI can enforce |

---

## Related Documents

- **Top-Level Statement Sweep**: `docs/review/top-level-statement-sweep.md` (rows 1–16, last 2026-10-12)
- **Coverage Status**: `docs/review/readiness-status_thesis_2026-08-28.md` (prior self-review, residual risks identified)
- **Change Record for Tutor**: `docs/review/tesis_cambios_para_tutor_2026-10-12.md` (design decisions, verification)
- **Figure Review**: `docs/review/thesis-figure-review_2026-10-13.md` (22 new figures added, audit findings)
- **RCA-001**: `docs/rca/RCA-001-manuscript-artifact-drift.md` (prevention mechanism: `verify_claims.py`)
- **ADR-0012**: Study nomenclature (functional names, never letters)
- **ADR-0023**: Follow-up chapter design (no new objectives/hypotheses; post-plan exploratory)
- **Claim Registry**: `pub/claim_registry.toml` (2,083 claims, resolvers, sites)
- **Thesis Followup Claims**: `pub/thesis_followup_claims.toml` (79 values printed in Ch.6)

---

## Approval & Handoff

**Mode**: PLANNING → EXECUTION (after sign-off)

**Handoff Checklist**:
- [ ] Architect completes this plan
- [ ] Author confirms priorities (which of Tasks 1–4 to pursue; Category A vs. B vs. C vs. D)
- [ ] Developer claims lane (if lane editing required)
- [ ] Verification gate confirmsplan alignment with `.ace/standards/`

**If defects found during execution**:
- [ ] Incident Responder creates RCA + regression guard (if severity high)
- [ ] QA Engineer validates fix + reruns verifiers
- [ ] Update this plan with new findings + adjusted schedule

---

**Next Step**: Await author decision on task prioritization and execution mode (concurrent tasks 1–4 vs. sequential).
