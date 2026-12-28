#!/usr/bin/env python3
"""Paper J: derive the codes from the yes/no questions of CODEBOOK.md and compare them with the coding.

    python scripts/paper_j_questions.py

Reads inventory/questions/answers.csv (for each construct, the numbers of ALL questions answered yes)
and inventory/suite_metrics_coded_checked.csv. The first yes gives the code. Writes
inventory/questions/mismatches.csv. It changes no code.
"""
import csv
from pathlib import Path

INV = Path(__file__).resolve().parents[1] / "docs/reports/paper_j/inventory"
TARGET = {1: "T9", 2: "T5", 3: "T10", 4: "T6", 5: "T7", 6: "T8", 7: "T3", 8: "T2", 9: "T1", 10: "T4", 11: "T1"}
EVIDENCE = {1: "E4", 2: "E6", 3: "E8", 4: "E3", 5: "E7", 6: "E2", 7: "E1", 8: "E9", 9: "E5"}
PROPERTY = {"T1": "P1", "T2": "P2", "T3": "P3", "T4": "P1", "T5": "P5", "T6": "P7", "T7": "P8"}


def read(p):
    return list(csv.DictReader(p.open(encoding="utf-8")))


def first(answers, table):
    yes = sorted(int(x) for x in answers.split(";") if x)
    return table[yes[0]] if yes else "FLAG"


def main():
    coded = {r["construct_id"]: r for r in read(INV / "suite_metrics_coded_checked.csv")
             if r["target"] and not r["same_construct_as"]}
    ans = {r["construct_id"]: r for r in read(INV / "questions/answers.csv")}
    if set(coded) != set(ans):
        raise SystemExit(f"answers and constructs differ: {set(coded) ^ set(ans)}")
    out = []
    for cid, a in ans.items():
        c = coded[cid]
        t = first(a["target_yes"], TARGET)
        got = {"target": t, "evidence": first(a["evidence_yes"], EVIDENCE),
               "property": a["axiom_property"] if t == "T8" else PROPERTY.get(t, "FLAG"),
               "model_access": a["access"]}
        out += [{"construct_id": cid, "metric": c["metric"], "field": k, "current": c[k], "by_questions": v,
                 "basis": a["basis"]} for k, v in got.items() if v != c[k]]
    with (INV / "questions/mismatches.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["construct_id", "metric", "field", "current", "by_questions", "basis"],
                           lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    print(f"{len(ans)} constructs, {len(out)} mismatches")
    for r in out:
        print(f"{r['construct_id']} {r['metric']}: {r['field']} {r['current']} -> {r['by_questions']}")


if __name__ == "__main__":
    main()
