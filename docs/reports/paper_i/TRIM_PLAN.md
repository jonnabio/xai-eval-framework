# Paper I: Plan to Reduce the AIP Manuscript to 14 Pages

**Status:** plan, written 2026-12-31 by Claude (Architect). **Approved by the author on 2026-12-31:**
all recommendations accepted; Gemini does the work in two phases (Sec. 3, "Recorded decisions").
**Request:** the author, 2026-12-31: reduce the paper to 14 pages.
**Base:** `main` at `3d91195d7` (draft of PR #237, claims registered in PR #241).
**Lane:** `paper-i`. These instructions are subordinate to `AGENTS.md`, `.aceconfig`,
`docs/rca/regression-guards.yaml`, ADR-0025, `ANALYSIS_PLAN.md`, `DRAFT_INSTRUCTIONS.md` and
`REVIEW_FIXES_INSTRUCTIONS.md`. All their rules still apply: no new analysis, no change to a
hypothesis, test or verdict, no typed numbers, no posting to arXiv, Zenodo or the journal.

---

## 1. Where the 20 pages go now

Measured on `submission/paper_i_aip.pdf` (LibreOffice render of the AIP DOCX, 20 pages) and on
`manuscript/paper_i_resolved.md`. About 480 words of running text fill one page.

| Part | Pages (approx.) | Words now | Floats |
| --- | --- | --- | --- |
| Title, abstract, keywords, declarations | 1.6 | 300 (abstract) + 259 (front matter) | - |
| 1 Introduction + 1.1 Related Work | 2.1 | 699 + 279 = 978 | - |
| 2 Methods (2.1 to 2.5) | 5.3 | 271 + 358 + 526 + 792 + 358 = 2,305 | Table 1 |
| 3 Results (3.1 to 3.6) | 6.7 | 183 + 361 + 257 + 404 + 431 + 464 = 2,100 | Tables 2, 3, 4; Figures 1 to 4 |
| 4 Discussion + 5 Conclusion | 2.6 | 178 + 272 + 154 + 303 + 225 = 1,132 | - |
| References (22) | 1.2 | - | - |
| **Total** | **20** (19.5 used) | body 6,703 incl. captions | 4 tables, 4 figures |

The eight captions have 381 words (37 to 57 words each).

**The cut is about 6 pages (30%).** Text cuts alone cannot do it without damage to the methods.
The plan combines (a) moving three secondary floats to a supplement, and (b) a cut of the text to
about 4,200 words, captions included (from 6,703).

---

## 2. Target page budget (14 pages)

| Part | Target pages | Target words | Change |
| --- | --- | --- | --- |
| Front matter | 1.4 | abstract 300 (no change) | Data Availability refers to Table 1 for the OpenML IDs (D3); AI statement shorter if the author agrees (D4) |
| Introduction + Related Work | 1.4 | 650 | Keep every citation (Sec. 4, rule 6) |
| Methods | 3.5 | 1,450 | Table 1 narrower (D2) |
| Results | 4.7 | 1,220 | Table 2, Figures 1 to 3 stay; Tables 3, 4 and Figure 4 go to the supplement (D1) |
| Discussion + Conclusion | 1.6 | 760 | |
| References | 1.2 | - | 22 references, no change |
| **Total** | **13.8** | body about 4,200 incl. captions (120) | 0.2 page margin; shorter captions and narrower figures give more |

Word budgets per section (hard limits; the build reports them, Sec. 6):

| Section | Now | Target | What to cut |
| --- | --- | --- | --- |
| 1 Introduction | 699 | 420 | Background paragraph; keep the gap, the four hypotheses in one sentence each, and the contributions |
| 1.1 Related Work | 279 | 230 | One sentence for each group of works; keep all citations |
| 2.1 Datasets | 271 | 200 | Strata list in one sentence |
| 2.2 Crossed design | 358 | 280 | Keep the design (seeds x bootstraps), the AUC tolerance rule |
| 2.3 Explainers | 526 | 330 | Keep configurations and budgets; pilot details to one sentence with its numbers |
| 2.4 Variance decomposition | 792 | 450 | Keep Equations 1 to 3 and the tests; remove text that restates the equations |
| 2.5 Prespecification, Deviation 1 | 358 | 190 | Keep the date, the plan commit reference, Deviation 1 and its reason; AI disclosure to one sentence that points to the statement |
| 3.1 Run integrity | 183 | 120 | |
| 3.2 H1 | 361 | 280 | Keep Fix 1 (exceptions) |
| 3.3 H2 | 257 | 200 | Keep Fix 1 (H2 datasets) |
| 3.4 H3 and H4 | 404 | 320 | Keep the small LR-reference fix |
| 3.5 Sensitivity | 431 | 180 | Text only, table to S1; keep Fix 2 in full |
| 3.6 Exploratory | 464 | 120 | Two or three sentences, table and figure to S1 |
| 4.1 Synthesis | 178 | 140 | Keep Fix 1 wording |
| 4.2 Comparison | 272 | 170 | Keep Fixes 4 and 5 |
| 4.3 Practical implications | 154 | 120 | Keep Fix 6 |
| 4.4 Limitations | 303 | 220 | Keep every item; shorter sentences |
| 5 Conclusion | 225 | 110 | Do not repeat Results; keep Fix 1 clause |
| Captions (4 remaining) | 195 | 120 | At most 30 words each; details to the text |

---

## 3. Decisions for the author

### Recorded decisions (author, 2026-12-31)

"Accept all recommendations; Gemini does the work in two phases."

| Decision | Recorded answer | What the agent does |
| --- | --- | --- |
| D1 | **(a)** generated supplement S1 | Build `paper_i_supplement_S1.docx` and `.pdf` (Tables S1 to S3, Figure S1). Add one sentence to Data Availability that names S1 and its repository path, and says that S1 goes into the Zenodo release with the raw shards. Do not deposit anything. |
| D2 | **(a)** narrower Table 1 | Table 1: dataset, OpenML ID, stratum (`stratum` of `paper_i_config.toml`), p, k. AUC, spread and tolerance counts go to Table S3; their range goes in one sentence of 3.1, from placeholders. |
| D3 | **approved** | In Data Availability, replace the list of the 16 OpenML IDs with "The OpenML IDs are listed in Table 1." |
| D4 | **no change now** | Do not change the AI statement. The author gives a shorter text later, if any. |
| D5 | **Gemini**, then Claude review | As Sec. 5. |
| D6 | **two phases** | Phase A (Developer) and Phase B (Scientific Editor) in separate sessions and separate commits. |

The D1 and D3 edits are the only approved changes to `front_matter.md`.

### The options as proposed

**D1. Supplement.** AIP says nothing on supplementary files, and an appendix counts in the pages.
- **(a) Recommended:** the build generates `submission/paper_i_supplement_S1.docx` and `.pdf`
  (Table S1 = now Table 3, sensitivity; Table S2 = now Table 4, exploratory; Figure S1 = now
  Figure 4; Table S3 = the AUC columns of Table 1, see D2), from the same claims and generators,
  so no number is typed. It is deposited with the Zenodo release of the raw shards and cited in Data
  Availability; it is also uploaded to AIP as a supplementary file if the submission system
  accepts one.
- (b) No supplement: the sensitivity analysis stays as text only, and the exploratory analyses
  are reduced to two sentences that point to `RESULTS_FULL.md` in the repository.

The prespecified sensitivity analysis stays reported in the main text in both options (verdict for
each hypothesis and Fix 2). Only its table moves.

**D2. Table 1.** (a) Recommended: keep dataset, OpenML ID, stratum, p and k; move the per-family
AUC, spread and tolerance counts to Table S3 and give their range in one sentence of 3.1.
(b) Keep Table 1 as it is (about 0.4 page more).

**D3. Data Availability** lists the 16 OpenML IDs, which Table 1 already prints. Recommended:
replace the list with "The OpenML IDs are listed in Table 1." This is the author's text, so the
agent does not change it without this approval.

**D4. AI statement.** It is 105 words, and the wording is still open with the author. A shorter
version saves about 3 lines. The author words it; the agent does not.

**D5. Who does the work.** Recommended: the Gemini agent, as for the draft and the round-2 fixes,
then a Scientific Advisor review by Claude. Alternative: Claude does it.

**D6. Two phases or one session.** `roles.md` does not allow two roles in one session (Developer
for the supplement build, Scientific Editor for the text). This is still open with the author
from round 2.

---

## 4. Rules for the trim

1. **No result is removed from the paper as a whole.** A number that leaves the main text goes to
   S1 (D1a) or stays derivable from the committed artifacts. No hypothesis verdict changes.
2. **Must stay in the main text:** the verdict of H1 to H4, with the test, n and Holm p; the
   H1 and H2 exceptions (Fix 1); the power-ceiling text (Fix 2); the abstract conclusion (Fix 3);
   Fixes 4 to 6 and the LR-reference fix; Deviation 1; the prespecification date; every
   limitation item; Equations 1 to 3.
3. **Abstract:** no change. It is 300 words, and its numbers are registered.
4. **No typed numbers.** Every number in the text and in S1 comes from a placeholder or a
   generator. New placeholders go in `claims_paper_i.py` and read a committed artifact.
5. **Captions:** at most 30 words. Panel explanations go into the legend of the figure or the
   text. A figure changes only through `figures_paper_i.py`.
6. **References:** keep all 22 cited. If one must go, the build gate must still show 100% DOI and
   at least 80% from 2024 or later (`.aceconfig`).
7. **Cross-references** stay symbolic (`<<ref:...>>`); a moved float gets its own S-numbering in
   the supplement and the main text refers to it as "Table S1" through a placeholder, never typed.
8. **Impersonal style**, APA 7, no first person (build gate).
9. **Front matter:** only the D1 and D3 edits recorded in Sec. 3. No other edit.

---

## 5. Order of work

**Phase A, Developer (only if D1a):**
1. Branch `paper/i-trim` from `main`; claim the lane.
2. `build_paper_i.py`: generate `paper_i_supplement_S1.docx` and `.pdf` from a new source block
   (or a second source file `manuscript/paper_i_supplement_source.md`), with the same placeholder
   resolution, table generators and figure generator; S-numbering for tables and figures; write
   its resolved Markdown `manuscript/paper_i_supplement_resolved.md`.
3. If D2a: split `table1_datasets` into the main table and Table S3 in `tables_paper_i.py`.
4. Add a page gate to the build: report AIP DOCX pages and words per section against Sec. 2;
   fail if the DOCX has more than 14 pages.
5. Build, run the gates (Sec. 6), commit: `build(paper-i): Developer - supplement S1 and page gate`.

**Phase B, Scientific Editor:**
1. Move Tables 3, 4 and Figure 4 (and the AUC columns if D2a) to the supplement source.
2. Cut each section to its budget in Sec. 2, in this order: Methods, Results, Discussion,
   Introduction, Conclusion. Build after each section.
3. Shorten the captions.
4. Build until the AIP DOCX has 14 pages or fewer. If it does not, **STOP** and report the page
   count and the three largest remaining sections; do not cut a "must stay" item.
5. Commit: `docs(paper-i): Scientific Editor - trim to 14 pages`.

**Phase C, claim registration (Claude, shared files):**
CI runs `register_paper_i.py --check` on every PR, so the trim PR is red until the registry is
regenerated. As in PR #181 (Paper H), Claude opens the PR from a `pubs/paper-i-trim-claims` branch
that carries the lane commits plus one shared-only commit:
1. `register_paper_i.py`: also read the supplement source and its resolved Markdown.
2. Registry: add `paper_i_supplement_resolved.md` to `[coverage]` and `[exclusivity]`;
   regenerate the block.
3. Run all gates; merge in the same session.

**Phase D:** Scientific Advisor review of the trimmed text by Claude: every "must stay" item,
every verdict, no claim that the evidence now in S1 no longer supports in the main text.

---

## 6. Gates

| Check | Pass |
| --- | --- |
| `.venv\Scripts\python.exe docs/reports/paper_i/scripts/build_paper_i.py` | exit 0, all build gates |
| AIP DOCX pages (LibreOffice render) | **14 or fewer** |
| Words per section | within Sec. 2 (report any excess) |
| Abstract | unchanged, 300 words, 5 parts, 0 citations |
| References | 22 cited (or gate of rule 6), 100% DOI, at least 80% from 2024 or later |
| `.venv\Scripts\python.exe -m pytest tests/analysis/test_paper_i_*.py -q` | all pass |
| `python scripts/pubs/register_paper_i.py --check` | exit 0 (after Phase C) |
| `python scripts/pubs/verify_claims.py`, `verify_sync.py`, `verify_exp4_reconstruction.py` | exit 0 |
| `python scripts/pubs/check_lane.py --staged` before each commit | exit 0 |
| `grep -n "PROPOSAL" docs/reports/paper_i/manuscript/paper_i_resolved.md` | no match |

Do not commit rebuilt figure PDFs that change only in metadata.

---

## 7. STOP and report (end of Phase B)

Push the branch, release the lane, and stop. Do not merge. Report in plain words:

1. The page count (AIP DOCX and arXiv PDF) and the words per section against Sec. 2.
2. For each "must stay" item of Sec. 4, rule 2: where it is now (section and sentence).
3. What moved to S1, and its page count.
4. The gates you ran, with the command and the result.
5. Anything that you could not do, and why.

---

## Appendix: kickoff messages (two sessions, D6)

**Session 1, Phase A (Developer):**

> You are the build agent for Paper I in `xai-eval-framework`, in the Developer role. Read
> `docs/reports/paper_i/TRIM_PLAN.md` in full, with the decisions the author recorded in its Sec. 3.
> It is subordinate to `AGENTS.md`, `.aceconfig`, ADR-0025, `ANALYSIS_PLAN.md`,
> `DRAFT_INSTRUCTIONS.md` and `REVIEW_FIXES_INSTRUCTIONS.md`. Start on `main`, create
> `paper/i-trim`, claim the lane (`check_lane.py claim --owner gemini-<date>-paper-i-trim-a`), and do
> Phase A of Sec. 5 only: supplement S1, the split of Table 1 (D2a), the page gate. Do not edit
> `paper_i_source.md` or `front_matter.md` in this session. Run the gates of Sec. 6, commit, push,
> release the lane and stop. Report what you changed, the gates with command and result, and the
> page counts. Do not post anything to arXiv, Zenodo or the journal.

**Session 2, Phase B (Scientific Editor), a new session after Phase A:**

> You are the editing agent for Paper I in `xai-eval-framework`, in the Scientific Editor role.
> Read `docs/reports/paper_i/TRIM_PLAN.md` in full, with the decisions the author recorded in its
> Sec. 3. It is subordinate to `AGENTS.md`, `.aceconfig`, ADR-0025, `ANALYSIS_PLAN.md`,
> `DRAFT_INSTRUCTIONS.md` and `REVIEW_FIXES_INSTRUCTIONS.md`. Check out `paper/i-trim` and pull it,
> take `main` into it, claim the lane (`check_lane.py claim --owner gemini-<date>-paper-i-trim-b`),
> and do Phase B of Sec. 5: move the floats to S1, cut each section to its budget in Sec. 2, shorten
> the captions, and make only the D1 and D3 edits to `front_matter.md`. Keep every item of Sec. 4,
> rule 2. Build after each section. Do not change `scripts/` in this session. Commit, push, release
> the lane, do not merge, and report as Sec. 7 says. If the AIP DOCX still has more than 14 pages,
> STOP and report. Do not post anything to arXiv, Zenodo or the journal.
