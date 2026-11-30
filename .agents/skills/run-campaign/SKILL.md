---
name: run-campaign
description: Launch, monitor, resume, and wrap up an AI-Scientist-v3 (`agsci run`) campaign on a validated task — locally, in tmux, or through Slurm. Interviews the user for the run-level decisions (agent and model, compute, budget, phases, paper inputs, external review), runs preflight checks, writes the launch script, and reports progress with a status summary command. Use when a user wants to start, check on, restart, or finish an agentic-scientist run. Building the task itself is the setup-task skill.
---

# run-campaign (xai-eval-framework project bridge)

This project integrates **Sakana AI Scientist v3** as a pinned Git submodule at `tools/sakana/`.
Because this repository spans Windows (where `core.symlinks=false`) and Linux hosts, this
project-local bridge skill under `.agents/skills/` works identically in **Antigravity**,
**Gemini CLI**, and **Codex** without relying on fragile Git symlinks.

## Required Governance & Security Pre-Check

Before preparing or launching any campaign in `xai-eval-framework`, read and enforce `AGENTS.md`
(Sakana AI Scientist v3 Governance) and `.aceconfig`:

1. **Explicit Principal Investigator approval is mandatory** before launching any campaign,
   pilot run, or review phase, and before incurring API or compute costs.
2. **Docker isolation is mandatory** (`container.enabled=true`, image
   `agentic-scientist/agent-cli:latest`). Do not switch to native host execution (`--mode native` /
   `container.enabled=false`) without explicit PI sign-off.
3. **Protect doctoral assets:** Never mount or target `thesis/`, `experiments/`, `outputs/`,
   `pub/`, `docs/reports/`, `src/`, or `configs/experiments/` as writable task or results paths.
   Direct campaign outputs to an isolated results root (e.g., `tools/sakana/results/` or
   `sakana_runs/`, both gitignored).
4. **Independent verification:** Sakana outputs are exploratory until independently verified under
   ACE and FOM-7 verification gates.

## Canonical Upstream Skill

Set `$AGSCI` to the repository's submodule root `tools/sakana` (do **not** compute
`realpath <skill_dir>/../..` from `.agents/skills/`).

Read and follow the complete upstream instructions, scripts, and references verbatim:

- **Instructions:** `tools/sakana/skills/run-campaign/SKILL.md`
- **Scripts:**
  - `tools/sakana/skills/run-campaign/scripts/write_launch.py`
  - `tools/sakana/skills/run-campaign/scripts/campaign_status.py`
- **References:** `tools/sakana/skills/run-campaign/references/run-options.md`
- **Isolated Python environment:**
  - Windows: `tools/sakana/.venv/Scripts/python.exe` (or `uv run` inside `tools/sakana/`)
  - Linux/macOS: `tools/sakana/.venv/bin/python` (or `uv run` inside `tools/sakana/`)
