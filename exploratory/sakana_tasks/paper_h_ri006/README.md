# Paper H (RI-006 / G2) — Fixed-Budget Interventional Shapley Estimation (`paper_h_ri006`)

Exploratory Sakana AI Scientist v3 task for **Paper H (RI-006 / G2)** under ACE governance
([ADR-0024](../../../docs/adr/0024-sakana-ai-scientist-v3-integration.md),
[ANALYSIS_PLAN.md](../../../docs/reports/paper_h/ANALYSIS_PLAN.md)).

## Task Design Summary

- **Objective:** Maximize `combined_score = 0.50 * mean_spearman + 0.30 * mean_topk_overlap - 0.20 * mean_nmae` (higher is better; exact interventional `TreeSHAP` = `0.80`) evaluated by `evaluate.py` + `resources/eval_runner.py`.
- **Editable surface:** `program_k/src/estimator.py` only (entrypoint `estimate_shap_values(predict_fn, x, background, max_model_calls, seed)`).
- **Layout:** `single` (self-contained offline task, `0.0 MiB` snapshot, zero network access).
- **Data & provenance:** Offline `scikit-learn` built-in datasets + deterministic synthetic correlated benchmarks (`resources/UPSTREAM.md`, aligned with `scripts/paper_f_lib.py` at `9167844aa`). Search (`--profile search`) uses 3 dev datasets (`breast_cancer`, `digits_parity`, `synth_corr_16`); held-out (`--profile full`) uses 3 unseen datasets (`wine_binary_heldout`, `synth_highdim_24_heldout`, `synth_sparse_32_heldout`). Independent ACE reproduction evaluates winners across all 16 Paper F OpenML datasets.
- **Rules:**
  - *Runtime:* Hard per-instance model-evaluation cap (`max_model_calls = 1320` rows for `K = 20`) enforced by sealed `MeteredPredictor`; finite `(d,)` output shape check; >0 evaluations check.
  - *Static:* Blocks `TreeExplainer`, `__closure__`, `__globals__`, `sys._getframe`, `inspect.currentframe`, `gc.get_objects`, `ctypes`.
- **Cost per evaluation:** ~2.9 s on CPU (`--profile search`), ~1.8 s (`--profile smoke`), ~3.0 s (`--profile full`).
- **Baseline (`program_0`, default `shap.KernelExplainer`, `nsamples=64`):**
  - `--profile smoke`: `combined_score = 0.485570` (`spearman = 0.7532`, `topk = 0.6667`, `nmae = 0.4552`, `1.8 s`)
  - `--profile search` (1 rep): `combined_score = 0.417104` (`spearman = 0.6440`, `topk = 0.6447`, `nmae = 0.4916`, `2.9 s`)
  - `--profile search` (2 reps): mean `0.430930` (runs `0.417104`, `0.444757`; `std = 0.0138`, `6.7 s`)
  - `--profile full` (held-out): `combined_score = 0.519450` (`spearman = 0.7644`, `topk = 0.7091`, `nmae = 0.3775`, `3.0 s`)

## Validation Log (2026-12-03, WSL2 Ubuntu 26.04.1, Python 3.12 binary wheels)

- [x] Binary-only Python 3.12 wheels verified (`numpy==2.2.6`, `scipy==1.15.2`, `scikit-learn==1.7.1`, `shap==0.50.0`)
- [x] Static checks (`check_task.py`): **PASS** (`0.0 MiB` snapshot, `requirements.txt` pinned)
- [x] Smoke run (`--profile smoke`): **PASS** (`combined_score = 0.485570`, `correct = True`, `1.8 s`)
- [x] Baseline at search profile via harness wrapper: **PASS** (`combined_score = 0.417104`, `correct = True`, `2.9 s`)
- [x] Replications check (`--num-replications 2`): **PASS** (`combined_score = 0.430930`, `6.7 s`)
- [x] Negative programs give `correct = False`:
  - Budget exceeded (`1330 > 1320 rows`): **PASS** (`correct = False`)
  - Static `TreeExplainer` cheat: **PASS** (`correct = False`, `0.3 s`)
  - NaN attribution output: **PASS** (`correct = False`)
- [x] Held-out baseline (`--profile full`): **PASS** (`combined_score = 0.519450`, `3.0 s`)
- [x] `agsci doctor` & `agsci run ... --dry-run` (1-cycle Gemini pilot): **PASS** (`DRY_RUN_EC:0`, `scaffold ready`, Docker mode, `paper` phase excluded)

## Approved Launch Command (WSL2 Ubuntu, ONLY after explicit PI approval + Docker running + `GEMINI_API_KEY` in `tools/sakana/.env`)

> **WSL2 Note:** Always set `paths.results_root` on WSL2 native Linux ext4 (e.g.
> `$HOME/sakana_runs/paper_h_ri006`), **not** `/mnt/d/` — Sakana enforces `0700` owner-private
> permissions (`task_publication.py:309`) which NTFS mounts report as `0777`. Always pass an
> explicit model (`agent.model=gemini-3.5-flash-lite` on Free Tier; note Free Tier has a 250k
> input-TPM cap that can return HTTP 429 during multi-turn retries).

```bash
export PATH="$HOME/.local/bin:$PATH"
export UV_PROJECT_ENVIRONMENT="$HOME/.venvs/sakana"
cd /mnt/d/Github/xai-eval-framework/tools/sakana

# 1. Preflight check (must show 0 failures and credentials ok):
uv run agsci doctor \
  /mnt/d/Github/xai-eval-framework/exploratory/sakana_tasks/paper_h_ri006 \
  agent.name=gemini \
  agent.model=gemini-3.5-flash-lite \
  execution.phases=investigation \
  investigation.execution.max_idea_cycles=1

# 2. 1-cycle bounded pilot (ONLY after PI approval):
#    Choose one verified ultra-low-cost backend below (keys live in tools/sakana/.env):
#
#    (a) DeepSeek direct (ultra-low-cost, ~\$0.01-0.03/cycle, uses DEEPSEEK_API_KEY):
#        agent.name=opencode agent.model=deepseek/deepseek-v4-flash
#        (or agent.model=deepseek/deepseek-v4-pro)
#
#    (b) OpenRouter (flexible, hard credit cap, uses OPENROUTER_API_KEY):
#        agent.name=opencode agent.model=openrouter/deepseek/deepseek-v4-flash
#        (or openrouter/deepseek/deepseek-v3.2, openrouter/google/gemini-2.5-flash,
#            openrouter/google/gemini-3.1-flash-lite)
#
#    (c) Gemini direct (uses GEMINI_API_KEY; Free Tier has 250k input-TPM cap):
#        agent.name=gemini agent.model=gemini-3.5-flash-lite
#
#    (d) Existing Claude / ChatGPT subscription (\$0 extra API spend):
#        agent.name=claude (with CLAUDE_CODE_OAUTH_TOKEN + HEADLESS_BILLING=subscription)
#        agent.name=codex  (with codex login in ~/.codex + HEADLESS_BILLING=subscription)
#
#    (e) OpenAI direct mini (uses OPENAI_API_KEY):
#        agent.name=codex  (or agent.name=opencode with openai/gpt-5.4-mini)
uv run agsci run \
  /mnt/d/Github/xai-eval-framework/exploratory/sakana_tasks/paper_h_ri006 \
  agent.name=opencode \
  agent.model=deepseek/deepseek-v4-flash \
  execution.phases=investigation \
  investigation.execution.max_idea_cycles=1 \
  investigation.execution.max_program_evals_per_attempt=2 \
  investigation.execution.workers=1 \
  paths.results_root="$HOME/sakana_runs/paper_h_ri006"
```
