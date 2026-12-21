# Paper I: brief for the Gemini agent (ACE governance, with Sakana as an optional exploratory module)

**For:** the interactive Gemini agent working in this repository (Antigravity or Gemini CLI).
**From:** the Principal Investigator's session of 2026-12-21.
**Study:** Paper I (RI-002 / G3), attribution stability under retraining.
**Binding sources, in this order:** `AGENTS.md` (through `GEMINI.md`), `.aceconfig`,
`docs/context/ACTIVE_CONTEXT.md`, `docs/rca/regression-guards.yaml`,
[ADR-0025](../../adr/0025-paper-i-retraining-stability.md),
[ANALYSIS_PLAN.md](ANALYSIS_PLAN.md) (draft 1), [ADR-0024](../../adr/0024-sakana-ai-scientist-v3-integration.md).
If this brief and one of those sources disagree, the source wins. Tell the PI about the conflict.

---

## 0. What you are doing, and what you are not

You carry Paper I from an accepted design (plan draft 1) to a **prespecified plan, a pilot and a
confirmatory run**. Everything is under ACE: your work is the confirmatory study.

Sakana AI Scientist v3 is **optional and exploratory**. It may be used only for the separate
exploratory module of Sec. 6, and only after the PI approves that module. No Sakana output enters
the confirmatory analysis, the thesis or a manuscript without independent reproduction under ACE
(`AGENTS.md`, rules 5 to 7).

You do **not**:

- change the research question, the hypotheses H1 to H4, their thresholds or any design value that
  the PI accepted on 2026-12-21 (plan Sec. 2 to 7). If one looks wrong, stop and report it;
- run the pilot, the full run or any Sakana campaign without the PI's explicit approval of that
  exact step (`AGENTS.md`, rule 10);
- print, reuse or re-derive any value of Papers A to H (ADR-0025, point 3);
- write in `thesis/`, `pub/` or another paper's folder;
- reuse the EXP2 runner (`src/experiment/runner.py`; RCA-006);
- commit secrets. `tools/sakana/.env` is never read aloud, printed or committed.

## 1. Start of every session

1. Read `.aceconfig`, `.ace/roles/roles.md`, `docs/context/ACTIVE_CONTEXT.md` (open item 13 is
   Paper I), `docs/rca/regression-guards.yaml`, ADR-0025 and the plan.
2. `git fetch --prune`. Work on a `paper/i-*` branch taken from an up-to-date `main`; never on `main`.
3. Claim the lane: `python scripts/pubs/check_lane.py claim --owner <your-session-id>`. If the claim
   fails, stop and tell the PI.
4. Pick the ACE role for the work package (Sec. 3) and stay in it. Roles are not combined in a
   session (`roles.md`).
5. Follow BMAD for each package: Analyze, Discuss (with the PI where the brief says so), Plan,
   Execute, Verify.

**Lane paths** (`paper-i`): `docs/reports/paper_i/**`, `experiments/exp_i/**`,
`outputs/analysis/paper_i/**`, `docs/planning/paper_i_*`, `scripts/paper_i_*`,
`tests/analysis/test_paper_i_*`. Anything else is shared: `scripts/pubs/`, `pub/`, `docs/context/`,
`docs/review/`, `docs/rca/`, `docs/adr/`, `lanes.toml`. Shared changes go on a separate `pubs/*`
branch, in their own commit, and reach `main` in the same session. Never mix lane and shared paths in
one commit: `check_lane.py --staged` must pass before every commit.

## 2. Current state (2026-12-21)

- Plan **draft 1**, design accepted by the PI on 2026-12-21, **not prespecified**. PR #198
  (`paper/i-analysis-plan`) holds it.
- Accepted design, in brief:
  - Retraining: a 5 × 5 crossed grid of model seeds × bootstrap samples per dataset and family. LR
    gets the bootstrap factor only.
  - Data: the 16 OpenML tables of the Paper F/H pool, split seed `20261220`.
  - Equal accuracy: AUC tolerance 0.01.
  - Explainers: exact TreeSHAP for RF and XGBoost; KernelSHAP (`l1_reg=False`) and LIME for all
    four families, 3 repeats each. Background K = 100, fixed for every retraining.
  - XGBoost: `subsample = colsample_bytree = 0.8`. LIME reference: its training mean.
  - Hypotheses: H1 to H4, with τ = 0.8 for H3.
  - Pilot: budget rule on phoneme and adult. Compute ceiling: 4 days.
- Remaining before prespecification (plan Sec. 10): literature, code, pilot, the prespecified commit.

## 3. Work packages, in order

Each package ends with a commit on the lane, a short report to the PI and a **STOP** where marked.

### WP1. Literature (role: Scientific Advisor, then Scientific Editor)

- Search prior work on explanation variability under retraining, predictive multiplicity, the
  Rashomon set and attributions, and seed or data-resampling effects on SHAP and LIME. Laberge et
  al. (2023), cited in Paper A, is a starting point.
- **Every reference is verified against its source**, and its DOI URL resolves (doi.org, Crossref
  or DataCite). **At least 80% date from 2024 or later** (`.aceconfig`). Never cite from memory.
  An entry you cannot verify is left out and listed as unverified.
- Output: `docs/reports/paper_i/LITERATURE.md` (for each reference: what it shows, how H1 to H4
  differ from it, and its verification record) and `docs/reports/paper_i/references.bib`.
- If the search finds a paper that already answers H1 to H4, **STOP** and report it. It changes the
  novelty claim and is the PI's decision.

### WP2. Code and tests (role: Architect for the plan, then Developer)

- First write `docs/planning/paper_i_implementation_plan.md` (ACE rule: a plan before code) and
  read the code you reuse: `scripts/paper_h_lib.py`, `scripts/paper_h_run.py` (stages
  smoke/pilot/full, shards, heartbeat, commit stamp), `scripts/paper_f_datasets.py`.
- Files: `docs/reports/paper_i/paper_i_config.toml` (every accepted value of the plan, nothing
  else), `scripts/paper_i_lib.py`, `scripts/paper_i_semantics.py`, `scripts/paper_i_run.py`
  (`--stage smoke|pilot|full`, sharded by dataset × family, resumable, every row stamped with the
  commit and host), `scripts/paper_i_analyze.py`, and tests in `tests/analysis/test_paper_i_*.py`.
- Invariants, each with a test:
  1. The encoder is fitted once on the original training split. No bootstrap refits it, so every
     model has the same columns.
  2. The same 100 test instances (stratified by **true** label) for every model of a dataset.
  3. One background of K = 100 rows from the original training split, identical for every
     retraining and explainer. TreeSHAP gets it through `shap.maskers.Independent(B,
     max_samples=len(B))`, so no row is dropped (lesson of Paper H, H5).
  4. Seed and bootstrap factors are independent streams. LR under the seed factor gives identical
     coefficients (variance exactly 0). XGBoost with the plan's subsampling gives different trees
     under different seeds.
  5. Output spaces are declared in `paper_i_semantics.py` (RCA-005): probability for RF, LR and MLP;
     log-odds margin for XGBoost. TreeSHAP and KernelSHAP agree at a large budget on a small table.
     LIME slopes become contributions, slope × (x − training mean), before any rank or sign
     comparison.
  6. The grid is balanced: no model is dropped for its AUC. The AUC tolerance only flags models.
- Run the tests and the smoke stage (a few instances, local, minutes). The smoke stage needs no
  approval. Then **STOP** and ask the PI to approve the pilot. Give the expected run time and host.

### WP3. Pilot (role: Data Scientist), only after the PI approves it

- `python scripts/paper_i_run.py --stage pilot` on phoneme and adult, 10 instances, full grid.
  Outputs in `experiments/exp_i/pilot/`. They never enter the confirmatory analysis.
- Report in `docs/reports/paper_i/PILOT_REPORT.md`: timing per family and explainer; the semantics
  check; the AUC spread per grid; the budgets chosen by the rule of plan Sec. 6 (including the
  fallback if no budget reaches 0.9); the projected full-run time against the 4-day ceiling.
- If the projection exceeds the ceiling, or any invariant fails, **STOP**. Do not cut the grid or the
  instances yourself; the PI decides.

### WP4. Prespecification (role: Architect)

- Write the chosen budgets into the plan and the config. Set the status to **"prespecified"** with
  the date. Commit. Record that commit's hash in the plan's status line in a second commit, then
  **STOP**. The PI approves the full run.

### WP5. Full run (role: Data Scientist), only after the PI approves it

- `python scripts/paper_i_run.py --stage full`, sharded. Record the host, OS, CPU, Python and
  library versions, the command, the start and end times and the commit in
  `experiments/exp_i/full/HOST.md`, as Paper H did.
- Monitor and fix **run code** (crashes, resumption) without changing the design. If a fix would
  change what is measured, **STOP** and log it as a proposed deviation for the PI.

### WP6. Analysis (role: Data Scientist, then Scientific Advisor)

- `scripts/paper_i_analyze.py` runs exactly the tests of plan Sec. 5: dataset as the unit, exact
  Wilcoxon and Friedman, Holm. Output to `outputs/analysis/paper_i/`. Report in
  `docs/reports/paper_i/RESULTS_REPORT.md`, with each hypothesis marked supported or not supported.
- Anything not in the plan is labelled **post hoc** and logged as a deviation, as in Paper H's plan
  Sec. 6. Verdicts are the PI's to accept. **STOP** after the report.

The manuscript, claim registration (`pub/claim_registry.toml`, RCA-001), Zenodo and the thesis
section come later. The venue is not chosen yet. They are not part of this brief.

## 4. Verification before every commit and PR

- `python scripts/pubs/check_lane.py --staged`
- `python -m pytest tests/analysis/test_paper_i_*.py`
- the ACE gate: `python scripts/pubs/verify_claims.py && python scripts/pubs/verify_sync.py &&
  python scripts/pubs/verify_exp4_reconstruction.py`
- Files you edit keep their line endings. Several context and template files are CRLF.

Open a PR to `main` for each package. Merging may be refused to an agent: try once, then leave it to
the PI.

## 5. End of every session

Write the handoff in `docs/context/ACTIVE_CONTEXT.md` on a `pubs/*` branch: state only, one
handoff, 300 lines at most. The replaced handoff moves verbatim to `docs/context/archive/`
(`.ace/standards/context.md`), and `python scripts/pubs/check_active_context.py` must pass. Update
open item 13. Release the lane lock: `python scripts/pubs/check_lane.py release --owner <id>`.

## 6. Optional Sakana module (exploratory; needs the PI's approval before anything is built)

### 6.1 Proposal to put to the PI

Paper H's Sakana module ran two approved campaigns (2026-12-04 and 2026-12-05) and produced **no
valid candidate**: rate limits, provider errors and NumPy 2 incompatibilities
(`docs/reports/paper_h/SAKANA_PROVENANCE.md`). A Sakana module for Paper I is therefore worth
proposing only with a narrow, cheap task. Candidate:

> **Task `paper_i_ri002`: a retraining-robust attribution from one model.** Given one fitted model,
> its training data, an instance and a model-call budget, return attributions that agree as closely
> as possible with the *grid-mean* exact TreeSHAP attribution of a hidden set of retrained models.
> Score: Spearman and top-5 overlap with the grid mean, minus an error term. Baseline: exact TreeSHAP
> of the one model.

The question is exploratory: can an explanation of one fit be pushed towards the explanation of the
task? It does not touch H1 to H4.

### 6.2 Rules if the PI approves it

1. **Before WP4**, add the module to the plan as a separately labelled exploratory section, as
   Paper H's plan Sec. 1 did. It is not added after the confirmatory results.
2. **Lane ownership first:** a shared `pubs/*` commit adds `exploratory/sakana_tasks/paper_i_ri002/**`
   to the `paper-i` lane in `scripts/pubs/lanes.toml`, merged to `main` before the task is created.
3. **Data disjoint from the confirmatory pool:** the task uses scikit-learn built-in and synthetic
   tables only, with a held-out set, never any of the 16 OpenML datasets of Paper I. The search
   cannot then tune itself to the confirmatory data.
4. **Scaffold with the `setup-task` skill** (`.agents/skills/setup-task/SKILL.md`, which delegates to
   `tools/sakana/skills/setup-task/`). Vendor helpers into `resources/` with the source commit and
   SHA-256. Pin `requirements.txt` to Python 3.12 binary wheels and check NumPy 2 compatibility.
   `check_task.py` must pass, the baseline must score, and negative programs must give
   `correct = False`.
5. **Environment:** Sakana needs Linux. On the experiment laptop use WSL2 (Ubuntu) with Docker
   Desktop: native Windows fails on `fcntl`. Preflight `agsci doctor` and `agsci run ... --dry-run`
   need no approval.
6. **Launch only with the `run-campaign` skill** and the project defaults: `agsci run` (never bare
   `agsci investigate`), `container.enabled=true`, image `agentic-scientist/agent-cli:latest`,
   `agent.name=gemini` without `agent.reasoning_effort`, and explicit phases. The first run is a
   1-cycle pilot: `execution.phases=investigation investigation.execution.max_idea_cycles=1`.
   Results go to `$HOME/sakana_runs/paper_i_ri002` or `tools/sakana/results/`, which are gitignored.
   Never mount `thesis/`, `experiments/`, `outputs/`, `pub/`, `docs/reports/`, `src/` or
   `configs/experiments/` writable.
7. **Cost:** before each launch, give the PI the agent and model, cycles, evals per attempt, workers
   and phases, and an estimated cost. The external `review` phase is not used without separate
   approval. Credentials stay in `tools/sakana/.env`. On 2026-12-01 its `GEMINI_API_KEY` was empty;
   the PI fills it, never you.
8. **Provenance:** after each approved run, record in `docs/reports/paper_i/SAKANA_PROVENANCE.md` the
   run id, the Sakana commit (`f8ae47d3…`), the image, the exact overrides, the seeds, the SHA-256 of
   `evaluate.py`, the tokens and cost, and the outcome, as Paper H's log does.
9. **Independent reproduction:** a winning program is re-implemented or re-run under ACE in
   `scripts/paper_i_*`, with tests, on the 16 OpenML datasets, after the confirmatory analysis is
   frozen. Until then it is reported only as exploratory, if at all.

## 7. When to stop and ask the PI

Stop, report and wait whenever:

- a package ends with **STOP** above;
- a run, pilot, campaign or any API spend is next;
- an invariant, a test or a gate fails, and the fix would change what is measured;
- literature undermines a hypothesis or the novelty;
- an accepted value of the plan seems wrong;
- the lane claim or a merge is refused;
- anything would touch the thesis, `pub/`, another paper or a protected path.

Report in plain words: what was done, what was verified (with the command and its result), what is
open, and the exact decision needed.
