# Paper H (RI-006 / G2) — Venue: Journal of Computer Sciences Institute (JCSI)

**Venue locked by the author on 2026-12-08.**  
*Journal of Computer Sciences Institute* (J. Comput. Sci. Inst.), Lublin University of Technology, Poland. ISSN 2544-0764 (online). Site: <https://ph.pollub.pl/index.php/jcsi/about/submissions>.

---

## 1. Binding Journal Rules (Verified Against 2025 JCSI Template & Paper F Acceptance)

| Item | Requirement |
|---|---|
| Language | English only |
| Length | **4 to 8 pages** (target **7.5–8 pages**, ~4,200–4,800 words including figures & tables) in the 2025 JCSI DOCX template |
| Layout | A4, two columns (8 cm each, 1 cm gap), margins 2.5 cm top/bottom, 2.0 cm left/right, Times New Roman 10 pt, single-spaced, justified |
| Upload files | Double-blind initial submission (`blind.docx` + matching `.pdf`); camera-ready after acceptance as `surname_of_corresponding_author.docx` + `.pdf` |
| Abstract | **At most 800 characters, spaces included** (~115–125 words) |
| Keywords | 3 to 6, separated by semicolons |
| Section 1 | **Introduction** — literature review (2020–2025), purpose, research gap, and **explicitly stated research hypothesis** |
| Section 2 | **Materials and methods** — 16-dataset pool, tree ensembles, RCA-005 exact TreeSHAP & 50k LIME references, budget grids, statistical tests |
| Section 3 | **Selected results** — 3 compact tables + 4 figures; full per-dataset/per-seed tables archived on GitHub & Zenodo |
| Section 4 | **Discussion and conclusions** — explicit evaluation against Section 1 hypotheses, named **"Possible sources of error"** paragraph, **2–3 numbered original conclusions**, future work |
| Figures | Centered in single column (8 cm) or full width (17 cm), caption below, ≥ 300 DPI PNG + vector PDF/SVG master, **alternative description (alt-text) required for every figure** |
| Tables | Numbered, title above, font at most 2 pt smaller than body text |
| References | Numbered `[1]` in order of first citation; active DOI links; exact JCSI punctuation (`vol(issue) (year) pages.`, conferences as `In Name (year) pages.`, every entry ending with `.`); 15–22 references, minimal self-citation (≤ 2) |
| Declarations | **Generative AI declaration** (dedicated paragraph before References + submission-system entry naming tools and purpose), Conflict of Interest, Data & Code availability (GitHub + Zenodo DOI) |
| Fees & Licence | Zero APC / publication fees; CC BY 4.0 |
| Checks | Double-blind peer review + Crossref Similarity Check (iThenticate) |

---

## 2. Coordination with Paper F (Accepted in JCSI Vol. 41, 2026)

1. **Zero overlap of splits, models, or research question:** Paper F (*How Dataset-Dependent Are Tabular Explainability Benchmarks?*, accepted in JCSI Vol. 41, 2026) studied *cross-dataset rank transferability*. Paper H reuses only the 16 public OpenML dataset IDs and loader code, executing brand-new train/test splits, fresh tree models, and a completely distinct *compute-budget convergence* benchmark (640,000 explanations).
2. **Self-citation & similarity hygiene:** Cite Paper F once in Section 2 to disclose dataset-pool reuse transparently, cite Paper A at most once for the ACE evaluation framework (≤ 2 self-citations total), and draft 100% original prose so iThenticate similarity remains negligible.
3. **Proactive coverage of JCSI Reviewer A lessons from Paper F:** Report both Top-3 and Top-5 overlap (justifying $k$ explicitly) and formally test dataset feature-type stratification (pure-numeric vs. mixed/categorical, H4).
4. **Target issue:** Submitting in December 2026 targets **Vol. 43 (30 June 2027)** comfortably, with upside for **Vol. 42 (30 March 2027)** if review matches Paper F's turnaround.

---

## 3. Git & Zenodo Archival Policy

- **Tracked in Git (branch `paper/h-budget-quality`) and frozen in a tagged Zenodo release:**
  - All aggregated confirmatory & hypothesis-test tables (`outputs/analysis/paper_h/full/`).
  - All 160 compressed raw instance-level shard files (`experiments/exp_h/full/**/*.jsonl.gz` + `*.done`, 20.14 MB total, ~125 KB/file) so any reviewer or reader can re-run `scripts/paper_h_analyze.py` and `scripts/paper_h_hypotheses.py` bit-for-bit without repeating the 32.5-hour sweep.
  - All figure generator scripts, vector masters, PNG exports, alt-text file, and manuscript sources under `docs/reports/paper_h/`.
- **Optional Sakana exploratory track:** Kept strictly out of the confirmatory JCSI manuscript and documented transparently in [SAKANA_PROVENANCE.md](SAKANA_PROVENANCE.md) for doctoral governance.
