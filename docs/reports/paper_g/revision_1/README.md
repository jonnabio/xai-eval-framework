# Paper G, revision 1 (*Informática y Sistemas*, submission 8895)

The editor asked for four changes before review (received 2026-12-07; due within 7 days, by
**2026-12-14**). The submitted files (`../submission/`) are frozen
(`SUBMITTED_SNAPSHOT.sha256`). The revision edits the manuscript source
(`../paper_g_draft.md`, `../references.toml`) and the two build scripts, and builds into
`build/`.

| File | What |
|---|---|
| `DECISION_LETTER.md` | The editor's requests, verbatim |
| `CHANGELOG.md` | Items E-1 to E-4: analysis, remediation, changes C-001 to C-009; open items |
| `REFERENCE_AUDIT.md` | Every reference, its DOI status, and why the 8 without a DOI have none (generated) |
| `RESPONSE_TO_EDITOR.md` | The response letter (Spanish) |
| `SUBMITTED_SNAPSHOT.sha256` | Hashes of the submitted files |
| `build/paper_g_rev1_blind.docx/.pdf` | **Revised manuscript** (blind; PDF from LibreOffice for the page count) |
| `build/paper_g_rev1_changes_marked.docx/.pdf` | Submitted vs revised, changes tracked (Word comparison) |
| `build/paper_g_rev1_response.docx/.pdf` | Response letter |
| `build/Figure_1..5.png/.svg` | Figures, unchanged |
| `scripts/build_revision.py` | Builds everything above (needs pandoc, LibreOffice, Word) |
| `scripts/reference_audit.py` | Writes `REFERENCE_AUDIT.md`; fails on a reference without a DOI and without a justification |

```bash
.venv/Scripts/python.exe docs/reports/paper_g/revision_1/scripts/build_revision.py
python scripts/pubs/register_paper_g.py && python scripts/pubs/verify_claims.py
```

To send to the journal: `build/paper_g_rev1_blind.docx`,
`build/paper_g_rev1_changes_marked.docx` (or `.pdf`), `build/paper_g_rev1_response.pdf`. The
figures are unchanged.
