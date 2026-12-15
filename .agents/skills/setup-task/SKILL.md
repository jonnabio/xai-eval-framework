---
name: setup-task
description: Turn a research problem, benchmark, or existing code repository into a task directory that AI-Scientist-v3 (`agsci run`) can optimize — task.md, evaluate.py, capture.py, and a baseline program_0 — then validate it with real evaluations. Also writes brief-only task.md files for the harness's experimental drafting phase. Use when a user asks to set up, port, wrap, or scaffold a task, benchmark, leaderboard, or speedrun for the agentic scientist. Launching and monitoring runs is the separate run-campaign skill.
---

# setup-task (xai-eval-framework project bridge)

This project integrates **Sakana AI Scientist v3** as a pinned Git submodule at `tools/sakana/`.
Because this repository spans Windows (where `core.symlinks=false`) and Linux hosts, this
project-local bridge skill under `.agents/skills/` works identically in **Antigravity**,
**Gemini CLI**, and **Codex** without relying on fragile Git symlinks.

## Required Governance Pre-Check

Before scaffolding any task in `xai-eval-framework`, read and enforce `AGENTS.md` (Sakana AI
Scientist v3 Governance) and `.aceconfig`:

1. ACE remains the governing authority; frozen FOM-7 protocols take precedence.
2. Separate exploratory Sakana tasks from confirmatory doctoral work — place tracked Sakana
   task scaffolds under `exploratory/sakana_tasks/<study_id>/` (owned by the study's lane in
   `scripts/pubs/lanes.toml`) and **never** scaffold or write inside protected directories
   (`thesis/`, `experiments/`, `outputs/`, `pub/`, `docs/reports/`, `src/`, `configs/experiments/`).
3. Vendor any needed project helpers (loaders, metrics) into `resources/` inside the task folder
   at a recorded repository commit SHA and SHA-256 hash so `src/` is never mounted into Sakana
   containers. Ensure `requirements.txt` contains strictly pinned `name==version` wheels with
   prebuilt Python 3.12 Linux wheels (the default Docker image has no C compiler).
4. Require explicit Principal Investigator approval before executing validation runs that incur
   API or non-trivial compute costs.

## Canonical Upstream Skill

Set `$AGSCI` to the repository's submodule root `tools/sakana` (do **not** compute
`realpath <skill_dir>/../..` from `.agents/skills/`).

Read and follow the complete upstream instructions, scripts, and references verbatim:

- **Instructions:** `tools/sakana/skills/setup-task/SKILL.md`
- **Scripts:**
  - `tools/sakana/skills/setup-task/scripts/new_task.py`
  - `tools/sakana/skills/setup-task/scripts/check_task.py`
- **References:** `tools/sakana/skills/setup-task/references/`
- **Isolated Python environment:**
  - Windows: `tools/sakana/.venv/Scripts/python.exe` (or `uv run` inside `tools/sakana/`)
  - Linux/macOS: `tools/sakana/.venv/bin/python` (or `uv run` inside `tools/sakana/`)
