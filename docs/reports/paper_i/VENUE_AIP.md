# Paper I (RI-002 / G3) — Venue: Acta Informatica Pragensia (AIP)

**Venue locked by the author on 2026-12-30** ([ADR-0025](../../adr/0025-paper-i-retraining-stability.md), point 8; PR #229).  
*Acta Informatica Pragensia* (*AIP*), Prague University of Economics and Business (VŠE), Czech Republic. e-ISSN 1805-4951. Creative Commons Attribution 4.0 International License (CC BY 4.0). Zero submission or publication fee. Editorial system: Actavia.

**Official sources verified on 2026-12-30:**
- Submission Guidelines: <https://aip.vse.cz/for-authors/aut-990000-0700_Submission-Guidelines.php>
- Ethics Policy: <https://aip.vse.cz/about-journal/inf-990000-0300_Publication-Ethics.php>
- Peer Review Policy: <https://aip.vse.cz/for-authors/aut-990000-0400_Peer-Review-Policy.php>
- Official DOCX Template (`000037.docx`, 50,322 bytes, SHA-256 `76c31ed8e1f81c1ab8246bdbb1a97ef8e56982df25bc0cb2ef42825231ccab20`): <https://aip.vse.cz/attachments/000037.docx>

---

## 1. Binding Journal Rules (Quoted from Official AIP Pages)

| Item | Requirement & Official Quote / Source |
| --- | --- |
| **Article type** | **Article** (research article; reviewed by ≥ 2 independent reviewers; Peer Review Policy: *"Manuscripts submitted as Article and Review (article types) are reviewed as rapidly as possible with reviewers asked to provide responses within 30 days. An editorial decision is generally reached within 7 weeks of submission..."*). |
| **Length & format** | **DOCX** (Microsoft Word). No hard page limit (Submission Guidelines: *"Acta Informatica Pragensia has no restrictions on the length of manuscripts. The text should be concise and comprehensive."* and *"Manuscripts must be in the DOCX format (Microsoft Word editor)."*). Target ~12–16 pages (concise IMRaD, compatible with ADR-0025). |
| **Title** | **Maximum 100 characters** (Submission Guidelines: *"Title: The maximum length of the title of a manuscript is 100 characters."*). |
| **Authors & university email** | Full first and last names, ORCID for all authors, full affiliation (`Department, Faculty/School, University, Town, Country; email`). Submission Guidelines state: *"Manuscripts must include the author(s) name(s), affiliation(s) and email address(es)."* The university-email rule does **not** appear on AIP's web pages; its sole source is the bracketed note in the official DOCX template `000037.docx`: *"* Correspondence: Evzen Manuskus (e-mail@my-university.com) [The corresponding author should use a university email.]"*. |
| **Structured abstract** | **Maximum 300 words**, five required subheadings (**Background**, **Objective**, **Methods**, **Results**, **Conclusion**), **no citations** (Submission Guidelines: *"The abstract should not exceed 300 words, and it should include the following: Background ... Objective ... Methods ... Results ... Conclusion ... Do not cite references to literature in the abstract."*). |
| **Keywords** | **5 to 10 keywords**, separated by semicolons (`000037.docx` example: `Keywords: Accumsan; Tincidunt kduj; Vivamus; Scelerisque.`; Submission Guidelines: *"Five to ten pertinent keywords need to be added after the abstract."*). |
| **Structure (IMRaD)** | **Front matter** (Title, Authors/Affiliations, Structured Abstract, Keywords, Additional Information and Declarations) → **Research manuscript sections** (`Introduction`, `Methods`, `Results`, `Discussion`, optional `Conclusion`) → **Back matter** (optional `Appendix`, `References`). Submission Guidelines: *"Research manuscript sections: Introduction, Methods, Results, Discussion, Conclusion (optional) – according to the IMRaD structure."* |
| **Heading levels** | **Maximum 3 heading levels** (Submission Guidelines: *"A maximum of three levels of headings can be used."*). |
| **Page layout & typography** | A4 (`210 × 297 mm`), **2.5 cm margins** on all four sides, **1.0 line spacing**, serif body font (**11 pt** per Submission Guidelines; Palatino Linotype in `000037.docx`), left-justified (Submission Guidelines: *"Margins should be 2.5 cm on all four sides. The text must be 1.0 spacing, in serif font (11 points), justified left."*). Source code in Courier New 10 pt. |
| **Equations** | Centered, consecutively numbered, created with native Word equations (OMML / Microsoft Equation Editor; Times New Roman 10 pt). Template `000037.docx` places numbered display equations inside a borderless **2×1 table** (`[In the case of equations, use a 2x1 table, as you can see here.]`), with `(1)` right-aligned in style `Textpspvku`. |
| **Figures & captions** | Centered, consecutively numbered, print quality (**≥ 1,000 px width/height or ≥ 300 DPI**), JPEG or PNG inserted into Word, caption **below** the figure (Submission Guidelines: *"Figures or diagrams are placed in Word with a title, caption and source below the figure: 'Figure 1: Caption. Source: (Author's surname, year)'."* Note: `000037.docx` uses style `FigTab` [Arial 10 pt Italic] and notes `[If you didn't create the image, add a source.]`; we will use `Figure N: Caption. Source: Authors.` for original figures to satisfy both). |
| **Tables & captions** | Native Word tables (never pasted as images), centered, consecutively numbered, font **≥ 8 pt**, caption **above** the table (Submission Guidelines: *"Tables should be centred and numbered consecutively. They should be written by a Word tool (not pasted as pictures) and placed in Word with a title, caption and source above the table: 'Table 7: Caption. Source: Authors'. To facilitate the copy-editing of larger tables, smaller fonts may be used, but no less than 8 points."*). |
| **References** | **APA 7th edition**, sorted alphabetically, **DOIs included wherever available**, every listed reference cited in text, **preference for Web of Science (Web of Knowledge) and Scopus-indexed journals and conferences** (Submission Guidelines: *"To cite sources in the References section, use the APA style, seventh edition ... Include the digital object identifier (DOI) for all references where available. The contribution should primarily refer to relevant scientific journals and conferences that are indexed in the Web of Knowledge and Scopus. References have to be sorted alphabetically. All references have to be cited in the text (uncited papers must not be included in the reference list)."*). |
| **Required Declarations (`Additional Information and Declarations`)** | Placed between Keywords and Introduction in `000037.docx`. Required items for Paper I: **Acknowledgments** (people only; omit if none), **Funding** (or state no external funding), **Conflict of Interests** (`The authors declare no conflict of interest.`), **Author Contributions** (CRediT 14 roles with initials, or sole-author statement: *"The author confirms being the sole contributor of this work."*), **Statement on the Use of Artificial Intelligence Tools** (**must replace** the default *"didn't use artificial intelligence tools"* text in `000037.docx`; see below), **Data Availability** (GitHub/Zenodo link + OpenML dataset IDs — note: raw `.npz` shards [`254.31 MiB`] are currently local on `JonaAsusROG` and must be archived on Zenodo and checked against `experiments/exp_i/full/NPZ_SHA256_MANIFEST.csv` before submission; Ethics Policy: *"Authors may be asked to provide raw data for peer review (if relevant). Authors should retain data used in their research for a reasonable period of time after publication or publish them in an open repository (a link to these data should be provided in the article)."*). **Delete** `Institutional Review Board Statement` and `Informed Consent Statement` because Paper I uses only public anonymized benchmark tables and involves no human subjects or animals (Submission Guidelines: *"Delete this item if the research did not involve humans or animals."*). |
| **AI Tools Policy (two required sites)** | Permitted as a software tool with full human accountability, **mandatory disclosure in TWO places** — (1) in the **Methods** section (naming all tools used — Antigravity/Gemini and Claude — and exact scope, including whether Gemini drafted manuscript prose in Step 2) and (2) in **Additional Information and Declarations → Statement on the Use of Artificial Intelligence Tools** (replacing `000037.docx`'s default "no AI" sentence). Ethics Policy verbatim: *"The use of AI tools must be transparently mentioned in the Methods section (or similar section) of the manuscript, where it must be clearly stated how the AI tool was used and which tool was used. The use of AI tools in a manuscript must also be disclosed in the Additional Information and Declarations section (Statement on the Use of Artificial Intelligence Tools; see Submission Guidelines) of any manuscript submitted to Acta Informatica Pragensia. In accordance with the COPE recommendation, the AI tools do not meet the authorship criteria and thus cannot be listed as authors on manuscripts or articles."* |
| **Double-blind review & plagiarism** | **Double-blind peer review** (≥ 2 independent reviewers) + **iThenticate** check at Stage 1 (Peer Review Policy: *"The reviewing process in Acta Informatica Pragensia is double-blind and consists of two stages ... all submissions are checked for plagiarism by iThenticate"*). Ethics Policy specifies that *"The Managing Editor removes any identification of the authorship before the manuscript is submitted for a peer review process."* Therefore, the DOCX includes full author metadata in front matter per Submission Guidelines, while body prose must avoid self-identifying first-person links to prior author papers (use third-person citations), and **the GitHub URL (which identifies the author) must appear only in the front-matter Data Availability statement — which the Managing Editor strips — and never in the manuscript body**. |
| **Preprint / arXiv policy** | **Not stated** on the AIP website (confirmed 2026-12-30; only Conference Papers Policy is stated in Ethics Policy). Per ADR-0025 point 8, an arXiv PDF is built from the same source for readiness, but **nothing is posted to arXiv until the Editor-in-Chief confirms permission in writing**. |

---

## 2. Official DOCX Template (`000037.docx`) Inventory

Direct XML inspection of `000037.docx` (`word/styles.xml`, `word/document.xml`) shows:

- **Page geometry:** A4 (`w=11906, h=16838` twips = `210 × 297 mm`), margins `1417` twips (`2.5 cm`) on all four sides, header/footer `708` twips (`1.25 cm`), single column. Includes `word/header1.xml`, `word/footer1.xml`, and `word/media/image1.png` (AIP running header banner).
- **Czech-localized Word style IDs used by the template:**

| Style ID (`w:styleId`) | Display Name (`w:name`) | Font / Formatting in `000037.docx` | Role in Template |
| --- | --- | --- | --- |
| `Normln` | `Normal` | Palatino Linotype (serif) | Body paragraphs, front matter, declarations |
| `Nadpis1` | `heading 1` | Arial, 15 pt, Bold | Level-1 IMRaD headings (`Introduction`, `Methods`, `Results`, `Discussion`, `Conclusion`, `References`) |
| `Nadpis2` | `heading 2` | Arial, 13 pt, Bold | Level-2 subsection headings |
| `Nadpis3` | `heading 3` | Arial, 12 pt, Bold | Level-3 sub-subsection headings (deepest allowed) |
| `FigTab` | `Fig + Tab` | Arial, 10 pt, Italic | Figure captions (below figure), table captions (above table), algorithm captions |
| `References` | `References` | Arial, 9 pt | Alphabetical APA 7 reference list |
| `Programovykod` | `Programovy kod` | Courier New | Source code blocks (if any) |
| `Odstavecseseznamem` | `List Paragraph` | Inherited | Bulleted / numbered lists |
| `Textpspvku` | `Text příspěvku` | 10 pt | Equation number cell `(1)` inside 2×1 equation table |

- **Required structural order in `000037.docx`:**
  1. Title → Author list with superscript numbers & `[ORCID]` → Affiliations with emails → `* Correspondence: Name (university-email)`
  2. `Abstract:` → `Background:`, `Objective:`, `Methods:`, `Results:`, `Conclusion:`
  3. `Keywords:` (5–10 semicolon-separated)
  4. `Additional Information and Declarations` (`Acknowledgments`, `Funding`, `Conflict of Interests`, `Author Contributions`, `Statement on the Use of Artificial Intelligence Tools`, `Data Availability`; IRB and Informed Consent deleted for Paper I)
  5. `Introduction` (with optional `Literature review` level-2 subsection) → `Methods` (includes AI-tool disclosure) → `Results` → `Discussion` → `Conclusion` → optional `Appendix A` → `References`

---

## 3. Single-Source Build Plan (AIP DOCX + arXiv Plain-LaTeX PDF)

### 3.1 Architecture (Zero Numerical Drift Between Journal DOCX and arXiv PDF)

Following the Paper H / Paper J single-source pattern, **one Markdown master** produces both outputs and feeds `scripts/pubs/register_paper_i.py`:

```text
outputs/analysis/paper_i/full/{full_summary.json, full_cells.csv}
docs/reports/paper_i/paper_i_config.toml + experiments/exp_i/full/*/*/meta.json
        │
        ▼  docs/reports/paper_i/scripts/build_paper_i.py
docs/reports/paper_i/manuscript/paper_i_source.md      (human-edited prose + <<claim_id>> tokens)
        │
        ├──► paper_i_resolved.md                       (all <<claim_id>> tokens resolved; verified by register_paper_i.py)
        │
        ├──► (a) Journal DOCX (AIP):
        │        pandoc paper_i_resolved.md --reference-doc=000037.docx --citeproc --csl=apa.csl
        │        + Python XML post-processor (maps Pandoc fallback styles -> Normln / FigTab / 2x1 equation tables)
        │        → docs/reports/paper_i/submission/paper_i_aip.docx
        │
        └──► (b) arXiv Preprint PDF (held locally until editor's written permission):
                 pandoc paper_i_resolved.md --to=latex --template=arxiv_plain.tex --natbib (or --citeproc)
                 + tools/tectonic-portable/tectonic.exe (or MiKTeX pdflatex)
                 → docs/reports/paper_i/submission/paper_i_arxiv.tex + paper_i_arxiv.pdf
```

**Automatic numbering of figures, tables, and equations (project rule, `.aceconfig` & `.ace/standards/documentation.md` — never hard-typed):**
- **Single source (`paper_i_source.md`):** No figure, table, or equation number is typed literally anywhere in captions or prose. Captions and display equations carry symbolic IDs (`{#fig:variance}`, `{#tbl:primary}`, `{#eq:anova}`), and prose cites them via symbolic tokens (`<<ref:fig:variance>>`, `<<ref:tbl:primary>>`, `<<ref:eq:anova>>`).
- **AIP DOCX (`paper_i_aip.docx`):** Because Pandoc DOCX does not emit Word numbering fields natively, the Python XML post-processor in `build_paper_i.py` injects native **Word `SEQ` fields** (`SEQ Figure \* ARABIC`, `SEQ Table \* ARABIC`, `SEQ Equation \* ARABIC`) wrapped in Word bookmarks (`_Ref_fig_*`, `_Ref_tbl_*`, `_Ref_eq_*`) into every figure caption, table caption, and the `(1)` right-hand cell (`Textpspvku`) of AIP's borderless 2×1 equation table. Every in-text reference becomes a native **Word `REF` field** (`REF _Ref_... \h`) with its cached display value populated by `build_paper_i.py` so numbers render immediately on open and auto-update via `Ctrl+A, F9` in Word/LibreOffice if elements are reordered.
- **arXiv LaTeX PDF (`paper_i_arxiv.tex` / `.pdf`):** `build_paper_i.py` maps the same symbolic IDs to standard LaTeX `\label{fig:...}` / `\label{tbl:...}` / `\label{eq:...}` and `\ref{...}` / `\eqref{...}`, so LaTeX generates every number automatically.
- **Build-gate check:** `build_paper_i.py` fails if any hard-coded literal `Figure <digit>`, `Table <digit>`, or `Equation (<digit>)` appears in `paper_i_source.md`, or if any `<<ref:...>>` target is undefined.

**Why Markdown + Pandoc (`3.9.0.2`, already installed) + Python XML post-processor:**
- Every printed number is resolved once into `paper_i_resolved.md` from `full_summary.json` / `full_cells.csv` before either target renders, making numerical drift between the AIP DOCX and the arXiv PDF impossible.
- Pandoc natively emits **Microsoft Office Math (OMML)** for Word equations and clean LaTeX math for arXiv from the exact same `$...$` / `$$...$$` expressions, native Word tables from Markdown pipe tables, and APA 7 citations + bibliography from `references.bib` via `--citeproc`.
- Automated build checks (modeled on Paper J's `build_paper_j_aair.py`) will enforce: title ≤ 100 chars, structured abstract ≤ 300 words with all 5 subheadings and 0 citations, 5–10 keywords, heading depth ≤ 3, all figures ≥ 300 DPI and ≥ 1,000 px, zero unresolved `<<...>>` tokens, 100% cited references, and zero drift against `pub/claim_registry.toml`.
- **ArXiv hold:** `paper_i_arxiv.pdf` is generated locally for verification only and **will not be uploaded to arXiv** until the AIP Editor-in-Chief confirms preprint permission in writing.

### 3.2 One-Page Dummy Build Test Results (Executed 2026-12-30)

Tested in scratch (`dummy.md` containing title, author + ORCID, structured 5-part abstract, keywords, 3 heading levels, inline + display math, a 2-row pipe table with caption, a 300 DPI PNG figure with caption, and an APA 7 reference in `::: {custom-style="References"}`):

- **Command (DOCX):** `pandoc dummy.md -o dummy_aip.docx --reference-doc=000037.docx` → exit `0`, zero warnings.
- **Command (arXiv PDF):** `pandoc dummy.md -s -o dummy_arxiv.tex --to=latex -V geometry:margin=2.5cm -V fontsize=11pt` + `tools/tectonic-portable/tectonic.exe dummy_arxiv.tex` → exit `0`, produced clean 58,190-byte `dummy_arxiv.pdf`.
- **What the generated DOCX looks like (XML inspection):**
  - **Passed natively:** A4 page geometry (`11906 × 16838` twips), 2.5 cm margins (`1417` twips all sides), AIP header banner (`word/media/image1.png`) preserved; `#` / `##` / `###` mapped directly to AIP's Czech style IDs **`Nadpis1`**, **`Nadpis2`**, **`Nadpis3`** (Arial 15/13/12 pt Bold); math converted to **4 native Word OMML objects**; pipe table converted to **1 native Word table**; 300 DPI PNG embedded cleanly; `::: {custom-style="References"}` mapped directly to AIP's **`References`** style (Arial 9 pt).
  - **Four small items requiring a ~40-line Python XML post-processor in `build_paper_i.py`:**
    1. Pandoc assigns `FirstParagraph` and `BodyText` to body paragraphs (synthesized styles not in `000037.docx`) → post-processor rewrites both to `Normln` (Palatino Linotype 11 pt, single spacing, left-justified).
    2. Pandoc assigns `TableCaption` and `ImageCaption` to captions → post-processor rewrites both to AIP's `FigTab` (Arial 10 pt Italic, centered), verifies table caption sits above the table and figure caption sits below the figure, and replaces symbolic caption prefixes with native Word `SEQ Table \* ARABIC` / `SEQ Figure \* ARABIC` fields + bookmarks (and in-text `<<ref:...>>` with Word `REF` fields).
    3. Pandoc assigns `Title` and `Author` to YAML front matter → post-processor formats the front-matter block (Title, Authors/ORCIDs, Affiliations, Correspondence, Structured Abstract, Keywords, Additional Information and Declarations) in `Normln` matching `000037.docx`'s exact layout.
    4. Numbered display equations → post-processor wraps display equations in AIP's borderless 2×1 table with a native Word `SEQ Equation \* ARABIC` field inside parentheses in the right-hand `Textpspvku` cell (never hard-typed `(1)`).

---

## 4. References Audit Against AIP's WoS / Scopus Preference (`references.bib`, 29 Entries)

Rechecked all 29 entries of [references.bib](references.bib) on **2026-12-30** against OpenAlex, Crossref/DataCite DOIs, and publisher pages.

### 4.1 WoS / Scopus-Indexed Peer-Reviewed & Accepted Entries (17 / 29 — Retain)

| BibTeX Key | Year | Venue | Indexing (WoS / Scopus) | AIP Action |
| --- | :---: | --- | --- | --- |
| `apicella2027stochasticity` | 2027 | *Neurocomputing* (Elsevier, 714:135822) | WoS SCIE + Scopus | **Keep** |
| `spieker2026metamorphic` | 2026 | *IEEE COMPSAC 2026* (pp. 2477–2482) | WoS CPCI + Scopus | **Keep** |
| `donnelly2026universe` | 2026 | *AISTATS 2026* (PMLR 300, pp. 802–810) | Scopus (PMLR) | **Keep** |
| `gao2026uncertainty` | 2026 | *ICPRAM 2026* (SciTePress, pp. 435–442) | WoS CPCI + Scopus | **Keep** |
| `cavus2026rashomon` | 2026 | *Information Systems Frontiers* (Springer) | WoS SCIE + Scopus | **Keep** |
| `haghighat2026resolving` | 2026 | *AAAI 2026* (40(44):37435–37442) | WoS CPCI + Scopus | **Keep** |
| `hwang2026multiplicity` | 2026 | Accepted at *NeurIPS 2026* (Eval. & Datasets Track; proceedings not yet posted; arXiv:2601.12654) | Scopus (once proceedings posted) | **Keep** (primary peer-reviewed anchor; recheck proceedings URL/pages before submission) |
| `hwang2025representation` | 2025 | *ACM FAccT 2025* (pp. 1588–1601) | WoS CPCI + Scopus | **Keep** |
| `lin2025credit` | 2025 | *Risks* (MDPI, 13(12):238) | WoS ESCI + Scopus | **Keep** |
| `saadallah2025regularization` | 2025 | *CEUR Workshop Proceedings* (Vol. 4017, pp. 9–16) | Scopus (CEUR-WS) | **Keep** (optional if cited in Related Work) |
| `kobylinska2024medical` | 2024 | *IEEE JBHI* (28(11):6454–6465) | WoS SCIE + Scopus | **Keep** |
| `gunasekaran2024mamcr` | 2024 | *SN Computer Science* (Springer, 5(5):503) | WoS ESCI + Scopus | **Keep** |
| `rudin2024amazing` | 2024 | *ICML 2024* (PMLR 235) | Scopus (PMLR) | **Keep** |
| `biecek2024question` | 2024 | *ICML 2024* (PMLR 235, pp. 3996–4006) | Scopus (PMLR) | **Keep** |
| `laberge2023partial` | 2023 | *JMLR* (24(364):1–50) | WoS SCIE + Scopus | **Keep** (add JMLR URL alongside arXiv DOI) |
| `muller2023empirical` | 2023 | *ECML PKDD 2023* (Springer LNCS, pp. 462–478) | WoS CPCI + Scopus | **Keep** |
| `donnelly2023rid` | 2023 | *NeurIPS 2023* (pp. 6267–6279) | Scopus | **Omit from AIP submission** (author decision, 2026-12-30) — removed to make space for `ribeiro2016why`; the same group's work is covered by `donnelly2026universe`. Entry kept in `references.bib` as a literature record. |

### 4.2 Non-Indexed Project Boundary Citations (3 / 29)

| BibTeX Key | Year | Venue / Type | Published Version? | AIP Action & Reason |
| --- | :---: | --- | --- | --- |
| `herrera2026agreement` | 2026 | *Advances in Artificial Intelligence Research* (Vol. 6) | Published (DOI `10.54569/aair.2067827`; not WoS/Scopus) | **Keep** — required boundary citation (ADR-0025 point 3: names per-seed refitting as future work). |
| `herrera2026dataset` | 2026 | Zenodo archive v0.15.0 (Paper F code/data; Paper F accepted in *JCSI* Vol. 41, 2026) | Dataset DOI `10.5281/zenodo.23325483`; *JCSI* article in press (not WoS/Scopus) | **Keep** — required boundary citation (ADR-0025 point 3: motivates separating sources of variation and documents the 16-dataset OpenML pool). |
| `herrera2026framework` | 2026 | *RIMI* (No. 3) | Published (DOI `10.69850/rimi.vi3.307`; not WoS/Scopus) | **Omit from AIP submission** unless needed — omitting limits self-citations to 2 and increases the WoS/Scopus share. |

### 4.3 Preprints (9 / 29 — Rechecked 2026-12-30; None Published in a Peer-Reviewed Venue Yet)

| BibTeX Key | Year | Identifier | Published Version Found (2026-12-30)? | AIP Action & Reason |
| --- | :---: | --- | --- | --- |
| `caraker2026firstmover` | 2026 | `arXiv:2603.22346` | No (under major revision at TMLR; OpenAlex/search confirm preprint only) | **Keep as preprint** — direct concurrent boundary for H2 / XGBoost collinearity and seed-vs-data variance decomposition (`ANALYSIS_PLAN.md` Sec. 5); clearly labelled preprint, no Paper I claim rests on it alone. |
| `pant2026calibrating` | 2026 | `10.5281/zenodo.23449898` (v1.0) | No (self-archived preprint only) | **Keep as preprint** — direct concurrent boundary on bootstrap retraining vs input noise (`ANALYSIS_PLAN.md` Sec. 5); clearly labelled preprint, no Paper I claim rests on it alone. |
| `xiang2026roshap` | 2026 | `arXiv:2605.15154` | No (preprint only) | **Omit from AIP submission** — not indexed in WoS/Scopus and not required for boundary positioning. |
| `rawal2026disambiguate` | 2026 | `arXiv:2601.08703` | No (non-archival MURE Workshop at AAAI 2026) | **Omit from AIP submission** — non-archival; Rashomon disambiguation is already covered by WoS/Scopus `laberge2023partial`, `cavus2026rashomon`. |
| `zhu2026interval` | 2026 | `arXiv:2610.11953` | No (preprint only) | **Omit from AIP submission** — non-indexed preprint; not needed for Paper I claims. |
| `williams2026bagging` | 2026 | `arXiv:2604.17694` | No (preprint only) | **Omit from AIP submission** — non-indexed preprint; seed stochasticity is covered by WoS/Scopus `apicella2027stochasticity`. |
| `fataki2026nids` | 2026 | `arXiv:2612.24426` | No (submitted preprint only) | **Omit from AIP submission** — non-indexed domain preprint (NIDS); not needed. |
| `bensmail2025genepanels` | 2025 | `arXiv:2512.22240` | No (preprint only) | **Omit from AIP submission** — non-indexed preprint on hyperparameter-grid sensitivity; our design fixes hyperparameters. |
| `li2024guidance` | 2024 | `arXiv:2407.18482` | No (preprint / CoRR only) | **Omit from AIP submission** — non-indexed preprint; Rashomon attribution guidance is covered by `laberge2023partial`, `kobylinska2024medical`, `rudin2024amazing`. |

**Resulting AIP manuscript bibliography profile (22 citations):** the 20 retained entries above plus **two** foundational method citations: `lundberg2017unified` (Lundberg & Lee, 2017, NeurIPS; SHAP and KernelSHAP; arXiv DOI `10.48550/arXiv.1705.07874`, checked against DataCite on 2026-12-30; no pages, as in the official BibTeX) and `ribeiro2016why` (Ribeiro, Singh & Guestrin, 2016, KDD '16, pp. 1135–1144; LIME; DOI `10.1145/2939672.2939778`, checked against Crossref on 2026-12-30). This is **18 / 22 (81.8%)** WoS/Scopus-indexed peer-reviewed or accepted-NeurIPS works, **2** required project boundary citations (Papers E & F) and **2** explicitly labelled concurrent preprints (`caraker2026firstmover`, `pant2026calibrating`).

**Recency (project rule, `.aceconfig`: at least 80% of the list from 2024 or later):** **18 / 22 (81.8%)**. Pre-2024 entries: `laberge2023partial`, `muller2023empirical`, `lundberg2017unified`, `ribeiro2016why`. Author decisions (2026-12-30): `donnelly2023rid` removed and `ribeiro2016why` added; **no further pre-2024 entry** (one more gives 18 / 23, 78.3%, and fails the rule). TreeSHAP, random forest and XGBoost are therefore named in Methods by their software and version (`shap`, `scikit-learn`, `xgboost`), without a separate reference. All retained preprints will be rechecked once more immediately before submission.
