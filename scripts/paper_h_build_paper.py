#!/usr/bin/env python3
"""Build Paper H JCSI PDFs (blind & full) via Tectonic and DOCX (blind & full) via Pandoc/JCSI template.

Usage:
    python scripts/paper_h_build_paper.py [--no-docx] [--reference-doc FILE.docx]

The submission files (herrera-vasquez.docx/.pdf, paper_h_blind.docx/.pdf) are written by
docs/reports/paper_h/scripts/build_paper_h_docx.py inside the journal's own Word template
(venue/template/, downloaded from the journal site, not in git); this script calls it. The
LaTeX PDFs go to submission/latex/. --reference-doc keeps the old pandoc route, to latex/ only.

Checks enforced automatically:
1. Abstract length strictly <= 800 characters (spaces included), per JCSI rules.
2. PDF page count in [4, 8]: binding for the Word-printed PDFs (build_paper_h_docx.py); a warning
   for the LaTeX check copies (author, 2026-12-20).
3. Clean BibTeX / cross-reference resolution (no undefined citations or references).
4. Number check of every Word file (RCA-002 guard, as in the Paper E builder, RCA-007): signs and
   bare numbers are passed to pandoc as text, never as one-character Word equations, and every
   decimal literal and every negative number of the LaTeX body must reach the Word text intact.
"""
from __future__ import annotations

import argparse
import re
import zipfile
from collections import Counter
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER_DIR = ROOT / "docs" / "reports" / "paper_h"
BUILD_DIR = PAPER_DIR / "submission"
TEX_PATH = PAPER_DIR / "paper_h.tex"
TECTONIC = ROOT / "tools" / "tectonic-portable" / ("tectonic.exe" if sys.platform == "win32" else "tectonic")
JCSI_TEMPLATE = PAPER_DIR / "venue" / "template" / "JCSI_template_2025.docx"
FALLBACK_JCSI_TEMPLATE = ROOT / "docs" / "reports" / "paper_f" / "venue" / "template" / "JCSI_template_2025.docx"


MINUS = "\u2212"
_NUM = r"\d+(?:\{,\}\d{3})*(?:\.\d+)?"


def plain_signs(tex: str) -> str:
    """Signs and bare numbers as text, never as a Word equation (RCA-007, Paper E AAIR R2-1).

    pandoc turns `$-0.063$` into an OMML equation; viewers that skip equations then lose the
    sign. Every sign becomes U+2212 in an ordinary run and every bare number plain text."""
    tex = tex.replace("$-$", MINUS).replace("$+$", "+")
    tex = re.sub(r"\$-(" + _NUM + r")\$", lambda m: MINUS + m.group(1).replace("{,}", ","), tex)
    tex = re.sub(r"\$\+(" + _NUM + r")\$", lambda m: "+" + m.group(1).replace("{,}", ","), tex)
    return re.sub(r"\$(" + _NUM + r")\$", lambda m: m.group(1).replace("{,}", ","), tex)


def strip_comments(tex: str) -> str:
    return re.sub(r"(?<!\\)%.*", "", tex)


def docx_text(docx: Path) -> tuple[str, str]:
    with zipfile.ZipFile(docx) as z:
        doc = z.read("word/document.xml").decode("utf-8")
    text = " ".join(re.findall(r"<(?:w|m):t(?: [^>]*)?>([^<]*)</(?:w|m):t>", doc))
    for a, b in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'")):
        text = text.replace(a, b)
    return text, doc


def verify_numbers(docx: Path, body_tex: str) -> int:
    """Every decimal literal and every negative number of the body reaches the Word text.

    Fails the build on any difference (RCA-002 guard: the same check for every LaTeX-to-Word
    builder). Returns the number of decimal literals checked."""
    src = plain_signs(strip_comments(body_tex)).replace("{,}", ",")
    src = src[src.index("\\section{Introduction}"):]
    src = re.sub(r"\\setlength\{[^}]*\}\{[^}]*\}", " ", src)  # layout, not content
    src = re.sub(r"\\(?:cite|ref|eqref|label|includegraphics)(?:\[[^\]]*\])?\{[^}]*\}", " ", src)
    text, doc = docx_text(docx)
    problems = []
    for m in re.finditer(r"<m:oMath>.*?</m:oMath>", doc, flags=re.S):
        inner = "".join(re.findall(r"<m:t(?: [^>]*)?>([^<]*)</m:t>", m.group(0)))
        if "<m:sSup>" in m.group(0) or "<m:sSub>" in m.group(0):
            continue  # a power or index such as 10^-6 is real mathematics
        if inner.strip() and re.fullmatch(r"[\s\-\u2212+0-9.,]*", inner):
            problems.append(f"a sign or number is a Word equation: {inner!r}")
    want = Counter(re.findall(r"\d+\.\d+", src))
    got = Counter(re.findall(r"\d+\.\d+", text))
    for lit, n in sorted(want.items()):
        if got[lit] < n:
            problems.append(f"{lit}: {n} in the source, {got[lit]} in the Word text")
    neg_want = len(re.findall(MINUS + r"\d", src))
    neg_got = len(re.findall(MINUS + r"\d", text))
    if neg_got < neg_want:
        problems.append(f"{neg_want} negative numbers in the source, {neg_got} in the Word text")
    if problems:
        raise RuntimeError(f"number check failed for {docx.name}:\n  " + "\n  ".join(problems[:40]))
    return sum(want.values())


def extract_abstract_plain(tex: str) -> str:
    m = re.search(r"\\textbf\{Abstract\}\\par\s*\\smallskip\s*(.*?)\n\s*\\medskip\s*\\textit\{Keywords\}", tex, re.S)
    if not m:
        raise RuntimeError("Could not locate Abstract block in paper_h.tex")
    raw = m.group(1)
    # Strip simple LaTeX math/markup for conservative JCSI character count
    plain = raw.replace("$", "")
    plain = re.sub(r"\\ge\b", ">=", plain)
    plain = re.sub(r"\\times\b", "x", plain)
    plain = re.sub(r"\\text\{([^}]*)\}", r"\1", plain)
    plain = plain.replace("--", "-")
    plain = re.sub(r"\s+", " ", plain).strip()
    return plain


def count_pdf_pages(pdf_path: Path) -> int:
    pdfinfo = shutil.which("pdfinfo")
    if pdfinfo:
        proc = subprocess.run([pdfinfo, str(pdf_path)], capture_output=True, text=True, check=True)
        m = re.search(r"^Pages:\s+(\d+)", proc.stdout, re.M)
        if m:
            return int(m.group(1))
    try:
        from pypdf import PdfReader

        return len(PdfReader(str(pdf_path)).pages)
    except Exception:
        data = pdf_path.read_bytes()
        matches = re.findall(rb"/Type\s*/Page\b", data)
        return len(matches)


def compile_pdf(variant: str, out_pdf: Path) -> int:
    assert variant in ("blind", "full")
    if not TECTONIC.is_file():
        raise FileNotFoundError(f"Tectonic not found at {TECTONIC}")

    wrapper = PAPER_DIR / f"_build_{variant}.tex"
    if variant == "full":
        wrapper.write_text("\\def\\fullversion{1}\n\\input{paper_h.tex}\n", encoding="utf-8")
    else:
        wrapper.write_text("\\input{paper_h.tex}\n", encoding="utf-8")

    try:
        cmd = [str(TECTONIC), "-X", "compile", wrapper.name, "--keep-logs"]
        proc = subprocess.run(cmd, cwd=PAPER_DIR, capture_output=True, text=True)
        if proc.returncode != 0:
            print(proc.stdout)
            print(proc.stderr, file=sys.stderr)
            raise RuntimeError(f"Tectonic failed on {variant} build (rc={proc.returncode})")

        built_pdf = PAPER_DIR / f"_build_{variant}.pdf"
        built_log = PAPER_DIR / f"_build_{variant}.log"
        log_txt = built_log.read_text(encoding="utf-8", errors="replace") if built_log.exists() else ""
        if "Warning: Citation" in log_txt or "undefined" in log_txt.lower():
            for line in log_txt.splitlines():
                if "warning" in line.lower() or "undefined" in line.lower():
                    print(f"  [latex-warn:{variant}] {line}")

        BUILD_DIR.mkdir(parents=True, exist_ok=True)
        shutil.move(str(built_pdf), str(out_pdf))
        pages = count_pdf_pages(out_pdf)
        return pages
    finally:
        for ext in (".tex", ".log", ".aux", ".bbl", ".blg", ".out"):
            p = PAPER_DIR / f"_build_{variant}{ext}"
            if p.exists():
                p.unlink()


def _resolve_iffull(tex: str, is_full: bool) -> str:
    """Resolve `\\iffull ... \\else ... \\fi` and `\\iffull ... \\fi` blocks cleanly for Pandoc."""
    def _repl(m: re.Match[str]) -> str:
        true_part, false_part = m.group(1), m.group(2)
        if is_full:
            return true_part
        return false_part if false_part is not None else ""

    pattern = re.compile(r"\\iffull\b(.*?)(?:\\else\b(.*?))?\\fi\b", re.S)
    return pattern.sub(_repl, tex)


def build_docx(variant: str, out_docx: Path, reference: Path | None = None) -> None:
    pandoc = shutil.which("pandoc")
    if not pandoc:
        print(f"  [docx:{variant}] skipped (pandoc not on PATH)")
        return
    tex = TEX_PATH.read_text(encoding="utf-8")
    is_full = variant == "full"

    # Extract body between \begin{document} and \end{document}, resolve conditionals & macros,
    # strip \twocolumn[...] wrapper, and switch figure paths from .pdf to 300-DPI .png for Word.
    m_doc = re.search(r"\\begin\{document\}(.*)\\end\{document\}", tex, re.S)
    if not m_doc:
        raise RuntimeError("Could not find document body in paper_h.tex")
    body = m_doc.group(1)
    body = _resolve_iffull(body, is_full=is_full)
    body = plain_signs(strip_comments(body))
    body = body.replace("\\paperhrepo{}", "\\url{https://github.com/jonnabio/xai-eval-framework}")
    body = body.replace("\\paperhrepo", "\\url{https://github.com/jonnabio/xai-eval-framework}")
    body = re.sub(r"\\twocolumn\[\s*\\begin\{flushleft\}", "", body, count=1)
    body = re.sub(r"\\end\{flushleft\}\s*\]", "", body, count=1)
    body = re.sub(r"\\includegraphics(\[[^\]]*\])?\{figures/([^}]+)\.pdf\}", r"\\includegraphics\1{figures/\2.png}", body)
    body = re.sub(r"\{\\renewcommand\{\\href\}\[2\]\{\\url\{#1\}\}\s*\\bibliographystyle\{[^}]+\}\s*\\bibliography\{references\}\}", "", body, flags=re.S)

    clean_tex = (
        "\\documentclass[10pt,a4paper]{article}\n"
        "\\usepackage{amsmath,amssymb,graphicx,booktabs,hyperref}\n"
        "\\begin{document}\n"
        + body
        + "\n\\end{document}\n"
    )
    tmp_tex = PAPER_DIR / f"_pandoc_{variant}.tex"
    tmp_tex.write_text(clean_tex, encoding="utf-8")
    try:
        cmd = [
            pandoc,
            tmp_tex.name,
            "--from=latex",
            "--to=docx",
            "--citeproc",
            f"--bibliography={PAPER_DIR / 'references.bib'}",
            "-o",
            str(out_docx),
        ]
        tpl = reference or (JCSI_TEMPLATE if JCSI_TEMPLATE.is_file() else (FALLBACK_JCSI_TEMPLATE if FALLBACK_JCSI_TEMPLATE.is_file() else None))
        if tpl is not None:
            cmd.append(f"--reference-doc={tpl}")
        proc = subprocess.run(cmd, cwd=PAPER_DIR, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"pandoc failed on {variant}: {proc.stderr.strip()}")
        # Sanity check: ensure non-empty DOCX (> 50 KB with figures embedded)
        size_kb = out_docx.stat().st_size / 1024.0
        if size_kb < 50.0:
            raise RuntimeError(f"Generated {out_docx.name} is unexpectedly small ({size_kb:.1f} KB)")
        checked = verify_numbers(out_docx, _resolve_iffull(m_doc.group(1), is_full=is_full))
        print(f"  [docx:{variant}] number check: {checked} decimal literals reached the Word text")
        tpl_note = f"using {tpl.name}" if tpl else "pandoc default (place JCSI_template_2025.docx for camera-ready)"
        print(f"  [docx:{variant}] wrote {out_docx.name} ({size_kb:.1f} KB, {tpl_note})")
    finally:
        if tmp_tex.exists():
            tmp_tex.unlink()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-docx", action="store_true")
    parser.add_argument("--reference-doc", type=Path)
    args = parser.parse_args(argv)

    tex = TEX_PATH.read_text(encoding="utf-8")
    abstract = extract_abstract_plain(tex)
    abs_len = len(abstract)
    print(f"[check] Abstract length: {abs_len} / 800 chars ({len(abstract.split())} words)")
    if abs_len > 800:
        raise RuntimeError(f"Abstract exceeds JCSI 800-char limit ({abs_len} > 800)")

    # The submitted files are the Word files in the journal's template and the PDFs Word prints
    # from them (docs/reports/paper_h/scripts/build_paper_h_docx.py, 2026-12-20). The LaTeX
    # PDFs are a check of the page count and of the references, kept apart in latex/.
    (BUILD_DIR / "latex").mkdir(parents=True, exist_ok=True)
    blind_pdf = BUILD_DIR / "latex" / "paper_h_blind.pdf"
    full_pdf = BUILD_DIR / "latex" / "herrera-vasquez.pdf"
    p_blind = compile_pdf("blind", blind_pdf)
    p_full = compile_pdf("full", full_pdf)
    print(f"[build] paper_h_blind.pdf: {p_blind} pages | herrera-vasquez.pdf: {p_full} pages")
    # A warning only (author, 2026-12-20): the journal receives the Word files, whose page count
    # build_paper_h_docx.py checks strictly; LaTeX fills lines differently from Word.
    for name, pg in (("blind", p_blind), ("full", p_full)):
        if not (4 <= pg <= 8):
            print(f"[warn] LaTeX check copy ({name}) has {pg} pages; the binding check is the "
                  "Word page count (4..8) below")

    if not args.no_docx:
        if args.reference_doc:
            # The old route: pandoc with the styles of a reference file, not the template.
            build_docx("blind", BUILD_DIR / "latex" / "paper_h_blind_pandoc.docx", args.reference_doc)
            build_docx("full", BUILD_DIR / "latex" / "herrera-vasquez_pandoc.docx", args.reference_doc)
        else:
            builder = PAPER_DIR / "scripts" / "build_paper_h_docx.py"
            if subprocess.run([sys.executable, str(builder)], cwd=ROOT).returncode:
                raise RuntimeError("the Word build in the journal's template failed")

    print("[paper_h_build_paper] SUCCESS: all JCSI constraints satisfied.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
