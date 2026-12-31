# Paper I Manuscript Build (`Acta Informatica Pragensia` + arXiv Edition)

**Title:** *The Model or the Explainer? Sources of Variance in Tabular Feature Attributions*  
**Status:** Draft built from single source (`paper_i_source.md`); front matter worded by the Principal Investigator (open items below); **not submitted and not posted to arXiv or Zenodo**.

## Open Items Before Submission

Open items are tracked here, never as tags in the manuscript text.

1. **Zenodo DOI.** Archive the 64 raw `.npz` shards on Zenodo, check them against `experiments/exp_i/full/NPZ_SHA256_MANIFEST.csv`, and add the DOI to the Data Availability statement in `front_matter.md`.
2. **AI statement.** The PI confirms the final wording of the Statement on the Use of Artificial Intelligence Tools and of the matching Methods paragraph (AIP template replaces its default no-AI sentence with it).
3. **Double-blind copy.** The author block and the repository URL in Data Availability identify the author; the AIP Managing Editor removes the front matter for review. Do not move the URL into the body.
4. **Scientific Advisor fixes.** Required fixes 1 to 6 of the review on PR #237.

## How to Build

```powershell
.venv\Scripts\python.exe docs/reports/paper_i/scripts/build_paper_i.py
```

Requires the local official AIP template `docs/reports/paper_i/journal_files/000037.docx` (not committed; SHA-256 `76c31ed8e1f81c1ab8246bdbb1a97ef8e56982df25bc0cb2ef42825231ccab20`), `pandoc`, `tools/tectonic-portable/tectonic.exe`, and LibreOffice (`soffice`) for DOCX page-count rendering.

## Files

| File | Role |
| --- | --- |
| `manuscript/paper_i_source.md` | Single human-edited manuscript source (`<<claim_id>>` placeholders, symbolic labels, APA 7 citation keys) |
| `manuscript/front_matter.md` | Author block, declarations, AI statement, and Data Availability (worded by the Principal Investigator; no tags in the text) |
| `scripts/build_paper_i.py` | Orchestrates claim resolution, figure/table generation, all 11 build gates, DOCX + arXiv builds |
| `manuscript/paper_i_resolved.md` | Generated resolved Markdown (for reading, diffs, and claim registration) |
| `manuscript/generated/claims_paper_i.toml` | Generated manifest of every printed placeholder value and its source artifact |
| `figures/` | Generated 300 DPI PNG (>= 1,000 px) and vector PDF figures (4 figures) |
| `submission/paper_i_aip.docx` | Generated AIP manuscript on official template `000037.docx` (native Word `SEQ`/`REF` fields, 2x1 OMML equations, booktabs tables >= 8 pt) |
| `submission/paper_i_aip.pdf` | LibreOffice PDF render of `paper_i_aip.docx` for visual inspection and page count |
| `submission/paper_i_arxiv.tex`, `.pdf` | Generated arXiv preprint built from the same resolved text via Tectonic (**held locally; not posted**) |

## Last Build Verification Summary

| Metric / Check | Result |
| --- | --- |
| Build gates (Sec. 6, Gates 1–11 + double-blind + RCA-007) | **ALL PASS** |
| AIP DOCX page count (LibreOffice render) | **19 pages** (target 12–16) |
| arXiv PDF page count (Tectonic render) | **17 pages** |
| Structured abstract word count | **282 words** (limit 300; 5 parts; 0 citations) |
| Manuscript body word count (resolved prose + captions) | **6406 words** |
| Keywords count | **7** (limit 5–10) |
| References cited | **22 / 22** (18/22 = **81.8%** from 2024 or later; 100% DOI) |
| Native Word numbering fields in DOCX | `SEQ` (4 fig, 4 tbl, 3 eq) + **22 `REF` fields**; **183 OMML** equation objects |
