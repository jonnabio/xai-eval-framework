# Gemini / Antigravity Project Instructions (`xai-eval-framework`)

@AGENTS.md

## Agent Specifics

- **Governing config:** Always check `.aceconfig` and `docs/context/ACTIVE_CONTEXT.md` before
  making repository edits, and claim the active lane via `python scripts/pubs/check_lane.py claim`.
- **Project-local Sakana skills:** `setup-task` and `run-campaign` are configured in
  `.agents/skills/` (auto-discovered natively by Antigravity, Gemini CLI, and Codex) and delegate
  to the pinned submodule at `tools/sakana/skills/`.
- **Existing project skills:** Preserve all existing skills in `.ace/skills/` and
  `.agents/skills/`.
- **Authentication separation:** Your interactive Antigravity session is separate from Sakana's
  internal containerized `gemini` agent (`@google/gemini-cli` inside Docker), which authenticates
  exclusively via `GEMINI_API_KEY` or `GOOGLE_API_KEY` in the untracked `tools/sakana/.env` file
  (not personal Google OAuth).
