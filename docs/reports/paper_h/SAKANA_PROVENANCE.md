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
| `20261204_225135` | 2026-12-04 | Approved 2026-12-04 (1-cycle pilot) | `gemini` / `gemini-3.5-flash-lite` | `investigation`, 1 cycle, 1 eval/attempt, 1 worker, Docker | `agent.name=gemini agent.model=gemini-3.5-flash-lite execution.phases=investigation investigation.execution.max_idea_cycles=1 investigation.execution.max_program_evals_per_attempt=1 paths.results_root=$HOME/sakana_runs/paper_h_ri006` | Task default (`42+17*ds`, `5000+...`) | No winner (`program_1` *Stratified Antithetic Interventional Shapley Estimator* hit NumPy shape bug caught by evaluator, then Free Tier 250k TPM 429; 4.7k output tokens, \$0 Free Tier / \$0.0686 list-price est.) | N/A (infrastructure pilot; end-to-end Docker + evaluator + provenance verified) |
| `20261205_172439` | 2026-12-05 | Approved 2026-12-05 (3-cycle campaign) | `opencode` / `deepseek/deepseek-v4-flash` (Cycle 1) → resumed with `openrouter/deepseek/deepseek-v3.2` (Cycles 2–3) | `investigation`, 3 cycles, 2 evals/attempt, 1 worker, Docker | `agent.name=opencode agent.model=openrouter/deepseek/deepseek-v3.2 execution.phases=investigation investigation.execution.max_idea_cycles=3 investigation.execution.max_program_evals_per_attempt=2 paths.results_root=$HOME/sakana_runs/paper_h_ri006` | Task default (`42+17*ds`, `5000+...`) | No winner (`3/3` evals failed with `correct=False`: Cycle 1 direct DeepSeek 5xx; Cycle 2 `LinAlgError` from unnormalized weights; Cycle 3 `IndexError` then `AttributeError: numpy has no attribute math` under NumPy 2.2.6; 48.8k output tokens, reported cost `\$0.5995`: `\$0.0177` DeepSeek + `\$0.5818` OpenRouter) | N/A (held-out `--profile full` skipped; no valid candidate to reproduce) |
