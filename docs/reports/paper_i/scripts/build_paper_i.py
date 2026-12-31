#!/usr/bin/env python3
"""Single-source build pipeline for Paper I (RI-002 / G3).

    python docs/reports/paper_i/scripts/build_paper_i.py [--no-pdf]

Reads:
  - docs/reports/paper_i/manuscript/front_matter.md
  - docs/reports/paper_i/manuscript/paper_i_source.md
  - docs/reports/paper_i/references.bib (filtered to the 22 AIP entries)
  - docs/reports/paper_i/journal_files/000037.docx (local, SHA-256 verified)
  - Committed analysis artifacts (full_summary.json, full_cells.csv, config, metas, pilot)

Writes:
  - docs/reports/paper_i/manuscript/paper_i_resolved.md
  - docs/reports/paper_i/manuscript/generated/claims_paper_i.toml
  - docs/reports/paper_i/manuscript/generated/references_aip.bib
  - docs/reports/paper_i/figures/*.png (300 DPI, >= 1,000 px) and *.pdf
  - docs/reports/paper_i/submission/paper_i_aip.docx
  - docs/reports/paper_i/submission/paper_i_aip.pdf (LibreOffice render for review/page count)
  - docs/reports/paper_i/submission/paper_i_arxiv.tex and paper_i_arxiv.pdf (Tectonic; NOT posted)
  - docs/reports/paper_i/manuscript/README.md (updated build record)

Enforces all 11 build gates of DRAFT_INSTRUCTIONS.md Sec. 6 plus double-blind
and RCA-007 checks; writes no submission outputs if any gate fails.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
PAPER_I = HERE.parent
ROOT = PAPER_I.parents[2]
sys.path.insert(0, str(HERE))

from claims_paper_i import ClaimValue, build_claims, load_artifacts  # noqa: E402
from docx_postprocess_paper_i import postprocess_aip_docx  # noqa: E402
from figures_paper_i import FIGURES, generate_all_figures  # noqa: E402
from tables_paper_i import TABLES, render_markdown_table  # noqa: E402

MANUSCRIPT_DIR = PAPER_I / "manuscript"
GENERATED_DIR = MANUSCRIPT_DIR / "generated"
FIGURES_DIR = PAPER_I / "figures"
SUBMISSION_DIR = PAPER_I / "submission"

SOURCE_PATH = MANUSCRIPT_DIR / "paper_i_source.md"
FRONT_MATTER_PATH = MANUSCRIPT_DIR / "front_matter.md"
RESOLVED_PATH = MANUSCRIPT_DIR / "paper_i_resolved.md"
SUPP_SOURCE_PATH = MANUSCRIPT_DIR / "paper_i_supplement_source.md"
SUPP_RESOLVED_PATH = MANUSCRIPT_DIR / "paper_i_supplement_resolved.md"
CLAIMS_TOML_PATH = GENERATED_DIR / "claims_paper_i.toml"
FILTERED_BIB_PATH = GENERATED_DIR / "references_aip.bib"
README_PATH = MANUSCRIPT_DIR / "README.md"

MAX_AIP_PAGES = 14
MAX_CAPTION_WORDS = 30
CAPTIONS_WORD_BUDGET = 120
SECTION_WORD_BUDGETS: tuple[tuple[str, str, int], ...] = (
    ("1", "1 Introduction", 420),
    ("1.1", "1.1 Related Work", 230),
    ("2.1", "2.1 Datasets", 200),
    ("2.2", "2.2 Crossed design", 280),
    ("2.3", "2.3 Explainers", 330),
    ("2.4", "2.4 Variance decomposition", 450),
    ("2.5", "2.5 Prespecification, Deviation 1", 190),
    ("3.1", "3.1 Run integrity", 120),
    ("3.2", "3.2 H1", 280),
    ("3.3", "3.3 H2", 200),
    ("3.4", "3.4 H3 and H4", 320),
    ("3.5", "3.5 Sensitivity", 180),
    ("3.6", "3.6 Exploratory", 120),
    ("4.1", "4.1 Synthesis", 140),
    ("4.2", "4.2 Comparison", 170),
    ("4.3", "4.3 Practical implications", 120),
    ("4.4", "4.4 Limitations", 220),
    ("5", "5 Conclusion", 110),
)

BIB_PATH = PAPER_I / "references.bib"
CSL_PATH = ROOT / "docs" / "reports" / "paper_g" / "venue" / "csl" / "apa.csl"
TEMPLATE_PATH = PAPER_I / "journal_files" / "000037.docx"
TEMPLATE_SHA256 = "76c31ed8e1f81c1ab8246bdbb1a97ef8e56982df25bc0cb2ef42825231ccab20"
ARXIV_HEADER = HERE / "arxiv_header.tex"
TECTONIC_EXE = ROOT / "tools" / "tectonic-portable" / "tectonic.exe"

DECIDED_TITLE = "The Model or the Explainer? Sources of Variance in Tabular Feature Attributions"
ALLOWED_REFS = (
    "apicella2027stochasticity",
    "spieker2026metamorphic",
    "donnelly2026universe",
    "gao2026uncertainty",
    "cavus2026rashomon",
    "haghighat2026resolving",
    "hwang2026multiplicity",
    "hwang2025representation",
    "lin2025credit",
    "saadallah2025regularization",
    "kobylinska2024medical",
    "gunasekaran2024mamcr",
    "rudin2024amazing",
    "biecek2024question",
    "laberge2023partial",
    "muller2023empirical",
    "lundberg2017unified",
    "ribeiro2016why",
    "herrera2026agreement",
    "herrera2026dataset",
    "caraker2026firstmover",
    "pant2026calibrating",
)

PLACEHOLDER_RE = re.compile(r"<<([A-Za-z0-9_.:-]+)>>")
CITE_KEY_RE = re.compile(r"@([a-z]+[0-9]{4}[a-z0-9_]*)")
HARD_NUM_RE = re.compile(r"\b(Figure|Table|Equation)\s*\(?S?\d")
FIRST_PERSON_RE = re.compile(r"\b(we|our|ours|ourselves|us|my|mine|myself)\b", re.IGNORECASE)
FIRST_PERSON_I_RE = re.compile(r"(?<![A-Za-z0-9_.-])I(?![A-Za-z0-9_.-])")
BANNED_ACCURACY_RE = re.compile(r"\b(same accuracy|equal accuracy)\b", re.IGNORECASE)
COMMIT_HASH_RE = re.compile(r"\b(030db449e|d5790324a|fca3bc473|db1430ff4|f6c071d87)\b")


def fail(msg: str) -> None:
    sys.exit(f"build_paper_i GATE FAIL: {msg}")


# --------------------------------------------------------------------------- BibTeX filter
def parse_bib_entries(bib_text: str) -> dict[str, dict]:
    """Parse top-level BibTeX entries preserving raw text, year, and doi."""
    entries: dict[str, dict] = {}
    pos = 0
    while True:
        m = re.search(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", bib_text[pos:])
        if not m:
            break
        start = pos + m.start()
        key = m.group(2).strip()
        # Scan balanced braces
        depth = 0
        i = pos + m.start()
        while i < len(bib_text):
            ch = bib_text[i]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
            i += 1
        else:
            fail(f"Unclosed BibTeX entry for key {key}")
        raw = bib_text[start:end]
        y_m = re.search(r"\byear\s*=\s*[\{\"']?(\d{4})[\}\"']?", raw, re.IGNORECASE)
        d_m = re.search(r"\bdoi\s*=\s*[\{\"']([^\"'\}]+)[\}\"']", raw, re.IGNORECASE)
        entries[key] = {
            "raw": raw,
            "year": int(y_m.group(1)) if y_m else 0,
            "doi": d_m.group(1).strip() if d_m else "",
        }
        pos = end
    return entries


# --------------------------------------------------------------------------- Source parsing
def parse_source(source_text: str) -> tuple[dict[str, str], list[tuple[str, object]]]:
    """Parse paper_i_source.md into metadata and ordered structured blocks."""
    lines = source_text.splitlines()
    meta: dict[str, str] = {}
    blocks: list[tuple[str, object]] = []
    i = 0
    para_lines: list[str] = []

    def flush_para() -> None:
        if para_lines:
            blocks.append(("p", "\n".join(para_lines).strip()))
            para_lines.clear()

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("%"):
            i += 1
            continue

        if stripped.startswith("@title:"):
            flush_para()
            meta["title"] = stripped[len("@title:"):].strip()
            i += 1
            continue

        if stripped.startswith("@keywords:"):
            flush_para()
            meta["keywords"] = stripped[len("@keywords:"):].strip()
            i += 1
            continue

        if stripped == "@abstract":
            flush_para()
            abs_lines = []
            i += 1
            while i < len(lines) and lines[i].strip() != "@end":
                abs_lines.append(lines[i])
                i += 1
            if i >= len(lines):
                fail("Unclosed @abstract block")
            meta["abstract"] = "\n".join(abs_lines).strip()
            i += 1
            continue

        if stripped.startswith("::: "):
            flush_para()
            parts = stripped[4:].split()
            if len(parts) != 2 or parts[0] not in ("table", "figure", "equation"):
                fail(f"Invalid block directive: {stripped}")
            kind, ident = parts[0], parts[1]
            for pfx in ("tbl:", "fig:", "eq:"):
                if ident.startswith(pfx):
                    ident = ident[len(pfx):]
            content_lines = []
            i += 1
            while i < len(lines) and lines[i].strip() != ":::":
                content_lines.append(lines[i])
                i += 1
            if i >= len(lines):
                fail(f"Unclosed ::: {kind} {ident} block")
            if kind in ("table", "figure"):
                cap = ""
                for cl in content_lines:
                    if cl.strip().startswith("caption:"):
                        cap = cl.strip()[len("caption:"):].strip()
                if not cap:
                    fail(f"Missing caption in ::: {kind} {ident}")
                blocks.append((kind, (ident, cap)))
            else:
                eq_tex = "\n".join(content_lines).strip()
                if not eq_tex:
                    fail(f"Empty equation body in ::: equation {ident}")
                blocks.append(("equation", (ident, eq_tex)))
            i += 1
            continue

        if re.match(r"^#{1,6}\s+", stripped):
            flush_para()
            level = len(stripped) - len(stripped.lstrip("#"))
            title = stripped[level:].strip()
            blocks.append(("heading", (level, title)))
            i += 1
            continue

        if stripped == "":
            flush_para()
            i += 1
            continue

        para_lines.append(line)
        i += 1

    flush_para()
    return meta, blocks


# --------------------------------------------------------------------------- Placeholders & Gates
SUP_TO_ASCII = str.maketrans("\u207b\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079", "-0123456789")
SCI_UNI_RE = re.compile(r"(\d+\.\d+)\s*\u00d7\s*10([\u207b\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079]+)")


def _sci_to_latex_math(text: str, wrap_ensure: bool = False) -> str:
    """Convert Unicode scientific notation (4.58 × 10⁻⁵) to LaTeX 4.58 \\times 10^{-5}."""
    def repl(m: re.Match) -> str:
        exp = m.group(2).translate(SUP_TO_ASCII)
        core = f"{m.group(1)} \\times 10^{{{exp}}}"
        return f"\\ensuremath{{{core}}}" if wrap_ensure else core
    return SCI_UNI_RE.sub(repl, text)


def _normalize_inline_math_sci(text: str, for_latex: bool) -> str:
    """Inside $...$ spans convert Unicode 4.58 × 10⁻⁵ to LaTeX 4.58 \\times 10^{-5};
    for LaTeX prose outside $...$ wrap in \\ensuremath{...} so XeTeX renders cleanly."""
    parts = re.split(r"(\$[^$\n]+\$)", text)
    out = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1:  # inside $...$
            out.append(_sci_to_latex_math(part, wrap_ensure=False))
        elif for_latex:
            out.append(SCI_UNI_RE.sub(
                lambda m: f"`\\ensuremath{{{m.group(1)} \\times 10^{{{m.group(2).translate(SUP_TO_ASCII)}}}}}`{{=latex}}",
                part,
            ))
        else:
            out.append(part)
    return "".join(out)


def resolve_placeholders(
    text: str,
    claims: dict[str, ClaimValue],
    used_claims: set[str],
    numbers: dict[str, int],
    ref_mode: str,
    used_refs: set[str],
    *,
    supp_numbers: dict[str, int] | None = None,
    number_prefix: str = "",
) -> str:
    """Resolve <<claim_id>> and <<ref:kind:ident>> tokens for md/docx/latex modes.

    When resolving main-manuscript cross-references, <<ref:supp:kind:ident>> (or a
    <<ref:kind:ident>> whose target moved to Supplement S1) resolves to plain-text
    S-numbered references (e.g., "Table S1", "Figure S1") in every output mode.
    """
    def _format_plain_ref(kind: str, label: str) -> str:
        if kind == "fig":
            return f"Figure {label}"
        if kind == "tbl":
            return f"Table {label}"
        return f"Equation ({label})"

    def repl(m: re.Match) -> str:
        tok = m.group(1)
        if tok.startswith("ref:"):
            target = tok[4:]
            if target.startswith("supp:"):
                sub = target[5:]
                if not supp_numbers or sub not in supp_numbers:
                    fail(f"Gate 1: undefined supplement cross-reference <<{tok}>>")
                kind, _ = sub.split(":", 1)
                return _format_plain_ref(kind, f"S{supp_numbers[sub]}")
            if target in numbers:
                used_refs.add(target)
                kind, ident = target.split(":", 1)
                num = numbers[target]
                if ref_mode == "md":
                    return _format_plain_ref(kind, f"{number_prefix}{num}")
                if ref_mode == "docx":
                    return f"ZZPI_REF_{kind}_{ident}ZZ"
                if ref_mode == "latex":
                    if kind == "fig":
                        return f"`Figure~\\ref{{fig:{ident}}}`{{=latex}}"
                    if kind == "tbl":
                        return f"`Table~\\ref{{tbl:{ident}}}`{{=latex}}"
                    return f"`Equation~\\eqref{{eq:{ident}}}`{{=latex}}"
                fail(f"Unknown ref_mode {ref_mode}")
            if supp_numbers and target in supp_numbers:
                kind, _ = target.split(":", 1)
                return _format_plain_ref(kind, f"S{supp_numbers[target]}")
            fail(f"Gate 1: undefined cross-reference <<{tok}>>")
        if tok not in claims:
            fail(f"Gate 1: unresolved claim placeholder <<{tok}>>")
        used_claims.add(tok)
        return claims[tok].text

    out = PLACEHOLDER_RE.sub(repl, text)
    if "<<" in out or ">>" in out:
        fail(f"Gate 1: leftover angle-bracket placeholder in: {out[:120]}")
    if ref_mode == "docx":
        out = _normalize_inline_math_sci(out, for_latex=False)
    elif ref_mode == "latex":
        out = _normalize_inline_math_sci(out, for_latex=True)
    return out


def check_gates(
    source_raw: str,
    meta: dict[str, str],
    blocks: list[tuple[str, object]],
    claims: dict[str, ClaimValue],
    bib_entries: dict[str, dict],
    numbers: dict[str, int],
    used_refs: set[str],
    resolved_body_md: str,
    resolved_abstract: str,
    figure_paths: dict[str, tuple[Path, Path]],
    artifacts: dict,
) -> dict[str, object]:
    """Run all 11 build gates of DRAFT_INSTRUCTIONS.md Sec. 6 + double-blind check."""
    # Gate 10: Template existence & exact SHA-256
    if not TEMPLATE_PATH.exists():
        fail(f"Gate 10: AIP template missing at {TEMPLATE_PATH}")
    actual_sha = hashlib.sha256(TEMPLATE_PATH.read_bytes()).hexdigest().lower()
    if actual_sha != TEMPLATE_SHA256:
        fail(f"Gate 10: AIP template SHA-256 mismatch: {actual_sha} != {TEMPLATE_SHA256}")

    # Gate 2: No literal Figure/Table/Equation + digit in paper_i_source.md
    source_no_comments = "\n".join(l for l in source_raw.splitlines() if not l.strip().startswith("%"))
    m_hard = HARD_NUM_RE.search(source_no_comments)
    if m_hard:
        fail(f"Gate 2: literal typed number found in paper_i_source.md: {m_hard.group(0)!r}")

    # Gate 3: Decided title verbatim & <= 100 chars
    title = meta.get("title", "")
    if title != DECIDED_TITLE:
        fail(f"Gate 3: title mismatch: {title!r} != {DECIDED_TITLE!r}")
    if len(title) > 100:
        fail(f"Gate 3: title length {len(title)} exceeds 100 characters")

    # Gate 4: Structured abstract <= 300 words, 5 required parts, 0 citations
    abs_raw = meta.get("abstract", "")
    if CITE_KEY_RE.search(abs_raw):
        fail("Gate 4: abstract cites a reference")
    for part in ("Background:", "Objective:", "Methods:", "Results:", "Conclusion:"):
        if part not in resolved_abstract:
            fail(f"Gate 4: abstract missing required part {part!r}")
    abs_plain = re.sub(r"[*_`]", "", resolved_abstract)
    abs_words = len(abs_plain.split())
    if abs_words > 300:
        fail(f"Gate 4: abstract has {abs_words} words (limit 300)")

    # Gate 5: 5 to 10 keywords
    kw_raw = meta.get("keywords", "").rstrip(".")
    kws = [k.strip() for k in kw_raw.split(";") if k.strip()]
    if not (5 <= len(kws) <= 10):
        fail(f"Gate 5: keyword count {len(kws)} not in 5..10")

    # Gate 6: Heading depth <= 3
    for kind, val in blocks:
        if kind == "heading":
            level, htitle = val
            if level > 3:
                fail(f"Gate 6: heading deeper than level 3 (H{level}): {htitle!r}")

    # Gate 1 (cross-ref completeness): every figure, table, equation must be cited at least once
    uncited_elems = sorted(set(numbers.keys()) - used_refs)
    if uncited_elems:
        fail(f"Gate 1: uncited figure/table/equation label(s): {uncited_elems}")

    # Gate 7: Exact 22 references, all cited, all have DOI, >= 80% from 2024+
    cited_keys = set(CITE_KEY_RE.findall(source_no_comments))
    allowed_set = set(ALLOWED_REFS)
    extra_cited = sorted(cited_keys - allowed_set)
    if extra_cited:
        fail(f"Gate 7: citation key(s) outside the 22 allowed AIP references: {extra_cited}")
    missing_cited = sorted(allowed_set - cited_keys)
    if missing_cited:
        fail(f"Gate 7: allowed reference(s) not cited in text: {missing_cited}")
    n_recent = 0
    for k in ALLOWED_REFS:
        if k not in bib_entries:
            fail(f"Gate 7: allowed key {k} missing from references.bib")
        if not bib_entries[k]["doi"]:
            fail(f"Gate 7: reference {k} has no DOI in references.bib")
        if bib_entries[k]["year"] >= 2024:
            n_recent += 1
    recency = n_recent / len(ALLOWED_REFS)
    if recency < 0.80:
        fail(f"Gate 7: recency {n_recent}/{len(ALLOWED_REFS)} ({100*recency:.1f}%) < 80%")

    # Gate 8: Figures >= 300 DPI and >= 1,000 px
    for sym_id, (png_path, pdf_path) in figure_paths.items():
        if not png_path.exists() or not pdf_path.exists():
            fail(f"Gate 8: missing figure output for {sym_id}")
        with Image.open(png_path) as im:
            w, h = im.size
            dpi = im.info.get("dpi", (0, 0))
            dx, dy = float(dpi[0]), float(dpi[1])
            if dx < 299.0 or dy < 299.0:
                fail(f"Gate 8: figure {png_path.name} DPI ({dx:.1f}, {dy:.1f}) < 300")
            if w < 1000 or h < 1000:
                fail(f"Gate 8: figure {png_path.name} size {w}x{h} < 1000 px")

    # Gate 9: Prohibited wording and first-person pronouns in body + abstract
    check_text = resolved_abstract + "\n" + resolved_body_md
    m_acc = BANNED_ACCURACY_RE.search(check_text)
    if m_acc:
        fail(f"Gate 9: prohibited accuracy phrase found: {m_acc.group(0)!r}")
    m_fp = FIRST_PERSON_RE.search(check_text)
    if m_fp:
        fail(f"Gate 9: first-person pronoun found in body/abstract: {m_fp.group(0)!r}")
    # Strip math spans before checking standalone pronoun "I"
    no_math = re.sub(r"\$\$.*?\$\$|\$[^$\n]+\$", " ", check_text, flags=re.S)
    m_i = FIRST_PERSON_I_RE.search(no_math)
    if m_i:
        ctx = no_math[max(0, m_i.start() - 25):m_i.end() + 25]
        fail(f"Gate 9: standalone 'I' found in body/abstract: {ctx!r}")

    # Double-blind check on body (no author GitHub URL, no commit hashes)
    if "github.com/jonnabio" in resolved_body_md.lower():
        fail("Double-blind check: repository URL appeared in manuscript body (allowed only in front-matter Data Availability)")
    m_hash = COMMIT_HASH_RE.search(resolved_body_md)
    if m_hash:
        fail(f"Double-blind check: commit hash {m_hash.group(0)!r} found in manuscript body")

    # Gate 11: Independent re-derivation check (compare claims against freshly loaded artifacts)
    recomputed = build_claims(load_artifacts())
    for cid, cv in claims.items():
        if cid not in recomputed or recomputed[cid].text != cv.text:
            fail(f"Gate 11: claim drift detected for {cid}")

    body_words = len(re.sub(r"[*_`#|]", " ", resolved_body_md).split())
    return {
        "abstract_words": abs_words,
        "body_words": body_words,
        "n_keywords": len(kws),
        "n_refs": len(ALLOWED_REFS),
        "n_recent_refs": n_recent,
        "recency_pct": 100.0 * recency,
    }


# --------------------------------------------------------------------------- LaTeX helpers
def _latex_escape(s: str) -> str:
    # Preserve Unicode scientific notation by converting it into \ensuremath{...} after escaping
    placeholders: list[str] = []
    def hold_sci(m: re.Match) -> str:
        exp = m.group(2).translate(SUP_TO_ASCII)
        placeholders.append(f"\\ensuremath{{{m.group(1)} \\times 10^{{{exp}}}}}")
        return f"ZZSCITOK{len(placeholders) - 1}ZZ"
    s = SCI_UNI_RE.sub(hold_sci, s)
    s = s.replace("\\", "\\textbackslash{}")
    for ch, rep in (("&", "\\&"), ("%", "\\%"), ("$", "\\$"), ("#", "\\#"),
                    ("_", "\\_"), ("{", "\\{"), ("}", "\\}"), ("~", "\\textasciitilde{}"),
                    ("^", "\\textasciicircum{}")):
        s = s.replace(ch, rep)
    for idx, expr in enumerate(placeholders):
        s = s.replace(f"ZZSCITOK{idx}ZZ", expr)
    return s


def render_latex_table(ident: str, caption: str, headers: list[str], rows: list[list[str]]) -> str:
    colspec = "l" + "c" * (len(headers) - 1)
    cap_esc = _latex_escape(caption.strip().rstrip(".") + ". Source: Authors.")
    lines = [
        "\\begin{table}[htbp]",
        "\\centering",
        f"\\caption{{{cap_esc}}}",
        f"\\label{{tbl:{ident}}}",
        "\\footnotesize",
        "\\setlength{\\tabcolsep}{3.5pt}",
        "\\resizebox{\\linewidth}{!}{%",
        f"\\begin{{tabular}}{{{colspec}}}",
        "\\toprule",
        " & ".join(f"\\textbf{{{_latex_escape(h)}}}" for h in headers) + " \\\\",
        "\\midrule",
    ]
    for r in rows:
        lines.append(" & ".join(_latex_escape(c) for c in r) + " \\\\")
    lines += [
        "\\bottomrule",
        "\\end{tabular}%",
        "}",
        "\\end{table}",
    ]
    return "\n".join(lines)


def render_latex_figure(ident: str, stem: str, caption: str) -> str:
    cap_esc = _latex_escape(caption.strip().rstrip(".") + ". Source: Authors.")
    return "\n".join([
        "\\begin{figure}[htbp]",
        "\\centering",
        f"\\includegraphics[width=\\linewidth]{{../figures/{stem}.pdf}}",
        f"\\caption{{{cap_esc}}}",
        f"\\label{{fig:{ident}}}",
        "\\end{figure}",
    ])


def check_supplement_gates(
    supp_raw: str,
    supp_blocks: list[tuple[str, object]],
    supp_numbers: dict[str, int],
    supp_used_refs: set[str],
    supp_body_md: str,
    figure_paths: dict[str, tuple[Path, Path]],
) -> None:
    """Run build gates on Supplement S1 (no typed numbers, refs, headings, style, double-blind)."""
    supp_no_comments = "\n".join(l for l in supp_raw.splitlines() if not l.strip().startswith("%"))
    m_hard = HARD_NUM_RE.search(supp_no_comments)
    if m_hard:
        fail(f"Supplement Gate 2: literal typed number found in paper_i_supplement_source.md: {m_hard.group(0)!r}")

    for kind, val in supp_blocks:
        if kind == "heading":
            level, htitle = val
            if level > 3:
                fail(f"Supplement Gate 6: heading deeper than level 3 (H{level}): {htitle!r}")
        elif kind == "figure":
            sym_id = f"fig:{val[0]}"
            if sym_id not in figure_paths:
                fail(f"Supplement Gate 8: unknown figure {sym_id}")

    uncited = sorted(set(supp_numbers.keys()) - supp_used_refs)
    if uncited:
        fail(f"Supplement Gate 1: uncited supplement float(s): {uncited}")

    m_acc = BANNED_ACCURACY_RE.search(supp_body_md)
    if m_acc:
        fail(f"Supplement Gate 9: prohibited accuracy phrase found: {m_acc.group(0)!r}")
    m_fp = FIRST_PERSON_RE.search(supp_body_md)
    if m_fp:
        fail(f"Supplement Gate 9: first-person pronoun found: {m_fp.group(0)!r}")
    no_math = re.sub(r"\$\$.*?\$\$|\$[^$\n]+\$", " ", supp_body_md, flags=re.S)
    m_i = FIRST_PERSON_I_RE.search(no_math)
    if m_i:
        ctx = no_math[max(0, m_i.start() - 25):m_i.end() + 25]
        fail(f"Supplement Gate 9: standalone 'I' found: {ctx!r}")

    if "github.com/jonnabio" in supp_body_md.lower():
        fail("Supplement double-blind check: repository URL appeared in supplement body")
    m_hash = COMMIT_HASH_RE.search(supp_body_md)
    if m_hash:
        fail(f"Supplement double-blind check: commit hash {m_hash.group(0)!r} found in supplement body")


def compute_section_word_counts(
    blocks: list[tuple[str, object]],
    claims: dict[str, ClaimValue],
    numbers: dict[str, int],
    supp_numbers: dict[str, int] | None = None,
) -> tuple[dict[str, int], dict[str, int]]:
    """Count resolved prose words per numbered section and words per float caption."""
    sec_words: dict[str, int] = {}
    cap_words: dict[str, int] = {}
    h1 = 0
    h2 = 0
    cur_sec = ""
    dummy_claims: set[str] = set()
    dummy_refs: set[str] = set()

    for kind, val in blocks:
        if kind == "heading":
            level, _ = val
            if level == 1:
                h1 += 1
                h2 = 0
                cur_sec = str(h1)
            elif level == 2:
                h2 += 1
                cur_sec = f"{h1}.{h2}"
            sec_words.setdefault(cur_sec, 0)
        elif kind == "p":
            resolved = resolve_placeholders(
                str(val), claims, dummy_claims, numbers, "md", dummy_refs, supp_numbers=supp_numbers
            )
            w = len(re.sub(r"[*_`#|]", " ", resolved).split())
            sec_words[cur_sec] = sec_words.get(cur_sec, 0) + w
        elif kind in ("table", "figure"):
            ident, cap_raw = val
            resolved = resolve_placeholders(
                cap_raw, claims, dummy_claims, numbers, "md", dummy_refs, supp_numbers=supp_numbers
            )
            pfx = "tbl" if kind == "table" else "fig"
            cap_words[f"{pfx}:{ident}"] = len(re.sub(r"[*_`#|]", " ", resolved).split())
    return sec_words, cap_words


def check_page_gate(docx_pages: int | None, max_pages: int = MAX_AIP_PAGES) -> None:
    """Enforce the TRIM_PLAN.md Sec. 5/6 page gate on the rendered AIP DOCX."""
    if docx_pages is None:
        fail("Page gate: AIP DOCX page count unavailable (LibreOffice render missing)")
    if docx_pages > max_pages:
        fail(f"Page gate: AIP DOCX has {docx_pages} pages (limit {max_pages})")


def format_budget_report(
    section_words: dict[str, int],
    caption_words: dict[str, int],
    docx_pages: int | None,
    arxiv_pages: int | None,
    supp_pages: int | None,
) -> str:
    """Format a readable section-by-section word budget and page count report."""
    lines = [
        f"Page counts: AIP DOCX = {docx_pages if docx_pages is not None else 'n/a'} pp (limit {MAX_AIP_PAGES}), "
        f"arXiv PDF = {arxiv_pages if arxiv_pages is not None else 'n/a'} pp, "
        f"Supplement S1 = {supp_pages if supp_pages is not None else 'n/a'} pp",
        "Section word budgets (TRIM_PLAN.md Sec. 2):",
    ]
    total_prose = 0
    total_target = 0
    for sec_id, label, target in SECTION_WORD_BUDGETS:
        actual = section_words.get(sec_id, 0)
        total_prose += actual
        total_target += target
        delta = actual - target
        status = f"OVER +{delta}" if delta > 0 else "OK"
        lines.append(f"  {label:<36} {actual:>5} / {target:<4} ({status})")
    cap_total = sum(caption_words.values())
    cap_delta = cap_total - CAPTIONS_WORD_BUDGET
    cap_status = f"OVER +{cap_delta}" if cap_delta > 0 else "OK"
    lines.append(f"  {'Captions (' + str(len(caption_words)) + ' floats)':<36} {cap_total:>5} / {CAPTIONS_WORD_BUDGET:<4} ({cap_status})")
    for key, cw in caption_words.items():
        if cw > MAX_CAPTION_WORDS:
            lines.append(f"    - {key}: {cw} words (OVER +{cw - MAX_CAPTION_WORDS} vs {MAX_CAPTION_WORDS}-word caption limit)")
    lines.append(f"  {'Total (prose + captions)':<36} {total_prose + cap_total:>5} / {total_target + CAPTIONS_WORD_BUDGET:<4}")
    return "\n".join(lines)


# --------------------------------------------------------------------------- Document assembly
def assemble_supplement(
    supp_meta: dict[str, str],
    supp_blocks: list[tuple[str, object]],
    claims: dict[str, ClaimValue],
    artifacts: dict,
) -> tuple[str, str, dict[str, int], dict[str, str], set[str], set[str], str]:
    """Assemble Supplement S1 resolved Markdown and DOCX-intermediate Markdown with S-numbering."""
    supp_numbers: dict[str, int] = {}
    supp_captions: dict[str, str] = {}
    used_claims: set[str] = set()
    used_refs: set[str] = set()

    n_tbl = n_fig = 0
    for kind, val in supp_blocks:
        if kind == "table":
            n_tbl += 1
            supp_numbers[f"tbl:{val[0]}"] = n_tbl
        elif kind == "figure":
            n_fig += 1
            supp_numbers[f"fig:{val[0]}"] = n_fig

    table_data = {
        f"tbl:{val[0]}": TABLES[f"tbl:{val[0]}"](artifacts)
        for kind, val in supp_blocks if kind == "table"
    }

    title = supp_meta.get("title", f"Supplementary Material S1: {DECIDED_TITLE}")
    md_lines: list[str] = [
        "<!-- GENERATED by docs/reports/paper_i/scripts/build_paper_i.py from paper_i_supplement_source.md. Do not edit. -->",
        "",
        f"# {title}",
        "",
    ]
    docx_lines: list[str] = [
        f"ZZPI_TITLEZZ {title}",
        "",
    ]
    body_chunks: list[str] = []

    for kind, val in supp_blocks:
        if kind == "heading":
            level, htitle = val
            hashes = "#" * level
            md_lines += [f"{hashes} {htitle}", ""]
            docx_lines += [f"{hashes} {htitle}", ""]
            body_chunks.append(htitle)
        elif kind == "p":
            txt = str(val)
            p_md = resolve_placeholders(txt, claims, used_claims, supp_numbers, "md", used_refs, number_prefix="S")
            p_dx = resolve_placeholders(txt, claims, used_claims, supp_numbers, "docx", used_refs, number_prefix="S")
            md_lines += [p_md, ""]
            docx_lines += [p_dx, ""]
            body_chunks.append(p_md)
        elif kind == "table":
            ident, cap_raw = val
            key = f"tbl:{ident}"
            cap_md = resolve_placeholders(cap_raw, claims, used_claims, supp_numbers, "md", used_refs, number_prefix="S")
            supp_captions[key] = cap_md
            headers, rows = table_data[key]
            md_tbl = render_markdown_table(headers, rows)
            num = supp_numbers[key]
            md_lines += [f"*Table S{num}: {cap_md.rstrip('.')}. Source: Authors.*", "", md_tbl, ""]
            docx_lines += [f"ZZPI_TBLCAP_{ident}ZZ", "", md_tbl, ""]
            body_chunks.append(cap_md)
        elif kind == "figure":
            ident, cap_raw = val
            key = f"fig:{ident}"
            stem = FIGURES[key][0]
            cap_md = resolve_placeholders(cap_raw, claims, used_claims, supp_numbers, "md", used_refs, number_prefix="S")
            supp_captions[key] = cap_md
            num = supp_numbers[key]
            png_rel = f"../figures/{stem}.png"
            md_lines += [f"![]({png_rel})", "", f"*Figure S{num}: {cap_md.rstrip('.')}. Source: Authors.*", ""]
            docx_lines += [f"![]({png_rel}){{width=5.6in}}", "", f"ZZPI_FIGCAP_{ident}ZZ", ""]
            body_chunks.append(cap_md)

    return (
        "\n".join(md_lines),
        "\n".join(docx_lines),
        supp_numbers,
        supp_captions,
        used_claims,
        used_refs,
        "\n".join(body_chunks),
    )


def assemble_documents(
    meta: dict[str, str],
    blocks: list[tuple[str, object]],
    front_matter_raw: str,
    claims: dict[str, ClaimValue],
    artifacts: dict,
    *,
    supp_numbers: dict[str, int] | None = None,
) -> tuple[str, str, str, dict[str, int], dict[str, str], set[str], set[str], str, str]:
    """Build resolved MD, DOCX-intermediate MD, and LaTeX-intermediate MD from one source."""
    # Pre-assign numbers in appearance order
    numbers: dict[str, int] = {}
    captions: dict[str, str] = {}
    used_claims: set[str] = set()
    used_refs: set[str] = set()

    n_tbl = n_fig = n_eq = 0
    for kind, val in blocks:
        if kind == "table":
            ident, _ = val
            n_tbl += 1
            numbers[f"tbl:{ident}"] = n_tbl
        elif kind == "figure":
            ident, _ = val
            n_fig += 1
            numbers[f"fig:{ident}"] = n_fig
        elif kind == "equation":
            ident, _ = val
            n_eq += 1
            numbers[f"eq:{ident}"] = n_eq

    # Resolve front matter per output mode (supports <<ref:tbl:datasets>> in Data Availability)
    fm_md = resolve_placeholders(front_matter_raw, claims, used_claims, numbers, "md", used_refs, supp_numbers=supp_numbers)
    fm_dx = resolve_placeholders(front_matter_raw, claims, used_claims, numbers, "docx", used_refs, supp_numbers=supp_numbers)
    fm_tx = resolve_placeholders(front_matter_raw, claims, used_claims, numbers, "latex", used_refs, supp_numbers=supp_numbers)

    def _split_fm(fm_str: str) -> tuple[str, str]:
        parts = fm_str.split("<!-- DECLARATIONS -->")
        return parts[0].strip(), (parts[1].strip() if len(parts) > 1 else "")

    fm_authors_md, fm_decls_md = _split_fm(fm_md)
    fm_authors_dx, fm_decls_dx = _split_fm(fm_dx)
    fm_authors_tx, fm_decls_tx = _split_fm(fm_tx)

    abs_md = resolve_placeholders(meta["abstract"], claims, used_claims, numbers, "md", used_refs, supp_numbers=supp_numbers)
    abs_docx = resolve_placeholders(meta["abstract"], claims, used_claims, numbers, "docx", used_refs, supp_numbers=supp_numbers)
    abs_tex = resolve_placeholders(meta["abstract"], claims, used_claims, numbers, "latex", used_refs, supp_numbers=supp_numbers)

    # Pre-build table data once (zero drift!)
    table_data = {f"tbl:{ident}": TABLES[f"tbl:{ident}"](artifacts)
                  for kind, val in blocks if kind == "table" for ident in (val[0],)}

    md_lines: list[str] = [
        "<!-- GENERATED by docs/reports/paper_i/scripts/build_paper_i.py from paper_i_source.md. Do not edit. -->",
        "",
        f"# {meta['title']}",
        "",
        fm_authors_md,
        "",
        "**Abstract:**",
        "",
        abs_md,
        "",
        f"**Keywords:** {meta['keywords']}",
        "",
        fm_decls_md,
        "",
    ]

    docx_lines: list[str] = [
        f"ZZPI_TITLEZZ {meta['title']}",
        "",
        fm_authors_dx,
        "",
        "**Abstract:**",
        "",
        abs_docx,
        "",
        f"**Keywords:** {meta['keywords']}",
        "",
        fm_decls_dx,
        "",
    ]

    tex_lines: list[str] = [
        "---",
        f'title: "{meta["title"]}"',
        "---",
        "",
        fm_authors_tx,
        "",
        "**Abstract**",
        "",
        abs_tex,
        "",
        f"**Keywords:** {meta['keywords']}",
        "",
        fm_decls_tx,
        "",
    ]

    body_md_chunks: list[str] = []

    for kind, val in blocks:
        if kind == "heading":
            level, htitle = val
            hashes = "#" * level
            md_lines += [f"{hashes} {htitle}", ""]
            docx_lines += [f"{hashes} {htitle}", ""]
            tex_lines += [f"{hashes} {htitle}", ""]
            body_md_chunks.append(htitle)

        elif kind == "p":
            txt = str(val)
            p_md = resolve_placeholders(txt, claims, used_claims, numbers, "md", used_refs, supp_numbers=supp_numbers)
            p_dx = resolve_placeholders(txt, claims, used_claims, numbers, "docx", used_refs, supp_numbers=supp_numbers)
            p_tx = resolve_placeholders(txt, claims, used_claims, numbers, "latex", used_refs, supp_numbers=supp_numbers)
            md_lines += [p_md, ""]
            docx_lines += [p_dx, ""]
            tex_lines += [p_tx, ""]
            body_md_chunks.append(p_md)

        elif kind == "table":
            ident, cap_raw = val
            key = f"tbl:{ident}"
            cap_md = resolve_placeholders(cap_raw, claims, used_claims, numbers, "md", used_refs, supp_numbers=supp_numbers)
            captions[key] = cap_md
            headers, rows = table_data[key]
            md_tbl = render_markdown_table(headers, rows)
            num = numbers[key]

            md_lines += [f"*Table {num}: {cap_md.rstrip('.')}. Source: Authors.*", "", md_tbl, ""]
            docx_lines += [f"ZZPI_TBLCAP_{ident}ZZ", "", md_tbl, ""]
            tex_lines += ["```{=latex}", render_latex_table(ident, cap_md, headers, rows), "```", ""]
            body_md_chunks.append(cap_md)

        elif kind == "figure":
            ident, cap_raw = val
            key = f"fig:{ident}"
            stem = FIGURES[key][0]
            cap_md = resolve_placeholders(cap_raw, claims, used_claims, numbers, "md", used_refs, supp_numbers=supp_numbers)
            captions[key] = cap_md
            num = numbers[key]
            png_rel = f"../figures/{stem}.png"

            md_lines += [f"![]({png_rel})", "", f"*Figure {num}: {cap_md.rstrip('.')}. Source: Authors.*", ""]
            docx_lines += [f"![]({png_rel}){{width=5.6in}}", "", f"ZZPI_FIGCAP_{ident}ZZ", ""]
            tex_lines += ["```{=latex}", render_latex_figure(ident, stem, cap_md), "```", ""]
            body_md_chunks.append(cap_md)

        elif kind == "equation":
            ident, eq_tex = val
            key = f"eq:{ident}"
            num = numbers[key]
            md_lines += [f"$$\n{eq_tex}\n$$  ({num})", ""]
            docx_lines += [f"ZZPI_EQSTART_{ident}ZZ", "", f"$$\n{eq_tex}\n$$", "", f"ZZPI_EQEND_{ident}ZZ", ""]
            tex_lines += [
                "```{=latex}",
                f"\\begin{{equation}}\\label{{eq:{ident}}}\n{eq_tex}\n\\end{{equation}}",
                "```",
                "",
            ]

    # Append References heading for Pandoc --citeproc
    for lst in (md_lines, docx_lines, tex_lines):
        lst += ["# References", "", "::: {#refs}", ":::", ""]

    return (
        "\n".join(md_lines),
        "\n".join(docx_lines),
        "\n".join(tex_lines),
        numbers,
        captions,
        used_claims,
        used_refs,
        "\n".join(body_md_chunks),
        abs_md,
    )


def count_pdf_pages(pdf_path: Path) -> int | None:
    """Count pages in a PDF (handles both plain and FlateDecode ObjStm PDFs)."""
    if not pdf_path.exists():
        return None
    import zlib
    data = pdf_path.read_bytes()
    # Direct uncompressed /Type /Page count
    direct = len(re.findall(rb"/Type\s*/Page\b(?!\s*s)", data))
    if direct > 0:
        return direct
    # Inspect compressed object streams (e.g., Tectonic / xdvipdfmx)
    counts = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
        try:
            dec = zlib.decompress(m.group(1))
        except zlib.error:
            continue
        for cm in re.finditer(rb"/Type\s*/Pages\b[^>]*/Count\s+(\d+)|/Count\s+(\d+)[^>]*/Type\s*/Pages\b", dec):
            counts.append(int(cm.group(1) or cm.group(2)))
    if counts:
        return max(counts)
    # Fallback: uncompressed /Pages /Count
    for cm in re.finditer(rb"/Type\s*/Pages\b[^>]*/Count\s+(\d+)|/Count\s+(\d+)[^>]*/Type\s*/Pages\b", data):
        counts.append(int(cm.group(1) or cm.group(2)))
    return max(counts) if counts else None


def find_soffice() -> str | None:
    p = shutil.which("soffice") or shutil.which("libreoffice")
    if p:
        return p
    win_default = Path(r"C:\Program Files\LibreOffice\program\soffice.exe")
    return str(win_default) if win_default.exists() else None


def write_claims_toml(claims: dict[str, ClaimValue], used_claims: set[str]) -> None:
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    lines = [
        "# GENERATED by docs/reports/paper_i/scripts/build_paper_i.py. Do not edit.",
        "# Every resolved placeholder printed in docs/reports/paper_i/manuscript/paper_i_resolved.md.",
        "",
    ]
    for cid in sorted(used_claims):
        cv = claims[cid]
        lines += [
            "[[claim]]",
            f'id = "paper_i.{cid}"',
            f'value = "{cv.text}"',
            f'source = "{cv.source}"',
            f'expression = "{cv.expression}"',
            "",
        ]
    CLAIMS_TOML_PATH.write_text("\n".join(lines), encoding="utf-8")


def write_manuscript_readme(
    stats: dict,
    docx_stats: dict,
    docx_pages: int | None,
    arxiv_pages: int | None,
    supp_pages: int | None = None,
    supp_docx_stats: dict | None = None,
    section_words: dict[str, int] | None = None,
    caption_words: dict[str, int] | None = None,
) -> None:
    sec_rows = []
    if section_words is not None and caption_words is not None:
        for sec_id, label, target in SECTION_WORD_BUDGETS:
            actual = section_words.get(sec_id, 0)
            delta = actual - target
            status = f"OVER (+{delta})" if delta > 0 else "OK"
            sec_rows.append(f"| {label} | {actual} | {target} | {status} |")
        cap_total = sum(caption_words.values())
        cap_delta = cap_total - CAPTIONS_WORD_BUDGET
        cap_status = f"OVER (+{cap_delta})" if cap_delta > 0 else "OK"
        sec_rows.append(f"| Captions ({len(caption_words)} floats) | {cap_total} | {CAPTIONS_WORD_BUDGET} | {cap_status} |")
    sec_table = "\n".join(sec_rows)
    supp_seq_summary = (
        f"`SEQ` ({supp_docx_stats['seq_fig']} fig, {supp_docx_stats['seq_tbl']} tbl) + "
        f"**{supp_docx_stats['ref_fields']} `REF` fields**"
        if supp_docx_stats
        else "n/a"
    )
    page_status = (
        "PASS" if (docx_pages is not None and docx_pages <= MAX_AIP_PAGES)
        else (f"OVER (+{docx_pages - MAX_AIP_PAGES} vs {MAX_AIP_PAGES})" if docx_pages is not None else "n/a")
    )
    content = f"""# Paper I Manuscript Build (`Acta Informatica Pragensia` + arXiv + Supplement S1)

**Title:** *{DECIDED_TITLE}*  
**Status:** Draft built from single source (`paper_i_source.md`) and Supplement S1 (`paper_i_supplement_source.md`); front matter worded by the Principal Investigator (open items below); **not submitted and not posted to arXiv or Zenodo**.

## Open Items Before Submission

Open items are tracked here, never as tags in the manuscript text.

1. **Zenodo DOI.** Archive the 64 raw `.npz` shards and Supplement S1 on Zenodo, check the shards against `experiments/exp_i/full/NPZ_SHA256_MANIFEST.csv`, and add the DOI to the Data Availability statement in `front_matter.md`.
2. **AI statement.** The PI confirms the final wording of the Statement on the Use of Artificial Intelligence Tools and of the matching Methods paragraph (AIP template replaces its default no-AI sentence with it).
3. **Double-blind copy.** The author block and the repository URL in Data Availability identify the author; the AIP Managing Editor removes the front matter for review. Do not move the URL into the body.
4. **14-page trim (TRIM_PLAN.md).** Phase B trims `paper_i_source.md` to <= {MAX_AIP_PAGES} pages and applies D1/D3 to `front_matter.md`; Phase C updates `pub/claim_registry.toml`; Phase D completes Scientific Advisor review.

## How to Build

```powershell
.venv\\Scripts\\python.exe docs/reports/paper_i/scripts/build_paper_i.py
```

Requires the local official AIP template `docs/reports/paper_i/journal_files/000037.docx` (not committed; SHA-256 `{TEMPLATE_SHA256}`), `pandoc`, `tools/tectonic-portable/tectonic.exe`, and LibreOffice (`soffice`) for DOCX page-count rendering.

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
| AIP DOCX page count (LibreOffice render) | **{docx_pages if docx_pages is not None else "n/a"} pages** (limit {MAX_AIP_PAGES}; **{page_status}**) |
| Supplement S1 page count (LibreOffice render) | **{supp_pages if supp_pages is not None else "n/a"} pages** ({supp_seq_summary}) |
| arXiv PDF page count (Tectonic render) | **{arxiv_pages if arxiv_pages is not None else "n/a"} pages** |
| Structured abstract word count | **{stats["abstract_words"]} words** (limit 300; 5 parts; 0 citations) |
| Manuscript body word count (resolved prose + captions) | **{stats["body_words"]} words** |
| Keywords count | **{stats["n_keywords"]}** (limit 5–10) |
| References cited | **{stats["n_refs"]} / 22** ({stats["n_recent_refs"]}/{stats["n_refs"]} = **{stats["recency_pct"]:.1f}%** from 2024 or later; 100% DOI) |
| Native Word numbering fields in AIP DOCX | `SEQ` ({docx_stats["seq_fig"]} fig, {docx_stats["seq_tbl"]} tbl, {docx_stats["seq_eq"]} eq) + **{docx_stats["ref_fields"]} `REF` fields**; **{docx_stats["omml_count"]} OMML** equation objects |

## Section Word Budgets (`TRIM_PLAN.md` Sec. 2)

| Section | Words | Target | Status |
| --- | ---: | ---: | --- |
{sec_table}
"""
    README_PATH.write_text(content, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build Paper I AIP DOCX, Supplement S1, and arXiv PDF from single source.")
    ap.add_argument("--no-pdf", action="store_true", help="Skip LibreOffice DOCX->PDF and Tectonic PDF compilation.")
    ap.add_argument(
        "--no-page-gate",
        action="store_true",
        help="Report AIP DOCX page count and section word budgets without failing when pages > 14.",
    )
    args = ap.parse_args(argv)

    artifacts = load_artifacts()
    claims = build_claims(artifacts)
    source_raw = SOURCE_PATH.read_text(encoding="utf-8")
    front_matter_raw = FRONT_MATTER_PATH.read_text(encoding="utf-8")
    bib_entries = parse_bib_entries(BIB_PATH.read_text(encoding="utf-8"))

    meta, blocks = parse_source(source_raw)

    # Generate figures into FIGURES_DIR first so Gate 8 inspects actual outputs
    figure_paths = generate_all_figures(artifacts, FIGURES_DIR)

    # Assemble Supplement S1 first so S-numbers are available for main-to-supplement cross-refs
    supp_raw = SUPP_SOURCE_PATH.read_text(encoding="utf-8")
    supp_meta, supp_blocks = parse_source(supp_raw)
    (
        supp_resolved_md,
        supp_docx_md,
        supp_numbers,
        supp_captions,
        supp_used_claims,
        supp_used_refs,
        supp_body_md,
    ) = assemble_supplement(supp_meta, supp_blocks, claims, artifacts)

    (
        resolved_md,
        docx_md,
        tex_md,
        numbers,
        captions,
        used_claims,
        used_refs,
        resolved_body_md,
        resolved_abstract,
    ) = assemble_documents(meta, blocks, front_matter_raw, claims, artifacts, supp_numbers=supp_numbers)

    # Run ALL content build gates (main + supplement) BEFORE writing any submission outputs
    stats = check_gates(
        source_raw=source_raw,
        meta=meta,
        blocks=blocks,
        claims=claims,
        bib_entries=bib_entries,
        numbers=numbers,
        used_refs=used_refs,
        resolved_body_md=resolved_body_md,
        resolved_abstract=resolved_abstract,
        figure_paths=figure_paths,
        artifacts=artifacts,
    )
    check_supplement_gates(
        supp_raw=supp_raw,
        supp_blocks=supp_blocks,
        supp_numbers=supp_numbers,
        supp_used_refs=supp_used_refs,
        supp_body_md=supp_body_md,
        figure_paths=figure_paths,
    )

    section_words, caption_words = compute_section_word_counts(
        blocks, claims, numbers, supp_numbers=supp_numbers
    )

    # Write filtered 22-entry BibTeX, resolved Markdowns, and claims manifest
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    SUBMISSION_DIR.mkdir(parents=True, exist_ok=True)
    FILTERED_BIB_PATH.write_text(
        "\n\n".join(bib_entries[k]["raw"] for k in ALLOWED_REFS) + "\n",
        encoding="utf-8",
    )
    RESOLVED_PATH.write_text(resolved_md, encoding="utf-8")
    SUPP_RESOLVED_PATH.write_text(supp_resolved_md, encoding="utf-8")
    write_claims_toml(claims, used_claims | supp_used_claims)

    docx_out = SUBMISSION_DIR / "paper_i_aip.docx"
    arxiv_tex = SUBMISSION_DIR / "paper_i_arxiv.tex"
    arxiv_pdf = SUBMISSION_DIR / "paper_i_arxiv.pdf"
    aip_pdf = SUBMISSION_DIR / "paper_i_aip.pdf"
    supp_docx_out = SUBMISSION_DIR / "paper_i_supplement_S1.docx"
    supp_pdf = SUBMISSION_DIR / "paper_i_supplement_S1.pdf"

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        docx_md_path = tmp / "paper_i_docx_in.md"
        tex_md_path = tmp / "paper_i_tex_in.md"
        supp_docx_md_path = tmp / "paper_i_supp_docx_in.md"
        docx_md_path.write_text(docx_md, encoding="utf-8")
        tex_md_path.write_text(tex_md, encoding="utf-8")
        supp_docx_md_path.write_text(supp_docx_md, encoding="utf-8")

        # 1. Build AIP DOCX via Pandoc + reference-doc + APA 7 citeproc
        cmd_docx = [
            "pandoc",
            str(docx_md_path),
            "-o", str(docx_out),
            f"--reference-doc={TEMPLATE_PATH}",
            "--citeproc",
            f"--bibliography={FILTERED_BIB_PATH}",
            f"--csl={CSL_PATH}",
            f"--resource-path={MANUSCRIPT_DIR}",
        ]
        subprocess.run(cmd_docx, check=True, cwd=str(MANUSCRIPT_DIR))

        # Post-process DOCX XML (AIP styles, SEQ/REF fields, 2x1 OMML equations, booktabs tables, RCA-007)
        docx_stats = postprocess_aip_docx(docx_out, numbers=numbers, captions=captions)

        # 2. Build Supplement S1 DOCX via Pandoc + AIP reference-doc + S-numbered SEQ/REF post-processor
        cmd_supp_docx = [
            "pandoc",
            str(supp_docx_md_path),
            "-o", str(supp_docx_out),
            f"--reference-doc={TEMPLATE_PATH}",
            f"--resource-path={MANUSCRIPT_DIR}",
        ]
        subprocess.run(cmd_supp_docx, check=True, cwd=str(MANUSCRIPT_DIR))
        supp_docx_stats = postprocess_aip_docx(
            supp_docx_out, numbers=supp_numbers, captions=supp_captions, number_prefix="S"
        )

        # 3. Build arXiv LaTeX via Pandoc + APA 7 citeproc
        cmd_tex = [
            "pandoc",
            str(tex_md_path),
            "-s",
            "--to=latex",
            "-o", str(arxiv_tex),
            "--citeproc",
            f"--bibliography={FILTERED_BIB_PATH}",
            f"--csl={CSL_PATH}",
            f"--include-in-header={ARXIV_HEADER}",
            "-V", "documentclass=article",
            "-V", "papersize=a4",
            "-V", "fontsize=11pt",
            "-V", "geometry:margin=2.5cm",
            "-V", "colorlinks=true",
        ]
        subprocess.run(cmd_tex, check=True, cwd=str(SUBMISSION_DIR))

    docx_pages = None
    arxiv_pages = None
    supp_pages = None
    if not args.no_pdf:
        # Compile arXiv PDF via Tectonic
        if not TECTONIC_EXE.exists():
            fail(f"Tectonic not found at {TECTONIC_EXE}")
        subprocess.run(
            [str(TECTONIC_EXE), str(arxiv_tex.name)],
            check=True,
            cwd=str(SUBMISSION_DIR),
        )
        arxiv_pages = count_pdf_pages(arxiv_pdf)

        # Render AIP DOCX and Supplement S1 DOCX to PDF via LibreOffice
        soffice = find_soffice()
        if soffice:
            subprocess.run(
                [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(SUBMISSION_DIR), str(docx_out)],
                check=True,
                capture_output=True,
                timeout=180,
            )
            docx_pages = count_pdf_pages(aip_pdf)
            subprocess.run(
                [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(SUBMISSION_DIR), str(supp_docx_out)],
                check=True,
                capture_output=True,
                timeout=180,
            )
            supp_pages = count_pdf_pages(supp_pdf)

    write_manuscript_readme(
        stats,
        docx_stats,
        docx_pages,
        arxiv_pages,
        supp_pages=supp_pages,
        supp_docx_stats=supp_docx_stats,
        section_words=section_words,
        caption_words=caption_words,
    )
    print(format_budget_report(section_words, caption_words, docx_pages, arxiv_pages, supp_pages))
    if not args.no_pdf and not args.no_page_gate:
        check_page_gate(docx_pages, MAX_AIP_PAGES)
    print(
        f"OK: built {docx_out.relative_to(ROOT)} ({docx_pages} pp), "
        f"{supp_docx_out.relative_to(ROOT)} ({supp_pages} pp), and "
        f"{arxiv_pdf.relative_to(ROOT)} ({arxiv_pages} pp) | "
        f"abstract={stats['abstract_words']}w, body={stats['body_words']}w, "
        f"refs={stats['n_refs']} ({stats['recency_pct']:.1f}% >=2024), "
        f"claims={len(used_claims | supp_used_claims)}, "
        f"SEQ=({docx_stats['seq_fig']}f/{docx_stats['seq_tbl']}t/{docx_stats['seq_eq']}e), "
        f"REFs={docx_stats['ref_fields']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
