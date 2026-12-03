# Paper H (RI-006 / G2) — Sakana AI Scientist v3 Provenance Log

> **Governance (AGENTS.md Rule 8 / ADR-0024):** Raw Sakana run directories live in gitignored
> `sakana_runs/` or `tools/sakana/results/`. Every PI-approved Sakana campaign or pilot executed
> for Paper H **must** be recorded here by the research team (never edited autonomously by Sakana)
> before any exploratory finding is discussed in the manuscript.

---

## Task Snapshot Identity

| Field | Value |
|---|---|
| Task directory | `exploratory/sakana_tasks/paper_h_ri006/` |
| Sakana submodule commit | `f8ae47d324edcb6c0d430552f1c7729748c0d411` (`tools/sakana/`) |
| Docker image | `agentic-scientist/agent-cli:latest` (ID `074af3fec1c5`) |
| `evaluate.py` SHA-256 | `4E1B4B4311BAE2F104B953E468742051A3EF9B3E04486E31C50003D2F2EED90C` |
| `resources/eval_runner.py` SHA-256 | `F051C2B33AA56F134D59F0D279054913704E1E43140212E384314497C6382736` |
| `program_0/src/estimator.py` SHA-256 | `5E86559716A1A7628EF974CE928969E637047C2AF2BC18258F65F742A97B6BEC` |
| Validated baseline (`--profile search`) | `combined_score = 0.417104` (2-rep mean `0.430930`), `2.9 s`, `correct = True` |
| Validated baseline (`--profile full` held-out) | `combined_score = 0.519450`, `3.0 s`, `correct = True` |

---

## Campaign Run Registry

| Run ID | Date (UTC) | PI Approval | Agent & Model | Phases & Cycles | Overrides | Seeds | Winner Score (Dev / Held-out) | Independent ACE Reproduction |
|---|---|---|---|---|---|---|---|---|
| *(none yet — awaiting PI launch approval)* | — | — | — | — | — | — | — | — |
