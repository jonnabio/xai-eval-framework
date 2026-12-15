# ADR-0024: Project-Local Integration of Sakana AI Scientist v3

> **Status:** Accepted  
> **Date:** 2026-11-26  
> **Related:** [ADR-001](ADR-001-ace-framework-adoption.md), [ADR-0013](0013-publication-branching-model.md), [ADR-0021](0021-one-working-tree-per-paper.md), `AGENTS.md`, `GEMINI.md`

---

## Context

`xai-eval-framework` is a mature doctoral research repository governed by the ACE Framework
(`.aceconfig`), FOM-7 experimental protocols, claim-registry verification (`pub/claim_registry.toml`),
and lane-isolation rules (`scripts/pubs/lanes.toml`). To support optional, AI-assisted exploratory
scientific workflows (e.g., prototyping research ideas from `docs/planning/research_ideas.md`)
without compromising frozen protocols, historical results, or the core Python dependency stack, we
integrate Sakana AI's **AI Scientist v3** (`The Agentic Scientist`,
`https://github.com/SakanaAI/AI-Scientist-v3`).

---

## Decision

1. **Project-local Git submodule (`tools/sakana/`).**
   Sakana AI Scientist v3 is vendored as an unmodified Git submodule at `tools/sakana/`, pinned at
   upstream commit:
   - **Repository:** `https://github.com/SakanaAI/AI-Scientist-v3.git`
   - **Pinned commit:** `f8ae47d324edcb6c0d430552f1c7729748c0d411` (`2026-11-20`, *"Merge pull request #10 from SakanaAI/feat/paper-writing-style"*)
   - **License:** Apache-2.0
   - **Upgrade path:** Independent of core doctoral dependencies via `git -C tools/sakana fetch`,
     explicit commit pin update, and `uv sync --frozen` + Docker image rebuild.

2. **Isolated Python virtual environment (`tools/sakana/.venv`).**
   Dependencies are installed strictly inside `tools/sakana/.venv` using `uv sync --frozen` against
   the upstream `uv.lock` (Python >= 3.11; installed with CPython 3.11.11). The repository root
   `.venv`, `requirements.txt`, `requirements-frozen.txt`, `environment.yml`, and `Dockerfile` are
   completely untouched.

3. **Portable project-local skills (`.agents/skills/`).**
   Sakana's native research skills (`setup-task` and `run-campaign`) are exposed via thin
   project-local bridge skills in `.agents/skills/setup-task/SKILL.md` and
   `.agents/skills/run-campaign/SKILL.md` that delegate to `tools/sakana/skills/<name>/SKILL.md`
   with `$AGSCI = tools/sakana`.
   - **Why `.agents/skills/`:** `.agents/skills/` is the unified workspace skill path
     auto-discovered natively by **Antigravity**, **Gemini CLI**, and **Codex**, keeping all
     project skills alongside `scientific-book-editor` and `scientific-data-visualization` without
     requiring standalone `gemini-cli` personal Google OAuth (deprecated for individual accounts).
   - **Why thin bridges instead of Git symlinks:** This repository is actively worked on across
     Windows laptops (`git config core.symlinks = false`) and Linux/WSL2 environments. Git
     symlinks check out as plain text files on Windows clones without Developer Mode/admin
     privileges, breaking skill discovery and `realpath`-based harness resolution. Thin bridge
     files work identically on Windows and Linux without duplicating or modifying upstream code.
   - Existing ACE skills (`.ace/skills/`) and project skills (`.agents/skills/`) remain untouched.

4. **Governance subordination (`AGENTS.md` and `GEMINI.md`).**
   ACE remains the sole governing authority. Ten binding governance rules in `AGENTS.md` (loaded by
   Gemini CLI via `GEMINI.md`) enforce separation between exploratory and confirmatory research,
   immutability of protected doctoral assets, independent verification of any Sakana-generated
   evidence, and explicit Principal Investigator approval prior to running campaigns or incurring
   API costs.

5. **Security and sandboxing controls.**
   - **Containerized execution mandatory:** Sakana invokes internal coding agents via `headless-cli`
     with full tool permissions (`--allow yolo`). Every live campaign must execute inside Sakana's
     official Docker image (`agentic-scientist/agent-cli:latest`, built from
     `tools/sakana/src/docker/agent-cli/Dockerfile`) with `container.enabled=true`.
   - **Protected asset isolation:** Doctoral directories (`thesis/`, `experiments/`, `outputs/`,
     `pub/`, `docs/reports/`, `src/`, `configs/experiments/`) must never be used as Sakana task
     directories or mounted writable into containers. Exploratory outputs stay under gitignored
     `tools/sakana/results/` or `sakana_runs/`.
   - **Credential isolation:** Internal agent API keys (`GEMINI_API_KEY` or `GOOGLE_API_KEY`, etc.)
     live exclusively in an untracked `tools/sakana/.env` file (excluded by both
     `tools/sakana/.gitignore` and root `.gitignore`), separate from the interactive Gemini CLI
     user login (`~/.gemini/`) and from `configs/secrets/api_keys.env`.
   - **RCA-004 preservation:** `.gitignore` additions are placed above the final
     `!outputs/analysis/paper_g/logs/` exception block.

---

## Separation of Agent Roles

| Role | Where it runs | How it authenticates | Scope |
|---|---|---|---|
| **Interactive project coding agent** | Antigravity (or standalone `gemini` CLI via API key) | Antigravity account login (standalone `gemini-cli` personal OAuth is retired) | Reads `GEMINI.md`/`AGENTS.md`, auto-discovers `.agents/skills/` (`setup-task`, `run-campaign`, `scientific-book-editor`, `scientific-data-visualization`), assists with ACE-governed setup & preflight |
| **Sakana internal research agent** | Inside Docker image `agentic-scientist/agent-cli:latest` (`@google/gemini-cli` driven by `headless-cli` with `agent.name=gemini`) | `GEMINI_API_KEY` or `GOOGLE_API_KEY` mounted from untracked `tools/sakana/.env` (`container.env_file=.env`) | Scoped strictly to one isolated run snapshot (`results/<task>/<agent>/<run_id>/`) |

---

## Computational, Portability, and Financial Resource Requirements

- **Docker image build (verified locally 2026-11-30):** `agentic-scientist/agent-cli:latest`
  (built cleanly on Docker Desktop 27.5.1, image ID `074af3fec1c5`, `7.16 GB`) bundles Python
  3.12.16, Node v22.23.5, TeX Live 2025 (`pdflatex`), Chromium, Draw.io desktop + Xvfb,
  Autoillustrate `0.4.8`, `headless-cli` `0.6.1` (`93cd9b06b85f`), and all supported agent CLIs
  (including `@google/gemini-cli` `0.71.1`). Expect ~7–8 GB disk and ~10–15 minutes on initial
  build.
- **CPU vs. GPU:** CPU-only tasks (e.g., `examples/circpack`) run on CPU without NVIDIA hardware.
  GPU task presets (e.g., `preset=grpo`) require `nvidia-smi`-visible GPUs matching
  `container.gpu_count`.
- **Windows + WSL2 / Docker Desktop execution boundary (verified 2026-11-26 & 2026-11-30):**
  - *Native Windows (PowerShell / Win32 Python):* Submodule init, isolated `uv sync --frozen`,
    Gemini CLI project-local skills, Docker image build, and `uv run agsci --help` work natively.
    However, upstream Sakana (`f8ae47d3`) imports POSIX-only `fcntl` at module load
    (`src/orchestrator/state.py:6`, `src/final_evaluation/runner.py:6`) and calls `os.killpg`
    (`src/investigation/runtime.py`), so `agsci doctor` and `agsci run` (including `--dry-run`)
    fail under native Win32 Python with `ModuleNotFoundError: No module named 'fcntl'`.
  - *Local WSL2 + Docker Desktop on Windows (verified live 2026-11-30):* Local WSL2
    `Ubuntu 26.04.1 LTS` (kernel `6.18.58.1-microsoft-standard-WSL2`) with Docker Desktop WSL2
    integration enabled (`Docker 29.10.1`) and an isolated Linux venv on fast ext4 storage
    (`UV_PROJECT_ENVIRONMENT="$HOME/.venvs/sakana"`) keeps 100% of the workflow on the local
    Windows workstation — no external Linux server is required. Verified live inside WSL2:
    `uv run agsci doctor` (**13 ok, 0 failures**; `docker daemon: reachable`, `gpus: 1 visible`,
    `agent image: agentic-scientist/agent-cli:latest`) and
    `uv run agsci doctor examples/circpack agent.name=gemini` (**21 ok, 0 failures**;
    `task: circpack: scaffold ready`).
- **Verified upstream `agsci run` defaults & project overrides:**
  - `agsci run` defaults to `container.enabled=true`, `agent.name=claude`,
    `investigation.execution.max_idea_cycles=3`, and all 6 phases including `paper`
    (`task_drafting,investigation,ablations,final_evaluation,posthoc,paper`); external `review` is
    off by default. Standalone `agsci investigate` defaults to `container.enabled=false` and 20
    cycles and must not be used bare.
  - Project campaigns launched through `run-campaign` therefore explicitly pass `agent.name=gemini`
    (never `agent.reasoning_effort`, which Sakana rejects for Gemini) and explicit
    `execution.phases=...` (starting with `execution.phases=investigation
    investigation.execution.max_idea_cycles=1` for pilots; dropping `final_evaluation` on
    hand-written tasks without `task_contract.json`).
- **Tracked task definitions and provenance (Rule 8):**
  - Raw campaign outputs remain gitignored (`tools/sakana/results/`, `sakana_runs/`).
  - Tracked exploratory task definitions (`task.md`, `evaluate.py`, `capture.py`, `program_0/`,
    vendored `resources/` with source commit SHA & SHA-256) live under
    `exploratory/sakana_tasks/<study_id>/` and are owned by that study's lane in
    `scripts/pubs/lanes.toml`.
  - Each approved run records a tracked provenance entry (`SAKANA_PROVENANCE.md` / `provenance.json`)
    in the study's report folder (`run_id`, pinned Sakana commit, Hydra overrides, seeds, and
    SHA-256 of `evaluate.py`).
- **Financial controls:** API token spend scales with
  `max_idea_cycles × max_program_evals_per_attempt × workers × phases` (default `agsci run` uses
  3 cycles; `preset=paper` uses 20 cycles; ablations default to 5 replications; optional `review`
  phase sends the manuscript to OpenAI). Every live run requires explicit Principal Investigator
  budget approval before launch.

---

## Consequences

- **Positive:** Zero impact on core PhD dependencies, frozen protocols, claim registry, or CI
  verification gates; clean submodule upgrade path; portable across Windows and Linux hosts.
- **Negative:** Requires `git submodule update --init --recursive` and `uv sync --frozen` inside
  `tools/sakana/` on each host where Sakana is used; Docker image requires local build per run
  host.
- **Neutral:** No persistent daemons, databases, or external orchestration services are introduced.
