#!/usr/bin/env python3
"""Paper G, revision 1 (editor's pre-review requests of 2026-12-07): every file of the revision.

    .venv/Scripts/python.exe docs/reports/paper_g/revision_1/scripts/build_revision.py

Needs pandoc, LibreOffice (soffice, page count) and Word (COM: comparison and PDF). Steps:
  1. The submitted files (../submission/) are checked against SUBMITTED_SNAPSHOT.sha256.
  2. References are verified (../scripts/verify_references.py) and the revised manuscript is
     built into build/ (../scripts/build_paper_g.py --final --out build).
  3. Word compares the submitted .docx with the revised one:
     build/paper_g_rev1_changes_marked.docx/.pdf (every change shown as a tracked change).
  4. REFERENCE_AUDIT.md is regenerated (scripts/reference_audit.py).
  5. RESPONSE_TO_EDITOR.md becomes build/paper_g_rev1_response.docx/.pdf (internal header and
     change ids C-### removed).
  6. The submitted files are checked again.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REV = Path(__file__).resolve().parents[1]
G = REV.parent
ROOT = Path(__file__).resolve().parents[5]
BUILD = REV / "build"
WORK = REV / "_work"
PY = sys.executable
NAME = "paper_g_rev1"
SUBMITTED_DOCX = G / "submission" / "paper_g_blind.docx"
SOFFICE = Path(r"C:\Program Files\LibreOffice\program")

COMPARE_PS1 = r"""
param([string]$orig, [string]$rev, [string]$out, [string]$pdf)
$ErrorActionPreference = "Stop"
$w = New-Object -ComObject Word.Application
$w.Visible = $false
$w.DisplayAlerts = 0
$o = $null; $r = $null; $c = $null
try {
  $o = $w.Documents.Open($orig, $false, $true)
  $r = $w.Documents.Open($rev, $false, $true)
  $c = $w.CompareDocuments($o, $r, 2, 1, $true, $true, $true, $true, $true, $true, $true, $true, $true, $true, "Author", $true)
  $c.SaveAs2($out, 12)
  $c.ActiveWindow.View.RevisionsFilter.Markup = 2
  $c.ActiveWindow.View.ShowRevisionsAndComments = $true
  $c.ExportAsFixedFormat($pdf, 17, $false, 0, 0, 1, 1, 7, $true, $true, 0, $true, $true, $false)
  "revisions=" + $c.Revisions.Count
} finally {
  foreach ($d in @($c, $r, $o)) { if ($d) { try { $d.Close(0) } catch {} } }
  $w.Quit()
}
"""

PDF_PS1 = r"""
param([string]$docx, [string]$pdf)
$ErrorActionPreference = "Stop"
$w = New-Object -ComObject Word.Application
$w.Visible = $false
$w.DisplayAlerts = 0
$d = $null
try {
  $d = $w.Documents.Open($docx, $false, $true)
  $d.ExportAsFixedFormat($pdf, 17)
  "pages=" + $d.ComputeStatistics(2)
} finally {
  if ($d) { try { $d.Close(0) } catch {} }
  $w.Quit()
}
"""


def check_snapshot() -> None:
    for line in (REV / "SUBMITTED_SNAPSHOT.sha256").read_text(encoding="utf-8").splitlines():
        digest, name = line.split(maxsplit=1)
        path = G / name.lstrip("*")
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            sys.exit(f"submitted file changed: {name}")
    print("submitted files unchanged (SUBMITTED_SNAPSHOT.sha256)")


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    if SOFFICE.exists():
        env["PATH"] = env["PATH"] + os.pathsep + str(SOFFICE)
    r = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True,
                       encoding="utf-8", **kw)
    if r.returncode:
        sys.exit(f"failed: {' '.join(cmd)}\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    return r


def powershell(script: str, *args: Path) -> str:
    ps1 = WORK / "_word.ps1"
    ps1.write_text(script, encoding="utf-8")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        str(ps1), *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"Word failed:\n{r.stdout[-1200:]}\n{r.stderr[-1200:]}")
    return r.stdout


def letter_markdown() -> str:
    text = (REV / "RESPONSE_TO_EDITOR.md").read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = text[text.index("Estimado"):]                               # internal header dropped
    text = re.sub(r"\s*\((?:C-\d{3}(?:,\s*)?)+\)", "", text)          # internal change ids
    if re.search(r"_\[|C-\d{3}|TODO", text):
        sys.exit("the response letter still holds a placeholder or an internal id")
    return text


def justify(docx: Path) -> None:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    doc = Document(str(docx))
    for name in ("Normal", "Body Text", "First Paragraph", "Block Text", "Compact"):
        try:
            doc.styles[name].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        except KeyError:
            pass
    doc.save(str(docx))


def main() -> int:
    check_snapshot()
    BUILD.mkdir(exist_ok=True)
    WORK.mkdir(exist_ok=True)
    try:
        run([PY, str(G / "scripts" / "verify_references.py")])
        out = run([PY, str(G / "scripts" / "build_paper_g.py"), "--evidence-map", "--final",
                   "--out", str(BUILD), "--stem", f"{NAME}_blind"])
        print(out.stdout.strip().splitlines()[-1])
        marked = BUILD / f"{NAME}_changes_marked.docx"
        for p in (marked, marked.with_suffix(".pdf")):
            p.unlink(missing_ok=True)
        r = powershell(COMPARE_PS1, SUBMITTED_DOCX, BUILD / f"{NAME}_blind.docx", marked,
                       marked.with_suffix(".pdf"))
        print("changes marked: " + (re.search(r"revisions=(\d+)", r) or [None, "?"])[1]
              + " Word revisions")
        print(run([PY, str(REV / "scripts" / "reference_audit.py")]).stdout.strip())
        md = WORK / "response.md"
        md.write_text(letter_markdown(), encoding="utf-8")
        letter = BUILD / f"{NAME}_response.docx"
        run(["pandoc", str(md), "-f", "markdown", "-t", "docx", "-o", str(letter)])
        justify(letter)
        r = powershell(PDF_PS1, letter, letter.with_suffix(".pdf"))
        print("response letter: " + (re.search(r"pages=(\d+)", r) or [None, "?"])[1] + " pages")
    finally:
        shutil.rmtree(WORK, ignore_errors=True)
    check_snapshot()
    for f in sorted(BUILD.iterdir()):
        print(f"  {f.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
