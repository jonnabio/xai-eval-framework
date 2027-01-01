# Active Context: XAI Evaluation Framework

> **This file holds the current state only. History is in the archive:
> [`docs/context/archive/README.md`](archive/README.md)** (index, one file per day).
> Read the archive when the task needs more than this file gives; when and how is
> rule CTX-3 of [`.ace/standards/context.md`](../../.ace/standards/context.md).
> Limit: 300 lines, checked in CI by `scripts/pubs/check_active_context.py`.

**Last updated:** 2026-12-31, by `claude-2026-12-31-handoff-final`: session end. Paper I registered (PRs #240, #241), trimmed to 13 AIP pages with Supplement S1 and reviewed (PRs #242 to #244), archived as Zenodo 0.20.0, 10.5281/zenodo.25853673, with the 64 shards (PRs #245 to #251). Ready for submission after the arXiv question.

## Current objective

**Paper E: PUBLISHED 2026-12-16** in AAIR, Volume 6 (2026), DOI [10.54569/aair.2067827](https://doi.org/10.54569/aair.2067827); accepted 2026-12-01
after revision 1 (submitted 2026-11-25; editor Remzi Gürfidan). No issue number or page range on
the article page. Nothing to do; never rebuild or edit it. Record: `docs/reports/paper_e/README.md`.

**Paper G** (*Do faithfulness metrics agree?*, lane `paper-g`, *Informática y Sistemas*):
**SUBMITTED 2026-11-17**, submission 8895 (acknowledged the same day). Pre-submission review,
reviewer fixes, declarations and template compliance: PRs #143 and #144. **Revision 1 submitted;
the editor is proceeding to review** (2026-12-14): similarity screening cleared on 2026-12-10 (author,
2026-12-14). Wait for the reviewers. Revision 1 record: PR #173 (merged); PR #174 closed.

**Paper H** (*How Many Samples Are Enough?*, lane `paper-h`, JCSI): **Submitted to JCSI (author report, 2026-12-26), ID 11066.**
The KernelSHAP arm was re-run with `l1_reg=False` (deviation 7), H1-H5 re-analysed, the verdicts
accepted by the author (2026-12-14), the manuscript rewritten and its 225 claims registered: PR #181,
on `main`. Results and verdicts: `docs/reports/paper_h/RESULTS_L1OFF_2026-12-13.md`. Archive: Zenodo 0.18.0,
10.5281/zenodo.25207271 (release `paper-h-jcsi-2026-12-14`). The capped run
stays in the paper as the library-default example. On 2026-12-15 the hypotheses were restated in
plain words with their thresholds and the commit hashes left the body (PRs #189, #190); title kept.
The author completed the final read. PR #201 merged. The editor replied on 2026-12-28 with a
publication timeline (end of Q1 2027 at the earliest, more likely end of Q2); await the reviews.

**Paper I** (*The Model or the Explainer? Sources of Variance in Tabular Feature Attributions*, title decided by the author 2026-12-30; RI-002 / G3, lane `paper-i`): **results in; venue chosen; manuscript trimmed to 13 AIP pages with Supplement S1, registered and archived (Zenodo 0.20.0, 10.5281/zenodo.25853673; PRs #240 to #249, 2026-12-31); not submitted.**
Attribution stability under retraining. Decided by the author on 2026-12-20 (ADR-0025, PR #197):
both retraining factors crossed (model seed; bootstrap of the training data), reported in the
thesis follow-up chapter (proposed name *Estudio de Estabilidad ante el Reentrenamiento*). Venue:
*Acta Informatica Pragensia* (author, 2026-12-30; ADR-0025, point 8). Analysis plan **prespecified on 2026-12-28** (commit `030db449e`, PR #216), explainer budgets
fixed from the pilot. Confirmatory run done (PR #228, 2026-12-30): 64 of 64 parts, H1 to H4
supported; Deviation 1 narrowed the seed check to the plan's rule. No Sakana module (author, 2026-12-21; ADR-0025, point 7). The work is handed to the
Gemini agent through `docs/reports/paper_i/AGENT_BRIEF_GEMINI.md` (work packages WP1 to WP6, stop
points for the author, kickoff message). Plan and brief: PR #198 (branch `paper/i-analysis-plan`).
WP1 literature review merged in PR #203; WP2 code, tests and smoke run in PR #207;
WP3 pilot in PR #212 (`docs/reports/paper_i/PILOT_REPORT.md`). WP6 step 1: PR #230 (merged). Drafting: `DRAFT_INSTRUCTIONS.md` (PR #234). Trim: `TRIM_PLAN.md` (PR #242). See item 13.

**Paper J** (four-axis taxonomy of evaluation metrics, lane `paper-j`, AAIR): **manuscript complete,
not submitted.** The codes of the 45 Quantus/OpenXAI constructs are derived from yes/no questions that a
language model answered, on all four axes (PR #217); no inter-coder agreement was measured, and the paper
says so. AAIR template, named manuscript, blinded copy, title page, letter and form: PRs #218 to #223.
Zenodo 0.19.0, 10.5281/zenodo.25737870. Counts registered (`register_paper_j.py`). See item 14.

**Paper B, revision 1** (C&I 2067810): **SUBMITTED 2026-11-12** after the editor reopened the
step left empty on 2026-11-10. Wait for the decision. The thesis objective below is unchanged.

**Close the thesis.** The tutor's note of 2026-10-12 asks for no change. On the author's
instruction of the same day, every paper is now reflected in the thesis (ADR-0023): a
new Chapter 6, `thesis/estudios-de-seguimiento.qmd`, reports the three later studies
(D, E, F) and the later controls of the inter-judge study (C); the conclusions render
as Chapter 7. No objective, hypothesis or proposition changed. Plan:
`docs/planning/thesis_followup_studies_plan_2026-10-12.md`. Record for the tutor, in
Spanish: `docs/review/tesis_cambios_para_tutor_2026-10-12.md` and `.docx`.

**Reconciliation with Papers A–F, 2026-11-23/24** (PRs #148, #149, #150; RCA-006). Audit and its
dispositions: `docs/review/thesis-papers-reconciliation-audit_2026-11-23.md` (closed). In the
thesis: Paper F's Reviewer A additions in Ch. 6 `sec-seg-transferencia` (in words, the numeric vs
mixed check marked *post hoc*); the mechanism of LIME's instability in Ch. 7 `sec-limitaciones`
(no Paper B revision-1 number); Adult's encoded width 108 (was 103) and "ocho variables
categóricas" (was 13); the EXP2 provenance limits (WP0 F7a–c, F8) disclosed in Ch. 3
(`sec-muestreo`, `sec-cobertura`, `sec-trazabilidad`, `tbl-validity-threats`). No confirmatory
statistic, objective or hypothesis changed. Earlier, PR #141 (2026-11-16, tutor's note) corrected
the DOI of Abdul Kadir et al. (2023) to 10.1109/INES59282.2023.10297629; the duplicate
`kadir2023` entry is now removed.

Since 2026-10-13 the thesis has **29 figures, 45 tables and 19 equations**, each
numbered and cited in the text (`scripts/pubs/check_equations.py`, in CI). What was
added and why: `docs/review/thesis-figure-review_2026-10-13.md`.

**Decided (2026-10-12), by the author and agreed by the tutor (reported by the author):**
a chapter of its own, no new objective, the three study names, the present length. The
record states them as agreed.

Standing task **Task 3 / RCA-001 Phase 2**:

1. Coverage sweep of the thesis: **done 2026-10-12**; every thesis source is under
   `[coverage]`. Not swept: Paper A (published; its file is not under coverage).
2. Not started: emit the registry values as LaTeX macros and Quarto inline values, and
   a CI job that builds every output and fails on undefined references and crossref
   warnings. Detail: archive `2026-09-04.md`, `2026-09-06.md`.

**Rules of the follow-up chapter** (ADR-0023):

- It prints only values registered for the papers. To print another one, add its claim
  id to `pub/thesis_followup_claims.toml` and run
  `python scripts/pubs/register_thesis_followup.py`; CI runs `--check`.
- If a paper is revised and a value changes, that check fails until the chapter prints
  the new value.
- `capitulo-6-conclusiones.qmd` keeps its file name although it renders as Chapter 7.
- New row 15 and 16 of `docs/review/top-level-statement-sweep.md` guard the status of
  the follow-up studies and the table of what they add.

## Publication status

| Paper | Title | Venue | Status | Record |
|---|---|---|---|---|
| **A** | *A framework for rigorous evaluation of model-agnostic explainability methods: multi-metric statistical benchmarking, operational protocol, and reproducibility* | *Revista de Investigación Multidisciplinaria Iberoamericana* (RIMI) | Published | 2026; DOI [10.69850/rimi.vi3.307](https://doi.org/10.69850/rimi.vi3.307) |
| **B** | *When Does SHAP Outperform LIME? Model- and Configuration-Dependent Results from a Paired Tabular Benchmark* | *Computers and Informatics* (C&I, DergiPark) | **Revision 1 submitted 2026-11-12** (2067810; major revision of 2026-11-06) | Revision C-000 – C-056, final check passes; 15 pp, supplement 52 pp; files from `ci_journal/revision_1/build/`. Record: `revision_1/README.md`, "Submission". Submitted 2026-10-21 |
| **C** | *Do LLM Judges Agree on the Quality of Explanations? A Two-Panel Reliability Study* | *Tecnología en Marcha*, AI special issue | Submitted | 2026-10-06 (reported by the author); number not recorded. Fourth draft. Zenodo 0.12.0, [10.5281/zenodo.23165763](https://doi.org/10.5281/zenodo.23165763) |
| **D** | *Are explanations less reliable when the model is wrong? Post-hoc explanation quality on misclassified instances* | *Tecnología en Marcha*, AI special issue | **Submitted 2026-10-03** | Through the author account (date given by the author on 2026-10-22); number not recorded. Zenodo 0.5.0, [10.5281/zenodo.23130014](https://doi.org/10.5281/zenodo.23130014) |
| **E** | *Do Explainers Agree on Which Features Matter? Instance-Level Agreement between SHAP and LIME* | *Advances in Artificial Intelligence Research* (AAIR, DergiPark) | **Published 2026-12-16**, Vol. 6 (2026); accepted 2026-12-01 after revision 1 (submitted 2026-11-25; major revision of 2026-11-24; R1 minor, R2 and R3 major) | DOI [10.54569/aair.2067827](https://doi.org/10.54569/aair.2067827); DergiPark article 2067827. Revision: 21 items, `aair_journal/revision_1/` (manuscript 14 pp, changes marked, response 12 pp, supplement 9 pp); Zenodo 0.16.0, [10.5281/zenodo.24518192](https://doi.org/10.5281/zenodo.24518192). First submitted 2026-10-22. Word edition `docs/reports/paper_e/aair_journal/` (14 pages; intihal.net similarity 1%). Withdrawn from *Computación y Sistemas* (submission 6783 of 2026-10-04) by the author for its queue; withdrawal confirmed by the editor. Record: `aair_journal/AAIR_SUBMISSION.md`. Zenodo 0.8.0, [10.5281/zenodo.23142429](https://doi.org/10.5281/zenodo.23142429) |
| **F** | *How Dataset-Dependent Are Tabular Explainability Benchmarks?* | *Journal of Computer Sciences Institute* | **Accepted by the reviewer; final version submitted 2026-10-25** (editor's request of the same day); to be published in Vol. 41 (2026) | Submitted 2026-10-12; submission 10503; 8 pages. Format corrections sent to the editor 2026-10-13. Zenodo 0.15.0, [10.5281/zenodo.23325483](https://doi.org/10.5281/zenodo.23325483). To be published in Vol. 41 (2026) (author, 2026-11-25). Final files: `herrera-vasquez-final.pdf` (no. 47982) and `.docx` (no. 47981), in `submission/final_2026-10-25/`. Review and what was done: `docs/reports/paper_f/README.md`, sections 9 and 10 |
| **G** | *Do faithfulness metrics agree? Metric-dependent rankings of post-hoc explanations on tabular data* | *Informática y Sistemas* (UTM) | **In review**: revision 1 submitted; editor proceeding to review, similarity screening cleared 2026-12-10 (author, 2026-12-14); first submitted 2026-11-17 (submission 8895) | `docs/reports/paper_g/` (README, `review/BULLETPROOF_REVIEW_2026-11-17.md`); submitted files `submission/paper_g_blind.docx` (16 pp) and `Figure_1..5.png`, from PR #144 (`db0be47da`). Run: PR #123; analysis: #126-#140 |
| **H** | *How Many Samples Are Enough? Compute Budget Against Explanation Quality in Post-Hoc Tabular Explainability* | *Journal of Computer Sciences Institute* | **Submitted 2026-12-26**, JCSI 11066. Editor 2026-12-28: subject to positive reviews, published end of Q1 2027 at the earliest, more likely end of Q2; author confirmed by reply. No review decision | `docs/reports/paper_h/` (RESULTS_L1OFF_2026-12-13, ANALYSIS_PLAN section 6 deviations 1-9; review `review/DEEP_REVISION_2026-12-12.md`); 8 pp; 225 claims registered (RCA-001). Runs: first (capped) `experiments/exp_h/full/`, re-run `experiments/exp_h/l1off/full/` (160 shards, `1d6f458ca`). Zenodo 0.18.0, [10.5281/zenodo.25207271](https://doi.org/10.5281/zenodo.25207271), both runs (0.17.0, 10.5281/zenodo.25124538, holds only the capped run) |
| **I** | *The Model or the Explainer? Sources of Variance in Tabular Feature Attributions* (author, 2026-12-30) | *Acta Informatica Pragensia* (AIP; ADR-0025 point 8) | **Manuscript complete and registered; not submitted.** Draft PR #237 (two reviews); claims registered (PRs #240, #241; 542 claims with S1); trimmed to 14-page limit (`TRIM_PLAN.md`, PR #242; Gemini phases A and B, Claude registration and review, PR #243; wording fixes PR #244): AIP DOCX 13 pp, arXiv PDF 13 pp, Supplement S1 3 pp; abstract unchanged (300 words), 22 references; Zenodo 0.20.0, [10.5281/zenodo.25853673](https://doi.org/10.5281/zenodo.25853673) (release `paper-i-aip-2026-12-31`; code, 64 full-run shards, S1), in Data Availability; author block and declarations set by the author | `docs/reports/paper_i/`; ADR-0025; lane `paper-i`. `RESULTS_FULL.md`, `VENUE_AIP.md`, `OUTLINE.md`, `CLAIMS_INVENTORY.md`, `DRAFT_INSTRUCTIONS.md`, `REVIEW_FIXES_INSTRUCTIONS.md`, `manuscript/`, `submission/`. Raw shards committed (PR #247; author lifted the WP5 size rule, 2026-12-31) and in Zenodo 0.20.0 |
| **J** | *Which evaluation metric answers which question? A four-axis taxonomy of evaluation metrics for post-hoc explanations* | *Advances in Artificial Intelligence Research* (AAIR, DergiPark) | **Manuscript complete, not submitted** (2026-12-29) | `docs/reports/paper_j/`; ADR-0026; lane `paper-j`. Files in `aair/submission/` (12 pp). 40 claims registered (RCA-001). No corpus search. Zenodo 0.19.0, [10.5281/zenodo.25737870](https://doi.org/10.5281/zenodo.25737870) (archived before the DOI was printed in the manuscript) |

- **No submitted paper is rebuilt, edited or re-analysed unless its journal asks for a
  revision.** Record every decision of a journal in this table, in the paper's README and in the
  author's one-line control table, [`PUBLICATION_STATUS.md`](PUBLICATION_STATUS.md).
- The combined Paper B+C was desk-rejected by TMLR (2026-10-02) and by *Inteligencia
  Artificial* (2026-10-04), then split into B and C (ADR-0022). It is not a current
  submission.
- **CIFIE/FOM-7 chapter:** Editorial Revision 1 received 2026-10-23 (editor Dra. Irene Arostegui, 5 comments); fully attended on 2026-10-24 (commit `b40556cc2` on `main`). Built clean in color and B/W (~8,203 words, limit 9,000 words); formal response letter in md/docx/pdf (Option A, single author Jonathan Herrera-Vásquez). Ready for dispatch to the editor. Detail: `publications/book_chapters/2026_cifie_xai_fom7/drafts/v5_revision_1/`.
- Revision routes, known limits of each submitted paper and the Zenodo release route:
  the paper's README and archive `2026-10-12.md` (Paper F), `2026-10-05.md` (C),
  `2026-10-04.md` (B, E), `2026-10-03.md` (D).

## Repository state

- Three machines. **Documentation laptop** (Windows, `C:\Users\jonna\Github`) edits documents;
  **experiment laptop** (Windows, `D:\Github\xai-eval-framework`, Ryzen 5 4600H) is Paper B's
  recorded host; **Linux run host** (`jonnabio-Latitude-5450`, Ubuntu 26.04.1, i5-1335U, 14 GiB)
  is Paper G's only recorded host. On it, `~/xai-eval-framework` is the run clone (branch
  `paper/g-runs`, lock `paper-g-run-host`, never edited by hand) and
  `~/Documents/GitHub/xai-eval-framework` is a documentation clone.
- **Merged branches deleted 2026-12-21 (author):** `paper/b-ci-revision-1`, `paper/g-editor-rev1-2026-12-07`, `paper/g-runs` (run record is on `main`, PR #123) and `thesis/rca-001-phase-2` (PR #167; the thesis lane branches from `main` when it resumes).
- `paper/b-rev1-runs` (raw cohort B2 rows and logs, 6,716 files, about 169 MB; merges cleanly) is
  ahead of `main`, **not merged**, and kept on GitHub only (author, 2026-12-01; protected); the
  analyses it feeds are on `main` (`outputs/analysis/paper_b_rev1/`, `revision_1/results/`).
- **Branches on GitHub (2026-12-31):** `main`, `paper/j-taxonomy`,
  `paper/b-rev1-runs`, `paper/g-runs` (present again; not checked), `pubs/research-ideas-backlog`,
  `pubs/paper-j-author-review` (not recorded before; not checked),
  `pubs/publication-status-table-2026-12-16` and `pubs/h-submission-2026-12-26` (both merged), and
  `claude/compassionate-bell-cdm2q7` (defense storyline of Papers A to J; one planning file, not merged). On the
  other machines: `git fetch --prune`, and do not push an old local copy of a deleted branch.
- **Research ideas:** the full list (RI-001 to RI-020, with G1 to G12) is in
  `docs/planning/paper_ideas_g2_g6_2026-11-13.md`; `docs/planning/research_ideas.md` only points
  to it. The branch `pubs/research-ideas-backlog` is kept on GitHub (author, 2026-11-30) and takes
  `main` before each new edit.
- **Sakana AI Scientist v3** (ADR-0024, PR #162): submodule `tools/sakana`, exploratory use only.
  Setup on the experiment laptop, checked 2026-12-01: Ubuntu (WSL2) has its user, the agent image
  was built on 2026-11-30, `GEMINI_API_KEY` in `tools/sakana/.env` is empty. Any campaign needs
  the author's explicit approval (`AGENTS.md`, rule 10).
- Locks: `paper-g-run-host` in the run clone only (goes stale 12 h after the last publish, by
  design). On the run host the publisher timer still runs (item 8), with the read-only dashboard
  (`paper-g-dashboard` user unit, http://127.0.0.1:8766) until the author closes it.
- Lanes and the paths they own: `scripts/pubs/lanes.toml`.
- The thesis renders to Word with seven chapters and no unresolved reference
  (`thesis/render.ps1`; `thesis/_output/JHerrera_XAI_Tesis_Doctorado.docx` is tracked).

## Open with the author

0. **CIFIE/FOM-7 chapter:** Revision 1 attended; author to dispatch the package
   (`capitulo_cifie_xai_fom7_Revision_1_Atendido.docx`, `_bn.docx`,
   `RESPUESTA_A_REVISORES_REVISION_1.pdf`) to editor Dra. Irene Arostegui.
1. **Paper F:** final version submitted 2026-10-25; wait for the journal (proofs or
   publication, target issue 30 March 2027).
2. Submission numbers of Papers C and D. Paper B (C&I) is 2067810; Paper E (AAIR) is DergiPark article 2067827.
3. The final text of Paper F's comments to the editor (not shown to the session).
4. **The publication licence of the book chapter**: whether it allows the ten figures
   the thesis now shares with it (`fig_d1` to `fig_d4`, `fig_d6` to `fig_d11`). Not
   confirmed by the author; to check before deposit.
5. **Branch protection: set on 2026-12-01.** `main`: pull request and the checks `fragments`,
   `lanes` and `exp4-reconstruction` required, administrators included, no force-push or deletion.
   `paper/b-rev1-runs`: no force-push or deletion. Consequence to accept or change: the claim push
   to `main` of `scripts/managed_runner.ps1` and `.sh` is now refused.
6. **Before deposit:** the prior-publication policy of each journal with a paper under
   review (B at C&I, C, D, F), since the thesis now carries their results, and the licence of
   Paper E, published in AAIR under CC BY-NC 4.0. Paper F's comments to the editor state that
   the thesis is not deposited.
7. The table of contents is refreshed by the author in Word after every render.
8. **Issue #118 and the Linux publisher:** the Paper G publisher still runs on the run host and has
   posted 475 "refused a commit" comments since 2026-11-23 (last seen 2026-12-01). On that host:
   `systemctl --user disable --now paper-g-publish.timer`. Only then close #118: while the timer
   runs, a closed issue makes the publisher open a new one.
9. **Paper G:** submitted 2026-11-17, declarations completed (no funding, no conflicts, the AI
   statement in the author's text), pages checked in Word (archive `2026-11-18.md`). The author
   confirmed on 2026-12-02 that the editor was told the source is public and that the Compilatio
   check (similarity and AI-content limits) was run and passed. The author directed the AI-assisted
   drafting from their own ideas and is responsible for the content. Revision 1 (editor's pre-review
   requests) submitted; in review since 2026-12-14, similarity screening cleared 2026-12-10. At
   acceptance: author block, Zenodo.
10. **Linux run host:** automatic updates were paused for the run (`unattended-upgrades`,
    `apt-daily*.timer` disabled 2026-11-14). No further Paper G run is planned (experimental
    phase complete), so they can be re-enabled (author, sudo):
    `sudo systemctl enable --now unattended-upgrades apt-daily-upgrade.timer apt-daily.timer`.
11. **Tutor record:** the edits of 2026-11-23/24 and the Ch. 5 sentence of 2026-12-01 are now listed
    in `docs/review/tesis_cambios_para_tutor_2026-10-12.md` and `.docx`, with the Resumen/Abstract
    rewording of 2026-12-02 (sweep log 2026-12-02); the author sends it after refreshing the Word
    table of contents of the thesis.
12. **Paper H:** await the JCSI reviews (submission 11066). On 2026-12-28 the editor (M. Zoła) gave the
    publication timeline and asked the author to confirm processing; the author replied and confirmed.
13. **Paper I:** (a) design decisions: **closed** (all proposals accepted,
    2026-12-21); (b) WP1 literature review merged (PR #203); (c) `paper_i_*` code and tests (WP2): merged (PR #207);
    (d) pilot (WP3): done (PR #212); (e) WP4: plan prespecified
    (PR #216); (f) WP5 confirmatory run: merged (PR #228); (g) venue: *Acta Informatica Pragensia*
    (2026-12-30). **(h) WP6 step 1** (rules, build plan, outline, claims list): PR #230, reviewed by Claude and
    fixed by Gemini, merged; title decided (2026-12-30); references final (PR #233). (i) WP6 step 2 draft:
    PR #237 (Gemini), reviewed by Claude 2026-12-31. (j) round-2 fixes (Gemini, from
    `REVIEW_FIXES_INSTRUCTIONS.md`) and Claude re-review: done, PR #237 merged 2026-12-31. **(k) claims registered (PRs #240,
    #241); (l) trim to 14 pages (author's decisions D1 to D6 in `TRIM_PLAN.md` Sec. 3; PRs #242 to #244): done, 13 pp.
    **Open:** (m) the author asks the editor about arXiv before any preprint is posted; (n) Zenodo: done, 0.20.0
    (10.5281/zenodo.25853673) holds the 64 shards and S1; DOI in Data Availability (PRs #245 to #249); (o) AI statement wording kept as is for now (D4); the author may shorten it. Done by
    the Gemini agent from `docs/reports/paper_i/AGENT_BRIEF_GEMINI.md` (PR #198 merged). Also
    for the author: report the fourth follow-up study to the tutor (ADR-0023 was agreed for three), and
    decide whether Papers G and H enter the thesis too (ADR-0025, point 6).
14. **Paper J, before submission (author):** read the manuscript and `inventory/questions/context.csv`;
    similarity report (at most 20%); three suggested reviewers and the date in the cover letter; sign
    the copyright form (never commit the signed copy). (Agent): look again for published versions of the
    six arXiv-only references. **Open:** section 3.5 may mention the author's check of 15 constructs
    (`inventory/questions/SOURCE_CHECK_15.md`) only once the author says whether the sources were opened
    or only the list was read. An independent coder stays optional.

## Active constraints

The full list as it stood, with the reason for each: archive `undated-state-sections.md`
("Active Constraints"). The ones that bind current work:

- **Lanes (ADR-0013, ADR-0021).** Claim before any edit; `main` is never worked on
  directly. A commit never mixes a lane's paths with shared paths (`pub/`,
  `scripts/pubs/`, `docs/rca/`, `docs/context/`, `docs/review/`, `.zenodo.json`,
  `CITATION.cff`, `pubs-sync.yml`). Shared commits go on a `pubs/*` branch and reach
  `main` in the session they are made; lanes then take `main`. Lanes never merge into
  each other.
- **Guards.** RCA-001 to RCA-007 in `docs/rca/regression-guards.yaml`; RCA-006 (EXP2 cohort
  provenance) guards Ch. 3, Ch. 7, the appendices and `WP0_FINDINGS.md`: the EXP2 runner is not
  reused for a new cohort, the width stays 108, the Ch. 3 disclosures stay. Any edit
  to a numeric result: `verify_claims.py`, `verify_sync.py`,
  `verify_exp4_reconstruction.py`. Any rescoped claim in a chapter:
  `docs/review/top-level-statement-sweep.md`.
- **Coverage is a trunk event.** Adding a file to `[coverage]` turns CI red on every
  lane: triage it on a `pubs/*` branch and merge before any lane takes it.
- **Registry.** A number that needs arithmetic over registered values uses the
  `diff:<exprA>|<exprB>` resolver, not `[[unbacked]]`. `pub/claim_registry.toml` is
  CRLF: after a programmatic edit, check for `\r\r\n` and re-parse.
  `pub/fragments/` is generated: never edit or hand-merge it, run
  `scripts/pubs/generate_fragments.py`.
- **Thesis text.** Spanish prose; reports, commits and interaction in English. Study
  names are functional, never letters, and the thesis names no paper (ADR-0012); the
  anchors `#sec-estudio-a`, `#sec-estudio-b`, `#sec-exp4-fiabilidad` are frozen. The
  aggregation level is stated wherever a number could be read at more than one.
- **Thesis title, Resumen and Abstract** are authored in `pub/claims.toml`; the two
  languages mirror each other paragraph for paragraph; any figure they cite is
  registered first.
- **Thesis build.** `thesis/render.ps1`; close the Word file first. Presentation is
  applied after the render by `scripts/enforce_docx_thesis_format.py` (CRLF file) from
  `thesis/cover.txt` and the `.qmd` sources: never type section numbers into headings,
  never hand-format Dedicatoria or Agradecimientos, keep `number-sections: true`. Check
  layout claims in `word/document.xml`, not by a green render. The author ## Latest handoff - 2026-12-31, SESSION END (Paper I: registered, trimmed to 13 pages, reviewed, archived on Zenodo)

Session of 2026-12-31 on `JonaAsusROG` (Claude: Developer for registration and release, Architect for the
trim plan, Scientific Advisor for the review; Gemini: Developer and Scientific Editor phases). The earlier
2026-12-31 handoffs are in `docs/context/archive/2026-12-31.md`.

- **Completed**
  - **Registration:** typed `15,000` replaced by a claim (lane PR #240); `scripts/pubs/register_paper_i.py`,
    `paper_i` resolver in `claim_sources.py`, CI step, `paper_i_resolved.md` under coverage and exclusivity
    (PR #241).
  - **Trim plan** `docs/reports/paper_i/TRIM_PLAN.md` (PR #242); author accepted all recommendations (D1a
    Supplement S1, D2a narrow Table 1, D3, D4 AI statement unchanged, D5 Gemini then Claude, D6 two phases).
  - **Trim (PR #243):** Gemini Phase A `7e5e7819a` (S1 build, page gate, word budgets) and Phase B
    `3014ad628` (text cut, Tables 3-4 and Figure 4 to S1); Gemini did both in one session on the author's
    instruction. Claude Phase C: the script reads S1; `paper_i_supplement_resolved.md` under coverage and
    exclusivity; 542 claims. AIP DOCX 13 pp, arXiv PDF 13 pp, S1 3 pp; abstract unchanged (300 words).
  - **Review (Phase D):** all items that must stay present; 5 wording fixes (causal verbs, lost qualifiers)
    made by Gemini (`2dbbdda31`) and registered (PR #244).
  - **Zenodo:** staging script `docs/reports/paper_i/scripts/stage_zenodo_paper_i.py`, deposit README and
    `zenodo/RELEASE.md` (PRs #245, #246). The author chose the GitHub release route and lifted the WP5 size
    rule: 64 full-run shards committed (PR #247, 254.31 MiB, not LFS), 0.20.0 metadata (PR #248), release
    `paper-i-aip-2026-12-31`, **Zenodo 0.20.0, DOI 10.5281/zenodo.25853673** (published; 1,427.92 MiB; 64
    shards, manifest and S1 inside; two shards downloaded from the record match the manifest). DOI in Data
    Availability with the author-approved sentence (PR #249); context (PR #250); licence line of
    `README_DEPOSIT.md` set to MIT, the record's licence (PR #251).
  - Header "Manuscript for peer review in Acta Informatica Pragensia" is from the official template; kept.
- **Current State**
  - `main` clean; no open PR; locks free. Paper I complete, registered, archived, not submitted
    (`submission/paper_i_aip.docx`, 13 pp; S1 `.docx`/`.pdf`). Papers A to H and J unchanged.
- **Next Steps**
  1. Author: ask the AIP editor about arXiv; then submit Paper I (AIP DOCX + S1). 2. Paper J item 14.
  3. After any Paper I text edit: rebuild, then `python scripts/pubs/register_paper_i.py` on a `pubs/*`
     branch; a new Zenodo version only if code, data or S1 change.
- **Blockers/Issues**
  - 0.20.0 holds the manuscript before the DOI was printed, and its `README_DEPOSIT.md` says CC BY 4.0
    (record licence: MIT; fixed on `main`). The repository is 254 MiB larger for good (shards in history).
  - Claims about Hwang 2026 and Lin 2025 not checked against the papers. Carried over: tutor report for the
    fourth study, ADR-0025 point 6, unmerged `claude/compassionate-bell-cdm2q7`.
- **Notes**
  - Rebuild: `.venv\Scripts\python.exe docs/reports/paper_i/scripts/build_paper_i.py` (page gate 14 AIP
    pages); do not commit figure PDFs or S1 files that change only in metadata.
  - Zenodo DOIs of GitHub releases: `https://zenodo.org/api/records?q=conceptrecid:19297723&all_versions=true`
    (public, no token). A reserved DOI of a manual upload is visible only in the author's account.
  - Kickoff messages for other agents are printed in the chat reply too (author, 2026-12-31).
