#!/usr/bin/env python3
"""Paper H: H1-H5 re-analysis with the l1_reg=False KernelSHAP arm (deviation 7).

KernelSHAP rows come from `experiments/exp_h/l1off/full/`; LIME rows from the first run,
`experiments/exp_h/full/`. The H1-H5 functions of paper_h_analyze.py and paper_h_hypotheses.py
are reused unchanged. Added here:
    absolute_elbows.csv        prespecified absolute criterion (ANALYSIS_PLAN 3.3): smallest budget
                               with rho >= 0.95 and nMAE <= 0.10 that holds at every larger budget
    h3_nmae_mean_vs_median.csv H3 nMAE per (K, B): mean over datasets (as coded) and median
    h2_by_dataset.csv          blowup rate per dataset and budget
    h4_stability_gap_vs_p.csv  post hoc: KernelSHAP-minus-LIME stability gap and its trend with p
    arm_comparison.csv         library-default arm against l1_reg=False, per K, budget and model

Usage:
    python scripts/paper_h_reanalysis.py            # writes outputs/analysis/paper_h/l1off/full/
    python scripts/paper_h_reanalysis.py --selftest # first-run rows must reproduce the first results
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import spearmanr, wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_h_analyze as analyze  # noqa: E402
import paper_h_hypotheses as hyp  # noqa: E402
import paper_h_lib as lib  # noqa: E402


def absolute_elbow(
    budgets: np.ndarray, rho: np.ndarray, nmae: np.ndarray, rho_min: float = 0.95, nmae_max: float = 0.10
) -> float:
    """Smallest budget meeting both thresholds there and at every larger budget; NaN if none."""
    order = np.argsort(budgets)
    ok = ((np.asarray(rho) >= rho_min) & (np.asarray(nmae) <= nmae_max))[order]
    holds = np.logical_and.accumulate(ok[::-1])[::-1]
    return float(np.asarray(budgets)[order][np.argmax(holds)]) if holds.any() else float("nan")


def absolute_elbows(by_cell: pd.DataFrame, cfg: dict[str, Any]) -> pd.DataFrame:
    thr = (float(cfg["measures"]["elbow_spearman_threshold"]), float(cfg["measures"]["elbow_nmae_threshold"]))
    rows = []
    for (exp, model, k), g in by_cell.groupby(["explainer", "model", "background_size"]):
        avg = g.groupby("budget", as_index=False)[["spearman_bg_k", "nmae_bg_k"]].mean()
        per = {
            ds: absolute_elbow(*(d[c].to_numpy() for c in ("budget", "spearman_bg_k", "nmae_bg_k")), *thr)
            for ds, d in g.groupby("dataset")
        }
        reached = [v for v in per.values() if np.isfinite(v)]
        top = avg.sort_values("budget").iloc[-1]
        rows.append({
            "explainer": exp, "model": model, "background_size": int(k),
            "elbow_dataset_mean": absolute_elbow(
                avg["budget"].to_numpy(), avg["spearman_bg_k"].to_numpy(), avg["nmae_bg_k"].to_numpy(), *thr),
            "rho_at_max_budget": round(float(top["spearman_bg_k"]), 6),
            "nmae_at_max_budget": round(float(top["nmae_bg_k"]), 6),
            "n_datasets": len(per), "n_datasets_reached": len(reached),
            "reached": ";".join(f"{d}:{int(v)}" for d, v in sorted(per.items()) if np.isfinite(v)),
        })
    return pd.DataFrame(rows)


def h2_by_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Blowup rate (nMAE > 10) per dataset and budget, to locate the blowups relative to p."""
    ks = df[df["explainer"] == "kernelshap"]
    t = ks.assign(blowup=ks["nmae_bg_k"] > 10.0).groupby(["dataset", "n_features", "budget"])["blowup"]
    t = t.agg(n_blowups="sum", n_obs="size").reset_index()
    t["budget_over_p"] = (t["budget"] / t["n_features"]).round(4)
    t["blowup_pct"] = (100.0 * t["n_blowups"] / t["n_obs"]).round(4)
    return t.sort_values(["n_features", "dataset", "budget"])


def h4_gap_vs_p(h4: pd.DataFrame) -> pd.DataFrame:
    """Post hoc: KernelSHAP-minus-LIME stability gap, sign count, exact Wilcoxon test, trend with p."""
    rows = []
    for ks in ("ks512_stab", "ks2048_stab"):
        for li in ("lime5k_stab", "lime10k_stab"):
            gap = h4[ks] - h4[li]
            rho, p_rho = spearmanr(h4["p_encoded"], gap)
            rows.append({
                "kernelshap": ks, "lime": li, "n_datasets": len(gap), "n_kernelshap_higher": int((gap > 0).sum()),
                "median_gap": round(float(gap.median()), 6),
                "wilcoxon_p": float(wilcoxon(gap, method="exact").pvalue),
                "gap_vs_p_rho": round(float(rho), 4), "gap_vs_p_pvalue": round(float(p_rho), 6),
            })
    return pd.DataFrame(rows)


def run_all(df: pd.DataFrame, cfg: dict[str, Any]) -> tuple[dict[str, pd.DataFrame], dict[str, Any]]:
    n_boot = int(cfg["measures"]["bootstrap_resamples"])
    by_cell, summary, elbows, meta = analyze.analyze_stage(df, cfg)
    h1 = hyp.compute_h1_multimetric_elbows(by_cell, cfg, resamples=n_boot)
    h2, h2_sum = hyp.compute_h2_blowups(df)
    h3, h3_sum = hyp.compute_h3_pareto(df, by_cell)
    h4, h4_sum = hyp.compute_h4_feature_type_split(df, cfg)
    h5, h5_sum = hyp.compute_h5_exactness(df)
    ks = by_cell[by_cell["explainer"] == "kernelshap"]
    h3_mm = ks.groupby(["background_size", "budget"])["nmae_ref"].agg(["mean", "median", "max"]).reset_index()
    wall = h3.set_index(["background_size", "budget"])["wall_seconds"]
    cost = wall.loc[list(zip(h3_mm["background_size"], h3_mm["budget"], strict=True))].to_numpy()
    for stat in ("mean", "median"):
        h3_mm[f"pareto_{stat}"] = hyp._pareto_mask(cost, h3_mm[stat].to_numpy(), False)
    head = h1[(h1["reference_mode"] == "within_bg") & h1["background_size"].isin([0, 100])]
    tables = {
        "budget_curves_by_cell": by_cell, "budget_curves_summary": summary, "elbow_estimates": elbows,
        "h1_multimetric_elbows": h1, "h2_underdetermined_blowups": h2, "h3_pareto_frontier": h3,
        "h4_feature_type_split": h4, "h5_exactness_verification": h5,
        "absolute_elbows": absolute_elbows(by_cell, cfg), "h3_nmae_mean_vs_median": h3_mm,
        "h2_by_dataset": h2_by_dataset(df), "h4_stability_gap_vs_p": h4_gap_vs_p(h4),
    }
    payload = {
        **meta, "stage": "full", "h1_headline_elbows": head.to_dict(orient="records"),
        "h2_underdetermined": h2_sum, "h3_pareto": h3_sum, "h4_feature_type_tests": h4_sum,
        "h4_posthoc_width_checks": hyp.compute_h4_posthoc(h4), "h5_exactness": h5_sum,
    }
    return tables, payload


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    cfg = lib.load_config()
    exp_dir = lib.ROOT / cfg["run"]["work_dir"]
    out_root = lib.ROOT / cfg["run"]["output_dir"]
    first = analyze.load_stage_rows(exp_dir, "full")

    if args.selftest:
        _, got = run_all(first, cfg)
        want = json.loads((out_root / "full" / "hypothesis_summary.json").read_text(encoding="utf-8"))
        got = json.loads(json.dumps(got))
        bad = [k for k in want if k.startswith("h") and k != "h1_headline_elbows" and got[k] != want[k]]
        # Continuous elbows come from an iterative fit and repeat only to about 1e-3 samples.
        pairs = [(g[k], w[k]) for g, w in zip(got["h1_headline_elbows"], want["h1_headline_elbows"], strict=True) for k in w]
        if not all(np.isclose(g, w, rtol=1e-5, atol=1e-5) if isinstance(w, float) else g == w for g, w in pairs):
            bad.append("h1_headline_elbows")
        print("selftest:", "OK, first-run hypothesis_summary.json reproduced" if not bad else f"DIFFERS in {bad}")
        return 1 if bad else 0

    rerun = analyze.load_stage_rows(exp_dir / "l1off", "full")
    if len(rerun) != 512000 or set(rerun["kernelshap_l1_reg"]) != {"False"} or set(rerun["explainer"]) != {"kernelshap"}:
        raise RuntimeError("l1off shards incomplete or not the l1_reg=False arm")
    lime = first[first["explainer"] == "lime"]
    tables, payload = run_all(pd.concat([rerun, lime], ignore_index=True), cfg)
    payload["sources"] = {"kernelshap": "experiments/exp_h/l1off/full", "lime": "experiments/exp_h/full"}

    cols = ["spearman_bg_k", "nmae_bg_k", "top3_jaccard_bg_k", "top5_jaccard_bg_k", "repeat_stability", "wall_seconds"]
    keys = ["model", "background_size", "budget"]
    capped = analyze.analyze_stage(first, cfg, n_resamples=10)[0]
    arms = [
        c[c["explainer"] == "kernelshap"].groupby(keys)[cols].mean().add_suffix(s)
        for c, s in ((capped, "_default"), (tables["budget_curves_by_cell"], "_l1off"))
    ]
    tables["arm_comparison"] = pd.concat(arms, axis=1).round(6).reset_index()

    out = out_root / "l1off" / "full"
    out.mkdir(parents=True, exist_ok=True)
    for name, t in tables.items():
        t.to_csv(out / f"{name}.csv", index=False)
    (out / "hypothesis_summary.json").write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    print(f"[paper_h_reanalysis] wrote {len(tables)} tables to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
