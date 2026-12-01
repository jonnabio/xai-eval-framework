# Quick Reference: Thesis Reconciliation Tasks

> **Superseded, kept as a dated record. Do not execute.** Replaced by the closed audit
> `docs/review/thesis-papers-reconciliation-audit_2026-11-23.md` and PRs #148 to #151.
> Known errors across these five planning files: every thesis chapter was already under coverage;
> Paper E's overlap range is 0.387 to 0.714; SHAP ranks first on 13 of 16 datasets for the
> fidelity gap and 14 of 16 for stability, not 16 of 16; Paper C is submitted, not published;
> `check_equations.py` has no `--coverage-report`; the `sec-estudio-*` anchors are frozen and stay;
> the files were not committed until 2026-12-01.

**Print this or keep it open while executing.**

---

## Task 1: Audit Thesis–Paper Coverage Map (3–4 hrs)

**What**: Verify every result in thesis is traced to papers A–F  
**Owner**: Scientific Advisor

### Checklist
- [ ] Extract all numeric results from each chapter
- [ ] Cross-reference against `pub/claim_registry.toml` (2,083 claims)
- [ ] Cross-reference against paper submission records (see table below)
- [ ] Identify any orphaned results (numbers not from any paper)
- [ ] Check all study names (must be functional, never letters per ADR-0012)

### Paper Status Reference
| Paper | Status | Submission | Venue | Chapters | Notes |
|---|---|---|---|---|---|
| A | Published | 2026 (RIMI) | RIMI | 1, 2, 4 | DOI [10.69850/rimi.vi3.307](https://doi.org/10.69850/rimi.vi3.307) |
| B | Rev 1 Submitted | 2026-11-12 | C&I 2067810 | 4, 5 | DergiPark |
| C | Submitted | 2026-10-06 | Tecnología | 5, 6 | AI issue |
| D | Submitted | 2026-10-03 | Tecnología | 6 | AI issue |
| E | Submitted | 2026-10-22 | AAIR | 6 | DergiPark |
| F | Accepted | 2026-10-25 | JCSI 10503 | 6 | Pub target 2027-03 |

### Success
✅ Mapping complete: Paper → Chapters  
✅ Zero orphaned results  
✅ All study names verified

---

## Task 2: Reconcile Major Findings (6–8 hrs)

**What**: Verify thesis numbers match paper sources  
**Owner**: Data Scientist / Scientific Editor

### Run These Commands
```bash
# Automated checks (must all pass):
python scripts/pubs/verify_claims.py
python scripts/pubs/verify_sync.py
python scripts/pubs/verify_exp4_reconstruction.py
pytest tests/analysis/test_*.py -v
```

### Key Results to Check
| Finding | Paper | Paper Value | Thesis Location | Expected Match |
|---|---|---|---|---|
| Fidelity (d_z) | A, B | 4.82 | Ch.4 | ✅ Exact |
| Stability (d_z) | A, B | 3.00 | Ch.4 | ✅ Exact |
| ICC(1,1) range | C | 0.321–0.601 | Ch.5, 6 | ✅ Exact |
| Stability drop (misclass) | D | –1.36 | Ch.6 | ✅ Exact |
| Jaccard overlap | E | 0.393–0.714 | Ch.6 | ✅ Exact |
| Transfer Spearman ρ | F | 0.67–0.88 | Ch.6 | ✅ Exact |

### Scope Checks
- [ ] Ch.4: LIME instability scoped to "Adult, this configuration"
- [ ] Ch.6, Paper D: German Credit non-reproduction noted
- [ ] Ch.6, Paper E: Overlap scoped to "three datasets"
- [ ] Ch.6, Paper F: Rankings scoped to "16 datasets, fixed protocol"
- [ ] Ch.5: Anchors/DiCE noted as exploratory (format issue)

### Success
✅ All verifiers pass  
✅ Zero mismatches (numbers match papers)  
✅ Scope statements clear and present

---

## Task 3: Determine & Revise High-Priority Sections (4–6 hrs)

**What**: Find and fix unregistered claims and scope drift  
**Owner**: Scientific Editor

### Category A: Automated Coverage Gaps
Run for each file: Ch.1, 2, 3, 5, 6, 7, appendices
```bash
python scripts/pubs/check_equations.py --coverage-report --file "thesis/ch1.qmd"
# Repeat for each file
```

**For each finding**:
1. Is it a numeric result? → Register in `pub/claim_registry.toml`
2. Is it a retired value? → Keep retired
3. Is it structural/non-numeric? → Mark `[[unbacked]]`

### Category B: Scope Wording
Reword these sections (1–2 hrs total):
- [ ] Ch.4 conclusion: Confirm "Adult dataset, this configuration"
- [ ] Ch.6 Paper D: Confirm "primary benchmark, external validation did not reproduce"
- [ ] Ch.6 Paper E: Confirm "three tabular datasets"
- [ ] Ch.6 Paper F: Confirm "16 datasets under fixed evaluation protocol"

### Category C: Ch.5 Anchors/DiCE
Add this disclaimer (~100 words):
```
Anchors and DiCE results in this section are exploratory due to format 
issues discovered in post-hoc controls (see Chapter 6 for details). 
The inter-judge reliability analysis for these methods remains limited 
to calibration purposes until format concerns are resolved.
```

### Category D: Prior-Publication Risk
✋ **Author task**: Query venues on prior-publication policies  
- C&I (Paper B under review)
- Tecnología en Marcha (Papers C, D under review)
- AAIR (Paper E under review)

### Success
✅ No new findings from coverage sweep (or all triaged)  
✅ Scope passages reworded and clear  
✅ Ch.5 Anchors/DiCE disclaimer added  
✅ Prior-publication policies confirmed

---

## Task 4: Update Issue Register & Verify (2–3 hrs)

**What**: Create final verification checklist; sign off on consistency  
**Owner**: QA Engineer

### Create Issue Registry (if defects found)
```markdown
# Issue Register: Thesis Reconciliation – 2026-11-23

| ID | File | Type | Severity | Status | Action |
|---|---|---|---|---|---|
| TR-001 | thesis/ch3.qmd | Unregistered | Medium | Fixed | Registered as paper_a.exp1.n_runs |
| ... | ... | ... | ... | ... | ... |
```

### Manual Verification Checklist
- [ ] Run `verify_claims.py` → All 2,083 claims pass
- [ ] Run `verify_sync.py` → Resumen/Abstract wired to fragments
- [ ] Run `verify_exp4_reconstruction.py` → EXP4 sources intact
- [ ] Top-level statements sweep (rows 1–16) → Consistent
- [ ] Figure sample audit (10–15 figures):
  - [ ] 5 figures from Ch.4: Caption matches data, in-text citation exists
  - [ ] 2 figures from Ch.6: Caption matches data, in-text citation exists
  - [ ] 1 figure each from Ch.1–3, 5, 7: Caption matches, citation exists
- [ ] Study nomenclature: Grep `sec-estudio-[a-z]` → Zero matches
- [ ] Retired values scan: Grep `[[retired]]` values → None reappear

### Sign-Off
✅ All verifiers pass  
✅ Issue registry filed (or "No defects found")  
✅ Manual checks complete  
✅ Thesis ready for viva and deposit

---

## Common Commands Cheat Sheet

```bash
# Verify artifact traceability
python scripts/pubs/verify_claims.py

# Verify fragment consistency
python scripts/pubs/verify_sync.py

# Check coverage (run per file)
python scripts/pubs/check_equations.py --coverage-report --file "thesis/ch4.qmd"

# Grep for scope words (high-risk wording)
grep -rn "estructural\|universal\|siempre\|garantiza\|valida" thesis/*.qmd pub/claims.toml

# Grep for letter-based study names
grep -rn "sec-estudio-[a-z]" thesis/*.qmd

# Grep for retired values (from pub/claim_registry.toml [[retired]] section)
grep -rn "0.607\|0.514\|0.412" thesis/*.qmd docs/reports/

# Render thesis to Word (after all edits)
cd thesis; powershell render.ps1
```

---

## Risk Hotspots

| Hotspot | Why | Check |
|---|---|---|
| Ch.4 cost figures | Prior audit found 2x, 14x, 16x errors | Spot-check 2–3 cost numbers against `outputs/analysis/` |
| Ch.5 ICC values | Exploratory role; masking issue discovered later | Verify text says "exploratory, ICC 0.321–0.601 primary cohort" |
| Ch.6 results | 79 claims registered from papers D, E, F | Run `verify_claims.py` specifically on `thesis/estudios-de-seguimiento.qmd` |
| Resumen/Abstract | Highest-risk (read first); must mirror English/Spanish | Run `verify_sync.py` after any edit |
| Figure colors | Prior audit found SHAP/LIME inverted | Spot-check 1 SHAP figure, 1 LIME figure for color consistency |

---

## Handoff Criteria

**Task 1 → 2**: Coverage map complete; orphan check passed  
**Task 2 → 3**: Verifiers pass; reconciliation report complete  
**Task 3 → 4**: Revisions documented; scope statements reworded  
**Task 4 → Done**: Issue registry filed; all manual checks passed; thesis ready  

---

## Questions?

Refer to:
- **Implementation Plan**: `docs/planning/thesis_reconciliation_plan_2026-11-23.md` (details)
- **Context Analysis**: `docs/review/thesis-reconciliation_analysis_2026-11-23.md` (background)
- **Executive Summary**: `docs/review/thesis-reconciliation_summary_2026-11-23.md` (overview)
- **This Handoff**: `docs/planning/HANDOFF_thesis-reconciliation_2026-11-23.md` (how to proceed)

---

**Estimated Time**: 15–21 hours (no defects); 21–37 hours (with RCAs)  
**Timeline**: 2–3 days execution (depending on parallelism)  
**Success**: Zero verifier failures; thesis defensible and deposit-ready

**Ready? Let's execute! 🚀**
