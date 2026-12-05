#!/usr/bin/env python3
"""Paper H (RI-006 / G2): aggregate completed shards and fit saturation elbows with bootstrap CIs.

Usage:
    python scripts/paper_h_analyze.py --stage smoke
    python scripts/paper_h_analyze.py --stage pilot
    python scripts/paper_h_analyze.py --stage full

Writes to `<out_dir>/<stage>/`:
    budget_curves_by_cell.csv   per dataset x model x explainer x background x budget
    budget_curves_summary.csv   aggregated across datasets and seeds
    elbow_estimates.csv         saturation curve fits + 95% cluster-bootstrap CIs
    summary.json                machine-readable provenance and summary
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_h_lib as lib  # noqa: E402


def load_stage_rows(work_dir: Path, stage: str) -> pd.DataFrame:
    stage_dir = work_dir / stage
    if not stage_dir.is_dir():
        raise FileNotFoundError(f"stage directory not found: {stage_dir}")
    records: list[dict[str, Any]] = []
    done_files = sorted(stage_dir.rglob("*.done"))
    for done_p in done_files:
        gz_p = done_p.with_suffix(".jsonl.gz")
        if not gz_p.is_file():
            continue
        with gzip.open(gz_p, "rt", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    records.append(json.loads(line))
    if not records:
        raise RuntimeError(f"no completed shard rows found in {stage_dir}")
    return pd.DataFrame.from_records(records)


def analyze_stage(
    df: pd.DataFrame,
    cfg: dict[str, Any],
    *,
    n_resamples: int | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    mcfg = cfg["measures"]
    resamples = int(n_resamples if n_resamples is not None else mcfg["bootstrap_resamples"])
    b_seed = int(mcfg["bootstrap_seed"])
    ceil_frac = float(mcfg["elbow_ceiling_fraction"])
    abs_thr = float(mcfg["elbow_spearman_threshold"])

    mean_cols = [
        "spearman_bg_k",
        "top3_jaccard_bg_k",
        "top5_jaccard_bg_k",
        "spearman_ref",
        "top3_jaccard_ref",
        "top5_jaccard_ref",
        "repeat_stability",
        "wall_seconds",
        "model_rows",
    ]
    nmae_cols = ["nmae_bg_k", "nmae_ref"]
    metric_cols = [
        "spearman_bg_k",
        "nmae_bg_k",
        "top3_jaccard_bg_k",
        "top5_jaccard_bg_k",
        "spearman_ref",
        "nmae_ref",
        "top3_jaccard_ref",
        "top5_jaccard_ref",
        "nmae_blowup_rate",
        "repeat_stability",
        "wall_seconds",
        "model_rows",
    ]

    df_work = df.copy()
    df_work["nmae_blowup_rate"] = ((df_work["nmae_bg_k"] > 10.0) | ~df_work["nmae_bg_k"].map(pd.notna)).astype(float)

    group_keys = ["explainer", "dataset", "model", "background_size", "budget"]
    cell_means = df_work.groupby(group_keys, as_index=False)[mean_cols + ["nmae_blowup_rate"]].mean()
    # Aggregate instance-level nMAE with median so singular WLS blowups at nsamples < p
    # do not poison the cell scale; blowup frequency is tracked explicitly in `nmae_blowup_rate`.
    cell_nmae_med = df_work.groupby(group_keys, as_index=False)[nmae_cols].median()
    by_cell = (
        cell_means.merge(cell_nmae_med, on=group_keys, how="inner")[group_keys + metric_cols]
        .sort_values(["explainer", "model", "background_size", "dataset", "budget"])
        .reset_index(drop=True)
    )

    summary_rows: list[dict[str, Any]] = []
    for (exp, model, bg_k, budget), grp in by_cell.groupby(
        ["explainer", "model", "background_size", "budget"], sort=True
    ):
        entry: dict[str, Any] = {
            "explainer": exp,
            "model": model,
            "background_size": int(bg_k),
            "budget": int(budget),
            "n_datasets": int(grp["dataset"].nunique()),
        }
        for col in metric_cols:
            entry[f"{col}_mean"] = round(float(grp[col].mean()), 6)
            entry[f"{col}_median"] = round(float(grp[col].median()), 6)
            entry[f"{col}_iqr"] = round(float(grp[col].quantile(0.75) - grp[col].quantile(0.25)), 6)
        summary_rows.append(entry)
    summary_df = pd.DataFrame(summary_rows)

    elbow_rows: list[dict[str, Any]] = []
    for (exp, model, bg_k), grp in by_cell.groupby(["explainer", "model", "background_size"], sort=True):
        if grp["budget"].nunique() < 3:
            continue
        for target_col, label in (("spearman_bg_k", "within_bg"), ("spearman_ref", "vs_max_ref")):
            if exp == "lime" and label == "vs_max_ref":
                continue  # identical for LIME
            ci = lib.bootstrap_elbow_ci(
                grp,
                budget_col="budget",
                quality_col=target_col,
                cluster_col="dataset",
                n_resamples=resamples,
                seed=b_seed,
                ceiling_fraction=ceil_frac,
                absolute_threshold=abs_thr,
            )
            elbow_rows.append(
                {
                    "explainer": exp,
                    "model": model,
                    "background_size": int(bg_k),
                    "reference_mode": label,
                    **{k: round(float(v), 6) for k, v in ci.items()},
                }
            )
    elbow_df = pd.DataFrame(elbow_rows)

    meta = {
        "n_raw_rows": int(len(df)),
        "n_datasets": int(df["dataset"].nunique()),
        "datasets": sorted(df["dataset"].unique().tolist()),
        "models": sorted(df["model"].unique().tolist()),
        "explainers": sorted(df["explainer"].unique().tolist()),
        "seeds": sorted(int(s) for s in df["seed"].unique().tolist()),
        "bootstrap_resamples": resamples,
    }
    return by_cell, summary_df, elbow_df, meta


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stage", choices=("smoke", "pilot", "full"), required=True)
    parser.add_argument("--work-dir", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--bootstrap-resamples", type=int, default=None)
    parser.add_argument("--config", type=Path, default=lib.CONFIG_PATH)
    args = parser.parse_args(argv)

    cfg = lib.load_config(args.config)
    work_dir = args.work_dir.resolve() if args.work_dir is not None else (lib.ROOT / cfg["run"]["work_dir"])
    out_root = args.out_dir.resolve() if args.out_dir is not None else (lib.ROOT / cfg["run"]["output_dir"])
    out_dir = out_root / args.stage
    out_dir.mkdir(parents=True, exist_ok=True)

    df = load_stage_rows(work_dir, args.stage)
    by_cell, summary_df, elbow_df, meta = analyze_stage(df, cfg, n_resamples=args.bootstrap_resamples)
    by_cell.to_csv(out_dir / "budget_curves_by_cell.csv", index=False)
    summary_df.to_csv(out_dir / "budget_curves_summary.csv", index=False)
    elbow_df.to_csv(out_dir / "elbow_estimates.csv", index=False)
    (out_dir / "summary.json").write_text(json.dumps(meta, indent=2, sort_keys=True), encoding="utf-8")
    print(f"[paper_h_analyze] wrote {len(by_cell)} cell rows and {len(elbow_df)} elbow fits to {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
