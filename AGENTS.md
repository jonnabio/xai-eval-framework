# Project Agent Instructions (`xai-eval-framework`)

## Governing Authority

This doctoral research repository is governed by the **ACE Framework** (`.aceconfig`).
All interactive and automated agents operating in this repository must follow:

- `.aceconfig` (core rules, role routing, verification gates, hooks)
- `.ace/standards/coding.md`, `.ace/standards/security.md`, `.ace/standards/context.md`
- `docs/context/ACTIVE_CONTEXT.md` (current session state and active constraints)
- `docs/rca/regression-guards.yaml` (protected invariants and regression guards)
- `scripts/pubs/lanes.toml` and `scripts/pubs/check_lane.py` (ADR-0013 / ADR-0021 lane ownership)

---

## Sakana AI Scientist v3 Governance

Sakana AI Scientist v3 (`tools/sakana/`, pinned Git submodule; see `docs/adr/0024-sakana-ai-scientist-v3-integration.md`)
is integrated strictly as an optional exploratory research engine under the following binding rules:

1. **ACE remains the governing authority.** Sakana operates subordinate to ACE rules, lane guards,
   ADRs, and verification gates.
2. **Sakana is an optional scientific experimentation tool.** Standard doctoral development,
   analysis, and verification workflows do not depend on Sakana.
3. **Existing FOM-7 protocols and approved experimental procedures take precedence.** Approved
   research questions, hypotheses, evaluation metrics, and statistical plans supersede any
   agent-proposed alternative.
4. **Sakana cannot independently modify approved research protocols.** Any protocol revision
   requires Principal Investigator review and a formal ACE decision/ADR.
5. **Exploratory research must be separated from confirmatory research.** Sakana tasks and
   campaign outputs must live in isolated exploratory directories (e.g., `tools/sakana/results/`
   or `sakana_runs/`), never mixed into confirmatory experiment cohorts or publication lanes.
6. **Sakana-generated evidence must be independently verified.** Outputs, code, statistics, and
   drafts produced by Sakana require independent reproduction and verification under ACE gates
   before inclusion in any manuscript or thesis artifact.
7. **Scientific claims cannot be accepted solely on the basis of an agent's conclusions.**
   Every claim entering a manuscript or the thesis must be backed by verified artifacts and
   registered in `pub/claim_registry.toml` (RCA-001).
8. **All new research activities require traceable experimental configurations, provenance, and
   reproducibility.** Record exact task definitions, pinned commits, seeds, environment versions,
   and run identifiers.
9. **Sakana must not overwrite historical experimental results or thesis artifacts.** Protected
   paths — including `thesis/`, `experiments/`, `outputs/`, `pub/`, `docs/reports/`, `src/`,
   `configs/experiments/`, and core dependency lock files (`requirements*.txt`, `environment.yml`,
   `Dockerfile`) — must never be mounted writable into autonomous Sakana containers or modified
   by Sakana agents.
10. **Explicit Principal Investigator approval is required before executing scientific campaigns
    or incurring additional API costs.** Preflight checks (`agsci doctor`, `agsci run ... --dry-run`)
    may be run for validation; launching any live campaign, pilot cycle, or external `review` phase
    requires explicit PI authorization.

### Execution Isolation & Agent Roles

- **Interactive coding agent (Antigravity / Gemini CLI):** Operates at the repository level using
  project-local skills in `.agents/skills/` (`setup-task`, `run-campaign`,
  `scientific-book-editor`, `scientific-data-visualization`) and `.ace/skills/` while following
  ACE governance.
- **Internal Sakana execution agents:** Run inside Sakana's Docker sandbox
  (`container.enabled=true`, image `agentic-scientist/agent-cli:latest`) via `headless-cli`
  with `--allow yolo`. Credentials are supplied only through an untracked `tools/sakana/.env`
  file (never committed to Git). Native non-containerized execution (`container.enabled=false`)
  is prohibited unless explicitly approved by the Principal Investigator.
