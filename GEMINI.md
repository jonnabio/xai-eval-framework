# Gemini CLI Project Instructions (`xai-eval-framework`)

@AGENTS.md

## Gemini CLI Specifics

- **Governing config:** Always check `.aceconfig` and `docs/context/ACTIVE_CONTEXT.md` before
  making repository edits, and claim the active lane via `python scripts/pubs/check_lane.py claim`.
- **Project-local Sakana skills:** `setup-task` and `run-campaign` are configured in
  `.gemini/skills/` and delegate to the pinned submodule at `tools/sakana/skills/`.
- **Existing project skills:** Preserve all existing skills in `.ace/skills/` and
  `.agents/skills/`.
- **Authentication separation:** Your interactive Gemini CLI session (user OAuth or local API key)
  is separate from Sakana's internal containerized `gemini` agent, which reads `GEMINI_API_KEY`
  or `GOOGLE_API_KEY` from the untracked `tools/sakana/.env` file.
