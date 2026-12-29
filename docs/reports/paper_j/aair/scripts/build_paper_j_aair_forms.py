#!/usr/bin/env python3
"""Cover letter and copyright form of Paper J for AAIR.

    python docs/reports/paper_j/aair/scripts/build_paper_j_aair_forms.py

The letter is built on the journal's cover-letter template (Paper E's journal_files/, local only);
the form on Paper E's unsigned copyright form, where only the title changes. Both take the title from
paper_j_aair_source.md. Reviewer names, dates and signatures are left for the author: once they are
filled in, do not run this script again, it overwrites both files.
"""
import copy
import re
import shutil
import subprocess
from pathlib import Path

import docx
from docx.enum.text import WD_COLOR_INDEX

HERE = Path(__file__).resolve().parents[1]
PAPER_E = HERE.parents[1] / "paper_e/aair_journal"
OUT = HERE / "submission"
AUTHOR = "Jonathan Herrera-Vásquez"
TITLE = re.search(r"^@title:\s*(.+)$", (HERE / "paper_j_aair_source.md").read_text(encoding="utf-8"),
                  re.M).group(1).strip()
PAPER_E_TITLE = ("Do Explainers Agree on Which Features Matter? Instance-Level Agreement between "
                 "SHAP and LIME")

PARAGRAPHS = [
    "With regard to the last statement: another manuscript by the author, “" + PAPER_E_TITLE + "” "
    "(no. 2067827), was submitted to this journal on October 22, 2026 and published on December 16, "
    "2026 (doi: https://doi.org/10.54569/aair.2067827). The present manuscript addresses a different "
    "question, cites that article and reproduces none of its results.",
    "The present study proposes a four-axis taxonomy of evaluation metrics for post-hoc explanations "
    "and a codebook of yes/no questions from which the codes are derived by rule. It applies the "
    "codebook to every metric of two open toolkits, Quantus and OpenXAI, states which claim each kind "
    "of score admits, and proposes a reporting checklist. It fits the journal's scope in machine "
    "learning and explainable artificial intelligence, and is submitted as a research article.",
    "An earlier form of the taxonomy is a chapter of the author's doctoral thesis, which has not been "
    "deposited. The use of a language model in the study is declared in the manuscript.",
    "Two copies of the manuscript are enclosed: one with the author's name and details, and one blinded "
    "copy for double-blind review. The separate title page states the relation to the author's earlier work.",
    "The Turkish title is a machine-assisted translation, and the author does not speak Turkish. The "
    "editorial office is kindly asked to correct it where needed.",
    "The format follows the journal's manuscript template file. Where the writing-rules page differs "
    "from it (columns, font, margins, headers), the template was followed; the limits of the page for "
    "pages, figures and tables, references, abstract and keywords are met.",
]


def set_text(p, text, mark=None):
    """Put the text in the first run (its format is kept); highlight the part named by mark."""
    first = p.runs[0]
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)
    for el in p._p.xpath("./w:proofErr"):
        p._p.remove(el)
    first.text = text if not mark else text[:text.index(mark)]
    if mark:
        r = p.add_run(mark)
        r.font.highlight_color = WD_COLOR_INDEX.YELLOW


def one(d, start):
    hits = [p for p in d.paragraphs if p.text.strip().startswith(start)]
    assert len(hits) == 1, (start, len(hits))
    return hits[0]


def properties(d, title):
    cp = d.core_properties
    cp.author = cp.last_modified_by = AUTHOR
    cp.title, cp.comments = title, ""


def letter():
    d = docx.Document(str(PAPER_E / "journal_files/cover_letter_template.docx"))
    opening = one(d, "I enclose herewith")
    set_text(opening, f"I enclose herewith a manuscript entitled “{TITLE}” for evaluation of possible "
                      "publication in Advances in Artificial Intelligence Research (AAIR).")
    last = one(d, "Any manuscript of the author")
    set_text(last, last.text.strip().rstrip(".") + ", except for the article named below.")
    reviewers = one(d, "Here are the suggestions")
    for text in PARAGRAPHS:
        for t in (text, ""):
            el = copy.deepcopy(opening._p)
            reviewers._p.addprevious(el)
            p = docx.text.paragraph.Paragraph(el, opening._parent)
            set_text(p, t)
    set_text(one(d, "Corresponding author"),
             f"Corresponding author of the manuscript: {AUTHOR}, Universidad Americana de Europa (UNADE), "
             "Department of Computer Science, Cancún, Quintana Roo, Mexico; jonnabio@gmail.com; "
             "https://orcid.org/0000-0002-7149-6635")
    set_text(one(d, "Submission"), "Submission Date: [Month Day, Year]", "[Month Day, Year]")
    properties(d, "Cover letter")
    return d, OUT / "paper_j_aair_cover_letter.docx"


def form():
    d = docx.Document(str(PAPER_E / "submission/paper_e_aair_copyright_form.docx"))
    set_text(one(d, "All authors of the manuscript titled"),
             f"All authors of the manuscript titled: “{TITLE}”")
    properties(d, "Copyright transfer form")
    assert PAPER_E_TITLE not in d.element.xml
    return d, OUT / "paper_j_aair_copyright_form.docx"


def main():
    outs = []
    for d, out in (letter(), form()):
        d.save(str(out))
        outs.append(str(out))
    soffice = shutil.which("soffice")
    if soffice:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(OUT), *outs],
                       check=True, capture_output=True, timeout=300)
    print("OK:", *(Path(o).name for o in outs))


if __name__ == "__main__":
    main()
