#!/usr/bin/env python3
"""Paper J in the layout of Advances in Artificial Intelligence Research (AAIR).

    python docs/reports/paper_j/aair/scripts/build_paper_j_aair.py [--no-pdf]

Reads paper_j_aair_source.md, references.toml and ../inventory/*.csv and writes:

    paper_j_aair_resolved.md              the text with every count resolved (generated)
    generated/claims_paper_j.toml         every number printed in the manuscript, with its source
    figures/fig_taxonomy.png, fig_heatmap.png
    submission/paper_j_aair_manuscript.docx   anonymous, for double-blind review
    submission/paper_j_aair_title_page.docx   author details, from title_page_source.md
    submission/paper_j_aair_manuscript.pdf (LibreOffice, for checking the page count; local)

Layout: the journal's template file is not in the repository (Paper E's journal_files/ are not
redistributed). The submitted Paper E manuscript, built from that template, is used as the
reference document: its page set-up, headers, footers, author block and paragraph formats are
kept; its body is replaced. Paper E's files are read, never written.

Checks (the build fails on any): no unresolved placeholder, citation or cross-reference; every
reference cited; at most 60 references and at least 80% dated 2024 or later; abstract at most 250
words; 3 to 6 keywords; at most 10 figures and tables; at most 15 pages when LibreOffice is found;
no trace of the author in the manuscript outside the reference list (text, headers, footers, properties).
"""
from __future__ import annotations

import argparse
import copy
import csv
import re
import shutil
import subprocess
import sys
import tomllib
from collections import Counter, OrderedDict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]          # docs/reports/paper_j/aair
J = HERE.parent                                      # docs/reports/paper_j
ROOT = Path(__file__).resolve().parents[5]
INV = J / "inventory"
RAW = INV / "suite_metrics_raw.csv"
CODED = INV / "suite_metrics_coded_final.csv"  # from the questions (scripts/paper_j_questions.py)
CONTEXT = INV / "questions/context.csv"
MISMATCH = INV / "questions/mismatches.csv"
SOURCE = HERE / "paper_j_aair_source.md"
REFS = HERE / "references.toml"
BASE_DOCX = ROOT / "docs/reports/paper_e/aair_journal/submission/paper_e_aair_manuscript.docx"
OUT = HERE / "submission"
FIG = HERE / "figures"
GEN = HERE / "generated"
TITLE_SOURCE = HERE / "title_page_source.md"

# Pinned sources of the inventory (inventory/README.md).
Q_VERSION = "0.6.0"
Q_SHA = "86d9763901ac8d192474d6eccbcdfa0a97d4ce667f8266e92452fe03fd563c78"
O_COMMIT = "a18288620464250856b55234266a6d1dabb64656"
O_DATE = "30 March 2024"

TARGETS = OrderedDict([
    ("T1", ("Local representativeness", "R")), ("T2", ("Consistency under perturbation", "R")),
    ("T3", ("Compactness", "R")), ("T4", ("Local causal relevance", "R")),
    ("T5", ("Operational efficiency", "R")), ("T6", ("Agreement with a reference", "K")),
    ("T7", ("Dependence on the model", "K")), ("T8", ("Conformity with an axiom", "K")),
    ("T9", ("Human reception", "M")), ("T10", ("Recourse outcome", "M"))])
EVIDENCE = OrderedDict([
    ("E1", ("Feature intervention", "R")), ("E2", ("Input perturbation", "R")),
    ("E3", ("External reference", "R")), ("E4", ("User study", "R")),
    ("E5", ("Explanation-only computation", "M")), ("E6", ("Resource measurement", "M")),
    ("E7", ("Model intervention", "K")), ("E8", ("Automated judge", "M")),
    ("E9", ("Cross-instance comparison", "K"))])
PROPERTIES = OrderedDict([
    ("P1", ("Faithfulness", "R")), ("P2", ("Robustness and stability", "R")),
    ("P3", ("Simplicity", "R")), ("P4", ("Completeness", "R")), ("P5", ("Efficiency", "R")),
    ("P6", ("Fairness of explanation quality", "R")), ("P7", ("Correctness against a reference", "K")),
    ("P8", ("Model sensitivity", "K")), ("P9", ("Plausibility, comprehensibility", "M")),
    ("P10", ("Usefulness", "M")), ("P11", ("Counterfactual validity", "M")),
    ("P12", ("Actionability", "M")), ("P13", ("Causal alignment", "M"))])
CONTEXTS = OrderedDict([
    ("C1", ("Audit and compliance", "R")), ("C2", ("Real-time inference", "R")),
    ("C3", ("End-user support", "R")), ("C4", ("Model diagnosis", "R")),
    ("C5", ("Recourse", "M")), ("C6", ("Method benchmarking", "K")), ("C0", ("Not stated", "K"))])
INITIAL = {c for d in (TARGETS, EVIDENCE, PROPERTIES) for c, (_, o) in d.items() if o == "R"}

NUMBER_WORDS = {0: "no", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six",
                7: "seven", 8: "eight", 9: "nine"}


def fail(msg: str) -> None:
    sys.exit(f"build_paper_j_aair: {msg}")


# --------------------------------------------------------------------------- values
def compute_values():
    raw = list(csv.DictReader(RAW.open(encoding="utf-8")))
    coded = list(csv.DictReader(CODED.open(encoding="utf-8")))
    cons = [r for r in coded if not r["same_construct_as"] and r["target"]]
    merged = [r for r in coded if r["same_construct_as"]]
    src_raw = "docs/reports/paper_j/inventory/suite_metrics_raw.csv"
    src_coded = "docs/reports/paper_j/inventory/suite_metrics_coded_final.csv"
    V: dict[str, tuple[str, str, str]] = {}

    def put(name, value, source, how):
        V[name] = (str(value), source, how)

    put("n_impl", len(raw), src_raw, "rows")
    put("n_impl_q", sum(r["suite"] == "Quantus" for r in raw), src_raw, "rows with suite Quantus")
    put("n_impl_o", sum(r["suite"] == "OpenXAI" for r in raw), src_raw, "rows with suite OpenXAI")
    put("n_q_cats", len({r["category"] for r in raw if r["suite"] == "Quantus"}), src_raw,
        "distinct Quantus categories")
    put("n_cons", len(cons), src_coded, "rows with a target and no same_construct_as")
    put("n_cons_q", sum(r["suite"] == "Quantus" for r in cons), src_coded, "constructs, Quantus")
    put("n_cons_o", sum(r["suite"] == "OpenXAI" for r in cons), src_coded, "constructs, OpenXAI")
    put("n_merged", NUMBER_WORDS.get(len(merged), len(merged)).capitalize(), src_coded,
        "rows with same_construct_as (spelled out at sentence start)")
    put("n_fair_base", sum(r["suite"] == "OpenXAI" for r in raw), src_raw,
        "OpenXAI metrics, each with a fairness variant")
    unc = [r for r in cons if r["evidence"].endswith("?")]
    put("n_uncodable", len(unc), src_coded, "constructs whose evidence code ends in ?")
    put("n_cons_codable", len(cons) - len(unc), src_coded, "constructs with an evidence category")
    if unc:
        fail("constructs without an evidence category: " + ", ".join(r["metric"] for r in unc))
    ctx = list(csv.DictReader(CONTEXT.open(encoding="utf-8")))
    mis = list(csv.DictReader(MISMATCH.open(encoding="utf-8")))
    src_q = "docs/reports/paper_j/inventory/questions/"
    if {r["field"] for r in mis} - {"evidence", "model_access"}:
        fail("mismatches.csv has a field the text of section 3.5 does not describe")
    put("n_mis_evidence", NUMBER_WORDS[sum(r["field"] == "evidence" for r in mis)],
        src_q + "mismatches.csv", "rows with field evidence")
    put("n_mis_access", NUMBER_WORDS[sum(r["field"] == "model_access" for r in mis)],
        src_q + "mismatches.csv", "rows with field model_access")
    cc = Counter(c for r in cons for c in r["context"].split(";"))
    for c in CONTEXTS:
        put(f"n_{c}", NUMBER_WORDS.get(cc[c], cc[c]), src_coded, f"context {c}")
    put("n_ctx_stated", len(cons) - cc["C0"], src_coded, "constructs with a declared use")
    put("n_ctx_arxiv", sum(r["identifier"].startswith("arXiv") for r in ctx),
        src_q + "context.csv", "identifier arXiv")
    ok = [r for r in cons if r["target"] in INITIAL and r["evidence"] in INITIAL
          and r["property"] in INITIAL]
    put("n_initial_ok", len(ok), src_coded,
        "constructs whose target, evidence and property all have origin R")
    put("n_added_needed", len(cons) - len(ok), src_coded, "n_cons - n_initial_ok")
    put("n_attr", sum(r["object"] == "A" for r in cons), src_coded, "object A")
    for m, k in (("image", "n_image"), ("tabular", "n_tabular"), ("any", "n_any")):
        put(k, sum(r["modality_as_implemented"] == m for r in cons), src_coded, f"modality {m}")
    for a in "BNW":
        put(f"n_acc_{a}", sum(r["model_access"] == a for r in cons), src_coded, f"model access {a}")
    ct = Counter(r["target"] for r in cons)
    ce = Counter(r["evidence"] for r in cons)
    cp = Counter(r["property"] for r in cons)
    for c in TARGETS:
        put(f"n_{c}", ct[c], src_coded, f"target {c}")
    for c in EVIDENCE:
        put(f"n_{c}", ce[c], src_coded, f"evidence {c}")
    for c in PROPERTIES:
        put(f"n_{c}", cp[c], src_coded, f"property {c}")
    put("n_modD", sum(r["evidence_modifier"] == "D" for r in cons if r["target"] == "T4"),
        src_coded, "T4 constructs with modifier D")

    def names(d, counter):
        empty = [f"{name[0].lower()}{name[1:]} ({c})" for c, (name, _) in d.items()
                 if counter[c] == 0]
        return ", ".join(empty[:-1]) + " or " + empty[-1] if len(empty) > 1 else empty[0]
    put("empty_targets", names(TARGETS, ct), src_coded, "targets with no construct")
    put("empty_evidence", names(EVIDENCE, ce), src_coded, "evidence sources with no construct")
    empty_p = [c for c in PROPERTIES if cp[c] == 0]
    put("empty_properties", "efficiency (P5), fairness as a separate construct (P6) or any of the "
        "human-grounded and recourse properties (P9 to P13)"
        if empty_p == ["P5", "P6", "P9", "P10", "P11", "P12", "P13"] else ", ".join(empty_p),
        src_coded, "properties with no construct")
    cells = {(r["target"], r["evidence"]) for r in cons if not r["evidence"].endswith("?")}
    put("n_cells_possible", len(TARGETS) * len(EVIDENCE), "taxonomy", "targets x evidence sources")
    put("n_cells_filled", len(cells), src_coded, "target-evidence pairs with a construct")
    by_t: dict[str, set] = {}
    for r in cons:
        by_t.setdefault(r["target"], set()).add(r["evidence"])
    put("n_targets_filled", len(by_t), src_coded, "targets with a construct")
    put("n_targets_single", sum(len(v) == 1 for v in by_t.values()), src_coded,
        "targets with constructs from one evidence code only (? counts as a code)")
    qcat = {r["metric"]: r["category"] for r in raw if r["suite"] == "Quantus"}
    faith = [r for r in cons if r["suite"] == "Quantus" and qcat.get(r["metric"]) == "faithfulness"]
    put("faith_T1", sum(r["target"] == "T1" for r in faith), src_coded + " + raw category",
        "Quantus faithfulness category, target T1")
    put("faith_T1_E1", sum((r["target"], r["evidence"]) == ("T1", "E1") for r in faith),
        src_coded + " + raw category", "Quantus faithfulness category, T1 and E1")
    put("faith_T1_E9", NUMBER_WORDS[sum((r["target"], r["evidence"]) == ("T1", "E9") for r in faith)],
        src_coded + " + raw category", "Quantus faithfulness category, T1 and E9")
    put("faith_T4", sum(r["target"] == "T4" for r in faith), src_coded + " + raw category",
        "Quantus faithfulness category, target T4")
    put("q_version", Q_VERSION, "docs/reports/paper_j/inventory/README.md", "pinned")
    put("q_sha12", Q_SHA[:12], "docs/reports/paper_j/inventory/README.md", "pinned")
    put("o_commit12", O_COMMIT[:12], "docs/reports/paper_j/inventory/README.md", "pinned")
    put("o_date", O_DATE, "docs/reports/paper_j/inventory/README.md", "commit date")
    if any(r["version"] != Q_VERSION for r in raw if r["suite"] == "Quantus"):
        fail("raw inventory is not Quantus " + Q_VERSION)
    if any(not O_COMMIT.startswith(r["version"]) for r in raw if r["suite"] == "OpenXAI"):
        fail("raw inventory is not the pinned OpenXAI commit")
    return V, cons, merged, raw


# --------------------------------------------------------------------------- source
def parse_source(text: str):
    meta, blocks = {}, []
    lines = [l for l in text.splitlines() if not l.startswith("%")]
    i = 0
    para: list[str] = []

    def flush():
        if para:
            blocks.append(("p", " ".join(x.strip() for x in para)))
            para.clear()
    while i < len(lines):
        l = lines[i]
        if l.startswith("@title:"):
            meta["title"] = l[7:].strip()
        elif l.startswith("@titletr:"):
            meta["titletr"] = l[9:].strip()
        elif l.startswith("@keywords:"):
            meta["keywords"] = l[10:].strip()
        elif l.strip() == "@abstract":
            j = lines.index("@end", i)
            meta["abstract"] = " ".join(x.strip() for x in lines[i + 1:j])
            i = j
        elif l.startswith("@nomgroup:"):
            flush(); blocks.append(("nomgroup", l[10:].strip()))
        elif l.startswith("@nom:"):
            flush(); a, b = l[5:].split("|", 1); blocks.append(("nom", (a.strip(), b.strip())))
        elif l.startswith("#* "):
            flush(); blocks.append(("h_un", l[3:].strip()))
        elif l.startswith("## "):
            flush(); blocks.append(("h2", l[3:].strip()))
        elif l.startswith("# "):
            flush(); blocks.append(("h1", l[2:].strip()))
        elif l.startswith("- "):
            flush(); blocks.append(("li", l[2:].strip()))
        elif l.startswith("::: "):
            flush()
            kind, ident = l[4:].split()
            j = i + 1
            cap, rows = "", []
            while lines[j].strip() != ":::":
                if lines[j].startswith("caption:"):
                    cap = lines[j][8:].strip()
                elif lines[j].startswith("|") and not re.match(r"^\|[-| ]+\|$", lines[j]):
                    rows.append([c.strip() for c in lines[j].strip().strip("|").split("|")])
                j += 1
            blocks.append((kind, (ident, cap, rows)))
            i = j
        elif not l.strip():
            flush()
        else:
            para.append(l)
        i += 1
    flush()
    return meta, blocks


# --------------------------------------------------------------------------- references
def load_refs():
    refs = {r["key"]: r for r in tomllib.loads(REFS.read_text(encoding="utf-8"))["ref"]}
    return refs


def format_ref(r) -> str:
    au = [a.strip() for a in r["authors"].split(",")]
    authors = ", ".join(au[:6]) + (", et al." if len(au) > 6 else "")
    t = f"“{r['title']}”"
    vol = r.get("volume", "")
    iss = f"({r['issue']})" if r.get("issue") else ""
    pages = f" {r['pages']}" if r.get("pages") else ""
    y = r["year"]
    if r["kind"] == "journal":
        body = f"{t}, {r['venue']}" + (f" {vol}{iss}" if vol or iss else "") + f" ({y}){pages}"
    elif r["kind"] in ("proc", "chapter"):
        body = f"{t}, In: {r['venue']}, ({y}){pages}"
    else:
        body = f"{t}, {r['venue']} ({y})"
    link = f"; doi: https://doi.org/{r['doi']}." if r.get("doi") else f". Available: {r['url']}."
    # "et al." already ends in a full stop
    return f"{authors.removesuffix(chr(46))}. {body}{link}"


class Citer:
    def __init__(self, refs):
        self.refs, self.order = refs, []

    def num(self, key):
        if key not in self.refs:
            fail(f"unknown citation {key}")
        if key not in self.order:
            self.order.append(key)
        return self.order.index(key) + 1

    def render(self, keys):
        ns = sorted({self.num(k) for k in keys})
        out, i = [], 0
        while i < len(ns):
            j = i
            while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1:
                j += 1
            out.append(f"[{ns[i]}]-[{ns[j]}]" if j - i >= 2 else
                       ", ".join(f"[{n}]" for n in ns[i:j + 1]))
            i = j + 1
        return ", ".join(out)


# --------------------------------------------------------------------------- resolve
def resolve_text(s, V, citer, labels):
    def ph(m):
        if m.group(1) not in V:
            fail(f"unknown placeholder {m.group(1)}")
        return V[m.group(1)][0]
    s = re.sub(r"<<(\w+)>>", ph, s)
    s = re.sub(r"\[(@[^\]]+)\]", lambda m: citer.render(
        [k.strip().lstrip("@") for k in m.group(1).split(";")]), s)

    def xr(m):
        key = f"{m.group(1)}:{m.group(2)}"
        if key not in labels:
            fail(f"unknown cross-reference {key}")
        return labels[key]
    s = re.sub(r"@(tbl|fig):(\w+)", xr, s)
    if "<<" in s or re.search(r"\[@", s):
        fail(f"unresolved text: {s[:80]}")
    return s


# --------------------------------------------------------------------------- tables
def gen_constructs(cons, merged):
    alias = {}  # merged implementations; the suite is named only when it differs from the construct's
    suite = {r["construct_id"]: r["suite"] for r in cons}
    for m in merged:
        cid = m["same_construct_as"]
        label = "" if m["suite"] == suite[cid] else {"Quantus": "Q: ", "OpenXAI": "O: "}[m["suite"]]
        alias.setdefault(cid, []).append(label + m["metric"])
    groups: OrderedDict = OrderedDict()
    tord = list(TARGETS)
    for r in sorted(cons, key=lambda r: (tord.index(r["target"]), r["evidence"], r["property"])):
        ev = r["evidence"] + (f" ({r['evidence_modifier']})" if r["evidence_modifier"] else "")
        k = (r["target"], r["evidence"], r["property"])
        name = r["metric"] + (f" (D)" if r["evidence_modifier"] == "D" else "")
        if r["construct_id"] in alias:
            name += " = " + ", ".join(alias[r["construct_id"]])
        groups.setdefault(k, {"Quantus": [], "OpenXAI": []})[r["suite"]].append(name)
    rows = [["Target", "Evidence", "Property", "n", "Constructs"]]
    for (t, e, p), d in groups.items():
        n = len(d["Quantus"]) + len(d["OpenXAI"])
        parts = []
        if d["Quantus"]:
            parts.append("Q: " + ", ".join(d["Quantus"]))
        if d["OpenXAI"]:
            parts.append("O: " + ", ".join(d["OpenXAI"]))
        rows.append([t, e, p, str(n), "; ".join(parts)])
    return rows, [8, 10, 9, 4, 69]


def gen_coverage(cons):
    rows = [["Axis", "Code", "Category", "Quantus", "OpenXAI", "Total"]]
    for axis, d, col in (("Target", TARGETS, "target"), ("Evidence", EVIDENCE, "evidence"),
                         ("Property", PROPERTIES, "property"), ("Context", CONTEXTS, "context")):
        first = True
        codes = list(d)
        for c in codes:
            hit = (lambda r: r[col].endswith("?")) if c == "?" else (lambda r: c in r[col].split(";"))
            q = sum(hit(r) and r["suite"] == "Quantus" for r in cons)
            o = sum(hit(r) and r["suite"] == "OpenXAI" for r in cons)
            name = d[c][0] if c in d else "No category (cross-instance comparison)"
            f = lambda x: str(x)
            rows.append([axis if first else "", c, name, f(q), f(o), f(q + o)])
            first = False
    return rows, [12, 8, 44, 12, 12, 12]


STATIC_WIDTHS = {"axes": [9, 6, 24, 51, 10], "scope": [8, 46, 46],
                 "questions": [10, 6, 74, 10], "benchmark": [16, 9, 10, 10, 55], "checklist": [20, 80]}


# --------------------------------------------------------------------------- figures
def make_figures(cons):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Patch
    plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 7.5})
    FIG.mkdir(parents=True, exist_ok=True)
    fill = {"R": "#1757ac", "M": "#519ced", "K": "#b6d5f8"}
    ink = {"R": "white", "M": "black", "K": "black"}
    ct = {col: Counter(c for r in cons for c in r[col].split(";"))
          for col in ("target", "evidence", "property", "context")}

    axes_def = [("Evaluation target", TARGETS, "target"), ("Evidence source", EVIDENCE, "evidence"),
                ("Quality property", PROPERTIES, "property"), ("Task context", CONTEXTS, "context")]
    import textwrap
    fig, ax = plt.subplots(figsize=(6.4, 6.0), dpi=300)
    ax.set_xlim(0, 4); ax.set_ylim(-1.2, 14.6); ax.axis("off")
    for x, (title, d, col) in enumerate(axes_def):
        ax.text(x + 0.45, 14.2, title, ha="center", va="center", fontweight="bold", fontsize=8)
        for y, (code, (name, origin)) in enumerate(d.items()):
            yy = 13.3 - y
            n = ct[col][code] if col else None
            empty = col is not None and n == 0
            ax.add_patch(FancyBboxPatch((x + 0.02, yy - 0.45), 0.72, 0.90,
                         boxstyle="round,pad=0,rounding_size=0.05",
                         fc=fill[origin] if not empty else "white",
                         ec="#555555" if empty else fill[origin],
                         ls=(0, (3, 2)) if empty else "-", lw=0.8))
            label = code + "  " + "\n".join(textwrap.wrap(name, 17, break_long_words=False))
            ax.text(x + 0.05, yy, label, ha="left", va="center", fontsize=5.1, linespacing=1.0,
                    color=ink[origin] if not empty else "#333333")
            if col:
                ax.text(x + 0.88, yy, "–" if empty else str(n), ha="right", va="center",
                        fontsize=7.5, color="#111111", fontweight="normal" if empty else "bold")
    handles = [Patch(fc=fill["R"], ec=fill["R"], label="R: first axis lists of the review"),
               Patch(fc=fill["M"], ec=fill["M"], label="M: review matrix"),
               Patch(fc=fill["K"], ec=fill["K"], label="K: added while coding the toolkits"),
               Patch(fc="white", ec="#555555", ls="--", label="no construct")]
    ax.legend(handles=handles, loc="lower center", ncol=2, fontsize=6.4, frameon=False,
              bbox_to_anchor=(0.5, -0.02), handlelength=1.4, columnspacing=1.5)
    fig.savefig(FIG / "fig_taxonomy.png", bbox_inches="tight"); plt.close(fig)

    rows = list(TARGETS)
    cols = list(EVIDENCE)
    grid = [[sum(r["target"] == t and ((c == "?" and r["evidence"].endswith("?")) or r["evidence"] == c)
                 for r in cons) for c in cols] for t in rows]
    vmax = max(max(g) for g in grid)
    ramp = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
    fig, ax = plt.subplots(figsize=(5.6, 3.6), dpi=300)
    for i, t in enumerate(rows):
        for j, c in enumerate(cols):
            v = grid[i][j]
            ax.add_patch(plt.Rectangle((j, len(rows) - 1 - i), 1, 1, fc="white", ec="#dddddd", lw=0.5))
            if v:
                k = min(len(ramp) - 1, int(round((v / vmax) * (len(ramp) - 1))))
                ax.add_patch(plt.Rectangle((j + 0.04, len(rows) - 1 - i + 0.04), 0.92, 0.92,
                                           fc=ramp[k], ec="white", lw=1))
                ax.text(j + 0.5, len(rows) - 0.5 - i, str(v), ha="center", va="center",
                        fontsize=7.5, color="white" if k >= 3 else "black")
    ax.set_xlim(0, len(cols)); ax.set_ylim(0, len(rows))
    ax.set_xticks([j + 0.5 for j in range(len(cols))])
    ax.set_xticklabels(cols, fontsize=7)
    ax.set_yticks([len(rows) - 0.5 - i for i in range(len(rows))])
    ax.set_yticklabels([f"{t} {TARGETS[t][0]}" for t in rows], fontsize=6.8)
    ax.xaxis.tick_top()
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xlabel("Evidence source (codes as in Table 1)", fontsize=7)
    fig.savefig(FIG / "fig_heatmap.png", bbox_inches="tight"); plt.close(fig)
    return {"taxonomy": (FIG / "fig_taxonomy.png", 15.5), "heatmap": (FIG / "fig_heatmap.png", 13.0)}


# --------------------------------------------------------------------------- docx
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def runs_xml(text, sz=20, base=""):
    """Inline markup: {{PENDING: ...}} highlighted, **bold**, *italic*."""
    out = []
    for part in re.split(r"(\{\{.*?\}\}|\*\*.+?\*\*|\*[^*]+?\*)", text):
        if not part:
            continue
        rpr = base
        if part.startswith("{{"):
            part = "[" + part[2:-2].strip() + "]"
            rpr += '<w:highlight w:val="yellow"/>'
        elif part.startswith("**"):
            part = part[2:-2]; rpr += "<w:b/><w:bCs/>"
        elif part.startswith("*"):
            part = part[1:-1]; rpr += "<w:i/><w:iCs/>"
        if "\t" in part:
            segs = part.split("\t")
            inner = '<w:tab/>'.join(f'<w:t xml:space="preserve">{esc(s)}</w:t>' for s in segs)
        else:
            inner = f'<w:t xml:space="preserve">{esc(part)}</w:t>'
        out.append(f'<w:r><w:rPr>{rpr}<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr>{inner}</w:r>')
    return "".join(out)


def build_docx(meta, blocks, V, citer, refs, figs, labels, tables):
    import docx
    from docx.oxml import parse_xml
    from docx.shared import Cm
    d = docx.Document(str(BASE_DOCX))
    body = d.element.body
    kids = list(body)
    sect = kids[-1]
    for k in kids[:-1]:
        body.remove(k)

    def add(xml):
        el = parse_xml(xml) if isinstance(xml, str) else xml
        sect.addprevious(el)
        return el

    def P(ppr, runs):
        return add(f"<w:p {NS}><w:pPr><w:widowControl w:val=\"0\"/>{ppr}</w:pPr>{runs}</w:p>")
    blank_c = '<w:jc w:val="center"/>'
    R = lambda t: resolve_text(t, V, citer, labels)

    P(blank_c, "")
    for t in (meta["title"], meta["titletr"]):
        P('<w:jc w:val="center"/><w:outlineLvl w:val="0"/>', runs_xml(t, 28, "<w:b/><w:bCs/>"))
    P(blank_c, "")  # no author block: double-blind review, see build_title_page
    ab_ppr = '<w:ind w:left="284" w:right="283"/><w:jc w:val="both"/>'
    P(ab_ppr, runs_xml("Abstract", 20, "<w:b/><w:bCs/>"))
    P(ab_ppr, "")
    P(ab_ppr, runs_xml(R(meta["abstract"]), 20))
    P(ab_ppr, "")
    P(ab_ppr, runs_xml("Keywords: ", 20, "<w:b/><w:bCs/><w:i/>") + runs_xml(meta["keywords"], 20, "<w:i/>"))
    P('<w:jc w:val="both"/>', "")

    head = lambda lvl: (f'<w:keepNext/><w:spacing w:after="60"/><w:jc w:val="both"/>'
                        f'<w:outlineLvl w:val="{lvl}"/>')
    tcount = fcount = 0
    for kind, val in blocks:
        if kind in ("h1", "h_un"):
            P('<w:jc w:val="both"/>', "")
            P(head(0), runs_xml(val, 20, "<w:b/><w:bCs/>"))
        elif kind == "h2":
            P('<w:jc w:val="both"/>', "")
            P(head(1), runs_xml(val, 20, "<w:b/><w:bCs/>"))
        elif kind == "p":
            P('<w:ind w:firstLine="284"/><w:jc w:val="both"/>', runs_xml(R(val), 20))
        elif kind == "li":
            P('<w:spacing w:before="20" w:after="20"/><w:ind w:left="568" w:hanging="284"/>'
              '<w:jc w:val="both"/>', runs_xml("•\t" + R(val), 20))
        elif kind == "table":
            ident, cap, rows = val
            tcount += 1
            P('<w:keepNext/><w:keepLines/><w:spacing w:before="120" w:after="60"/>'
              '<w:ind w:right="284"/><w:jc w:val="both"/>',
              runs_xml(f"Table {tcount}. ", 20, "<w:b/><w:bCs/>") + runs_xml(R(cap), 20, "<w:i/>"))
            rows, widths = tables[ident]
            add(table_xml(rows, widths, R))
            P('<w:jc w:val="both"/>', "")
        elif kind == "figure":
            ident, cap, _ = val
            fcount += 1
            path, wcm = figs[ident]
            p = d.add_paragraph()
            p._p.getparent().remove(p._p)
            p.paragraph_format.keep_with_next = True
            p.alignment = 1
            p.add_run().add_picture(str(path), width=Cm(wcm))
            sect.addprevious(p._p)
            P('<w:spacing w:before="60" w:after="120"/><w:jc w:val="both"/>',
              runs_xml(f"Figure {fcount}. ", 20, "<w:b/><w:bCs/>") + runs_xml(R(cap), 20, "<w:i/>"))
        elif kind == "nomgroup":
            P('<w:spacing w:before="60"/>', runs_xml(val, 18, "<w:i/>"))
        elif kind == "nom":
            P('<w:tabs><w:tab w:val="left" w:pos="1701"/></w:tabs><w:ind w:left="1701" w:hanging="1701"/>',
              runs_xml(f"{val[0]}\t{val[1]}", 18))
    P('<w:jc w:val="both"/>', "")
    P(head(0), runs_xml("References", 20, "<w:b/><w:bCs/>"))
    for n, key in enumerate(citer.order, 1):
        P('<w:spacing w:after="60"/><w:ind w:left="567" w:hanging="426"/>',
          runs_xml(f"[{n}]\t" + format_ref(refs[key]), 18))

    # Drop relationships of Paper E's body (images, links) that nothing refers to now.
    used = set(re.findall(r'r:(?:embed|id)="(rId\d+)"', d.element.xml))
    part = d.part
    for rid, rel in list(part.rels.items()):
        if rid not in used and (rel.reltype.endswith("/image") or rel.reltype.endswith("/hyperlink")):
            del part.rels[rid]
    cp = d.core_properties
    cp.title, cp.subject, cp.keywords = meta["title"], "Manuscript draft", meta["keywords"]
    cp.author = cp.last_modified_by = cp.comments = ""
    blind_headers(d)
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / "paper_j_aair_manuscript.docx"
    d.save(str(out))
    check_blind(out)
    return out, tcount, fcount


IDENTITY = re.compile(r"herrera|v[áa]squez|herrero|uceda|jonna|jonathan|unade|universidad americana|"
                      r"0000-0002-7149|xai-eval-framework|doctoral", re.I)
W_T = "{%s}t" % W


def blind_headers(d):
    """Remove the author's name and e-mail from the headers and footers of the reference document."""
    for rel in d.part.rels.values():
        if not rel.reltype.endswith(("/header", "/footer")):
            continue
        for p in rel.target_part.element.iter("{%s}p" % W):
            ts = [t for t in p.iter(W_T) if next(t.iterancestors("{%s}p" % W)) is p]
            text = "".join(t.text or "" for t in ts)
            if not IDENTITY.search(text):
                continue
            new = re.sub(r"\S+@\S+", "withheld for review", text).replace("Herrera-Vásquez", "Author")
            ts[0].text = new
            for t in ts[1:]:
                t.text = ""


def check_blind(path):
    """Fail if the author can be identified outside the reference list."""
    import zipfile
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not name.endswith((".xml", ".rels")):
                continue
            x = z.read(name).decode("utf-8")
            text = re.sub(r"<[^>]+>", "", x)
            if name == "word/document.xml":
                text = text[:text.rindex("References[1]")]
                x = ""
            for s in (text, x):
                m = IDENTITY.search(s)
                if m:
                    fail(f"identity trace in {name}: {s[max(0, m.start() - 30):m.end() + 30]!r}")


def build_title_page(meta):
    import docx
    from docx.oxml import parse_xml
    d = docx.Document(str(BASE_DOCX))
    body = d.element.body
    kids = list(body)
    keep = [copy.deepcopy(kids[4]), copy.deepcopy(kids[6])]  # author and affiliation lines
    sect = kids[-1]
    for k in kids[:-1]:
        body.remove(k)

    def P(ppr, runs=""):
        sect.addprevious(parse_xml(f"<w:p {NS}><w:pPr>{ppr}</w:pPr>{runs}</w:p>"))
    centre, bold = '<w:jc w:val="center"/>', "<w:b/><w:bCs/>"
    P(centre)
    for t in (meta["title"], meta["titletr"]):
        P(centre, runs_xml(t, 28, bold))
    for el in keep:
        P(centre)
        sect.addprevious(el)
    for line in TITLE_SOURCE.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("%"):
            continue
        if line.startswith("# "):
            P('<w:keepNext/><w:spacing w:before="200" w:after="60"/>', runs_xml(line[2:], 20, bold))
        else:
            P('<w:jc w:val="both"/>', runs_xml(line, 20))
    used = set(re.findall(r'r:(?:embed|id)="(rId\d+)"', d.element.xml))
    for rid, rel in list(d.part.rels.items()):
        if rid not in used and rel.reltype.endswith(("/image", "/hyperlink")):
            del d.part.rels[rid]
    cp = d.core_properties
    cp.title, cp.subject, cp.keywords, cp.comments = meta["title"], "Title page", "", ""
    out = OUT / "paper_j_aair_title_page.docx"
    d.save(str(out))
    return out


def table_xml(rows, widths, R):
    total = 8787
    grid = "".join(f'<w:gridCol w:w="{int(total * w / sum(widths))}"/>' for w in widths)
    out = [f'<w:tbl {NS}><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:jc w:val="center"/>'
           '<w:tblBorders><w:top w:val="single" w:sz="12" w:space="0" w:color="auto"/>'
           '<w:bottom w:val="single" w:sz="12" w:space="0" w:color="auto"/></w:tblBorders>'
           '<w:tblLayout w:type="fixed"/>'
           '<w:tblCellMar><w:left w:w="57" w:type="dxa"/><w:right w:w="57" w:type="dxa"/></w:tblCellMar>'
           f'<w:tblLook w:val="04A0"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>']
    for i, row in enumerate(rows):
        tr = ['<w:tr><w:trPr><w:cantSplit/>' + ('<w:tblHeader/>' if i == 0 else '') +
              '<w:jc w:val="center"/></w:trPr>']
        for j, cell in enumerate(row):
            border = ('<w:tcBorders><w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
                      '</w:tcBorders>') if i == 0 else ""
            w = int(total * widths[j] / sum(widths))
            tr.append(f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{border}'
                      '<w:tcMar><w:top w:w="28" w:type="dxa"/><w:bottom w:w="28" w:type="dxa"/></w:tcMar>'
                      f'</w:tcPr><w:p><w:pPr><w:widowControl w:val="0"/></w:pPr>'
                      f'{runs_xml(R(cell), 16, "<w:b/><w:bCs/>" if i == 0 else "")}</w:p></w:tc>')
        tr.append("</w:tr>")
        out.append("".join(tr))
    out.append("</w:tbl>")
    return "".join(out)


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-pdf", action="store_true")
    args = ap.parse_args()
    V, cons, merged, raw = compute_values()
    meta, blocks = parse_source(SOURCE.read_text(encoding="utf-8"))
    refs = load_refs()
    citer = Citer(refs)

    labels, tables = {}, {}
    nt = nf = 0
    for kind, val in blocks:
        if kind == "table":
            nt += 1; labels[f"tbl:{val[0].replace('gen:', '')}"] = f"Table\u00a0{nt}"
        elif kind == "figure":
            nf += 1; labels[f"fig:{val[0]}"] = f"Figure\u00a0{nf}"
    for kind, val in blocks:
        if kind == "table":
            ident, cap, rows = val
            if ident == "gen:constructs":
                tables[ident] = gen_constructs(cons, merged)
            elif ident == "gen:coverage":
                tables[ident] = gen_coverage(cons)
            else:
                tables[ident] = (rows, STATIC_WIDTHS[ident])
    blocks = [(k, (v[0], v[1], v[2]) if k == "table" else v) for k, v in blocks]

    # Resolve once in reading order (citation numbers follow first appearance, abstract excluded).
    resolved_md = [f"# {meta['title']}", "", f"*{meta['titletr']}*", "",
                   "**Abstract.** " + resolve_text(meta["abstract"], V, citer, labels), "",
                   "**Keywords:** " + meta["keywords"], ""]
    if citer.order:
        fail("the abstract cites a reference")
    for kind, val in blocks:
        if kind == "h1" or kind == "h_un":
            resolved_md += ["", f"## {val}", ""]
        elif kind == "h2":
            resolved_md += ["", f"### {val}", ""]
        elif kind == "p":
            resolved_md += [resolve_text(val, V, citer, labels), ""]
        elif kind == "li":
            resolved_md += ["- " + resolve_text(val, V, citer, labels)]
        elif kind == "table":
            ident, cap, _ = val
            rows, _ = tables[ident]
            resolved_md += ["", f"**{labels['tbl:' + ident.replace('gen:', '')]}.** "
                            + resolve_text(cap, V, citer, labels), ""]
            resolved_md += ["| " + " | ".join(resolve_text(c, V, citer, labels) for c in r) + " |"
                            for r in rows[:1]]
            resolved_md += ["|" + "---|" * len(rows[0])]
            resolved_md += ["| " + " | ".join(resolve_text(c, V, citer, labels) for c in r) + " |"
                            for r in rows[1:]] + [""]
        elif kind == "figure":
            ident, cap, _ = val
            resolved_md += ["", f"![{labels['fig:' + ident]}](figures/fig_{ident}.png)", "",
                            f"**{labels['fig:' + ident]}.** " + resolve_text(cap, V, citer, labels), ""]
        elif kind == "nomgroup":
            resolved_md += ["", f"*{val}*", ""]
        elif kind == "nom":
            resolved_md += [f"- {val[0]}: {val[1]}"]
    order = list(citer.order)
    resolved_md += ["", "## References", ""] + [f"[{i}] {format_ref(refs[k])}"
                                                 for i, k in enumerate(order, 1)]

    # Checks.
    unused = set(refs) - set(order)
    if unused:
        fail(f"references never cited: {sorted(unused)}")
    if len(order) > 60:
        fail(f"{len(order)} references, AAIR allows 60")
    recent = sum(refs[k]["year"] >= 2024 for k in order)
    if recent / len(order) < 0.80:
        fail(f"only {recent}/{len(order)} references from 2024 or later")
    words = len(resolve_text(meta["abstract"], V, Citer(refs), labels).split())
    if words > 250:
        fail(f"abstract has {words} words")
    nkw = len([k for k in meta["keywords"].rstrip(".").split(";") if k.strip()])
    if not 3 <= nkw <= 6:
        fail(f"{nkw} keywords")
    if nt + nf > 10:
        fail(f"{nt + nf} figures and tables, AAIR allows 10")

    figs = make_figures(cons)
    HERE.joinpath("paper_j_aair_resolved.md").write_text(
        "<!-- GENERATED by scripts/build_paper_j_aair.py from paper_j_aair_source.md. Do not edit. -->\n"
        + "\n".join(resolved_md) + "\n", encoding="utf-8")
    citer2 = Citer(refs)
    out, tc, fc = build_docx(meta, blocks, V, citer2, refs, figs, labels, tables)
    title_page = build_title_page(meta)
    if citer2.order != order:
        fail("citation order differs between the Markdown and the Word builds")

    GEN.mkdir(parents=True, exist_ok=True)
    lines = ["# GENERATED by scripts/build_paper_j_aair.py. Every value printed in the Paper J",
             "# manuscript, with its source. Not yet registered in pub/claim_registry.toml (shared",
             "# path: registration goes through a pubs/* branch once the coding is checked).", ""]
    src = SOURCE.read_text(encoding="utf-8")
    for k, (v, s, how) in V.items():
        if f"<<{k}>>" in src:
            lines += ["[[claim]]", f'id = "paper_j.{k}"', f'value = "{v}"', f'source = "{s}"',
                      f'derivation = "{how}"', ""]
    GEN.joinpath("claims_paper_j.toml").write_text("\n".join(lines), encoding="utf-8")

    pages = None
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice and not args.no_pdf:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(OUT), str(out), str(title_page)],
                       check=True, capture_output=True, timeout=300)
        info = subprocess.run(["pdfinfo", str(OUT / "paper_j_aair_manuscript.pdf")],
                              capture_output=True, text=True).stdout
        pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
        if pages > 15:
            fail(f"{pages} pages, AAIR allows 15")
    print(f"OK: {out.relative_to(ROOT)}; {len(order)} references ({recent} from 2024 or later, "
          f"{100 * recent / len(order):.0f}%); abstract {words} words; {nkw} keywords; "
          f"{tc} tables + {fc} figures; pages {pages if pages else 'not counted'}")


if __name__ == "__main__":
    main()
