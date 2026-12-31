# Paper I Manuscript Build (`Acta Informatica Pragensia` + arXiv + Supplement S1)

**Title:** *The Model or the Explainer? Sources of Variance in Tabular Feature Attributions*  
**Status:** Draft built from single source (`paper_i_source.md`) and Supplement S1 (`paper_i_supplement_source.md`); front matter worded by the Principal Investigator (open items below); **not submitted and not posted to arXiv or Zenodo**.

## Open Items Before Submission

Open items are tracked here, never as tags in the manuscript text.

1. **Zenodo DOI.** Archive the 64 raw `.npz` shards and Supplement S1 on Zenodo, check the shards against `experiments/exp_i/full/NPZ_SHA256_MANIFEST.csv`, and add the DOI to the Data Availability statement in `front_matter.md`.
2. **AI statement.** The PI confirms the final wording of the Statement on the Use of Artificial Intelligence Tools and of the matching Methods paragraph (AIP template replaces its default no-AI sentence with it).
3. **Double-blind copy.** The author block and the repository URL in Data Availability identify the author; the AIP Managing Editor removes the front matter for review. Do not move the URL into the body.
4. **14-page trim (TRIM_PLAN.md).** Phase B trims `paper_i_source.md` to <= 14 pages and applies D1/D3 to `front_matter.md`; Phase C updates `pub/claim_registry.toml`; Phase D completes Scientific Advisor review.

## How to Build

```powershell
.venv\Scripts\python.exe docs/reports/paper_i/scripts/build_paper_i.py
```

Requires the local official AIP template `docs/reports/paper_i/journal_files/000037.docx` (not committed; SHA-256 `76c31ed8e1f81c1ab8246bdbb1a97ef8e56982df25bc0cb2ef42825231ccab20`), `pandoc`, `tools/tectonic-portable/tectonic.exe`, and LibreOffice (`soffice`) for DOCX page-count rendering.

## Files

| File | Role |
| --- | --- |
| `manuscript/paper_i_source.md` | Single human-edited manuscript source (`<<claim_id>>` placeholders, symbolic labels, APA 7 citation keys) |
| `manuscript/paper_i_supplement_source.md` | Single human-edited Supplement S1 source (Tables S1–S3, Figure S1; S-numbered) |
| `manuscript/front_matter.md` | Author block, declarations, AI statement, and Data Availability (worded by the Principal Investigator; no tags in the text) |
| `scripts/build_paper_i.py` | Orchestrates claim resolution, figure/table generation, all build gates, page gate, DOCX + arXiv + Supplement S1 builds |
| `manuscript/paper_i_resolved.md` | Generated resolved main manuscript Markdown (for reading, diffs, and claim registration) |
| `manuscript/paper_i_supplement_resolved.md` | Generated resolved Supplement S1 Markdown (for reading, diffs, and claim registration) |
| `manuscript/generated/claims_paper_i.toml` | Generated manifest of every printed placeholder value and its source artifact |
| `figures/` | Generated 300 DPI PNG (>= 1,000 px) and vector PDF figures (4 figures) |
| `submission/paper_i_aip.docx` | Generated AIP manuscript on official template `000037.docx` (native Word `SEQ`/`REF` fields, 2x1 OMML equations, booktabs tables >= 8 pt) |
| `submission/paper_i_aip.pdf` | LibreOffice PDF render of `paper_i_aip.docx` for visual inspection and page count |
| `submission/paper_i_supplement_S1.docx`, `.pdf` | Generated Supplement S1 (Tables S1–S3, Figure S1; native Word S-numbered `SEQ`/`REF` fields) |
| `submission/paper_i_arxiv.tex`, `.pdf` | Generated arXiv preprint built from the same resolved text via Tectonic (**held locally; not posted**) |

## Last Build Verification Summary

| Metric / Check | Result |
| --- | --- |
| Content build gates (Sec. 6, Gates 1–11 + double-blind + RCA-007 + S1) | **ALL PASS** |
| AIP DOCX page count (LibreOffice render) | **20 pages** (limit 14; **OVER (+6 vs 14)**) |
| Supplement S1 page count (LibreOffice render) | **3 pages** (`SEQ` (1 fig, 3 tbl) + **8 `REF` fields**) |
| arXiv PDF page count (Tectonic render) | **18 pages** |
| Structured abstract word count | **300 words** (limit 300; 5 parts; 0 citations) |
| Manuscript body word count (resolved prose + captions) | **6703 words** |
| Keywords count | **7** (limit 5–10) |
| References cited | **22 / 22** (18/22 = **81.8%** from 2024 or later; 100% DOI) |
| Native Word numbering fields in AIP DOCX | `SEQ` (4 fig, 4 tbl, 3 eq) + **22 `REF` fields**; **188 OMML** equation objects |

## Section Word Budgets (`TRIM_PLAN.md` Sec. 2)

| Section | Words | Target | Status |
| --- | ---: | ---: | --- |
| 1 Introduction | 703 | 420 | OVER (+283) |
| 1.1 Related Work | 279 | 230 | OVER (+49) |
| 2.1 Datasets | 232 | 200 | OVER (+32) |
| 2.2 Crossed design | 368 | 280 | OVER (+88) |
| 2.3 Explainers | 540 | 330 | OVER (+210) |
| 2.4 Variance decomposition | 795 | 450 | OVER (+345) |
| 2.5 Prespecification, Deviation 1 | 373 | 190 | OVER (+183) |
| 3.1 Run integrity | 196 | 120 | OVER (+76) |
| 3.2 H1 | 260 | 280 | OK |
| 3.3 H2 | 266 | 200 | OVER (+66) |
| 3.4 H3 and H4 | 312 | 320 | OK |
| 3.5 Sensitivity | 404 | 180 | OVER (+224) |
| 3.6 Exploratory | 359 | 120 | OVER (+239) |
| 4.1 Synthesis | 180 | 140 | OVER (+40) |
| 4.2 Comparison | 273 | 170 | OVER (+103) |
| 4.3 Practical implications | 154 | 120 | OVER (+34) |
| 4.4 Limitations | 310 | 220 | OVER (+90) |
| 5 Conclusion | 229 | 110 | OVER (+119) |
| Captions (8 floats) | 373 | 120 | OVER (+253) |
