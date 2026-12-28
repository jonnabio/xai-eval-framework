#!/usr/bin/env python3
"""Paper J: build the author's review sheet for the draft coding, or read the decisions back.

    python scripts/paper_j_review_sheet.py build   # writes the workbook
    python scripts/paper_j_review_sheet.py apply   # reads the filled workbook, writes the checked CSV

build: docs/reports/paper_j/inventory/review/paper_j_coding_review.xlsx, one row per metric
implementation (the draft coding of suite_metrics_coded_draft.csv beside the toolkit's own summary
and references), with drop-down cells for the author's decision and codes.

apply: docs/reports/paper_j/inventory/suite_metrics_coded_checked.csv, the coding after the
author's decisions (an empty "your code" keeps the draft code), plus a log of every change. Two
fields follow from the decisions and are logged as "derived": the scope, which the codebook ties to
the target (section 7), and the "uncodable" flag, cleared once the evidence has a code. The
build of the manuscript keeps reading the draft until the author switches it to the checked file.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
INV = ROOT / "docs/reports/paper_j/inventory"
RAW, CODED = INV / "suite_metrics_raw.csv", INV / "suite_metrics_coded_draft.csv"
XLSX = INV / "review/paper_j_coding_review.xlsx"
CHECKED, LOG = INV / "suite_metrics_coded_checked.csv", INV / "review/review_changes.csv"

TARGETS = ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10"]
EVIDENCE = ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8", "E9"]
PROPS = [f"P{i}" for i in range(1, 14)]
SCOPE_OF = {"T1": "S1", "T2": "S4", "T3": "S5", "T4": "S2", "T5": "S6", "T6": "S3", "T7": "S7",
            "T8": "S8", "T9": "S9", "T10": "S10"}  # CODEBOOK.md, section 7
CODEBOOK = [
    ("Target", "T1", "Local representativeness", "Correlation or error between attribution values and output changes over many interventions"),
    ("Target", "T2", "Consistency under perturbation", "Explanation recomputed for perturbed inputs and compared"),
    ("Target", "T3", "Compactness", "Size or concentration, computed from the explanation alone"),
    ("Target", "T4", "Local causal relevance", "Output change when features are acted on in the explanation's order or selection"),
    ("Target", "T5", "Operational efficiency", "Time, memory or model queries"),
    ("Target", "T6", "Agreement with a reference", "Ground truth, annotation mask, causal model or domain rule is the comparator"),
    ("Target", "T7", "Dependence on the model", "Model parameters or explained output randomised"),
    ("Target", "T8", "Conformity with an axiom", "Tests a formal property (completeness, dummy, invariance)"),
    ("Target", "T9", "Human reception", "Measured on people"),
    ("Target", "T10", "Recourse outcome", "Counterfactual or recourse output changes the prediction / is feasible"),
    ("Evidence", "E1", "Feature intervention", "Features removed, replaced or perturbed; the MODEL OUTPUT is measured"),
    ("Evidence", "E2", "Input perturbation", "Input perturbed; the EXPLANATION is recomputed and compared"),
    ("Evidence", "E3", "External reference", "Comparison with ground truth, annotation, causal model, domain rule"),
    ("Evidence", "E4", "User study", "Responses or performance of people"),
    ("Evidence", "E5", "Explanation-only computation", "No model query"),
    ("Evidence", "E6", "Resource measurement", "Time, memory, number of model calls"),
    ("Evidence", "E7", "Model intervention", "Parameters or explained output randomised"),
    ("Evidence", "E8", "Automated judge", "A model (e.g. an LLM) rates the explanation"),
    ("Evidence", "E9", "Cross-instance comparison", "Instances with similar explanations should share the prediction"),
    ("Property", "P1", "Faithfulness", ""), ("Property", "P2", "Robustness and stability", ""),
    ("Property", "P3", "Simplicity", ""), ("Property", "P4", "Completeness", ""),
    ("Property", "P5", "Efficiency", ""), ("Property", "P6", "Fairness of explanation quality", "Used with modifier S"),
    ("Property", "P7", "Correctness against a reference", ""), ("Property", "P8", "Model sensitivity", ""),
    ("Property", "P9", "Plausibility, comprehensibility", ""), ("Property", "P10", "Usefulness", ""),
    ("Property", "P11", "Counterfactual validity", ""), ("Property", "P12", "Actionability", ""),
    ("Property", "P13", "Causal alignment", ""),
    ("Modifier", "R", "Retrained after removal (ROAR)", ""),
    ("Modifier", "D", "Distribution-aware replacement", "Imputation that limits out-of-distribution inputs"),
    ("Modifier", "S", "Stratified by subgroup", "Fairness variant"),
    ("Model access", "N", "None", "Explanation and reference only"),
    ("Model access", "B", "Black-box queries", ""), ("Model access", "W", "White-box", "Parameters or internals"),
]
RULES = [
    "1. Code from the definition in the source (the docstring and the original paper), not from the metric's name or the toolkit category.",
    "2. T1 or T4? A correlation or error between attribution VALUES and output changes is T1; acting on features in the explanation's ORDER or SELECTION is T4.",
    "3. E1 or E2? If the model OUTPUT is measured after the change: E1. If the EXPLANATION is recomputed: E2.",
    "4. If two codes fit, take the dominant use and write the other reading in Comment.",
    "5. If no category fits, choose Decision = Unsure and describe the construct in Comment: that may change the codebook.",
]

YELLOW = PatternFill("solid", fgColor="FFFF00")
GREY = PatternFill("solid", fgColor="EDEDED")
HEAD = PatternFill("solid", fgColor="1757AC")
F = "Arial"
thin = Side(style="thin", color="BBBBBB")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)

COLS = [  # header, width, source key or None (input), group
    ("ID", 6, "construct_id", "draft"), ("Toolkit", 8, "suite", "draft"),
    ("Metric", 22, "metric", "draft"), ("Toolkit category", 13, "category", "draft"),
    ("Toolkit summary (docstring)", 48, "summary", "draft"), ("Original references", 40, "references", "draft"),
    ("Same construct as", 9, "same_construct_as", "draft"),
    ("Draft target", 8, "target", "draft"), ("Draft evidence", 8, "evidence", "draft"),
    ("Draft modifier", 8, "evidence_modifier", "draft"), ("Draft property", 8, "property", "draft"),
    ("Draft access", 7, "model_access", "draft"), ("Draft modality", 9, "modality_as_implemented", "draft"),
    ("Draft note (definition used)", 44, "note", "draft"),
    ("Decision", 11, None, "input"), ("Your target", 8, None, "input"), ("Your evidence", 9, None, "input"),
    ("Your modifier", 8, None, "input"), ("Your property", 8, None, "input"),
    ("Your access", 7, None, "input"), ("Your modality", 9, None, "input"), ("Comment", 40, None, "input"),
    ("Final target", 8, "=T", "final"), ("Final evidence", 8, "=E", "final"),
    ("Final property", 8, "=P", "final"),
]
INPUT_OF = {"Your target": "Draft target", "Your evidence": "Draft evidence",
            "Your modifier": "Draft modifier", "Your property": "Draft property",
            "Your access": "Draft access", "Your modality": "Draft modality"}


def col(name):
    return get_column_letter([c[0] for c in COLS].index(name) + 1)


def rows():
    raw = {(r["suite"], r["metric"]): r for r in csv.DictReader(RAW.open(encoding="utf-8"))}
    out = []
    for r in csv.DictReader(CODED.open(encoding="utf-8")):
        x = dict(r)
        rr = raw.get((r["suite"], r["metric"]), {})
        x["category"] = rr.get("category", "(OpenXAI fairness variants)")
        x["summary"] = rr.get("summary", "") or "(no docstring)"
        x["references"] = rr.get("references", "")
        out.append(x)
    return out


def build():
    wb = Workbook()
    ins = wb.active
    ins.title = "Instructions"
    lines = [
        ("Paper J: review of the draft coding of Quantus and OpenXAI metrics", True),
        ("", False),
        ("Why: every count in the Paper J manuscript comes from this coding. The draft was prepared with AI assistance; the manuscript can say 'coded by the author' only after this review.", False),
        ("", False),
        ("What to edit: only the YELLOW cells of sheet 'Review' (columns Decision to Comment). Grey columns are the draft; blue-headed Final columns are formulas.", True),
        ("Decision: Accept (draft codes stand) | Change (fill the 'Your ...' cells you change; empty cells keep the draft) | Unsure (explain in Comment).", False),
        ("Codes: sheet 'Codebook'. Drop-downs list the allowed codes. Progress: sheet 'Progress'.", False),
        ("", False),
        ("Decision rules", True)] + [(r, False) for r in RULES] + [
        ("", False),
        ("Example of a filled row (not in the Review sheet):", True),
        ("Q32 Consistency -> Decision: Change | Your evidence: E9 | other 'Your' cells empty | Comment: 'Compares instances with the same explanation; adopt E9 as a ninth evidence category.'", False),
        ("", False),
        ("When done: save the file (same name), commit it, and ask for 'apply the review'. The script writes suite_metrics_coded_checked.csv and a change log; the manuscript is then rebuilt from the checked coding.", False),
        ("Build: python scripts/paper_j_review_sheet.py build  (regenerates this file from the CSVs; do not run after filling it in).", False),
    ]
    for i, (t, b) in enumerate(lines, 1):
        c = ins.cell(row=i, column=1, value=t)
        c.font = Font(name=F, bold=b, size=12 if i == 1 else 10)
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ins.column_dimensions["A"].width = 120

    cb = wb.create_sheet("Codebook")
    for j, h in enumerate(["Axis", "Code", "Category", "Include when"], 1):
        c = cb.cell(row=1, column=j, value=h)
        c.font = Font(name=F, bold=True, color="FFFFFF"); c.fill = HEAD
    for i, rec in enumerate(CODEBOOK, 2):
        for j, v in enumerate(rec, 1):
            c = cb.cell(row=i, column=j, value=v); c.font = Font(name=F, size=10)
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for j, w in enumerate([12, 7, 34, 70], 1):
        cb.column_dimensions[get_column_letter(j)].width = w
    cb.freeze_panes = "A2"

    rv = wb.create_sheet("Review", 1)
    data = rows()
    for j, (h, w, _, grp) in enumerate(COLS, 1):
        c = rv.cell(row=1, column=j, value=h)
        c.font = Font(name=F, bold=True, color="FFFFFF", size=10)
        c.fill = HEAD if grp != "input" else PatternFill("solid", fgColor="B38F00")
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        rv.column_dimensions[get_column_letter(j)].width = w
    n = len(data)
    for i, r in enumerate(data, 2):
        for j, (h, _, key, grp) in enumerate(COLS, 1):
            c = rv.cell(row=i, column=j)
            if grp == "draft":
                c.value = r.get(key, "") or None
                c.fill = GREY
            elif grp == "input":
                c.fill = YELLOW
            else:
                d = {"=T": ("Your target", "Draft target"), "=E": ("Your evidence", "Draft evidence"),
                     "=P": ("Your property", "Draft property")}[key]
                c.value = f'=IF({col(d[0])}{i}="",IF({col(d[1])}{i}="","",{col(d[1])}{i}),{col(d[0])}{i})'
            c.font = Font(name=F, size=9, bold=(h == "Metric"))
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = BOX
        rv.row_dimensions[i].height = 64
    rv.freeze_panes = f"{col('Draft target')}2"
    rv.auto_filter.ref = f"A1:{get_column_letter(len(COLS))}{n + 1}"
    rv.row_dimensions[1].height = 34

    def dv(values, colname, prompt):
        v = DataValidation(type="list", formula1='"' + ",".join(values) + '"', allow_blank=True,
                           showErrorMessage=True, errorTitle="Code not in the codebook",
                           error="Choose a code from the list (see sheet Codebook).",
                           promptTitle=colname, prompt=prompt, showInputMessage=True)
        rv.add_data_validation(v)
        v.add(f"{col(colname)}2:{col(colname)}{n + 1}")
    dv(["Accept", "Change", "Unsure"], "Decision", "Accept, Change or Unsure")
    dv(TARGETS, "Your target", "Leave empty to keep the draft target")
    dv(EVIDENCE, "Your evidence", "Leave empty to keep the draft evidence")
    dv(["R", "D", "S", "none"], "Your modifier", "'none' removes the draft modifier")
    dv(PROPS, "Your property", "Leave empty to keep the draft property")
    dv(["N", "B", "W"], "Your access", "N none, B black-box, W white-box")
    dv(["tabular", "image", "text", "any"], "Your modality", "As implemented in the toolkit")
    rng = f"A2:{get_column_letter(len(COLS))}{n + 1}"
    dcol = col("Decision")
    rv.conditional_formatting.add(rng, FormulaRule(formula=[f'${dcol}2="Unsure"'],
                                  font=Font(color="C00000")))
    rv.cell(row=1, column=[c[0] for c in COLS].index("Decision") + 1).comment = Comment(
        "Accept: draft codes stand. Change: fill only the codes you change. Unsure: explain in Comment.",
        "Paper J")
    rv.cell(row=1, column=[c[0] for c in COLS].index("Same construct as") + 1).comment = Comment(
        "Rows with an ID here are the same construct as that row: code them the same, or say in Comment why not.",
        "Paper J")

    pr = wb.create_sheet("Progress", 2)
    last = n + 1
    items = [("Rows to review", f"=COUNTA(Review!A2:A{last})"),
             ("Accepted", f'=COUNTIF(Review!{dcol}2:{dcol}{last},"Accept")'),
             ("Changed", f'=COUNTIF(Review!{dcol}2:{dcol}{last},"Change")'),
             ("Unsure", f'=COUNTIF(Review!{dcol}2:{dcol}{last},"Unsure")'),
             ("Not yet reviewed", "=B2-B3-B4-B5"),
             ("Share reviewed", "=IF(B2=0,0,(B3+B4+B5)/B2)")]
    pr["A1"], pr["B1"] = "Item", "Value"
    for c in (pr["A1"], pr["B1"]):
        c.font = Font(name=F, bold=True, color="FFFFFF"); c.fill = HEAD
    for i, (a, f) in enumerate(items, 2):
        pr.cell(row=i, column=1, value=a).font = Font(name=F)
        c = pr.cell(row=i, column=2, value=f); c.font = Font(name=F)
        if a == "Share reviewed":
            c.number_format = "0%"
    pr.column_dimensions["A"].width = 22
    XLSX.parent.mkdir(parents=True, exist_ok=True)
    wb.save(XLSX)
    print(f"wrote {XLSX.relative_to(ROOT)} ({n} rows)")


def apply():
    wb = load_workbook(XLSX, data_only=False)
    rv = wb["Review"]
    head = [c.value for c in rv[1]]
    idx = {h: i for i, h in enumerate(head)}
    draft = {r["construct_id"]: r for r in csv.DictReader(CODED.open(encoding="utf-8"))}
    fields = list(next(iter(draft.values())).keys()) + ["review_decision", "review_comment"]
    key = {"Your target": "target", "Your evidence": "evidence", "Your modifier": "evidence_modifier",
           "Your property": "property", "Your access": "model_access",
           "Your modality": "modality_as_implemented"}
    out, log, missing = [], [], []
    for row in rv.iter_rows(min_row=2, values_only=True):
        cid = row[idx["ID"]]
        if not cid:
            continue
        r = dict(draft[cid])
        dec = (row[idx["Decision"]] or "").strip()
        if not dec:
            missing.append(cid)
        for h, k in key.items():
            v = row[idx[h]]
            if v not in (None, ""):
                v = "" if v == "none" else str(v).strip()
                if v != r[k]:
                    log.append({"construct_id": cid, "metric": r["metric"], "field": k,
                                "draft": r[k], "checked": v, "basis": "author"})
                    r[k] = v
        derived = {}
        if r["target"]:
            derived["scope"] = SCOPE_OF[r["target"]]
        if r["ambiguity"] == "uncodable" and r["evidence"] in EVIDENCE:
            derived["ambiguity"] = ""
        for k, v in derived.items():
            if v != r[k]:
                log.append({"construct_id": cid, "metric": r["metric"], "field": k,
                            "draft": r[k], "checked": v, "basis": "derived"})
                r[k] = v
        r["review_decision"], r["review_comment"] = dec, row[idx["Comment"]] or ""
        out.append(r)
    if missing:
        sys.exit(f"not reviewed yet: {', '.join(missing)} (fill Decision for every row)")
    with CHECKED.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(out)
    with LOG.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["construct_id", "metric", "field", "draft", "checked", "basis"])
        w.writeheader(); w.writerows(log)
    print(f"wrote {CHECKED.relative_to(ROOT)}; {len(log)} code changes logged in {LOG.relative_to(ROOT)}")


if __name__ == "__main__":
    {"build": build, "apply": apply}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit(__doc__))()
