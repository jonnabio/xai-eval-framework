# Paper J, AAIR edition

**Status:** manuscript complete, 2026-12-29; **not submitted**. The author still has to do the final read, the
similarity report, the reviewers and date of the cover letter, and the signature of the copyright form.

## Build

```
python docs/reports/paper_j/aair/scripts/build_paper_j_aair.py
```

| File | Role |
| --- | --- |
| `paper_j_aair_source.md` | The text, with placeholders for every count; edit this file |
| `references.toml` | The references, with the bibliography each one was carried from |
| `scripts/build_paper_j_aair.py` | Resolves the counts from `../inventory/*.csv`, numbers citations, tables and figures, draws the figures, builds the Word file |
| `paper_j_aair_resolved.md` | Generated text, for reading and diffing |
| `generated/claims_paper_j.toml` | Generated: every printed count with its source (the numeric ones are in `pub/claim_registry.toml`) |
| `figures/` | Generated figures |
| `title_page_source.md` | Text of the title page; edit this file |
| `submission/paper_j_aair_title_page.docx` | Generated title page: author block and every statement that identifies the author |
| `scripts/build_paper_j_aair_forms.py` | Builds the cover letter and the copyright form. **Do not run it again once the author has filled them in** |
| `submission/paper_j_aair_cover_letter.docx` | Cover letter; reviewers and date left for the author |
| `submission/paper_j_aair_copyright_form.docx` | Copyright and conflict-of-interest form; dates and signatures left for the author. Do not commit the signed copy |
| `submission/paper_j_aair_manuscript_blinded.docx` | Generated **blinded copy**, for double-blind review; the build fails if the author is identifiable outside the reference list |
| `submission/paper_j_aair_manuscript.docx` | Generated manuscript **with the author's name and details**, in the AAIR layout (`.pdf` beside it is a LibreOffice print for the page count) |

The manuscript and the title page are built on **the journal's template file itself**
(<https://dergipark.org.tr/tr/download/journal-file/18038>, local copy in
`../../paper_e/aair_journal/journal_files/`, not redistributed; identical to the live file on
2026-12-28). The build stops if the file is missing or changed. The template's running head is bound to
the document title, so the build unwraps it; otherwise Word prints the title there.

The build fails if a placeholder, citation or cross-reference is unresolved, a reference is not
cited, there are more than 60 references or fewer than 80% from 2024 or later, the abstract exceeds
220 words (the template asks for about 200), keywords are not 3 to 6, figures and tables exceed 10, or the PDF exceeds 15 pages.
Last build: 12 pages (Word and LibreOffice), 45 references (37 from 2024 or later), abstract 215 words, 7 tables, 2 figures.

## Design

The empirical part is the coding of the two toolkits (Quantus 0.6.0, OpenXAI a1828862), which exists
now. The corpus search of `../ANALYSIS_PLAN.md` (section 3) is not in this draft: if the author
chooses it, it becomes a further section and the abstract changes. No result value of Papers A to I
is printed (ADR-0026, point 4); Paper A is cited for the metric definitions of the worked example.

## Open items

1. ~~The coding~~ **done 2026-12-28:** derived from the questions of `../CODEBOOK.md`; the build reads
   `../inventory/suite_metrics_coded_final.csv`. The author still has to read
   `../inventory/questions/context.csv` once before submission.
2. **Agreement check.** The manuscript reports none and states it as a limitation. An independent coder
   who uses only the questions would let section 3.5 and the limitation be strengthened.
3. ~~Generative-AI declaration~~ **worded by the author, 2026-12-28.**
4. ~~Release tag and archive DOI~~ **done 2026-12-28:** release `paper-j-aair-2026-12-28`, Zenodo 0.19.0,
   https://doi.org/10.5281/zenodo.25737870. Funding: none (author, 2026-12-28). The archived copy of the
   manuscript predates the DOI, so it does not print it.
5. ~~References~~ **checked 2026-12-28:** all 45 DOIs resolve at doi.org; title, authors, year, volume,
   issue and pages compared with Crossref or DataCite. Fixed: `gu2024` now cites the published version (The
   Innovation), three page ranges added, `hedstrom2023` links to its arXiv DOI (JMLR issues none).
   Six entries are arXiv-only. Checked again 2026-12-29 (arXiv, Crossref, OpenReview, web): no published
   version with its own DOI; `rawal2026` now names its workshop (MURE, AAAI 2026). `alkan2026` is announced
   for ACDSA 2027: look again just before submission. Not
   checked: whether each cited work supports the sentence that cites it.
6. ~~AAIR rules~~ **checked on the live pages 2026-12-28** (`../VENUE_AAIR.md`); the draft is within every
   numeric limit. Decided by the author the same day: research article; a manuscript with the author's name and
   a blinded copy, plus a title page.
7. **Turkish title:** machine-assisted; ask the editorial office to correct it, as for Paper E.
8. ~~Claims~~ **registered 2026-12-29** (PR #224). When a phrase with a number changes, run
   `scripts/pubs/register_paper_j.py` again; CI fails until the registry has the new phrase.
