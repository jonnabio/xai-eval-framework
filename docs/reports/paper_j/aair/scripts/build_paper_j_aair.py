#!/usr/bin/env python3
"""Paper J in the layout of Advances in Artificial Intelligence Research (AAIR).

    python docs/reports/paper_j/aair/scripts/build_paper_j_aair.py [--no-pdf]

Reads paper_j_aair_source.md, references.toml and ../inventory/*.csv and writes:

    paper_j_aair_resolved.md              the text with every count resolved (generated)
    generated/claims_paper_j.toml         every number printed in the manuscript, with its source
    figures/fig_taxonomy.png, fig_heatmap.png
    submission/paper_j_aair_manuscript.docx           with the author's name and details
    submission/paper_j_aair_manuscript_blinded.docx   the same text without them, for double-blind review
    submission/paper_j_aair_title_page.docx   author details, from title_page_source.md
    submission/paper_j_aair_manuscript.pdf (LibreOffice, for checking the page count; local)

Layout: built on the journal's template file itself (page set-up, styles, headers, footers), with the
paragraph and table formats of its sample text. The build stops if the file is missing or changed.

Checks (the build fails on any): no unresolved placeholder, citation or cross-reference; every
reference cited; at most 60 references and at least 80% dated 2024 or later; abstract at most 220
words (the template asks for about 200); 3 to 6 keywords; at most 10 figures and tables; at most 15 pages when LibreOffice is found;
no trace of the author in the blinded copy outside the reference list (text, headers, footers, properties).
"""
from __future__ import annotations

import argparse
import itertools
import statistics
import csv
import hashlib
import re
import shutil
import subprocess
import sys
import tomllib
import zipfile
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
# The journal's template, https://dergipark.org.tr/tr/download/journal-file/18038 (local, not redistributed).
TEMPLATE = ROOT / "docs/reports/paper_e/aair_journal/journal_files/manuscript_template.docx"
TEMPLATE_SHA = "d7a37b1b584e911d53c2352f6bd07292db14ab2c2ebadc5733c318b49e0076bd"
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
def faithfulness_example():
    """The worked example of the Introduction: one model, two explanations, three operations.

    f = 10 max(income, savings) + 3 (no late payments); all features 1, removal sets 0.
    Returns the output fall when the top-ranked feature is removed and the Pearson correlation of
    summed attributions with output changes over all non-empty subsets, for A and for B.
    """
    def f(removed):
        a, b, c = (0 if i in removed else 1 for i in range(3))
        return 10 * max(a, b) + 3 * c

    def drop(removed):
        return f(()) - f(removed)
    a, b = [0.0] * 3, (1, 1, 3)
    orders = list(itertools.permutations(range(3)))
    for order in orders:  # exact Shapley values: mean marginal contribution
        for k, i in enumerate(order):
            a[i] += (f(order[k + 1:]) - f(order[k:])) / len(orders)
    if any(abs(x - y) > 1e-9 for x, y in zip(a, (5, 5, 3))):
        fail(f"the Shapley values of the example are {a}")
    a = (5, 5, 3)
    subsets = [s for k in (1, 2, 3) for s in itertools.combinations(range(3), k)]
    res = {}
    for name, e in (("a", a), ("b", b)):
        order = sorted(range(3), key=lambda i: -e[i])
        r = statistics.correlation([sum(e[i] for i in s) for s in subsets], [drop(s) for s in subsets])
        res[name] = (drop(order[:1]), r, len(set(order[:2]) & {0, 1}))
    if not (res["a"][0] == 0 < res["b"][0] and res["a"][1] > res["b"][1] and res["a"][2] > res["b"][2]):
        fail("the example of the Introduction no longer gives the verdicts the text states")
    return a, b, res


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
    put("o_T6", sum((r["suite"], r["target"]) == ("OpenXAI", "T6") for r in cons), src_coded,
        "OpenXAI constructs, target T6")
    put("o_T4", NUMBER_WORDS[sum((r["suite"], r["target"]) == ("OpenXAI", "T4") for r in cons)], src_coded,
        "OpenXAI constructs, target T4")
    ex_a, ex_b, ex = faithfulness_example()
    src_ex = "docs/reports/paper_j/aair/scripts/build_paper_j_aair.py"
    put("ex_expl_a", "({}, {}, {})".format(*ex_a), src_ex, "faithfulness_example: exact Shapley values")
    put("ex_expl_b", "({}, {}, {})".format(*ex_b), src_ex, "faithfulness_example: explanation B")
    put("ex_drop_b", ex["b"][0], src_ex, "faithfulness_example: output fall, top feature of B removed")
    put("ex_corr_a", f"{ex['a'][1]:.2f}", src_ex, "faithfulness_example: correlation, A")
    put("ex_corr_b", f"{ex['b'][1]:.2f}", src_ex, "faithfulness_example: correlation, B")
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
def parse_source(text: str, blind: bool):
    keep, drop = ("blind", "named") if blind else ("named", "blind")
    text = "\n".join(l for l in text.splitlines() if not l.startswith("%"))
    text = re.sub(rf"\[\[{drop}:.*?\]\]", "", text, flags=re.S)
    text = re.sub(rf"\[\[{keep}:(.*?)\]\]", r"\1", text, flags=re.S)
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


def format_ref(r, italic=False):
    """Template form: Surname AB. “Title”, *Journal* 11(2) (2008) 123–131; doi: 10.xxx.

    Plain: one string. With italic=True: the text up to "doi: " and the DOI, which Word prints as a
    link to https://doi.org/<DOI>.
    """
    au = [a.strip() for a in r["authors"].split(",")]
    authors = ", ".join(au[:6]) + (", et al." if len(au) > 6 else "")
    t = f"“{r['title']}”"
    vol = r.get("volume", "")
    iss = f"({r['issue']})" if r.get("issue") else ""
    pages = f" {r['pages']}" if r.get("pages") else ""
    y = r["year"]
    if r["kind"] == "journal":
        venue = f"*{r['venue']}*" if italic else r["venue"]
        body = f"{t}, {venue}" + (f" {vol}{iss}" if vol or iss else "") + f" ({y}){pages}"
    elif r["kind"] in ("proc", "chapter"):
        body = f"{t}, In: {r['venue']}, ({y}){pages}"
    else:
        body = f"{t}, {r['venue']} ({y})"
    # "et al." already ends in a full stop
    text = f"{authors.removesuffix(chr(46))}. {body}"
    if not r.get("doi"):
        text += f". Available: {r['url']}."
        return (text, None) if italic else text
    return (text + "; doi: ", r["doi"]) if italic else text + f"; doi: https://doi.org/{r['doi']}."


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
                       ",".join(f"[{n}]" for n in ns[i:j + 1]))
            i = j + 1
        return ",".join(out)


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
        return f"**{labels[key]}**"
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
    """Two halves side by side: target and evidence, property and context."""
    halves = [[], []]
    for k, (axis, d, col) in enumerate((("Target", TARGETS, "target"), ("Evidence", EVIDENCE, "evidence"),
                                        ("Property", PROPERTIES, "property"), ("Context", CONTEXTS, "context"))):
        for i, c in enumerate(d):
            q, o = (sum(c in r[col].split(";") and r["suite"] == s for r in cons) for s in ("Quantus", "OpenXAI"))
            halves[k // 2].append([axis if i == 0 else "", c, d[c][0], str(q), str(o), str(q + o)])
    n = max(map(len, halves))
    for h in halves:
        h += [[""] * 6] * (n - len(h))
    head = ["Axis", "Code", "Category", "Q", "O", "n"]
    return [head * 2] + [a + b for a, b in zip(*halves)], [9, 6, 25, 3.5, 3, 3.5] + [9, 6, 25, 3.5, 3, 3.5]


STATIC_WIDTHS = {"axes": [9, 7.5, 26, 51, 6.5], "scope": [8, 46, 46],
                 "questions": [10, 6, 74, 10], "benchmark": [16, 9, 10, 10, 55], "checklist": [20, 80]}


# --------------------------------------------------------------------------- figures
def make_figures(cons):
    """Drawn at the printed size, in Times New Roman of 8 pt or more (template, section 2.3)."""
    import textwrap
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Patch
    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 8})
    FIG.mkdir(parents=True, exist_ok=True)
    cm = 1 / 2.54
    fill = {"R": "#1757ac", "M": "#519ced", "K": "#b6d5f8"}
    ink = {"R": "white", "M": "black", "K": "black"}
    ct = {col: Counter(c for r in cons for c in r[col].split(";"))
          for col in ("target", "evidence", "property", "context")}

    axes_def = [("Evaluation target", TARGETS, "target"), ("Evidence source", EVIDENCE, "evidence"),
                ("Quality property", PROPERTIES, "property"), ("Task context", CONTEXTS, "context")]
    w, h = 15.4, 14.6
    fig = plt.figure(figsize=(w * cm, h * cm), dpi=600)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    colw, boxw, rowh = w / 4, 3.05, 0.98
    for x, (title, d, col) in enumerate(axes_def):
        ax.text(x * colw + boxw / 2, h - 0.3, title, ha="center", va="center", fontweight="bold", fontsize=10)
        for y, (code, (name, origin)) in enumerate(d.items()):
            yy = h - 1.1 - y * rowh
            n = ct[col][code]
            ax.add_patch(FancyBboxPatch((x * colw + 0.05, yy - 0.44), boxw - 0.1, 0.88,
                         boxstyle="round,pad=0,rounding_size=0.08",
                         fc=fill[origin] if n else "white", ec=fill[origin] if n else "#555555",
                         ls="-" if n else (0, (3, 2)), lw=0.7))
            lines = textwrap.wrap(f"{code} {name}", 21, break_long_words=False)
            if len(lines) > 2:
                fail(f"figure label of {code} needs {len(lines)} lines")
            ax.text(x * colw + 0.14, yy, "\n".join(lines), ha="left", va="center", fontsize=8,
                    linespacing=1.0, color=ink[origin] if n else "#222222")
            ax.text(x * colw + boxw + 0.32, yy, str(n) if n else "–", ha="center", va="center",
                    fontsize=10, fontweight="bold" if n else "normal")
    handles = [Patch(fc=fill["R"], ec=fill["R"], label="R: first axis lists of the review"),
               Patch(fc=fill["M"], ec=fill["M"], label="M: review matrix"),
               Patch(fc=fill["K"], ec=fill["K"], label="K: added while coding the toolkits"),
               Patch(fc="white", ec="#555555", ls="--", label="No construct")]
    ax.legend(handles=handles, loc="lower center", ncol=4, fontsize=8, frameon=False,
              bbox_to_anchor=(0.5, 0.0), handlelength=1.3, columnspacing=1.2, borderpad=0)
    fig.savefig(FIG / "fig_taxonomy.png"); plt.close(fig)

    rows, cols = list(TARGETS), list(EVIDENCE)
    grid = [[sum(r["target"] == t and r["evidence"] == c for r in cons) for c in cols] for t in rows]
    vmax = max(max(g) for g in grid)
    ramp = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
    w2, h2 = 13.0, 7.0
    fig = plt.figure(figsize=(w2 * cm, h2 * cm), dpi=600)
    ax = fig.add_axes((0.37, 0.02, 0.62, 0.84))
    for i, t in enumerate(rows):
        for j, c in enumerate(cols):
            v, yy = grid[i][j], len(rows) - 1 - i
            ax.add_patch(plt.Rectangle((j, yy), 1, 1, fc="white", ec="#cccccc", lw=0.5))
            if v:
                k = min(len(ramp) - 1, int(round((v / vmax) * (len(ramp) - 1))))
                ax.add_patch(plt.Rectangle((j + 0.04, yy + 0.04), 0.92, 0.92, fc=ramp[k], ec="white", lw=1))
                ax.text(j + 0.5, yy + 0.47, str(v), ha="center", va="center", fontsize=9,
                        color="white" if k >= 3 else "black")
    ax.set_xlim(0, len(cols)); ax.set_ylim(0, len(rows))
    ax.set_xticks([j + 0.5 for j in range(len(cols))], cols, fontsize=9)
    ax.set_yticks([len(rows) - 0.5 - i for i in range(len(rows))],
                  [f"{t} {TARGETS[t][0]}" for t in rows], fontsize=9)
    ax.xaxis.tick_top(); ax.xaxis.set_label_position("top")
    ax.set_xlabel("Evidence source", fontsize=9)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.savefig(FIG / "fig_heatmap.png"); plt.close(fig)
    return {"taxonomy": (FIG / "fig_taxonomy.png", w), "heatmap": (FIG / "fig_heatmap.png", w2)}


# --------------------------------------------------------------------------- docx
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
W_T = "{%s}t" % W
BOLD = "<w:b/><w:bCs/>"
# Paragraph formats copied from the template's own paragraphs.
CENTRE = '<w:jc w:val="center"/>'
BOTH = '<w:jc w:val="both"/>'
ABSTRACT = '<w:ind w:left="284" w:right="283"/><w:jc w:val="both"/>'
HEADING = '<w:keepNext/><w:spacing w:after="60"/><w:outlineLvl w:val="{}"/>'
BODY = '<w:ind w:firstLine="284"/><w:jc w:val="both"/>'
NOMEN = '<w:tabs><w:tab w:val="left" w:pos="1134"/></w:tabs><w:ind w:left="1134" w:hanging="1134"/>'
REFERENCE = '<w:spacing w:after="60"/><w:ind w:left="567" w:hanging="426"/><w:jc w:val="both"/>'
STAR = '<w:r><w:rPr><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr><w:t>*</w:t></w:r>'
TEXT_WIDTH_PT = 8787 / 20


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def curly(t):
    t = re.sub(r'(^|[\s(\[*])"', r"\1“", t).replace('"', "”")
    return re.sub(r"(^|[\s(\[*])'(?!\d)", r"\1‘", t).replace("'", "’")


def runs_xml(text, sz=20, base=""):
    """Inline markup: {{PENDING: ...}} highlighted, **bold**, *italic*."""
    out = []
    for part in re.split(r"(\{\{.*?\}\}|\*\*.+?\*\*|\*[^*]+?\*)", curly(text)):
        if not part:
            continue
        rpr = base
        if part.startswith("{{"):
            part = "[" + part[2:-2].strip() + "]"
            rpr += '<w:highlight w:val="yellow"/>'
        elif part.startswith("**"):
            part = part[2:-2]; rpr = BOLD  # bold is upright, as "Table 1" in the template
        elif part.startswith("*"):
            part = part[1:-1]; rpr += "<w:i/><w:iCs/>"
        inner = "<w:tab/>".join(f'<w:t xml:space="preserve">{esc(s)}</w:t>' for s in part.split("\t"))
        out.append(f'<w:r><w:rPr>{rpr}<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr>{inner}</w:r>')
    return "".join(out)


def open_template():
    """The journal's file, emptied. Its page set-up, styles, headers and footers are kept."""
    import docx
    if not TEMPLATE.exists():
        fail(f"{TEMPLATE} not found: download it from https://dergipark.org.tr/tr/download/journal-file/18038")
    if hashlib.sha256(TEMPLATE.read_bytes()).hexdigest() != TEMPLATE_SHA:
        fail("the template differs from the version of 2026-12-28: compare the layout before building")
    d = docx.Document(str(TEMPLATE))
    body = d.element.body
    for k in list(body)[:-1]:
        body.remove(k)
    return d, body[-1]


def writer(sect):
    from docx.oxml import parse_xml

    def P(ppr, runs="", sz=20):
        """One paragraph; its mark has the text's size, so blank lines and cells are not taller."""
        sect.addprevious(parse_xml(
            f'<w:p {NS}><w:pPr><w:widowControl w:val="0"/>{ppr}<w:rPr><w:sz w:val="{sz}"/>'
            f'<w:szCs w:val="{sz}"/></w:rPr></w:pPr>{runs}</w:p>'))
    return P


def fill_running_parts(d, surname, email):
    """Template headers and footers: fill in name and e-mail, drop the grey instructions.

    The running head sits in a control bound to the document title, which would replace
    "Surname et al. / AAIR vol (20yy) p-p" by the title: the control is unwrapped.
    """
    q = lambda t: "{%s}%s" % (W, t)
    for rel in d.part.rels.values():
        if not rel.reltype.endswith(("/header", "/footer")):
            continue
        root = rel.target_part.element
        for sdt in list(root.iter(q("sdt"))):
            for el in list(sdt.find(q("sdtContent"))):
                sdt.addprevious(el)
            sdt.getparent().remove(sdt)
        for r in list(root.iter(q("r"))):
            c = r.find(q("rPr") + "/" + q("color"))
            if c is not None and c.get(q("val")) in ("808080", "A6A6A6", "BFBFBF"):
                for x in r.findall(q("t")):  # the text only: one of these runs holds the header's tab
                    r.remove(x)
        for p in root.iter(q("p")):
            ts = [t for t in p.iter(W_T) if next(t.iterancestors(q("p"))) is p]
            text = "".join(t.text or "" for t in ts)
            if text.startswith("Surname et al."):
                new = text.replace("Surname et al.", surname)
            elif "abc@xyz.com" in text:
                i = next(i for i, t in enumerate(ts) if "abc" in (t.text or ""))
                ts, new = ts[i:], " " + email
            else:
                continue
            ts[0].text = new
            ts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            for t in ts[1:]:
                t.text = ""


def drop_unused_rels(d):
    used = set(re.findall(r'r:(?:embed|id)="(rId\d+)"', d.element.xml))
    for rid, rel in list(d.part.rels.items()):
        if rid not in used and rel.reltype.endswith(("/image", "/hyperlink", "/oleObject")):
            del d.part.rels[rid]


def one_line(label, caption):
    """Whether a caption fits one line: the template centres those and justifies longer ones."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    plain = re.sub(r"\*", "", caption)
    width = sum(TextPath((0, 0), t, size=10, prop=FontProperties(family="Times New Roman", **k))
                .get_extents().width for t, k in ((label, {"weight": "bold"}), (plain, {"style": "italic"})))
    return width < TEXT_WIDTH_PT * 0.97


def author_details():
    src = TITLE_SOURCE.read_text(encoding="utf-8").splitlines()
    return {l[1:l.index(":")]: l[l.index(":") + 1:].strip() for l in src if l.startswith("@")}


def build_docx(meta, blocks, V, citer, refs, figs, labels, tables, blind):
    from docx.oxml import parse_xml
    from docx.shared import Cm
    d, sect = open_template()
    P = writer(sect)
    R = lambda t: resolve_text(t, V, citer, labels)
    sup = lambda t, sz: (f'<w:r><w:rPr><w:sz w:val="{sz}"/><w:vertAlign w:val="superscript"/></w:rPr>'
                         f"<w:t>{t}</w:t></w:r>")

    at = author_details()
    P(CENTRE, sz=28)
    for t in (meta["title"], meta["titletr"]):
        P(CENTRE + '<w:outlineLvl w:val="0"/>', runs_xml(t, 28, BOLD), 28)
    P(CENTRE)
    P(CENTRE, runs_xml(("Author name withheld for review" if blind else at["author"]) + " ", 22) + sup("1,", 22) + STAR, 22)
    P(CENTRE)
    P(CENTRE, sup("1", 18) + runs_xml(
        " Author affiliation withheld for review; ORCID withheld for review" if blind else
        f" {at['affiliation']}; {at['email']}; {at['orcid']}", 18), 18)
    P(CENTRE)
    P(ABSTRACT, runs_xml("Abstract", 20, BOLD))
    P(ABSTRACT)
    P(ABSTRACT, runs_xml(R(meta["abstract"])))
    P(ABSTRACT)
    P(ABSTRACT, runs_xml("Keywords: ", 20, BOLD + "<w:i/>") + runs_xml(meta["keywords"], 20, "<w:i/>"))

    tcount = fcount = 0
    prev, numbered = None, True
    for kind, val in blocks:
        if kind in ("h1", "h_un"):
            numbered = kind == "h1"
            P(BOTH)
            P(HEADING.format(0), runs_xml(val, 20, BOLD))
        elif kind == "h2":
            if prev != "h1":  # no blank line between a heading and its first subheading
                P(BOTH)
            P(HEADING.format(1), runs_xml(val, 20, BOLD))
        elif kind == "p":
            P(BODY if numbered else BOTH, runs_xml(R(val)))
        elif kind == "li":
            P('<w:ind w:left="568" w:hanging="284"/>' + BOTH, runs_xml("•\t" + R(val)))
        elif kind in ("table", "figure"):
            ident, cap, _ = val
            cap = R(cap)
            if kind == "table":
                tcount += 1
                label = f"Table {tcount}. "
                P(BOTH)
                P('<w:keepNext/><w:keepLines/><w:spacing w:after="60"/>'
                  + (CENTRE if one_line(label, cap) else BOTH),
                  runs_xml(label, 20, BOLD) + runs_xml(cap, 20, "<w:i/>"))
                sect.addprevious(parse_xml(table_xml(*tables[ident], R)))
            else:
                fcount += 1
                label = f"Figure {fcount}. "
                path, wcm = figs[ident]
                P(BOTH)
                p = d.add_paragraph()
                p._p.getparent().remove(p._p)
                p.paragraph_format.keep_with_next = True
                p.alignment = 1
                p.add_run().add_picture(str(path), width=Cm(wcm))
                sect.addprevious(p._p)
                P('<w:spacing w:before="60"/>' + (CENTRE if one_line(label, cap) else BOTH),
                  runs_xml(label, 20, BOLD) + runs_xml(cap, 20, "<w:i/>"))
        elif kind == "nomgroup":
            P("", runs_xml(val, 18, "<w:i/>"), 18)
        elif kind == "nom":
            P(NOMEN, runs_xml(f"{val[0]}\t{val[1]}", 18), 18)
        if prev in ("table", "figure") and kind in ("p", "li"):
            # blank line between a table or figure and the text that follows it
            last = sect.getprevious()
            P(BOTH)
            last.addprevious(sect.getprevious())
        prev = kind
    P(BOTH)
    P(HEADING.format(0), runs_xml("References", 20, BOLD))
    for n, key in enumerate(citer.order, 1):
        text, doi = format_ref(refs[key], italic=True)
        link = ""
        if doi:
            rid = d.part.relate_to(f"https://doi.org/{doi}", HYPERLINK, is_external=True)
            link = f'<w:hyperlink r:id="{rid}" w:history="1">{runs_xml(doi, 18)}</w:hyperlink>' + runs_xml(".", 18)
        P(REFERENCE, runs_xml(f"[{n}]\t{text}", 18) + link, 18)

    if blind:
        fill_running_parts(d, "Author", "withheld for review")
    else:
        fill_running_parts(d, at["surname"], at["email"])
    drop_unused_rels(d)
    cp = d.core_properties
    cp.title, cp.subject, cp.keywords = meta["title"], "", meta["keywords"]
    cp.author = cp.last_modified_by = "" if blind else "Jonathan Herrera-Vásquez"
    cp.comments = ""
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / ("paper_j_aair_manuscript_blinded.docx" if blind else "paper_j_aair_manuscript.docx")
    d.save(str(out))
    if blind:
        check_blind(out)
    return out, tcount, fcount


HYPERLINK = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"
IDENTITY = re.compile(r"herrera|v[áa]squez|herrero|uceda|jonna|jonathan|unade|universidad americana|"
                      r"0000-0002-7149|xai-eval-framework|zenodo\.25737870|doctoral", re.I)


def check_blind(path):
    """Fail if the author can be identified outside the reference list."""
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
    d, sect = open_template()
    P = writer(sect)
    sup = lambda t, sz: (f'<w:r><w:rPr><w:sz w:val="{sz}"/><w:vertAlign w:val="superscript"/></w:rPr>'
                         f"<w:t>{t}</w:t></w:r>")
    src = [l for l in TITLE_SOURCE.read_text(encoding="utf-8").splitlines() if l.strip() and l[0] != "%"]
    at = author_details()
    P(CENTRE, sz=28)
    for t in (meta["title"], meta["titletr"]):
        P(CENTRE, runs_xml(t, 28, BOLD), 28)
    P(CENTRE)
    P(CENTRE, runs_xml(at["author"] + " ", 22) + sup("1,", 22) + STAR, 22)
    P(CENTRE)
    P(CENTRE, sup("1", 18) + runs_xml(f" {at['affiliation']}; {at['email']}; {at['orcid']}", 18), 18)
    for line in src:
        if line.startswith("@"):
            continue
        if line.startswith("# "):
            P(BOTH)
            P(HEADING.format(0), runs_xml(line[2:], 20, BOLD))
        else:
            P(BOTH, runs_xml(line))
    fill_running_parts(d, at["surname"], at["email"])
    drop_unused_rels(d)
    cp = d.core_properties
    cp.title, cp.author, cp.last_modified_by = meta["title"], at["author"], at["author"]
    cp.subject, cp.keywords, cp.comments = "Title page", "", ""
    out = OUT / "paper_j_aair_title_page.docx"
    d.save(str(out))
    return out


def table_xml(rows, widths, R):
    """Template table: 8 pt, rules of 1.5 pt above and below, 0.5 pt under the header, no borders."""
    total = 8787
    ws = [int(total * w / sum(widths)) for w in widths]
    keep = len(rows) <= 8  # short tables stay on one page
    out = [f'<w:tbl {NS}><w:tblPr><w:tblW w:w="{sum(ws)}" w:type="dxa"/><w:jc w:val="center"/>'
           '<w:tblBorders><w:top w:val="single" w:sz="12" w:space="0" w:color="auto"/>'
           '<w:bottom w:val="single" w:sz="12" w:space="0" w:color="auto"/></w:tblBorders>'
           '<w:tblLayout w:type="fixed"/>'
           '<w:tblCellMar><w:left w:w="57" w:type="dxa"/><w:right w:w="57" w:type="dxa"/></w:tblCellMar>'
           f'<w:tblLook w:val="04A0"/></w:tblPr><w:tblGrid>{"".join(f"<w:gridCol w:w=%s/>" % chr(34).join(["", str(w), ""]) for w in ws)}</w:tblGrid>']
    for i, row in enumerate(rows):
        tr = ['<w:tr><w:trPr><w:cantSplit/><w:jc w:val="center"/>' + ('<w:tblHeader/>' if i == 0 else '') + '</w:trPr>']
        for j, cell in enumerate(row):
            border = ('<w:tcBorders><w:top w:val="single" w:sz="12" w:space="0" w:color="auto"/>'
                      '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/></w:tcBorders>') if i == 0 else ""
            kn = "<w:keepNext/>" if i == 0 or (keep and i < len(rows) - 1) else ""
            tr.append(f'<w:tc><w:tcPr><w:tcW w:w="{ws[j]}" w:type="dxa"/>{border}'
                      '<w:tcMar><w:top w:w="28" w:type="dxa"/><w:bottom w:w="28" w:type="dxa"/></w:tcMar></w:tcPr>'
                      f'<w:p><w:pPr>{kn}<w:widowControl w:val="0"/><w:rPr><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr></w:pPr>'
                      f'{runs_xml(R(cell), 16, BOLD if i == 0 else "")}</w:p></w:tc>')
        out.append("".join(tr) + "</w:tr>")
    return "".join(out) + "</w:tbl>"


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-pdf", action="store_true")
    args = ap.parse_args()
    V, cons, merged, raw = compute_values()
    meta, blocks = parse_source(SOURCE.read_text(encoding="utf-8"), blind=False)
    _, blind_blocks = parse_source(SOURCE.read_text(encoding="utf-8"), blind=True)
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
    if words > 220:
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
    citer2, citer3 = Citer(refs), Citer(refs)
    out, tc, fc = build_docx(meta, blocks, V, citer2, refs, figs, labels, tables, blind=False)
    blinded, *_ = build_docx(meta, blind_blocks, V, citer3, refs, figs, labels, tables, blind=True)
    title_page = build_title_page(meta)
    if citer2.order != order or citer3.order != order:
        fail("citation order differs between the Markdown and the Word builds")

    GEN.mkdir(parents=True, exist_ok=True)
    lines = ["# GENERATED by scripts/build_paper_j_aair.py. Every value printed in the Paper J",
             "# manuscript, with its source. The numeric ones are registered in pub/claim_registry.toml",
             "# by scripts/pubs/register_paper_j.py (run it again when a phrase with a number changes).", ""]
    src = SOURCE.read_text(encoding="utf-8")
    for k, (v, s, how) in V.items():
        if f"<<{k}>>" in src:
            lines += ["[[claim]]", f'id = "paper_j.{k}"', f'value = "{v}"', f'source = "{s}"',
                      f'derivation = "{how}"', ""]
    GEN.joinpath("claims_paper_j.toml").write_text("\n".join(lines), encoding="utf-8")

    pages = None
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice and not args.no_pdf:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(OUT), str(out), str(blinded), str(title_page)],
                       check=True, capture_output=True, timeout=300)
        pages = max(int(re.search(r"Pages:\s+(\d+)", subprocess.run(
            ["pdfinfo", str(p.with_suffix(".pdf"))], capture_output=True, text=True).stdout).group(1))
            for p in (out, blinded))
        if pages > 15:
            fail(f"{pages} pages, AAIR allows 15")
    print(f"OK: {out.relative_to(ROOT)}; {len(order)} references ({recent} from 2024 or later, "
          f"{100 * recent / len(order):.0f}%); abstract {words} words; {nkw} keywords; "
          f"{tc} tables + {fc} figures; pages {pages if pages else 'not counted'}")


if __name__ == "__main__":
    main()
