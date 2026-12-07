#!/usr/bin/env python3
"""Paper G, revision 1: reference-by-reference APA 7 audit (editor's item 3).

Reads the bibliography printed in the submitted and the revised .docx and writes
REFERENCE_AUDIT.md: one row per printed reference, its DOI status, and what revision 1 changed.
The justification of each reference without a DOI is stated in NO_DOI below; it is checked
against the list, so a new entry without a DOI and without a justification fails the script.

    .venv/Scripts/python.exe docs/reports/paper_g/revision_1/scripts/reference_audit.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document

REV = Path(__file__).resolve().parents[1]
G = REV.parent
SUBMITTED = G / "submission" / "paper_g_blind.docx"
REVISED = REV / "build" / "paper_g_rev1_blind.docx"
OUT = REV / "REFERENCE_AUDIT.md"

# First author (as printed) -> why the version of record has no DOI. Checked 2026-12-07 against
# Crossref (bibliographic search: no DOI for the version of record), the publisher's page and
# DataCite (the arXiv preprint DOI, which is a different version and is not cited for it).
NO_DOI = {
    "Lundberg": "NeurIPS 2017 (vol. 30). NeurIPS assigns no DOI to its proceedings before 2022 "
                "(DOIs 10.52202 start with vol. 35); the official proceedings page is cited. "
                "The arXiv preprint has 10.48550/arXiv.1705.07874, a different version.",
    "Yeh": "NeurIPS 2019 (vol. 32), no DOI for the reason above; official proceedings page "
           "cited. Preprint: 10.48550/arXiv.1901.09392.",
    "Hooker": "NeurIPS 2019 (vol. 32), no DOI for the reason above; official proceedings page "
              "cited. Preprint: 10.48550/arXiv.1806.10758.",
    "Krishna": "Transactions on Machine Learning Research publishes on OpenReview and assigns no "
               "DOI; the OpenReview record of the accepted article is cited. Preprint: "
               "10.48550/arXiv.2202.01602.",
    "Zheng": "ICLR 2025 publishes on OpenReview and assigns no DOI; the OpenReview record of the "
             "accepted paper is cited. Preprint: 10.48550/arXiv.2410.02970.",
    "Author": "Own earlier study, masked for double-blind review (APA 7 masked-review form). "
              "Full reference, with DOI where one exists, restored at acceptance.",
}

# First author -> change made in revision 1 (APA 7 check).
CHANGES = {
    "Jumbo Castillo": "NEW: article of Informática y Sistemas (editor's item 4); English "
                      "translation of the title in brackets; pages 41–51 from the journal page "
                      "(the DOI record holds \"X-Y\")",
    "Author": "Masked-review form of APA 7: \"Author\" and \"[Details omitted for masked "
              "review]\" (was \"Anonymous\" with a descriptive title)",
    "Aggul": "Article number added (1934235)",
    "Bilodeau": "Article number added (e2304406120)",
    "Li": "Article number added (2)",
    "Mitruț": "Article number added (338)",
    "Parashar": "Article number added (27)",
    "Šimić": "Article number added (26607)",
    "Salih": "Year of the issue of the version of record, 2025 (was 2024, online first); "
             "article number added (2400304); non-standard hyphen in Raisi-Estabragh corrected",
    "Nieradzik": "Year of the issue of the version of record, 2025 (was 2024, online first)",
    "Duan": "Year of the printed volume (ECCV 2024 proceedings), 2025 (was 2024, online first)",
    "Knab": "Year of the printed volume (xAI 2025 proceedings), 2026 (was 2025, online first)",
    "Ademi": "Year of the printed volume (xAI 2025 proceedings), 2026 (was 2025, online first)",
    "Agarwal": "Series title and volume separated: Advances in Neural Information Processing "
               "Systems, 35 (was \"Systems 35\")",
    "Klein": "Series title and volume separated (vol. 37)",
    "Decker": "Series title and volume separated (vol. 38)",
    "Akhavan Rahnama": "Editors of the edited volume added (were omitted)",
}
OPEN = {
    "Bommer": "Journal article with an e-locator in the publisher's PDF; the DOI record "
              "registers none and the publisher's page refused automated reading. To be "
              "checked by the author before submission (open item).",
}


def bib(path: Path) -> list[str]:
    ps = [p.text for p in Document(str(path)).paragraphs]
    i = max(k for k, t in enumerate(ps) if t.strip() == "Bibliographic references")
    return [t.strip() for t in ps[i + 1:] if t.strip()]


def first(entry: str) -> str:
    return re.split(r",|\.\s\(", entry, maxsplit=1)[0].strip()


def main() -> int:
    old, new = set(bib(SUBMITTED)), bib(REVISED)
    rows, missing = [], []
    for n, e in enumerate(new, 1):
        f = first(e)
        doi = re.search(r"https://doi\.org/\S+", e)
        if doi:
            status = "DOI"
        elif f in NO_DOI:
            status = "No DOI, justified"
        else:
            status = "NO DOI, NOT JUSTIFIED"
            missing.append(f)
        note = CHANGES.get(f, "")
        if e not in old and not note:
            missing.append(f"{f}: changed without a recorded reason")
        if f in OPEN:
            note = (note + "; " if note else "") + "OPEN: " + OPEN[f]
        rows.append(f"| {n} | {e.replace('|', '/')} | {status} | {note or 'Checked; no change'} |")
    no_doi = [f"| {k} | {v} |" for k, v in NO_DOI.items()]
    with_doi = sum("https://doi.org/" in e for e in new)
    text = "\n".join([
        "# Paper G, revision 1 — reference-by-reference APA 7 audit",
        "",
        "Generated by `scripts/reference_audit.py` from the bibliography printed in "
        "`build/paper_g_rev1_blind.docx`; do not edit. Editor's item 3 (2026-12-07).",
        "",
        f"**{len(new)} references; {with_doi} with DOI; {len(new) - with_doi} without, each "
        "justified below.** Every DOI resolves and agrees with its record "
        "(`scripts/verify_references.py`, `../REFERENCE_VERIFICATION.md`).",
        "",
        "Rules applied (APA 7, 7th ed.): DOI as https URL whenever one exists, else the URL of "
        "the version of record; year of the issue or printed volume of the version of record; "
        "article number in place of pages; editors of edited volumes; title of a non-English "
        "work followed by its English translation in brackets; masked-review form for the "
        "author's own work.",
        "",
        "## References without a DOI",
        "",
        "| First author | Why there is no DOI |",
        "|---|---|",
        *no_doi,
        "",
        "## Every reference",
        "",
        "| # | Reference as printed | DOI | Revision 1 |",
        "|---:|---|---|---|",
        *rows,
        "",
    ])
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.name}: {len(new)} references, {with_doi} with DOI")
    if missing:
        print("PROBLEMS:\n  " + "\n  ".join(missing))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
