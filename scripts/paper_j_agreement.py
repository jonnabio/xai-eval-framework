#!/usr/bin/env python3
"""Paper J: second-coder agreement check (ANALYSIS_PLAN.md, section 5, option A).

    python scripts/paper_j_agreement.py packet [--n 20] [--seed 20261228]
    python scripts/paper_j_agreement.py score

packet: draws a random subset of constructs, stratified by the author's target code so every
target in use appears at least once, and writes to docs/reports/paper_j/inventory/agreement/:

    coder_packet/coding_sheet.xlsx        for the coder: blinded items (no codes, no toolkit category)
    coder_packet/CODER_INSTRUCTIONS.md    for the coder (also .docx when pandoc is found)
    sample_key.csv                        NOT for the coder: blinded ID -> construct, seed, stratum

score: reads the returned coder_packet/coding_sheet.xlsx and compares it with the author's checked
coding (suite_metrics_coded_checked.csv): percent agreement and Cohen's kappa per axis (target,
evidence, property), every disagreement listed. Writes agreement_results.md and
agreement_disagreements.csv. Threshold of the plan: kappa >= 0.60 per axis.
"""
from __future__ import annotations

import argparse
import csv
import random
import shutil
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
INV = ROOT / "docs/reports/paper_j/inventory"
RAW, CHECKED = INV / "suite_metrics_raw.csv", INV / "suite_metrics_coded_checked.csv"
AG = INV / "agreement"
PACKET = AG / "coder_packet"
SHEET, KEY = PACKET / "coding_sheet.xlsx", AG / "sample_key.csv"
AXES = [("target", "Target"), ("evidence", "Evidence"), ("property", "Property")]
F = "Arial"

CODES = {
    "Target": [
        ("T1", "Local representativeness", "A correlation or error between the attribution VALUES and changes of the model output over many interventions or neighbours"),
        ("T2", "Consistency under perturbation", "The explanation is recomputed for slightly changed inputs and compared with the original explanation"),
        ("T3", "Compactness", "Size or concentration of the explanation itself"),
        ("T4", "Local causal relevance", "The output change when features are acted on in the ORDER or SELECTION the explanation gives (e.g. delete the top-k)"),
        ("T5", "Operational efficiency", "Cost of producing the explanation (time, memory, queries)"),
        ("T6", "Agreement with a reference", "The explanation is compared with a known reference: ground truth, annotation mask, causal model, domain rule"),
        ("T7", "Dependence on the model", "Whether the explanation changes when the model's parameters or the explained output are randomised"),
        ("T8", "Conformity with an axiom", "Whether the explanation satisfies a formal property (e.g. completeness, dummy, invariance)"),
        ("T9", "Human reception", "How people perceive or use the explanation"),
        ("T10", "Recourse outcome", "Whether a suggested change alters the prediction and can be carried out"),
    ],
    "Evidence": [
        ("E1", "Feature intervention", "Features are removed, replaced or perturbed and the MODEL OUTPUT is measured"),
        ("E2", "Input perturbation", "The input is perturbed and the EXPLANATION is recomputed and compared"),
        ("E3", "External reference", "Comparison with a ground truth, annotation, causal model or domain rule"),
        ("E4", "User study", "Responses or performance of people"),
        ("E5", "Explanation-only computation", "Computed from the explanation alone, no model query"),
        ("E6", "Resource measurement", "Time, memory or number of model calls"),
        ("E7", "Model intervention", "Model parameters or the explained output are randomised"),
        ("E8", "Automated judge", "A model (e.g. a language model) rates the explanation"),
        ("E9", "Cross-instance comparison", "Different instances are compared: those with similar explanations should share the prediction"),
    ],
    "Property": [
        ("P1", "Faithfulness", ""), ("P2", "Robustness and stability", ""), ("P3", "Simplicity", ""),
        ("P4", "Completeness", ""), ("P5", "Efficiency", ""), ("P6", "Fairness of explanation quality", ""),
        ("P7", "Correctness against a reference", ""), ("P8", "Model sensitivity", ""),
        ("P9", "Plausibility, comprehensibility", ""), ("P10", "Usefulness", ""),
        ("P11", "Counterfactual validity", ""), ("P12", "Actionability", ""), ("P13", "Causal alignment", ""),
    ],
    "Modifier (optional)": [
        ("R", "Retrained", "The model is retrained after features are removed"),
        ("D", "Distribution-aware replacement", "Removed features are imputed so inputs stay close to the data distribution"),
        ("S", "Stratified", "The score is compared across subgroups"),
    ],
}
RULES = [
    "Code from the DEFINITION of the metric (the summary given and, if needed, the original paper cited), not from its name.",
    "T1 or T4? A correlation or error between attribution VALUES and output changes is T1. Acting on features in the explanation's ORDER or SELECTION is T4.",
    "E1 or E2? If the MODEL OUTPUT is measured after the change: E1. If the EXPLANATION is recomputed and compared: E2.",
    "E2 or E9? Explanations of one input and its perturbed copy are compared: E2. Predictions of DIFFERENT instances are compared, given that their explanations agree: E9.",
    "Exactly one code per axis. If two fit, choose the dominant use and write the other in Comment.",
    "If nothing fits, leave the cell empty and describe the metric in Comment.",
]
# Neutral one-line descriptions where the coding note names a code or a coding decision.
NEUTRAL = {
    "Q09": "The input is perturbed with random noise; the change of the output is compared with the change that the attributions predict (squared error)",
    "Q18": "For instances whose explanations are similar to that of the explained instance, checks whether they receive the same prediction",
    "Q29": "The explanation for the predicted class is compared with the explanation for a randomly chosen other class",
    "Q32": "Probability that instances with the same explanation receive the same prediction",
}
BANNED = ("codebook", "rule ", "thesis", "listed under", "candidate")
EXAMPLES = [  # the five metrics of the author's earlier benchmark: none is in the sample
    ("Fidelity: correlation between attribution values and the drop in output when each feature is masked", "T1", "E1", "P1"),
    ("Stability: similarity of explanations of an instance and of copies with Gaussian noise", "T2", "E2", "P2"),
    ("Parsimony: share of features with non-zero attribution", "T3", "E5", "P3"),
    ("Faithfulness gap: output change when the top-k features are masked, minus random k", "T4", "E1", "P1"),
    ("Cost: wall time per explanation", "T5", "E6", "P5"),
]


def load():
    raw = {(r["suite"], r["metric"]): r for r in csv.DictReader(RAW.open(encoding="utf-8"))}
    cons = [r for r in csv.DictReader(CHECKED.open(encoding="utf-8"))
            if r["target"] and not r["same_construct_as"]]
    return raw, cons


def draw(cons, n, seed):
    rng = random.Random(seed)
    strata = defaultdict(list)
    for r in sorted(cons, key=lambda r: r["construct_id"]):
        strata[r["target"]].append(r)
    alloc = {t: 1 for t in strata}
    rest = n - len(alloc)
    total = len(cons)
    quota = {t: rest * len(v) / total for t, v in strata.items()}
    for t in strata:
        alloc[t] += int(quota[t])
    left = n - sum(alloc.values())
    for t in sorted(strata, key=lambda t: quota[t] - int(quota[t]), reverse=True)[:left]:
        alloc[t] += 1
    picked = []
    for t in sorted(strata):
        picked += [(t, r) for r in rng.sample(strata[t], min(alloc[t], len(strata[t])))]
    rng.shuffle(picked)
    return picked


def packet(n, seed):
    raw, cons = load()
    picked = draw(cons, n, seed)
    PACKET.mkdir(parents=True, exist_ok=True)
    with KEY.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item", "construct_id", "suite", "metric", "stratum_target", "seed", "n"])
        for i, (t, r) in enumerate(picked, 1):
            w.writerow([f"C{i:02d}", r["construct_id"], r["suite"], r["metric"], t, seed, n])

    wb = Workbook()
    ws = wb.active
    ws.title = "Coding"
    head = ["Item", "Toolkit", "Metric", "What it computes", "Toolkit documentation (first lines)",
            "Original references", "Target", "Evidence", "Modifier", "Property", "Confidence", "Comment"]
    widths = [6, 9, 22, 45, 40, 40, 8, 9, 8, 9, 10, 40]
    blue, yellow = PatternFill("solid", fgColor="1757AC"), PatternFill("solid", fgColor="FFFF00")
    thin = Side(style="thin", color="BBBBBB")
    for j, (h, w) in enumerate(zip(head, widths), 1):
        c = ws.cell(row=1, column=j, value=h)
        c.font = Font(name=F, bold=True, color="FFFFFF")
        c.fill = blue if j <= 6 else PatternFill("solid", fgColor="B38F00")
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(j)].width = w
    for i, (t, r) in enumerate(picked, 2):
        rr = raw.get((r["suite"], r["metric"]), {})
        what = NEUTRAL.get(r["construct_id"], r["note"])
        if any(w in what.lower() for w in BANNED):
            raise SystemExit(f"description of {r['construct_id']} reveals coding: {what}")
        vals = [f"C{i - 1:02d}", r["suite"], r["metric"], what,
                rr.get("summary") or "(no docstring)", rr.get("references", "")]
        for j in range(1, len(head) + 1):
            c = ws.cell(row=i, column=j, value=vals[j - 1] if j <= 6 else None)
            c.font = Font(name=F, size=9, bold=(j == 3))
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = Border(left=thin, right=thin, top=thin, bottom=thin)
            if j > 6:
                c.fill = yellow
        ws.row_dimensions[i].height = 75
    ws.freeze_panes = "D2"
    last = len(picked) + 1
    for colname, values in (("Target", [c for c, *_ in CODES["Target"]]),
                            ("Evidence", [c for c, *_ in CODES["Evidence"]]),
                            ("Property", [c for c, *_ in CODES["Property"]]),
                            ("Modifier", ["R", "D", "S"]), ("Confidence", ["high", "medium", "low"])):
        letter = get_column_letter(head.index(colname) + 1)
        dv = DataValidation(type="list", formula1='"' + ",".join(values) + '"', allow_blank=True,
                            showErrorMessage=True, error="Choose a code from the list (sheet Codebook).")
        ws.add_data_validation(dv)
        dv.add(f"{letter}2:{letter}{last}")

    cb = wb.create_sheet("Codebook")
    row = 1
    for axis, items in CODES.items():
        c = cb.cell(row=row, column=1, value=axis); c.font = Font(name=F, bold=True, size=11)
        row += 1
        for code, name, desc in items:
            for j, v in enumerate((code, name, desc), 1):
                c = cb.cell(row=row, column=j, value=v); c.font = Font(name=F, size=9)
                c.alignment = Alignment(wrap_text=True, vertical="top")
            row += 1
        row += 1
    c = cb.cell(row=row, column=1, value="Decision rules"); c.font = Font(name=F, bold=True, size=11)
    for k, rule in enumerate(RULES, 1):
        c = cb.cell(row=row + k, column=1, value=f"{k}. {rule}"); c.font = Font(name=F, size=9)
    row += len(RULES) + 2
    c = cb.cell(row=row, column=1, value="Worked examples (not in your sample)"); c.font = Font(name=F, bold=True, size=11)
    for k, (d, t, e, p) in enumerate(EXAMPLES, 1):
        c = cb.cell(row=row + k, column=1, value=f"{d}  ->  {t} / {e} / {p}"); c.font = Font(name=F, size=9)
    for j, w in enumerate((10, 32, 90), 1):
        cb.column_dimensions[get_column_letter(j)].width = w
    wb.save(SHEET)

    md = PACKET / "CODER_INSTRUCTIONS.md"
    md.write_text(instructions(len(picked)), encoding="utf-8")
    if shutil.which("pandoc"):
        subprocess.run(["pandoc", str(md), "-o", str(md.with_suffix(".docx"))], check=True)
    print(f"wrote {len(picked)} items; strata {dict(Counter(t for t, _ in picked))}; seed {seed}")


def instructions(n):
    lines = [
        "# Coding task: evaluation metrics for post-hoc explanations",
        "",
        "Thank you for acting as the second coder. Your codes are compared with the author's to check",
        "that the codebook can be applied consistently by another person. There is no right answer to",
        "match: code what you read.",
        "",
        "## What you receive",
        "",
        f"- `coding_sheet.xlsx`, sheet **Coding**: {n} metrics from two open evaluation toolkits (Quantus",
        "  and OpenXAI), each with a short description of what it computes, the first lines of the",
        "  toolkit's documentation and the papers it cites.",
        "- Sheet **Codebook**: every code, the decision rules and five worked examples.",
        "",
        "## What to do",
        "",
        "For each metric, fill the yellow cells:",
        "",
        "1. **Target**: what the metric interrogates (one code, T1 to T10).",
        "2. **Evidence**: the operation that produces the signal (one code, E1 to E9).",
        "3. **Modifier**: only if it applies (R, D or S); otherwise leave empty.",
        "4. **Property**: the quality the score is taken to show (one code, P1 to P13).",
        "5. **Confidence**: high, medium or low.",
        "6. **Comment**: optional; required if you hesitated between two codes or nothing fitted.",
        "",
        "Read the Codebook sheet first, then code in order. If a definition is too short, read the",
        "original paper cited in the row. Expect about 3 to 5 minutes per metric.",
        "",
        "## Please do not",
        "",
        "- consult the author, the project repository or any file of the project before you finish;",
        "- use a language model or other AI assistant to decide a code;",
        "- change the blue-headed columns.",
        "",
        "## Decision rules",
        "",
    ] + [f"{k}. {r}" for k, r in enumerate(RULES, 1)] + [
        "",
        "## When you finish",
        "",
        "Save the workbook under the same name and return it to the author. Please note the date and",
        "roughly how long the coding took, in the email or in the Comment of the last row.",
        "",
    ]
    return "\n".join(lines)


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")


def score():
    _, cons = load()
    author = {r["construct_id"]: r for r in cons}
    key = {r["item"]: r for r in csv.DictReader(KEY.open(encoding="utf-8"))}
    ws = load_workbook(SHEET, data_only=True)["Coding"]
    head = [c.value for c in ws[1]]
    rows = [dict(zip(head, r)) for r in ws.iter_rows(min_row=2, values_only=True) if r[0]]
    empty = [r["Item"] for r in rows if not all(r.get(h) for _, h in AXES)]
    if empty:
        print("items with an empty axis (counted as disagreement):", ", ".join(empty))
    res, dis = [], []
    for field, h in AXES:
        a = [author[key[r["Item"]]["construct_id"]][field] for r in rows]
        b = [(r.get(h) or "(empty)").strip() for r in rows]
        po, k = kappa(a, b)
        res.append((h, len(rows), po, k))
        for r, x, y in zip(rows, a, b):
            if x != y:
                dis.append({"item": r["Item"], "construct_id": key[r["Item"]]["construct_id"],
                            "metric": r["Metric"], "axis": h, "author": x, "coder": y,
                            "coder_comment": r.get("Comment") or ""})
    out = ["# Paper J: second-coder agreement", "",
           f"Items: {len(rows)} (sample_key.csv). Reference: suite_metrics_coded_checked.csv.",
           "Threshold (ANALYSIS_PLAN, section 5): kappa >= 0.60 per axis.", "",
           "| Axis | n | Agreement | Cohen's kappa | Meets 0.60 |", "|---|---|---|---|---|"]
    out += [f"| {h} | {n} | {po:.2f} | {k:.2f} | {'yes' if k >= 0.60 else 'no'} |" for h, n, po, k in res]
    out += ["", f"Disagreements: {len(dis)} (agreement_disagreements.csv). Resolve each by discussion and",
            "record any codebook change in CODEBOOK.md, section 11."]
    (AG / "agreement_results.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    with (AG / "agreement_disagreements.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["item", "construct_id", "metric", "axis", "author", "coder",
                                          "coder_comment"])
        w.writeheader(); w.writerows(dis)
    print("\n".join(out))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["packet", "score"])
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--seed", type=int, default=20261228)
    a = ap.parse_args()
    packet(a.n, a.seed) if a.cmd == "packet" else score()
