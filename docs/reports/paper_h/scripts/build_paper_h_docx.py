#!/usr/bin/env python3
"""Paper H in the Word template of Journal of Computer Sciences Institute.

    python docs/reports/paper_h/scripts/build_paper_h_docx.py [--no-pdf]

Reads paper_h.tex (written by build_paper_h.py; run that first) and writes, to submission/:

    herrera-vasquez.docx, herrera-vasquez.pdf   the manuscript in the journal's template and
                                                the same printed by Word, under the name the
                                                journal asks for (surname of the
                                                corresponding author)
    paper_h_blind.docx, paper_h_blind.pdf       the same without author data

Adapted from docs/reports/paper_f/scripts/build_paper_f_docx.py, the builder of Paper F's
accepted JCSI files (the editor's format requests of 2026-10-13 are kept: references in the
form of the template's examples, a hard space after every one-letter word, no index letter
for a single author).

The journal's file (venue/template/JCSI_template_2025.docx, downloaded from
https://ph.pollub.pl/index.php/jcsi/libraryFiles/downloadPublic/280 and not redistributed
here) is the package: its styles, headers, footers and settings are kept, and only the body
is replaced. Every paragraph takes a style of the template.

How the body is made:
1. The title block is written in the template's own paragraphs (one column).
2. The text from the Introduction on is converted by pandoc (through Quarto): native Word
   equations, tables, links and the embedded figures. Citations are numbered in the order
   of the reference list BibTeX wrote (elsarticle-num, order of first citation), and the
   list is printed from that same file.
3. The paragraphs get the template's styles; each numbered equation goes into the
   template's two-cell formula table; Figures 1-4 and Table 3 span the page, between
   continuous section breaks; the other tables stay in their column. Lists take the
   template's "Bulleted list" and "Numbered list" styles; each numbered list restarts at 1.

Checks (the build fails on any of them):
- every paragraph has a style of the template; every \\ref and citation is resolved;
- the equations in Word are those of the source;
- RCA-007 / RCA-002 number check (scripts/paper_h_build_paper.verify_numbers): no sign or
  bare number is a Word equation, and every decimal and negative number of the source
  reaches the Word text;
- abstract at most 800 characters with spaces, 3-6 keywords (author guidelines);
- 4 to 8 pages as Word prints them (author guidelines);
- the blind files carry no author data.

Word (through COM) repaginates, counts the pages and prints the PDF. Without Word the
.docx files are still written; pass --no-pdf.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[4]
H = Path(__file__).resolve().parents[1]
OUT = H / "submission"
TEMPLATE = H / "venue" / "template" / "JCSI_template_2025.docx"
TECTONIC = ROOT / "tools" / "tectonic-portable" / (
    "tectonic.exe" if sys.platform == "win32" else "tectonic")
sys.path.insert(0, str(ROOT / "scripts"))
from paper_h_build_paper import plain_signs, verify_numbers  # noqa: E402  (RCA-007 guard)

MIN_PAGES, MAX_PAGES = 4, 8
ABSTRACT_MAX = 800
TEXT_WIDTH_EMU = 6_050_000          # a little under the 17 cm between the margins
FIGURES = ["fig1_h1_saturation_elbows", "fig2_h2_underdetermined_cliff",
           "fig3_h3_pareto_frontier", "fig4_h4_feature_type_split"]
# Alternative descriptions of the tables, by the journal's rules (what the rows and columns
# are; no number: the values are in the tables, which the claim registry checks).
TABLE_ALT = [
    ("Experimental design and dataset pool",
     "One row for each part of the design: the two dataset strata, the models, the "
     "replicates, the KernelSHAP budgets and background sizes, and the LIME budgets. "
     "Columns: datasets or levels, encoded width, and scope."),
    ("KernelSHAP with the library default and with full regression",
     "One row for each sample budget. Columns: rank correlation and error against the exact "
     "reference for the library default, which keeps at most ten features, and for full "
     "regression."),
    ("Power-law fits and elbows",
     "One row for each explainer, model and measure. Columns: the fitted ceiling, scale and "
     "exponent, the grid elbow, the continuous elbow with its bootstrap interval, and the "
     "absolute elbow."),
    ("Selected KernelSHAP operating points",
     "One row for each pair of background size and coalition budget. Columns: rank "
     "correlation and error against the largest-background exact reference, and the mean "
     "time per explanation."),
    ("Repeat stability by feature type",
     "One row for each method. Columns: median repeat stability on pure-numeric and on "
     "mixed or categorical datasets, the difference, and the tests of the difference."),
]
AUTHOR = "Jonathan Herrera-V\u00e1squez"
AFFILIATION = ("Department of Computer Science, Universidad Americana de Europa (UNADE), "
               "Canc\u00fan, Quintana Roo, Mexico")
EMAIL = "jonnabio@gmail.com"
ORCID = "0000-0002-7149-6635"
BLIND_AUTHOR = "Author information omitted for double-blind review"
FULL_NAME = "herrera-vasquez"
BLIND_NAME = "paper_h_blind"

PAGE = ('<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1418" w:right="1134" w:bottom="1418" '
        'w:left="1134" w:header="709" w:footer="709" w:gutter="0"/>')
SECT_TWO = (f'<w:sectPr><w:type w:val="continuous"/>{PAGE}<w:cols w:num="2" w:space="567"/>'
            '<w:docGrid w:linePitch="360"/></w:sectPr>')
SECT_ONE = (f'<w:sectPr><w:type w:val="continuous"/>{PAGE}<w:cols w:space="708"/>'
            '<w:docGrid w:linePitch="360"/></w:sectPr>')
HEADER_SLOT = "<!--header of the text pages-->"
SMALL = '<w:sz w:val="16"/><w:szCs w:val="16"/>'      # 8 pt, two points under the text
MONO = ('<w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/>'
        '<w:sz w:val="18"/><w:szCs w:val="18"/>')   # code at 9 pt, within the two-point allowance
LIST_INDENT = '<w:ind w:left="284"/>'              # the left indent of the template's lists
RESTART_NUM_BASE = 900                                # numIds added for list restarts


def run(cmd: list[str], cwd: Path) -> None:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    if r.returncode:
        sys.exit(f"{cmd[0]} failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")


def alt_texts() -> list[str]:
    """The figure descriptions of figures/ALT_TEXT.md, in figure order."""
    md = (H / "figures" / "ALT_TEXT.md").read_text(encoding="utf-8")
    out = []
    for name in FIGURES:
        m = re.search(r"^## Figure \d+ \(`" + name + r"`\)\s*\n(.+?)(?=\n## |\Z)", md,
                      flags=re.S | re.M)
        if not m:
            sys.exit(f"figures/ALT_TEXT.md has no description of {name}")
        out.append(" ".join(m.group(1).split()))
    return out


# --- LaTeX side -------------------------------------------------------------------

def resolve_full(tex: str, full: bool) -> str:
    """Keep one branch of every \\iffull ... [\\else ...] \\fi block."""
    def pick(m: re.Match) -> str:
        return (m.group(1) if full else (m.group(2) or ""))
    return re.sub(r"\\iffull\b(.*?)(?:\\else\b(.*?))?\\fi\b", pick, tex, flags=re.DOTALL)


def reference_list() -> list[tuple[str, str]]:
    """(key, LaTeX text) of every reference, in the order BibTeX wrote them."""
    stub = H / "_docx_bbl.tex"
    stub.write_text("\\def\\fullversion{}\n\\input{paper_h}\n", encoding="utf-8")
    try:
        run([str(TECTONIC), "-X", "compile", "--keep-intermediates", "--outdir", str(OUT),
             stub.name], H)
        bbl = (OUT / "_docx_bbl.bbl").read_text(encoding="utf-8")
    finally:
        stub.unlink(missing_ok=True)
        for ext in (".aux", ".bbl", ".blg", ".out", ".pdf", ".log"):
            (OUT / f"_docx_bbl{ext}").unlink(missing_ok=True)
    items = []
    for key, text in re.findall(r"\\bibitem\{([^}]+)\}(.*?)(?=\\bibitem\{|\\end\{thebibliography\})",
                                bbl, flags=re.DOTALL):
        text = " ".join(text.split())
        # The journal's format ends an entry with ", https://doi.org/...".
        text = re.sub(r"\.?\s*(?:\\newblock\s*)?\\href\s*\{([^}]*)\}\s*\{\\path\{[^}]*\}\}\.?",
                      r", \\url{\1}", text)
        text = re.sub(r"\s*\\newblock\s*", " ", text)
        if "\\href" in text:
            sys.exit(f"reference {key}: a form this script does not convert:\n{text}")
        items.append((key, jcsi_reference(key, text)))
    return items


def jcsi_reference(key: str, text: str) -> str:
    """An entry of elsarticle-num in the form of the template's examples.

    The template writes the year in brackets after the source and the pages after it, with
    no "pp." and no "vol.": "Appl. Opt. 51(27) (2012) 6673-6682", "In 7th International
    Workshop on Science Gateways (2015) 34-39"; an entry ends with a full stop. (Asked by
    the JCSI editor for Paper F on 2026-10-13.)
    """
    def source(m: re.Match) -> str:
        name, volume, year, pages = m.groups()
        lead = "" if name.startswith("Proceedings") else "In "
        return (f", {lead}{name}" + (f" {volume}" if volume else "") + f" ({year})"
                + (f" {pages}" if pages else "") + ",")
    text = re.sub(r", in: (.+?)(?:, Vol\.~(\d+))?, (\d{4})(?:, pp\. ([\d\-]+))?,(?= \\url)",
                  source, text)
    text = re.sub(r"(\d)~\((\d+)\) \((\d{4})\)", r"\1(\2) (\3)", text)    # 57 (8) (2024)
    text = re.sub(r"~\((\d+)\) \((\d{4})\)", r" \1 (\2)", text)           # an issue, no volume
    text = re.sub(r", pp\. ([\d\-–]+)", r" \1", text)                     # pages without "pp."
    text = text.rstrip().rstrip(".") + "."
    if re.search(r"\bpp\.|\b[Vv]ol\.|\bin: |\d[~ ]\(\d+\) \(", text):
        sys.exit(f"reference {key}: not in the form of the template:\n{text}")
    return text


def cite_text(keys: list[str], number: dict[str, int]) -> str:
    """[1], [8, 9], [15-17]: numbers sorted, runs of three or more compressed."""
    nums = sorted(number[k] for k in keys)
    parts, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        parts.append(str(nums[i]) if j == i else
                     f"{nums[i]}, {nums[j]}" if j == i + 1 else f"{nums[i]}--{nums[j]}")
        i = j + 1
    return "[" + ", ".join(parts) + "]"


def section_numbers(body: str) -> dict[str, str]:
    """label -> "2.3" for every \\label that follows a numbered (sub)section."""
    out, sec, sub = {}, 0, 0
    for m in re.finditer(r"\\(section|subsection)(\*?)\{.*?\}(\\label\{([^}]+)\})?", body):
        if m.group(2):
            continue
        if m.group(1) == "section":
            sec, sub = sec + 1, 0
            num = str(sec)
        else:
            sub += 1
            num = f"{sec}.{sub}"
        if m.group(4):
            out[m.group(4)] = num
    return out


def split_gather(body: str) -> str:
    """Each line of a gather becomes its own numbered equation (the template's formula table
    holds one equation and its number)."""
    def lines(m: re.Match) -> str:
        parts = [p.strip() for p in re.split(r"\\\\", m.group(1)) if p.strip()]
        return "".join(f"\\begin{{equation}}\n{p}\n\\end{{equation}}\n" for p in parts)
    return re.sub(r"\\begin\{gather\}(.*?)\\end\{gather\}", lines, body, flags=re.DOTALL)


def lists_to_markers(body: str) -> str:
    """Items become marked paragraphs, styled later with the template's list styles."""
    count = 0

    def items(m: re.Match) -> str:
        nonlocal count
        env, inner = m.group(1), m.group(2)
        if env == "enumerate":
            count += 1
        mark = "BULLETITEM" if env == "itemize" else f"NUMITEM{count}"
        parts = [p.strip() for p in re.split(r"\\item\b", inner)[1:]]
        return "\n\n" + "\n\n".join(f"{mark} {p}" for p in parts) + "\n\n"
    return re.sub(r"\\begin\{(itemize|enumerate)\}(.*?)\\end\{\1\}", items, body, flags=re.DOTALL)


def pandoc_source(tex: str, refs: list[tuple[str, str]]) -> str:
    """The text from the Introduction to the declaration, as a small LaTeX file for pandoc."""
    macros = re.findall(r"\\newcommand\{\\paperh\w+\}\{.*\}", tex)
    body = tex[tex.index("\\section{Introduction}"):]
    body = body[:body.index("{\\renewcommand{\\href}")]
    body = re.sub(r"(?<!\\)%.*", "", body)                       # comments
    body = plain_signs(body)                                     # RCA-007
    body = re.sub(r"\\setlength\{[^}]*\}\{[^}]*\}", "", body)
    body = re.sub(r"\\(scriptsize|footnotesize|small)\b", "", body)
    number = {key: i for i, (key, _) in enumerate(refs, 1)}
    missing = {k.strip() for g in re.findall(r"\\cite\{([^}]*)\}", body)
               for k in g.split(",")} - set(number)
    if missing:
        sys.exit(f"cited but not in the reference list: {sorted(missing)}")
    body = re.sub(r"\\cite\{([^}]*)\}",
                  lambda m: cite_text([k.strip() for k in m.group(1).split(",")], number), body)
    # Numbers of sections, tables, figures and equations, in the order of the text.
    for label, num in section_numbers(body).items():
        body = body.replace(f"\\ref{{{label}}}", num)
    for prefix in ("tab", "fig"):
        for i, label in enumerate(re.findall(r"\\label\{(" + prefix + r":[^}]+)\}", body), 1):
            body = body.replace(f"\\ref{{{label}}}", str(i))
    for i, label in enumerate(re.findall(r"\\label\{(eq:[^}]+)\}", body), 1):
        body = body.replace(f"\\eqref{{{label}}}", f"({i})").replace(f"\\ref{{{label}}}", str(i))
    body = split_gather(body)
    body = re.sub(r"\\label\{[^}]*\}", "", body)
    if "\\ref{" in body or "\\eqref{" in body:
        sys.exit("a \\ref is left without a number")
    body = lists_to_markers(body)
    # Elements that span the page are fenced, to be put between section breaks later.
    for env in ("table", "figure"):
        body = re.sub(r"\\begin\{" + env + r"\*\}(?:\[[^\]]*\])?",
                      r"\n\nWIDEBEGIN\n\n\\begin{" + env + "}", body)
        body = body.replace(f"\\end{{{env}*}}", f"\\end{{{env}}}\n\nWIDEEND\n\n")
    body = re.sub(r"\\begin\{(table|figure)\}\[[^\]]*\]", r"\\begin{\1}", body)
    body = re.sub(r"(figures/[\w\-]+)\.pdf", r"\1.png", body)
    body = re.sub(r"\\section\*\{([^}]*)\}", r"\n\nUNNUMHEAD \1\n\n", body)
    body += "\n\nUNNUMHEAD References\n\n" + "\n\n".join(f"REFITEM {t}" for _, t in refs)
    return ("\\documentclass{article}\n\\usepackage{amsmath,amssymb,graphicx,booktabs,hyperref}\n"
            + "".join(m + "\n" for m in macros)
            + "\\begin{document}\n" + body + "\n\\end{document}\n")


# --- Word side --------------------------------------------------------------------

def text_of(xml: str) -> str:
    return "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", xml))


def set_style(p: str, style: str, sect: str = "", extra: str = "") -> str:
    """Give a pandoc paragraph a style of the template (and nothing else in its pPr)."""
    jc = re.search(r"<w:jc w:val=\"[^\"]+\"\s*/>", p.split("</w:pPr>")[0]) if "<w:pPr>" in p else None
    ppr = (f'<w:pPr><w:pStyle w:val="{style}"/>{extra}'
           f'{jc.group(0) if jc and style == "Table" else ""}{sect}</w:pPr>')
    p = re.sub(r"<w:pPr>.*?</w:pPr>", "", p, count=1, flags=re.DOTALL)
    return re.sub(r"<w:p>", "<w:p>" + ppr, p, count=1)


def strip_marker(p: str, marker: str) -> str:
    return re.sub(r"(<w:t[^>]*>)" + marker + r"\s*", r"\1", p, count=1)


def prefix_run(p: str, text: str) -> str:
    """Insert a run at the start of a paragraph's content."""
    run_xml = f'<w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r>'
    return re.sub(r"(</w:pPr>)", r"\1" + run_xml, p, count=1)


def small_math(xml: str) -> str:
    """Equation runs at the size of the small text around them (table cells, captions)."""
    rpr = ('<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/>' + SMALL + "</w:rPr>")
    return re.sub(r"<m:r>(<m:rPr>.*?</m:rPr>|<m:rPr\s*/>)?", lambda m: "<m:r>" + (m.group(1) or "") + rpr,
                  xml, flags=re.DOTALL)


def small_runs(xml: str) -> str:
    # A lone sign set as an equation ("<" before 0.001, a minus) becomes ordinary text.
    def sign(m: re.Match) -> str:
        t = "".join(re.findall(r"<m:t[^>]*>([^<]*)</m:t>", m.group(0)))
        return f"<w:r><w:t>{t}</w:t></w:r>" if t in ("&lt;", "−", "-") else m.group(0)
    xml = re.sub(r"<m:oMath>.*?</m:oMath>", sign, xml, flags=re.DOTALL)
    xml = re.sub(r"<w:r><w:rPr>", "<w:r><w:rPr>" + SMALL, xml)
    return small_math(re.sub(r"<w:r>(?!<w:rPr>)", f"<w:r><w:rPr>{SMALL}</w:rPr>", xml))


def restyle_table(tbl: str, example_tblpr: str) -> str:
    cells = re.findall(r"<w:tc>.*?</w:tc>", tbl, flags=re.DOTALL)
    rows = re.findall(r"<w:tr>.*?</w:tr>|<w:tr [^>]*>.*?</w:tr>", tbl, flags=re.DOTALL)
    ncol = max(len(re.findall(r"<w:tc>", r)) + sum(int(g) - 1 for g in
               re.findall(r'<w:gridSpan w:val="(\d+)"', r)) for r in rows) if rows else len(cells)
    spans = {}                                   # keep the merged cells of \multicolumn
    out = re.sub(r"<w:tblPr>.*?</w:tblPr>", example_tblpr, tbl, count=1, flags=re.DOTALL)
    out = re.sub(r"<w:tblGrid>.*?</w:tblGrid>", "<w:tblGrid>" + "<w:gridCol/>" * ncol
                 + "</w:tblGrid>", out, count=1, flags=re.DOTALL)

    def tcpr(m: re.Match) -> str:
        span = re.search(r'<w:gridSpan w:val="\d+"\s*/>', m.group(0))
        return f"<w:tcPr>{span.group(0)}</w:tcPr>" if span else ""
    out = re.sub(r"<w:tcPr>.*?</w:tcPr>", tcpr, out, flags=re.DOTALL)
    del spans
    out = re.sub(r"<w:trPr>.*?</w:trPr>", "", out, flags=re.DOTALL)
    out = re.sub(r"<w:p>.*?</w:p>", lambda m: set_style(m.group(0), "Table"), out,
                 flags=re.DOTALL)
    # The rows stay on one page: every row but the last is kept with the next.
    last = out.rindex("<w:tr")
    out = out[:last].replace('<w:pStyle w:val="Table"/>',
                             '<w:pStyle w:val="Table"/><w:keepNext/>') + out[last:]
    return small_runs(out)


def formula_table(template_formula: str, p: str, n: int) -> str:
    math = re.search(r"<m:oMathPara>.*?</m:oMathPara>", p, flags=re.DOTALL).group(0)
    out = re.sub(r"<m:oMathPara>.*?</m:oMathPara>", lambda _: math, template_formula, count=1,
                 flags=re.DOTALL)
    # The cached result of the template's SEQ field, between "separate" and "end".
    return re.sub(r'(<w:fldChar w:fldCharType="separate"/></w:r><w:r[^>]*>(?:<w:rPr>.*?</w:rPr>)?'
                  r"<w:t>)\d+(</w:t>)", rf"\g<1>{n}\g<2>", out, count=1, flags=re.DOTALL)


def break_paragraph(sect: str, before: int = 0) -> str:
    """An empty paragraph of almost no height that ends a section."""
    return (f'<w:p><w:pPr><w:pStyle w:val="Normaltextnoindent"/><w:spacing w:before="{before}" '
            f'w:after="0" w:line="20" w:lineRule="exact"/><w:rPr><w:sz w:val="2"/></w:rPr>{sect}'
            '</w:pPr></w:p>')


def convert_body(pandoc_doc: str, template_doc: str, figure_alt: list[str]) -> tuple[str, int, int]:
    """Blocks of pandoc with the template's styles.

    Returns the XML, the equations found and the number of numbered lists after the first
    (each needs its own restart of the numbering)."""
    template_tables = re.findall(r"<w:tbl>.*?</w:tbl>", template_doc, flags=re.DOTALL)
    template_formula = template_tables[0]
    example_tblpr = re.search(r"<w:tblPr>.*?</w:tblPr>", template_tables[1], flags=re.DOTALL).group(0)
    sect_two = SECT_TWO.replace("<w:sectPr>", "<w:sectPr>" + HEADER_SLOT)
    sect_one = SECT_ONE.replace("<w:sectPr>", "<w:sectPr>" + HEADER_SLOT)
    inner = pandoc_doc.split("<w:body>", 1)[1]
    inner = inner[:inner.rindex("<w:sectPr")]
    blocks = re.findall(r"<w:tbl>.*?</w:tbl>|<w:p>.*?</w:p>|<w:p/>", inner, flags=re.DOTALL)
    out: list[str] = []
    tables = figures = equations = 0
    wide = after_formula = False
    restarts = 0
    in_list = False                   # inside a list item that an equation interrupts
    for b in blocks:
        if b.startswith("<w:tbl>"):
            # pandoc puts the caption before its table, so `tables` is this table's number.
            title, description = TABLE_ALT[tables - 1]
            alt = (f'<w:tblCaption w:val="{escape(title)}"/>'
                   f'<w:tblDescription w:val="{escape(description)}"/></w:tblPr>')
            out.append(restyle_table(b, example_tblpr.replace("</w:tblPr>", alt)))
            continue
        if b == "<w:p/>":
            continue
        style = re.search(r'<w:pStyle w:val="([^"]+)"', b)
        style = style.group(1) if style else ""
        text = text_of(b).strip()
        was_formula, after_formula = after_formula, False
        was_list, in_list = in_list, False
        if text == "WIDEBEGIN":
            out.append(break_paragraph(sect_two))
            wide = True
        elif text == "WIDEEND":
            out.append(break_paragraph(sect_one, before=120))
            wide = False
        elif text.startswith("UNNUMHEAD"):
            out.append(set_style(strip_marker(b, "UNNUMHEAD"), "Referenceheading"))
            after_formula = True              # the paragraph after a heading has no indent
        elif text.startswith("REFITEM"):
            out.append(set_style(strip_marker(b, "REFITEM"), "References"))
        elif text.startswith("BULLETITEM"):
            out.append(set_style(strip_marker(b, "BULLETITEM"), "Bulletedlist"))
            after_formula = in_list = True
        elif m := re.match(r"NUMITEM(\d+)", text):
            k = int(m.group(1))
            extra = ""
            if k > 1:
                restarts = max(restarts, k - 1)
                extra = (f'<w:numPr><w:ilvl w:val="0"/>'
                         f'<w:numId w:val="{RESTART_NUM_BASE + k - 1}"/></w:numPr>')
            out.append(set_style(strip_marker(b, f"NUMITEM{k}"), "Numberedlist", extra=extra))
            after_formula = in_list = True
        elif "<m:oMathPara>" in b:
            equations += 1
            out.append(formula_table(template_formula, b, equations))
            after_formula, in_list = True, was_list
        elif style in ("Heading1", "Heading2"):
            out.append(set_style(b, style))
            after_formula = True
        elif style == "TableCaption":
            tables += 1
            b = prefix_run(set_style(b, "Tablecapture"), f"Table {tables}: ")
            out.append(small_math(b.replace('<w:pStyle w:val="Tablecapture"/>',
                                            '<w:pStyle w:val="Tablecapture"/><w:keepNext/>')))
        elif style == "ImageCaption":
            figures += 1
            out.append(small_math(prefix_run(set_style(b, "Figurecapture"), f"Figure {figures}: ")))
        elif style == "CaptionedFigure" or "<w:drawing>" in b:
            n = len([x for x in out if '<w:pStyle w:val="Figure"/>' in x])
            b = re.sub(r"<wp:docPr ([^>]*?)/?>", lambda m: "<wp:docPr " + re.sub(
                r'\s*descr="[^"]*"', "", m.group(1)) + f' descr="{escape(figure_alt[n])}"/>', b, count=1)
            out.append(set_style(b, "Figure", extra="<w:keepNext/>"))
        elif style in ("FirstParagraph", "BodyText", "Compact", ""):
            first = style == "FirstParagraph" or was_formula
            if was_list and was_formula:      # the rest of a list item after its equation
                out.append(set_style(b, "Normaltextnoindent", extra=LIST_INDENT))
                in_list = True
            else:
                out.append(set_style(b, "Normaltextnoindent" if first else "Normaltextwithindent"))
        else:
            sys.exit(f"a pandoc paragraph style this script does not map: {style!r}: {text[:60]}")
    if wide:
        sys.exit("a WIDEBEGIN without its WIDEEND")
    xml = re.sub(r'<w:rStyle w:val="Hyperlink"\s*/>', '<w:rStyle w:val="Hipercze"/>', "".join(out))
    xml = re.sub(r'<w:rStyle w:val="VerbatimChar"\s*/>', MONO, xml)   # \texttt
    left = set(re.findall(r'<w:[pr]Style w:val="([^"]+)"', xml)) - {
        "Heading1", "Heading2", "Referenceheading", "References", "Tablecapture", "Figurecapture",
        "Figure", "Numberedlist", "Bulletedlist", "Normaltextnoindent", "Normaltextwithindent",
        "Table", "formula", "Hipercze", "Odwoanieprzypisudolnego"}
    if left:
        sys.exit(f"styles that are not of the template remain: {sorted(left)}")
    return xml, equations, restarts


def add_restarts(numbering: str, restarts: int) -> str:
    """New list instances of the template's numbered list, each starting again at 1."""
    if not restarts:
        return numbering
    abstract = re.search(r'<w:num w:numId="4"[^>]*>\s*<w:abstractNumId w:val="(\d+)"/>',
                         numbering).group(1)
    nums = "".join(f'<w:num w:numId="{RESTART_NUM_BASE + i}"><w:abstractNumId w:val="{abstract}"/>'
                   '<w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>'
                   for i in range(1, restarts + 1))
    return numbering.replace("</w:numbering>", nums + "</w:numbering>")


def hard_spaces(xml: str) -> str:
    """A hard space after every word of one letter, so that none ends a line.

    Asked by the JCSI editor for Paper F on 2026-10-13. A word of one letter is a letter (a
    symbol set as an equation counts) with a space, a bracket or a quotation mark before it
    and a space after it; the initial of a name, followed by its full stop, is not one.
    """
    def paragraph(m: re.Match) -> str:
        parts = re.split(r"(<m:oMath>.*?</m:oMath>|<w:t(?: [^>]*)?>[^<]*</w:t>)", m.group(0),
                         flags=re.DOTALL)
        texts = []
        for i, part in enumerate(parts):
            if part.startswith("<m:oMath>"):
                texts.append((i, "".join(re.findall(r"<m:t[^>]*>([^<]*)</m:t>", part)), False))
            elif part.startswith("<w:t"):
                texts.append((i, re.sub(r"<[^>]+>", "", part), True))
        whole = "".join(t for _, t, _ in texts)
        spots = {s.end() - 1
                 for s in re.finditer("(?<![^\\s(\\[“‘\"])[^\\W\\d_] ", whole)}
        pos = 0
        for i, t, editable in texts:
            if editable:
                new = "".join("\u00a0" if pos + k in spots else c for k, c in enumerate(t))
                if new != t:
                    parts[i] = '<w:t xml:space="preserve">' + new + "</w:t>"
            pos += len(t)
        return "".join(parts)
    return re.sub(r"<w:p[ >].*?</w:p>", paragraph, xml, flags=re.DOTALL)


def scale_figures(xml: str, rels: dict[str, str], media: dict[str, bytes]) -> str:
    """Set every figure to the width of the text, keeping its proportions."""
    import struct

    def one(m: re.Match) -> str:
        drawing = m.group(0)
        rid = re.search(r'r:embed="([^"]+)"', drawing).group(1)
        data = media["word/" + rels[rid]]
        w, h = struct.unpack(">II", data[16:24])
        cx, cy = TEXT_WIDTH_EMU, round(TEXT_WIDTH_EMU * h / w)
        drawing = re.sub(r'<wp:extent cx="\d+" cy="\d+"\s*/>', f'<wp:extent cx="{cx}" cy="{cy}"/>', drawing)
        return re.sub(r'<a:ext cx="\d+" cy="\d+"\s*/>', f'<a:ext cx="{cx}" cy="{cy}"/>', drawing)
    return re.sub(r"<w:drawing>.*?</w:drawing>", one, xml, flags=re.DOTALL)


ABSTRACT_LATEX = [
    (r"\\rho", "ρ"), (r"\\ge\b", "≥"), (r"\\le\b", "≤"),
    (r"\\mathrm\{([^}]*)\}", r"\1"), (r"\\texttt\{([^}]*)\}", r"\1"), (r"\\times\b", "×"),
    (r"---", "—"), (r"--", "–"), (r"\\%", "%"), (r"~", "\u00a0"),
]


def abstract_text(latex: str) -> str:
    """The abstract as plain text (Unicode for its few symbols; p stays a marked variable)."""
    text = " ".join(latex.split())
    for pat, rep in ABSTRACT_LATEX:
        text = re.sub(pat, rep, text)
    # Spaces are trimmed inside the math only; the space after a closing $ is text.
    return re.sub(r"\$([^$]*)\$", lambda m: "$" + m.group(1).strip() + "$", text)


def abstract_runs(latex: str) -> str:
    """The abstract as runs: plain text, with the single-letter variables in italics."""
    text = abstract_text(latex)
    runs = []
    for i, part in enumerate(re.split(r"\$([^$]+)\$", text)):
        if not part:
            continue
        if i % 2:   # math: letters in italics, symbols upright
            # Single-letter variables (p, ρ) in italics; names such as nMAE stay upright.
            for piece in re.split(r"((?<![A-Za-z])[A-Za-zρ](?![A-Za-z]))", part):
                if not piece:
                    continue
                ital = re.fullmatch(r"[A-Za-zρ]", piece) is not None
                rpr = ("<w:rPr><w:i/><w:iCs/><w:lang w:val=\"en-GB\"/></w:rPr>" if ital else
                       "<w:rPr><w:lang w:val=\"en-GB\"/></w:rPr>")
                runs.append(f'<w:r>{rpr}<w:t xml:space="preserve">{escape(piece)}</w:t></w:r>')
            continue
        runs.append(f'<w:r><w:rPr><w:lang w:val="en-GB"/></w:rPr>'
                    f'<w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
    if "\\" in text or "{" in text:
        sys.exit(f"the abstract holds LaTeX this script does not convert: {text}")
    return "".join(runs)


def abstract_plain(tex: str) -> str:
    latex = re.search(r"\\textbf\{Abstract\}\\par\s*\\smallskip(.*?)\\medskip", tex,
                      flags=re.DOTALL).group(1)
    return abstract_text(latex).replace("$", "").strip()


def keyword_list(tex: str) -> list[str]:
    raw = " ".join(re.search(r"\\textit\{Keywords\}:(.*?)\\medskip", tex,
                             flags=re.DOTALL).group(1).split())
    return [k.strip() for k in raw.split(";") if k.strip()]


def title_block(template_doc: str, tex: str, full: bool) -> str:
    """The template's own first paragraphs, with the text of the paper."""
    paras = re.findall(r"<w:p[ >].*?</w:p>", template_doc.split("<w:body>", 1)[1], flags=re.DOTALL)
    by_text = {text_of(p).strip(): p for p in paras[:10]}
    copyright_p = next(p for p in paras[:10] if "<w:sectPr" in p)
    abstract_head = by_text["Abstract"]

    def para(style: str, runs: str, ppr_extra: str = "") -> str:
        return f'<w:p><w:pPr><w:pStyle w:val="{style}"/>{ppr_extra}</w:pPr>{runs}</w:p>'

    def r(text: str, rpr: str = "") -> str:
        return (f'<w:r><w:rPr>{rpr}<w:lang w:val="en-GB"/></w:rPr>'
                f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r>')

    title = re.search(r"\{\\Large\\bfseries (.*?)\\par\}", tex).group(1)
    abstract = re.search(r"\\textbf\{Abstract\}\\par\s*\\smallskip(.*?)\\medskip", tex,
                         flags=re.DOTALL).group(1)
    keywords = "; ".join(keyword_list(tex))
    base = '<w:vertAlign w:val="baseline"/>'
    out = [para("Papertitle", r(title), "<w:suppressAutoHyphens/>")]
    if full:
        # One author: no index letter before the affiliation (editor, 2026-10-13, Paper F).
        out.append(para("Authors", r(AUTHOR) + r("*")))
        out.append(para("Affilation", r(AFFILIATION, base)))
    else:
        out.append(para("Authors", r(BLIND_AUTHOR)))
    out.append(abstract_head)
    out.append(para("Abstract", abstract_runs(abstract)))
    out.append(para("Keywords", r("Keywords", "<w:i/><w:iCs/>") + r(": " + keywords)))
    if full:
        size = '<w:sz w:val="16"/><w:szCs w:val="16"/>'
        out.append(para("Footnote", '<w:r><w:rPr><w:rStyle w:val="Odwoanieprzypisudolnego"/>'
                        "</w:rPr><w:t>*</w:t></w:r><w:r><w:t>Corresponding author</w:t></w:r>"))
        out.append(para("Keywords", r("Email address", "<w:i/><w:iCs/>" + size)
                        + r(f": {EMAIL} (J. Herrera-V\u00e1squez). ", size)
                        + r("ORCID", "<w:i/><w:iCs/>" + size)
                        + r(f": https://orcid.org/{ORCID}", size)))
    out.append(copyright_p)
    return "".join(out)


def merge_namespaces(template_doc: str, pandoc_doc: str) -> str:
    """Declare on the template's root the prefixes pandoc uses and the template lacks."""
    troot = re.search(r"<w:document [^>]*>", template_doc).group(0)
    proot = re.search(r"<w:document [^>]*>", pandoc_doc).group(0)
    have = set(re.findall(r"xmlns:(\w+)=", troot))
    extra = "".join(f' xmlns:{p}="{u}"' for p, u in re.findall(r'xmlns:(\w+)="([^"]+)"', proot)
                    if p not in have)
    return template_doc.replace(troot, troot[:-1] + extra + ">", 1)


def assemble(full: bool, tex: str, refs: list[tuple[str, str]], figure_alt: list[str]) -> Path:
    name = FULL_NAME if full else BLIND_NAME
    tex = resolve_full(tex, full)
    src = H / f"_{name}_pandoc.tex"
    tmp = OUT / f"_{name}_pandoc.docx"
    source = pandoc_source(tex, refs)
    src.write_text(source, encoding="utf-8")
    try:
        run(["quarto", "pandoc", src.name, "-f", "latex", "-t", "docx", "-o", str(tmp),
             "--resource-path=."], H)
    finally:
        src.unlink(missing_ok=True)

    with zipfile.ZipFile(tmp) as zp:
        pandoc_doc = zp.read("word/document.xml").decode("utf-8")
        pandoc_rels = zp.read("word/_rels/document.xml.rels").decode("utf-8")
        pandoc_media = {n: zp.read(n) for n in zp.namelist() if n.startswith("word/media/")}
    tmp.unlink()

    with zipfile.ZipFile(TEMPLATE) as zt:
        template_doc = zt.read("word/document.xml").decode("utf-8")
        template_rels = zt.read("word/_rels/document.xml.rels").decode("utf-8")
        body, equations, restarts = convert_body(pandoc_doc, template_doc, figure_alt)
        expected = len(re.findall(r"\\begin\{(?:equation|multline)\}", source))
        if equations != expected:
            sys.exit(f"{equations} equations in Word, {expected} in the source")
        rel_target = {a["Id"]: a["Target"] for a in (dict(re.findall(r'(\w+)="([^"]*)"', rel))
                      for rel in re.findall(r"<Relationship [^>]*>", pandoc_rels))}
        body = scale_figures(body, rel_target, pandoc_media)
        if body.count("<w:drawing>") != len(FIGURES):
            sys.exit(f"{body.count('<w:drawing>')} figures in Word, {len(FIGURES)} expected")

        # Relationships of pandoc (links, the figures) under new ids; its media under new names.
        new_rels, media = [], {}
        for rel in re.findall(r"<Relationship [^>]*>", pandoc_rels):
            attr = dict(re.findall(r'(\w+)="([^"]*)"', rel))
            rid, rtype, target = attr["Id"], attr["Type"], attr["Target"]
            mode = ' TargetMode="External"' if attr.get("TargetMode") == "External" else ""
            kind = rtype.rsplit("/", 1)[1]
            if kind not in ("hyperlink", "image") or f'"{rid}"' not in body:
                continue
            new = f"rIdPH{len(new_rels) + 1}"
            body = body.replace(f'"{rid}"', f'"{new}"')
            if kind == "image":
                data = pandoc_media["word/" + target]
                target = f"media/paperh_{len(media) + 1}{Path(target).suffix}"
                media["word/" + target] = data
            new_rels.append(f'<Relationship Id="{new}" Type="{rtype}" Target="{target}"{mode}/>')

        block = title_block(template_doc, tex, full)
        final_sect = re.findall(r"<w:sectPr.*?</w:sectPr>", template_doc, flags=re.DOTALL)[1]
        body = body.replace(HEADER_SLOT,
                            re.search(r"<w:headerReference [^>]*/>", final_sect).group(0))
        head = merge_namespaces(template_doc, pandoc_doc)
        head = head[:head.index("<w:body>") + len("<w:body>")]
        document = head + hard_spaces(block + body) + final_sect + "</w:body></w:document>"

        kept = []
        for rel in re.findall(r"<Relationship [^>]*/>", template_rels):
            rid = re.search(r'Id="([^"]+)"', rel).group(1)
            kind = re.search(r'Type="[^"]*/([^"/]+)"', rel).group(1)
            if kind in ("hyperlink", "image") and f'"{rid}"' not in document:
                continue
            kept.append(rel)
        rels = (template_rels[:template_rels.index("<Relationship ")] + "".join(kept + new_rels)
                + "</Relationships>")
        used_media = set(re.findall(r'Target="(media/[^"]+)"', rels))
        for n in zt.namelist():
            if n.startswith("word/_rels/") and n != "word/_rels/document.xml.rels":
                used_media |= set(re.findall(r'Target="(media/[^"]+)"', zt.read(n).decode("utf-8")))

        out = OUT / f"{name}.docx"
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
            for item in zt.infolist():
                n = item.filename
                data = zt.read(n)
                if n == "word/document.xml":
                    data = document.encode("utf-8")
                elif n == "word/_rels/document.xml.rels":
                    data = rels.encode("utf-8")
                elif n == "word/numbering.xml":
                    data = add_restarts(data.decode("utf-8"), restarts).encode("utf-8")
                elif n.startswith("word/media/") and n[len("word/"):] not in used_media:
                    continue
                elif n == "docProps/core.xml":
                    data = core_properties(data.decode("utf-8"), tex, full).encode("utf-8")
                elif n == "docProps/thumbnail.emf":
                    continue                      # a picture of the template's first page
                elif n == "_rels/.rels":
                    data = re.sub(rb'<Relationship [^>]*thumbnail[^>]*/>', b"", data)
                elif n == "[Content_Types].xml":
                    text = data.decode("utf-8")
                    for ext, mime in (("png", "image/png"), ("jpeg", "image/jpeg")):
                        if any(m.endswith("." + ext) for m in media) and f'Extension="{ext}"' not in text:
                            text = text.replace("<Default ", f'<Default Extension="{ext}" '
                                                f'ContentType="{mime}"/><Default ', 1)
                    data = text.encode("utf-8")
                zo.writestr(n, data)
            for n, data in media.items():
                zo.writestr(n, data)
    return out


def core_properties(xml: str, tex: str, full: bool) -> str:
    title = re.search(r"\{\\Large\\bfseries (.*?)\\par\}", tex).group(1)
    who = AUTHOR if full else ""
    xml = re.sub(r"<dc:creator>.*?</dc:creator>|<dc:creator/>", f"<dc:creator>{escape(who)}</dc:creator>", xml)
    xml = re.sub(r"<cp:lastModifiedBy>.*?</cp:lastModifiedBy>|<cp:lastModifiedBy/>",
                 f"<cp:lastModifiedBy>{escape(who)}</cp:lastModifiedBy>", xml)
    return re.sub(r"<dc:title>.*?</dc:title>|<dc:title/>", f"<dc:title>{escape(title)}</dc:title>", xml)


WORD_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
  $doc = $word.Documents.Open($args[0], $false, $false)
  $doc.Fields.Update() | Out-Null
  $doc.Repaginate()
  $pages = $doc.ComputeStatistics(2)
  $doc.Save()
  $props = $args[2] -eq 'full'
  $doc.ExportAsFixedFormat($args[1], 17, $false, 0, 0, 0, 0, 0, $props)
  $doc.Close($false)
  Write-Output "pages=$pages"
} finally { $word.Quit() }
"""


def word_pass(docx: Path, full: bool, tex: str) -> int:
    """Word updates the fields, repaginates, saves, prints the PDF; returns the pages."""
    script = OUT / "_word.ps1"
    script.write_text(WORD_SCRIPT, encoding="utf-8")
    pdf = docx.with_suffix(".pdf")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                            str(script), str(docx), str(pdf), "full" if full else "blind"],
                           capture_output=True, text=True)
    finally:
        script.unlink(missing_ok=True)
    m = re.search(r"pages=(\d+)", r.stdout)
    if r.returncode or not m:
        sys.exit(f"Word failed on {docx.name}:\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    # Word signs the file it saves with the name of the Windows user; set the properties again.
    tmp = docx.with_suffix(".tmp")
    with zipfile.ZipFile(docx) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for n in zin.namelist():
            data = zin.read(n)
            if n == "docProps/core.xml":
                data = core_properties(data.decode("utf-8"), tex, full).encode("utf-8")
            zout.writestr(n, data)
    tmp.replace(docx)
    return int(m.group(1))


def blind_leaks(docx: Path, pdf: Path | None) -> list[str]:
    with zipfile.ZipFile(docx) as z:
        props = " ".join(z.read(n).decode("utf-8", "ignore") for n in ("docProps/core.xml", "docProps/app.xml"))
        doc = z.read("word/document.xml").decode("utf-8", "ignore")
    leaks = [f"props:{w}" for w in ("Herrera", EMAIL, ORCID, "UNADE", "jonnabio") if w.lower() in props.lower()]
    leaks += [f"text:{w}" for w in (EMAIL, ORCID, "UNADE", "jonnabio", "Corresponding author") if w in doc]
    if pdf and pdf.exists():
        raw = pdf.read_bytes()
        leaks += [f"PDF:{w}" for w in (EMAIL, ORCID, "Jonathan") if w.encode() in raw
                  or w.encode("utf-16-be") in raw]
    return leaks


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-pdf", action="store_true", help="do not open Word")
    args = ap.parse_args()
    if not TEMPLATE.exists():
        sys.exit(f"the journal's template is not at {TEMPLATE.relative_to(ROOT)}; download it "
                 "from https://ph.pollub.pl/index.php/jcsi/libraryFiles/downloadPublic/280")
    if shutil.which("quarto") is None:
        sys.exit("quarto (for its pandoc) is not installed")
    OUT.mkdir(exist_ok=True)
    tex = (H / "paper_h.tex").read_text(encoding="utf-8")
    abstract = abstract_plain(tex)
    keywords = keyword_list(tex)
    print(f"abstract  {len(abstract)} characters with spaces (limit {ABSTRACT_MAX}); "
          f"keywords {len(keywords)} (3-6)")
    if len(abstract) > ABSTRACT_MAX or not 3 <= len(keywords) <= 6:
        sys.exit("the abstract or the keywords break the author guidelines")
    refs = reference_list()
    figure_alt = alt_texts()
    failed = False
    for full in (False, True):
        docx = assemble(full, tex, refs, figure_alt)
        line = f"docx  {docx.relative_to(ROOT)}"
        pdf = None
        if not args.no_pdf:
            pages = word_pass(docx, full, tex)
            pdf = docx.with_suffix(".pdf")
            line += f" ({pages} pages in Word)"
            if not MIN_PAGES <= pages <= MAX_PAGES:
                line += f"  FAIL: the journal asks for {MIN_PAGES}-{MAX_PAGES} pages"
                failed = True
        checked = verify_numbers(docx, resolve_full(tex, full))
        line += f"; number check: {checked} decimals reached the Word text"
        if not full:
            leaks = blind_leaks(docx, pdf)
            if leaks:
                sys.exit(f"{docx.name}: the blind files carry author data: {leaks}")
        print(line)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
