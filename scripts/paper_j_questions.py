#!/usr/bin/env python3
"""Paper J: derive the codes from the yes/no questions of CODEBOOK.md and compare them with the coding.

    python scripts/paper_j_questions.py

Reads inventory/questions/context.csv (axis 4, with a quote per construct), inventory/questions/answers.csv (for each construct, the numbers of ALL questions answered yes)
and inventory/suite_metrics_coded_checked.csv. The first yes gives the code. Writes
inventory/questions/mismatches.csv (against the reviewed first coding) and
inventory/suite_metrics_coded_final.csv, the coding given by the questions.
"""
import csv
from pathlib import Path

INV = Path(__file__).resolve().parents[1] / "docs/reports/paper_j/inventory"
TARGET = {1: "T9", 2: "T5", 3: "T10", 4: "T6", 5: "T7", 6: "T4", 7: "T8", 8: "T3", 9: "T2", 10: "T1", 11: "T1"}
EVIDENCE = {1: "E4", 2: "E6", 3: "E8", 4: "E3", 5: "E7", 6: "E2", 7: "E1", 8: "E9", 9: "E5"}
PROPERTY = {"T1": "P1", "T2": "P2", "T3": "P3", "T4": "P1", "T5": "P5", "T6": "P7", "T7": "P8"}
SCOPE = {"T1": "S1", "T2": "S4", "T3": "S5", "T4": "S2", "T5": "S6", "T6": "S3", "T7": "S7", "T8": "S8",
         "T9": "S9", "T10": "S10"}  # CODEBOOK.md, section 7


def read(p):
    return list(csv.DictReader(p.open(encoding="utf-8")))


def first(answers, table):
    yes = sorted(int(x) for x in answers.split(";") if x)
    return table[yes[0]] if yes else "FLAG"


def main():
    coded = {r["construct_id"]: r for r in read(INV / "suite_metrics_coded_checked.csv")
             if r["target"] and not r["same_construct_as"]}
    ans = {r["construct_id"]: r for r in read(INV / "questions/answers.csv")}
    ctx = {r["construct_id"]: r for r in read(INV / "questions/context.csv")}
    if set(ctx) != set(coded) or any(r["quote_check"] == "NOT FOUND" for r in ctx.values()):
        raise SystemExit("context.csv: missing construct or unverified quote")
    if set(coded) != set(ans):
        raise SystemExit(f"answers and constructs differ: {set(coded) ^ set(ans)}")
    out, final = [], {}
    for cid, a in ans.items():
        c = coded[cid]
        t = first(a["target_yes"], TARGET)
        got = {"target": t, "evidence": first(a["evidence_yes"], EVIDENCE),
               "property": a["axiom_property"] if t == "T8" else PROPERTY.get(t, "FLAG"),
               "model_access": a["access"]}
        final[cid] = {**got, "scope": SCOPE.get(t, "FLAG"), "context": ctx[cid]["context"]}
        out += [{"construct_id": cid, "metric": c["metric"], "field": k, "current": c[k], "by_questions": v,
                 "basis": a["basis"]} for k, v in got.items() if v != c[k]]
    with (INV / "questions/mismatches.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["construct_id", "metric", "field", "current", "by_questions", "basis"],
                           lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    rows = read(INV / "suite_metrics_coded_checked.csv")
    for r in rows:
        r["context"] = ""
        r.update(final.get(r["construct_id"], {}))
        del r["review_decision"], r["review_comment"]
    with (INV / "suite_metrics_coded_final.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(ans)} constructs, {len(out)} mismatches")
    for r in out:
        print(f"{r['construct_id']} {r['metric']}: {r['field']} {r['current']} -> {r['by_questions']}")


if __name__ == "__main__":
    main()
