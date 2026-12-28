#!/usr/bin/env python3
"""Paper J: inventory of the metrics implemented in Quantus and OpenXAI.

Reads the sources without importing or running them (AST only), so no package
dependency is needed and nothing from the downloaded code executes.

  python -I scripts/paper_j_inventory.py --quantus-wheel quantus-0.6.0-py3-none-any.whl \
      --openxai-repo path/to/OpenXAI --out docs/reports/paper_j/inventory/suite_metrics_raw.csv

Output columns: suite, version, category, metric, source_file, summary, references.
"""
from __future__ import annotations

import argparse
import warnings
import ast
import csv
import hashlib
import re
import subprocess
import zipfile
from pathlib import Path

warnings.filterwarnings("ignore", category=SyntaxWarning)  # escape sequences in Quantus docstrings

QUANTUS_CATEGORIES = ["faithfulness", "robustness", "localisation", "complexity",
                      "randomisation", "axiomatic"]


def first_paragraph(doc: str | None) -> str:
    if not doc:
        return ""
    para = doc.strip().split("\n\n")[0]
    return " ".join(para.split())


def references(doc: str | None) -> str:
    if not doc or "References:" not in doc:
        return ""
    block = doc.split("References:", 1)[1].split("\n\n")[0]
    return " ".join(block.split())


def quantus_rows(wheel: Path) -> list[dict]:
    rows = []
    with zipfile.ZipFile(wheel) as zf:
        version = re.search(r"quantus-([\d.]+)-", wheel.name).group(1)
        for name in sorted(zf.namelist()):
            parts = name.split("/")
            if len(parts) != 4 or parts[:2] != ["quantus", "metrics"] or not name.endswith(".py"):
                continue
            category = parts[2]
            if category not in QUANTUS_CATEGORIES or parts[3] == "__init__.py":
                continue
            tree = ast.parse(zf.read(name).decode("utf-8"))
            for node in tree.body:
                if not isinstance(node, ast.ClassDef):
                    continue
                bases = [ast.unparse(b) for b in node.bases]
                if not any("Metric" in b for b in bases):
                    continue
                doc = ast.get_docstring(node)
                rows.append({"suite": "Quantus", "version": version, "category": category,
                             "metric": node.name, "source_file": name,
                             "summary": first_paragraph(doc), "references": references(doc)})
    return rows


def openxai_rows(repo: Path) -> list[dict]:
    commit = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True,
                            text=True, check=True).stdout.strip()
    tree = ast.parse((repo / "openxai" / "evaluator.py").read_text(encoding="utf-8"))
    groups: dict[str, list[str]] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, (ast.List, ast.Tuple)):
            target = ast.unparse(node.targets[0])
            if target.endswith("_metrics"):
                groups[target] = [ast.literal_eval(e) for e in node.value.elts]
    rows = []
    for group, names in groups.items():
        for metric in names:
            rows.append({"suite": "OpenXAI", "version": commit[:12], "category": group,
                         "metric": metric, "source_file": "openxai/evaluator.py",
                         "summary": "", "references": "Agarwal et al. (2022), OpenXAI"})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--quantus-wheel", type=Path, required=True)
    ap.add_argument("--openxai-repo", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    rows = quantus_rows(args.quantus_wheel) + openxai_rows(args.openxai_repo)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    sha = hashlib.sha256(args.quantus_wheel.read_bytes()).hexdigest()
    print(f"{len(rows)} metrics written to {args.out}; quantus wheel sha256 {sha}")


if __name__ == "__main__":
    main()
