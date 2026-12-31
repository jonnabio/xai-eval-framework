#!/usr/bin/env python3
"""AIP DOCX XML post-processor for Paper I.

Transforms the Pandoc-generated DOCX (built with --reference-doc=000037.docx)
so it conforms strictly to Acta Informatica Pragensia's template layout and
ACE numbering / RCA-007 guards:

1. Maps Pandoc synthesized styles (FirstParagraph, BodyText, Compact) to AIP's
   Normln (Palatino Linotype 11 pt, 1.0 spacing, left-justified).
2. Formats front-matter title (16 pt bold) and structured abstract/declarations.
3. Replaces @@TBLCAP:id@@ and @@FIGCAP:id@@ markers with AIP FigTab paragraphs
   containing native Word SEQ fields wrapped in bookmarks (_Ref_tbl_*, _Ref_fig_*).
4. Wraps @@EQSTART:id@@ ... @@EQEND:id@@ OMML display equations into AIP's
   borderless 2x1 table (8476 + 596 twips) with native Word SEQ Equation field
   in the right-aligned Textpspvku cell.
5. Replaces every @@REF:kind:id@@ marker anywhere in body or tables with native
   Word REF fields pointing to the bookmark with cached display values.
6. Formats native Word data tables (>= 8 pt, centered, booktabs horizontal rules,
   repeating header row, cantSplit, fixed width within 9072 twips).
7. Verifies zero leftover markers, zero OMML elements wrapping plain negative
   numbers (RCA-007), and valid SEQ/REF fields.
"""
from __future__ import annotations

import re
import shutil
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
XML_NS = "http://www.w3.org/XML/1998/namespace"

W = f"{{{W_NS}}}"
M = f"{{{M_NS}}}"

# Register namespaces cleanly so output XML stays Word-compliant
ET.register_namespace("w", W_NS)
ET.register_namespace("m", M_NS)
ET.register_namespace("r", "http://schemas.openxmlformats.org/officeDocument/2006/relationships")
ET.register_namespace("wp", "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing")
ET.register_namespace("a", "http://schemas.openxmlformats.org/drawingml/2006/main")
ET.register_namespace("pic", "http://schemas.openxmlformats.org/drawingml/2006/picture")
ET.register_namespace("w14", "http://schemas.microsoft.com/office/word/2010/wordml")
ET.register_namespace("mc", "http://schemas.openxmlformats.org/markup-compatibility/2006")

REF_PATTERN = re.compile(r"ZZPI_REF_(fig|tbl|eq)_([A-Za-z0-9_]+)ZZ")
STYLE_REMAP = {
    "FirstParagraph": "Normln",
    "BodyText": "Normln",
    "Compact": "Normln",
    "Bibliography": "References",
    "Heading1": "Nadpis1",
    "Heading2": "Nadpis2",
    "Heading3": "Nadpis3",
}


def _w(tag: str, attrib: dict | None = None, text: str | None = None) -> ET.Element:
    el = ET.Element(W + tag, {W + k if not k.startswith("{") else k: v for k, v in (attrib or {}).items()})
    if text is not None:
        el.text = text
    return el


def _run(text: str, *, bold: bool = False, italic: bool = False, sz: int | None = None,
         font: str | None = None) -> ET.Element:
    r = _w("r")
    if bold or italic or sz or font:
        rpr = _w("rPr")
        if font:
            rpr.append(_w("rFonts", {"ascii": font, "hAnsi": font, "cs": font}))
        if bold:
            rpr.append(_w("b"))
            rpr.append(_w("bCs"))
        if italic:
            rpr.append(_w("i"))
            rpr.append(_w("iCs"))
        if sz:
            rpr.append(_w("sz", {"val": str(sz)}))
            rpr.append(_w("szCs", {"val": str(sz)}))
        r.append(rpr)
    t = _w("t", {f"{{{XML_NS}}}space": "preserve"}, text)
    r.append(t)
    return r


def _field_runs(instr: str, cached: str, *, italic: bool = False, sz: int | None = None,
                font: str | None = None) -> list[ET.Element]:
    """Emit standard OOXML complex field runs (begin -> instrText -> separate -> cached -> end)."""
    def make_rpr() -> ET.Element | None:
        if not (italic or sz or font):
            return None
        rpr = _w("rPr")
        if font:
            rpr.append(_w("rFonts", {"ascii": font, "hAnsi": font, "cs": font}))
        if italic:
            rpr.append(_w("i"))
            rpr.append(_w("iCs"))
        if sz:
            rpr.append(_w("sz", {"val": str(sz)}))
            rpr.append(_w("szCs", {"val": str(sz)}))
        return rpr

    r_begin = _w("r")
    rpr = make_rpr()
    if rpr is not None:
        r_begin.append(rpr)
    r_begin.append(_w("fldChar", {"fldCharType": "begin"}))

    r_instr = _w("r")
    rpr = make_rpr()
    if rpr is not None:
        r_instr.append(rpr)
    r_instr.append(_w("instrText", {f"{{{XML_NS}}}space": "preserve"}, f" {instr} "))

    r_sep = _w("r")
    rpr = make_rpr()
    if rpr is not None:
        r_sep.append(rpr)
    r_sep.append(_w("fldChar", {"fldCharType": "separate"}))

    r_val = _run(cached, italic=italic, sz=sz, font=font)

    r_end = _w("r")
    rpr = make_rpr()
    if rpr is not None:
        r_end.append(rpr)
    r_end.append(_w("fldChar", {"fldCharType": "end"}))

    return [r_begin, r_instr, r_sep, r_val, r_end]


def _bookmark_name(kind: str, ident: str, number_prefix: str = "") -> str:
    return f"_Ref_{number_prefix}{kind}_{ident}"


def _build_caption_paragraph(kind: str, ident: str, num: int, caption_text: str,
                             bm_id: int, keep_next: bool, number_prefix: str = "") -> ET.Element:
    """Build an AIP FigTab caption paragraph with native Word SEQ field + bookmark."""
    seq_name = "Figure" if kind == "fig" else "Table"
    p = _w("p")
    ppr = _w("pPr")
    ppr.append(_w("pStyle", {"val": "FigTab"}))
    if keep_next:
        ppr.append(_w("keepNext"))
    ppr.append(_w("jc", {"val": "center"}))
    ppr.append(_w("spacing", {"before": "120", "after": "120", "line": "240", "lineRule": "auto"}))
    p.append(ppr)

    p.append(_run(f"{seq_name} {number_prefix}", italic=True, sz=20, font="Arial"))
    p.append(_w("bookmarkStart", {"id": str(bm_id), "name": _bookmark_name(kind, ident, number_prefix)}))
    for el in _field_runs(f"SEQ {seq_name} \\* ARABIC", str(num), italic=True, sz=20, font="Arial"):
        p.append(el)
    p.append(_w("bookmarkEnd", {"id": str(bm_id)}))
    cap_clean = caption_text.strip()
    if not cap_clean.endswith("."):
        cap_clean += "."
    p.append(_run(f": {cap_clean} Source: Authors.", italic=True, sz=20, font="Arial"))
    return p


def _build_equation_table(eq_para: ET.Element, ident: str, num: int, bm_id: int) -> ET.Element:
    """Wrap Pandoc OMML display equation inside AIP's borderless 2x1 table (8476 + 596 twips)."""
    tbl = _w("tbl")
    tbl_pr = _w("tblPr")
    tbl_pr.append(_w("tblW", {"w": "9072", "type": "dxa"}))
    tbl_pr.append(_w("jc", {"val": "center"}))
    borders = _w("tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        borders.append(_w(side, {"val": "none", "sz": "0", "space": "0", "color": "auto"}))
    tbl_pr.append(borders)
    tbl_pr.append(_w("tblLayout", {"type": "fixed"}))
    tbl.append(tbl_pr)

    grid = _w("tblGrid")
    grid.append(_w("gridCol", {"w": "8476"}))
    grid.append(_w("gridCol", {"w": "596"}))
    tbl.append(grid)

    tr = _w("tr")
    tr_pr = _w("trPr")
    tr_pr.append(_w("cantSplit"))
    tr.append(tr_pr)

    # Left cell: centered OMML equation paragraph
    tc1 = _w("tc")
    tc1_pr = _w("tcPr")
    tc1_pr.append(_w("tcW", {"w": "8476", "type": "dxa"}))
    tc1_pr.append(_w("vAlign", {"val": "center"}))
    tc1.append(tc1_pr)
    ppr = eq_para.find(W + "pPr")
    if ppr is None:
        ppr = _w("pPr")
        eq_para.insert(0, ppr)
    for old_jc in list(ppr.findall(W + "jc")):
        ppr.remove(old_jc)
    ppr.append(_w("jc", {"val": "center"}))
    tc1.append(eq_para)
    tr.append(tc1)

    # Right cell: (SEQ Equation) right-aligned in Textpspvku
    tc2 = _w("tc")
    tc2_pr = _w("tcPr")
    tc2_pr.append(_w("tcW", {"w": "596", "type": "dxa"}))
    tc2_pr.append(_w("vAlign", {"val": "center"}))
    tc2.append(tc2_pr)

    p_num = _w("p")
    p_num_pr = _w("pPr")
    p_num_pr.append(_w("pStyle", {"val": "Textpspvku"}))
    p_num_pr.append(_w("jc", {"val": "right"}))
    p_num.append(p_num_pr)
    p_num.append(_run("(", sz=20))
    p_num.append(_w("bookmarkStart", {"id": str(bm_id), "name": _bookmark_name("eq", ident)}))
    for el in _field_runs("SEQ Equation \\* ARABIC", str(num), sz=20):
        p_num.append(el)
    p_num.append(_w("bookmarkEnd", {"id": str(bm_id)}))
    p_num.append(_run(")", sz=20))
    tc2.append(p_num)
    tr.append(tc2)

    tbl.append(tr)
    return tbl


def _style_data_table(tbl: ET.Element) -> None:
    """Apply clean AIP booktabs styling (>= 8 pt font, centered, fixed width <= 9072 twips)."""
    rows = tbl.findall(W + "tr")
    if not rows:
        return
    ncols = max(len(tr.findall(W + "tc")) for tr in rows)
    total_w = 9072

    # Choose proportional widths by column count
    if ncols == 7:
        # Table 1 (datasets) or Table 2/3 (hypotheses)
        first_hdr = "".join(rows[0].findall(W + "tc")[0].itertext()).strip()
        if "Dataset" in first_hdr:
            weights = [2.0, 0.45, 0.4, 1.55, 1.55, 1.55, 1.55]
        elif "Hyp" in first_hdr and len(rows[0].findall(W + "tc")) == 7:
            third_hdr = "".join(rows[0].findall(W + "tc")[2].itertext()).strip()
            if third_hdr == "n":
                weights = [0.55, 1.95, 0.45, 2.35, 1.15, 1.10, 1.10]
            else:
                weights = [0.55, 1.85, 2.25, 1.15, 1.05, 1.05, 1.15]
        else:
            weights = [1.0] * ncols
    elif ncols == 6:
        # Table 4 / Table S2 (exploratory)
        weights = [1.35, 1.25, 1.25, 1.40, 1.35, 2.45]
    elif ncols == 5:
        second_hdr = "".join(rows[0].findall(W + "tc")[1].itertext()).strip()
        if "OpenML" in second_hdr:
            # Narrow Table 1 (D2a): Dataset, OpenML ID, Stratum, p, k
            weights = [2.1, 1.15, 2.1, 0.7, 0.6]
        elif "LR AUC" in second_hdr:
            # Table S3 (D2a): Dataset + 4 per-family AUC columns
            weights = [1.75, 1.85, 1.85, 1.85, 1.85]
        else:
            weights = [1.0] * ncols
    else:
        weights = [1.0] * ncols

    ws = [int(total_w * w / sum(weights)) for w in weights]
    ws[-1] += total_w - sum(ws)

    tbl_pr = tbl.find(W + "tblPr")
    if tbl_pr is None:
        tbl_pr = _w("tblPr")
        tbl.insert(0, tbl_pr)
    for tag in ("tblW", "jc", "tblBorders", "tblLayout", "tblCellMar", "tblStyle"):
        for old in list(tbl_pr.findall(W + tag)):
            tbl_pr.remove(old)

    tbl_pr.append(_w("tblW", {"w": str(total_w), "type": "dxa"}))
    tbl_pr.append(_w("jc", {"val": "center"}))
    borders = _w("tblBorders")
    borders.append(_w("top", {"val": "single", "sz": "12", "space": "0", "color": "auto"}))
    borders.append(_w("bottom", {"val": "single", "sz": "12", "space": "0", "color": "auto"}))
    for side in ("left", "right", "insideH", "insideV"):
        borders.append(_w(side, {"val": "none", "sz": "0", "space": "0", "color": "auto"}))
    tbl_pr.append(borders)
    tbl_pr.append(_w("tblLayout", {"type": "fixed"}))
    cell_mar = _w("tblCellMar")
    cell_mar.append(_w("top", {"w": "36", "type": "dxa"}))
    cell_mar.append(_w("bottom", {"w": "36", "type": "dxa"}))
    cell_mar.append(_w("left", {"w": "55", "type": "dxa"}))
    cell_mar.append(_w("right", {"w": "55", "type": "dxa"}))
    tbl_pr.append(cell_mar)

    old_grid = tbl.find(W + "tblGrid")
    if old_grid is not None:
        tbl.remove(old_grid)
    grid = _w("tblGrid")
    for col_w in ws:
        grid.append(_w("gridCol", {"w": str(col_w)}))
    tbl.insert(1, grid)

    font_sz = "16"  # 8 pt (AIP minimum >= 8 pt for dense data tables)
    for r_idx, tr in enumerate(rows):
        tr_pr = tr.find(W + "trPr")
        if tr_pr is None:
            tr_pr = _w("trPr")
            tr.insert(0, tr_pr)
        if tr_pr.find(W + "cantSplit") is None:
            tr_pr.append(_w("cantSplit"))
        if r_idx == 0 and tr_pr.find(W + "tblHeader") is None:
            tr_pr.append(_w("tblHeader"))

        for c_idx, tc in enumerate(tr.findall(W + "tc")):
            tc_pr = tc.find(W + "tcPr")
            if tc_pr is None:
                tc_pr = _w("tcPr")
                tc.insert(0, tc_pr)
            for tag in ("tcW", "tcBorders"):
                for old in list(tc_pr.findall(W + tag)):
                    tc_pr.remove(old)
            if c_idx < len(ws):
                tc_pr.append(_w("tcW", {"w": str(ws[c_idx]), "type": "dxa"}))
            if r_idx == 0:
                tcb = _w("tcBorders")
                tcb.append(_w("top", {"val": "single", "sz": "12", "space": "0", "color": "auto"}))
                tcb.append(_w("bottom", {"val": "single", "sz": "6", "space": "0", "color": "auto"}))
                tc_pr.append(tcb)

            for p in tc.findall(W + "p"):
                ppr = p.find(W + "pPr")
                if ppr is None:
                    ppr = _w("pPr")
                    p.insert(0, ppr)
                for old in list(ppr.findall(W + "spacing")) + list(ppr.findall(W + "jc")):
                    ppr.remove(old)
                ppr.append(_w("jc", {"val": "left"}))
                ppr.append(_w("spacing", {"before": "0", "after": "0", "line": "220", "lineRule": "auto"}))
                if r_idx == 0 and ppr.find(W + "keepNext") is None:
                    ppr.append(_w("keepNext"))
                for r in p.findall(W + "r"):
                    rpr = r.find(W + "rPr")
                    if rpr is None:
                        rpr = _w("rPr")
                        r.insert(0, rpr)
                    for tag in ("sz", "szCs"):
                        for old in list(rpr.findall(W + tag)):
                            rpr.remove(old)
                    rpr.append(_w("sz", {"val": font_sz}))
                    rpr.append(_w("szCs", {"val": font_sz}))
                    if r_idx == 0 and rpr.find(W + "b") is None:
                        rpr.append(_w("b"))
                        rpr.append(_w("bCs"))


def _replace_refs_in_paragraph(p: ET.Element, numbers: dict[str, int], number_prefix: str = "") -> int:
    """Replace @@REF:kind:ident@@ markers inside runs with native Word REF fields."""
    count = 0
    children = list(p)
    for child in children:
        if child.tag != W + "r":
            continue
        t_el = child.find(W + "t")
        if t_el is None or not t_el.text or "ZZPI_REF_" not in t_el.text:
            continue
        txt = t_el.text
        pos_in_p = list(p).index(child)
        p.remove(child)

        # Preserve original run formatting (italic/bold) if any
        orig_rpr = child.find(W + "rPr")
        new_elems: list[ET.Element] = []
        last = 0
        for m in REF_PATTERN.finditer(txt):
            if m.start() > last:
                r_pre = _w("r")
                if orig_rpr is not None:
                    r_pre.append(ET.fromstring(ET.tostring(orig_rpr)))
                r_pre.append(_w("t", {f"{{{XML_NS}}}space": "preserve"}, txt[last:m.start()]))
                new_elems.append(r_pre)

            kind, ident = m.group(1), m.group(2)
            key = f"{kind}:{ident}"
            if key not in numbers:
                raise RuntimeError(f"Undefined cross-reference target in DOCX post-processor: {key}")
            num_str = str(numbers[key])
            bm = _bookmark_name(kind, ident, number_prefix)
            prefix = {
                "fig": f"Figure {number_prefix}",
                "tbl": f"Table {number_prefix}",
                "eq": f"Equation ({number_prefix}",
            }[kind]
            suffix = ")" if kind == "eq" else ""

            r_pfx = _w("r")
            if orig_rpr is not None:
                r_pfx.append(ET.fromstring(ET.tostring(orig_rpr)))
            r_pfx.append(_w("t", {f"{{{XML_NS}}}space": "preserve"}, prefix))
            new_elems.append(r_pfx)

            new_elems.extend(_field_runs(f"REF {bm} \\h", num_str))

            if suffix:
                r_sfx = _w("r")
                if orig_rpr is not None:
                    r_sfx.append(ET.fromstring(ET.tostring(orig_rpr)))
                r_sfx.append(_w("t", {f"{{{XML_NS}}}space": "preserve"}, suffix))
                new_elems.append(r_sfx)

            count += 1
            last = m.end()

        if last < len(txt):
            r_post = _w("r")
            if orig_rpr is not None:
                r_post.append(ET.fromstring(ET.tostring(orig_rpr)))
            r_post.append(_w("t", {f"{{{XML_NS}}}space": "preserve"}, txt[last:]))
            new_elems.append(r_post)

        for offset, el in enumerate(new_elems):
            p.insert(pos_in_p + offset, el)
    return count


def postprocess_aip_docx(
    docx_path: Path,
    *,
    numbers: dict[str, int],
    captions: dict[str, str],
    number_prefix: str = "",
) -> dict[str, int]:
    """Post-process Pandoc DOCX in place and return verification counts."""
    tmp_path = docx_path.with_suffix(".tmp.docx")
    with zipfile.ZipFile(docx_path, "r") as zin:
        doc_xml = zin.read("word/document.xml")
        other_files = {name: zin.read(name) for name in zin.namelist() if name != "word/document.xml"}

    root = ET.fromstring(doc_xml)
    body = root.find(W + "body")
    if body is None:
        raise RuntimeError("Missing w:body in generated DOCX")

    # 1. Remap Pandoc synthesized styles to AIP template styles
    for pstyle in body.iter(W + "pStyle"):
        val = pstyle.attrib.get(W + "val", "")
        if val in STYLE_REMAP:
            pstyle.attrib[W + "val"] = STYLE_REMAP[val]

    # 2. Format title marker (@@TITLE@@) and center figure paragraphs
    bm_id = 100
    seq_counts = {"fig": 0, "tbl": 0, "eq": 0}
    in_references = False

    # First pass over direct body children for structural replacements
    new_children: list[ET.Element] = []
    children = list(body)
    i = 0
    while i < len(children):
        el = children[i]
        tag = el.tag

        if tag == W + "p":
            txt = "".join(el.itertext()).strip()

            # Track References section so entries get AIP References style (Arial 9 pt)
            pstyle = el.find(f"{W}pPr/{W}pStyle")
            if pstyle is not None and pstyle.attrib.get(W + "val") == "Nadpis1" and txt == "References":
                in_references = True
                ppr = el.find(W + "pPr")
                if ppr is not None and ppr.find(W + "numPr") is None:
                    numpr = _w("numPr")
                    numpr.append(_w("numId", {"val": "0"}))
                    ppr.append(numpr)

            if txt.startswith("ZZPI_TITLEZZ"):
                title_text = txt.replace("ZZPI_TITLEZZ", "", 1).strip()
                p_title = _w("p")
                ppr = _w("pPr")
                ppr.append(_w("pStyle", {"val": "Normln"}))
                ppr.append(_w("spacing", {"before": "120", "after": "180", "line": "240", "lineRule": "auto"}))
                p_title.append(ppr)
                p_title.append(_run(title_text, bold=True, sz=32))
                new_children.append(p_title)
                i += 1
                continue

            m_tbl = re.fullmatch(r"ZZPI_TBLCAP_([A-Za-z0-9_]+)ZZ", txt)
            if m_tbl:
                ident = m_tbl.group(1)
                key = f"tbl:{ident}"
                bm_id += 1
                seq_counts["tbl"] += 1
                new_children.append(_build_caption_paragraph(
                    "tbl", ident, numbers[key], captions[key], bm_id, keep_next=True, number_prefix=number_prefix
                ))
                i += 1
                continue

            m_fig = re.fullmatch(r"ZZPI_FIGCAP_([A-Za-z0-9_]+)ZZ", txt)
            if m_fig:
                ident = m_fig.group(1)
                key = f"fig:{ident}"
                bm_id += 1
                seq_counts["fig"] += 1
                new_children.append(_build_caption_paragraph(
                    "fig", ident, numbers[key], captions[key], bm_id, keep_next=False, number_prefix=number_prefix
                ))
                i += 1
                continue

            m_eq = re.fullmatch(r"ZZPI_EQSTART_([A-Za-z0-9_]+)ZZ", txt)
            if m_eq:
                ident = m_eq.group(1)
                key = f"eq:{ident}"
                if i + 2 >= len(children):
                    raise RuntimeError(f"Incomplete equation block for {key}")
                eq_para = children[i + 1]
                end_txt = "".join(children[i + 2].itertext()).strip()
                if end_txt != f"ZZPI_EQEND_{ident}ZZ":
                    raise RuntimeError(f"Expected ZZPI_EQEND_{ident}ZZ, got {end_txt!r}")
                bm_id += 1
                seq_counts["eq"] += 1
                new_children.append(_build_equation_table(eq_para, ident, numbers[key], bm_id))
                i += 3
                continue

            # Center image paragraphs cleanly
            if el.find(f".//{W}drawing") is not None:
                ppr = el.find(W + "pPr")
                if ppr is None:
                    ppr = _w("pPr")
                    el.insert(0, ppr)
                for old_jc in list(ppr.findall(W + "jc")):
                    ppr.remove(old_jc)
                ppr.append(_w("jc", {"val": "center"}))
                if ppr.find(W + "keepNext") is None:
                    ppr.append(_w("keepNext"))

            # Enforce AIP References style on reference entries after References heading
            if in_references and (pstyle is None or pstyle.attrib.get(W + "val") != "Nadpis1"):
                ppr = el.find(W + "pPr")
                if ppr is None:
                    ppr = _w("pPr")
                    el.insert(0, ppr)
                ps_el = ppr.find(W + "pStyle")
                if ps_el is None:
                    ps_el = _w("pStyle", {"val": "References"})
                    ppr.insert(0, ps_el)
                else:
                    ps_el.attrib[W + "val"] = "References"
                if ppr.find(W + "ind") is None:
                    ppr.append(_w("ind", {"left": "425", "hanging": "425"}))

            new_children.append(el)
            i += 1
            continue

        if tag == W + "tbl":
            _style_data_table(el)
            new_children.append(el)
            i += 1
            continue

        new_children.append(el)
        i += 1

    # Replace body children cleanly
    for child in list(body):
        body.remove(child)
    for child in new_children:
        body.append(child)

    # 3. Replace all @@REF:...@@ tokens across every paragraph (body + tables)
    ref_count = 0
    for p in body.iter(W + "p"):
        ref_count += _replace_refs_in_paragraph(p, numbers, number_prefix=number_prefix)

    # 4. Verify zero leftover ZZPI_...ZZ markers and RCA-007 (no plain negative-number OMML)
    full_text = "".join(body.itertext())
    leftover = re.findall(r"ZZPI_[A-Z0-9_]+ZZ", full_text)
    if leftover:
        raise RuntimeError(f"Unresolved DOCX post-processor markers: {leftover[:5]}")

    bad_omml = []
    for om in body.iter(M + "oMath"):
        om_txt = "".join(om.itertext()).strip()
        if re.fullmatch(r"[\-\u2212+]?\d+(\.\d+)?%?", om_txt):
            bad_omml.append(om_txt)
    if bad_omml:
        raise RuntimeError(f"RCA-007 violation: plain number(s) emitted as Word OMML equation: {bad_omml[:5]}")

    # Write updated DOCX
    updated_xml = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        zout.writestr("word/document.xml", updated_xml)
        for name, data in other_files.items():
            zout.writestr(name, data)
    shutil.move(str(tmp_path), str(docx_path))

    return {
        "seq_fig": seq_counts["fig"],
        "seq_tbl": seq_counts["tbl"],
        "seq_eq": seq_counts["eq"],
        "ref_fields": ref_count,
        "omml_count": len(list(body.iter(M + "oMath"))),
    }
