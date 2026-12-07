# Paper G, revision 1 — items, remediation and changes

Editor's items E-1 to E-4 (`DECISION_LETTER.md`). Each change C-### names the item it answers.
No result, number, figure, table or claim of the study changed; the manuscript is still 16
pages (journal limit 16), and `register_paper_g.py` and `verify_claims.py` pass.

## Items

| Item | Request | Analysis | Remediation | Changes |
|---|---|---|---|---|
| E-1 | Label the equations "Equation"; they show only "(1)"–"(5)" | Five numbered display equations; the text already cited them as "Equation (n)" but the number beside each equation was "(n)" alone | Each equation now carries "Equation (n)" at the right margin, the same form the text cites | C-001 |
| E-2 | CRediT roles of each author, if more than one | Single author; the submitted file deferred the statement to acceptance | CRediT statement given now, for the single author (name withheld for double-blind review), 12 of the 14 roles; Funding acquisition and Supervision stated as not applying | C-002 |
| E-3 | Final APA 7 check, reference by reference; some references have no DOI | 50 references checked one by one against APA 7 and their DOI or publisher record. 8 had no DOI: 5 published works whose publisher assigns none (NeurIPS 2017 and 2019, TMLR, ICLR) and 3 masked self-citations. 18 entries had another APA 7 departure | DOI wherever one exists (43 of 51); each of the 8 without one justified (`REFERENCE_AUDIT.md`); 18 entries corrected | C-003 to C-008 |
| E-4 | Cite an article of *Informática y Sistemas* | No article of the journal was cited | Jumbo Castillo et al. (2025), *Informática y Sistemas* 9(1), 41–51, DOI 10.33936/isrtic.v9i1.7406, cited in the Introduction where its finding bears on the study (biased outcomes of opaque AI software in credit evaluation and recidivism prediction, domains of two of the study's datasets, German credit and COMPAS) | C-009 |

## Changes

| Id | Item | Change | Where |
|---|---|---|---|
| C-001 | E-1 | "Equation (1)" … "Equation (5)" beside each display equation | `scripts/build_paper_g.py` (`equations_for_word`) |
| C-002 | E-2 | Author contributions: CRediT roles of the single author | `paper_g_draft.md`, Author contributions |
| C-003 | E-3 | Article number in place of pages for 7 journal articles (Aggul, Bilodeau, Li, Mitruț, Parashar, Salih, Šimić) | `scripts/verify_references.py` (`csl_entry`) |
| C-004 | E-3 | Year of the version of record's issue or printed volume for 5 entries first published online (Salih and Nieradzik 2025; Duan 2025; Knab and Ademi 2026); in-text citations follow | `references.toml` |
| C-005 | E-3 | NeurIPS series title and volume separated (Agarwal 35, Klein 37, Decker 38), as for the other NeurIPS entries | `references.toml` |
| C-006 | E-3 | Editors of the edited volume of Akhavan Rahnama (2024) listed (APA 7: first 19, ellipsis, last) | `scripts/verify_references.py` |
| C-007 | E-3 | Self-citations in APA 7 masked-review form: "Author (2026a)", "[Details omitted for masked review]" | `scripts/verify_references.py` |
| C-008 | E-3 | Non-standard hyphen in "Raisi-Estabragh" replaced | `scripts/verify_references.py` |
| C-009 | E-4 | New reference Jumbo Castillo et al. (2025) and one sentence in the Introduction, first paragraph | `references.toml`, `paper_g_draft.md` |

## Open item for the author

- **Bommer et al. (2024)**, *Artificial Intelligence for the Earth Systems* 3(3): the article
  probably has an e-locator (article number). The DOI record registers none, and the publisher's
  page refused automated reading, so none was added. Check the article's PDF; if it prints one,
  add `page = "<e-locator>"` to `bommer2024` in `references.toml` and rebuild.
- **CRediT and blinding:** the statement names no one, to keep the file blind. If the editor wants
  the name, it is one line in `paper_g_draft.md`.
