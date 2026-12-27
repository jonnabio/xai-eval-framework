#!/usr/bin/env python3
"""Paper I (RI-002 / G3): analysis script for smoke, pilot, and full stages.

Implements Plan Draft 2 Sec. 5 (2026-12-22; sidedness and zero-variance/weight rules
confirmed 2026-12-26):
- H1: per-instance retraining share > repeat share (exact Wilcoxon, one-sided "greater", Holm over 2 x 4)
- H2: per-instance bootstrap share > seed share (exact Wilcoxon, one-sided "greater", Holm over 3)
- H3: exact TreeSHAP median between-retraining top-k Jaccard < 0.8 on >= half of datasets (count + bootstrap CI)
- H4: KernelSHAP between-retraining top-k Jaccard differs across RF, XGB, MLP (two-sided Friedman + paired Wilcoxon-Holm)
- Secondary measures (all labelled exploratory): AUC spread, encoded width p, prediction-consensus
  stratification (threshold 0.5; never true-label correctness), global importance stability/ANOVA,
  and dataset collinearity.
- Pilot budget selection and 4-day compute projection when `--stage pilot`.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import friedmanchisquare, spearmanr, wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_i_lib as lib  # noqa: E402


# --- multiple testing & exact non-parametric inference ----------------------------------


def holm_adjust(p_values: list[float]) -> list[float]:
    """Holm-Bonferroni step-down adjusted p-values preserving input order (NaN stays NaN)."""
    out = [float("nan")] * len(p_values)
    valid = [(i, float(p)) for i, p in enumerate(p_values) if p is not None and math.isfinite(float(p))]
    m = len(valid)
    if m == 0:
        return out
    valid.sort(key=lambda pair: pair[1])
    running_max = 0.0
    for rank, (orig_idx, p) in enumerate(valid):
        adj = min(1.0, p * (m - rank))
        running_max = max(running_max, adj)
        out[orig_idx] = running_max
    return out


def exact_wilcoxon_signed_rank(
    diffs: np.ndarray,
    *,
    alternative: str,
) -> dict[str, Any]:
    """Exact Wilcoxon signed-rank test on finite differences `diffs`."""
    arr = np.asarray(diffs, dtype=np.float64)
    arr = arr[np.isfinite(arr)]
    n = int(len(arr))
    if n == 0:
        return {"n": 0, "median_diff": float("nan"), "statistic": float("nan"), "p_value": float("nan"), "note": "no finite observations"}
    med = float(np.median(arr))
    nz = arr[np.abs(arr) > 1e-15]
    if len(nz) == 0:
        return {"n": n, "median_diff": med, "statistic": 0.0, "p_value": 1.0, "note": "all differences zero"}
    if n < 2:
        return {"n": n, "median_diff": med, "statistic": float("nan"), "p_value": float("nan"), "note": "n < 2 datasets (smoke)"}
    res = wilcoxon(nz, alternative=alternative, method="exact")
    return {
        "n": n,
        "n_nonzero": int(len(nz)),
        "median_diff": med,
        "statistic": float(res.statistic),
        "p_value": float(res.pvalue),
        "alternative": alternative,
    }


def dataset_median_bootstrap_ci(
    values: np.ndarray,
    *,
    n_resamples: int = 2000,
    seed: int = 20261227,
) -> tuple[float, float]:
    arr = np.asarray(values, dtype=np.float64)
    arr = arr[np.isfinite(arr)]
    if len(arr) == 0:
        return float("nan"), float("nan")
    if len(arr) == 1:
        return float(arr[0]), float(arr[0])
    rng = np.random.default_rng(int(seed))
    draws = rng.integers(0, len(arr), size=(int(n_resamples), len(arr)))
    meds = np.median(arr[draws], axis=1)
    return float(np.percentile(meds, 2.5)), float(np.percentile(meds, 97.5))


# --- shard loading ----------------------------------------------------------------------


def load_stage_shards(base_dir: Path, stage: str) -> list[dict[str, Any]]:
    stage_dir = base_dir / stage
    if not stage_dir.exists():
        return []
    records = []
    for done_path in sorted(stage_dir.glob("*/*/shard.done")):
        sdir = done_path.parent
        meta = json.loads((sdir / "meta.json").read_text(encoding="utf-8"))
        npz = dict(np.load(sdir / "shard.npz", allow_pickle=False))
        records.append({"meta": meta, "arrays": npz, "dir": sdir})
    return records


# --- pilot analysis & budget selection (Plan Sec. 6) ------------------------------------


def analyze_pilot(records: list[dict[str, Any]], cfg: dict[str, Any]) -> dict[str, Any]:
    """Evaluate pilot budget grids, semantics checks, AUC spreads, and 7-worker 4-day projection.

    Budget selection rule (author, 2026-12-27): one budget per explainer — the smallest grid
    value at which all four families reach the 0.9 between-repeat top-k Jaccard target on both
    pilot datasets within the 4-day ceiling (projected for 7 workers); otherwise the largest
    grid value within the 4-day ceiling (shortfall reported).
    """
    pc = cfg["pilot"]
    target_j = float(pc["target_repeat_jaccard"])
    ceiling_days = float(pc["compute_ceiling_days"])
    ceiling_seconds = ceiling_days * 86400.0
    workers = int(pc.get("workers", cfg["run"].get("workers", 7)))
    expected_cells = len(pc["datasets"]) * len(cfg["families"])
    ks_grid = [int(x) for x in pc["kernelshap_budget_grid"]]
    lm_grid = [int(x) for x in pc["lime_budget_grid"]]
    zero_sign_tol = float(cfg["hypotheses"]["zero_sign_tol"])

    sweep_rows: list[dict[str, Any]] = []
    semantics_rows: list[dict[str, Any]] = []
    auc_rows: list[dict[str, Any]] = []

    for rec in records:
        meta = rec["meta"]
        arrs = rec["arrays"]
        ds, fam, k_val = meta["dataset"], meta["family"], int(meta["top_k"])
        auc_rows.append({
            "dataset": ds,
            "family": fam,
            "median_test_auc": meta["median_test_auc"],
            "auc_spread": meta["auc_spread"],
            "n_within_tolerance": meta["n_within_tolerance"],
            "n_models": meta["n_models"],
            "n_convergence_warnings": meta["n_convergence_warnings"],
            "fit_seconds": meta["timings"]["fit_seconds"],
        })
        if meta.get("semantics_check"):
            semantics_rows.append({"dataset": ds, "family": fam, **meta["semantics_check"]})

        for explainer, grid, key_prefix, timing_key in (
            ("kernelshap", ks_grid, "pilot_kernelshap_b", "pilot_kernelshap_seconds_by_budget"),
            ("lime", lm_grid, "pilot_lime_b", "pilot_lime_seconds_by_budget"),
        ):
            tmap = meta["timings"].get(timing_key, {})
            for b in grid:
                akey = f"{key_prefix}{b}"
                if akey not in arrs:
                    continue
                rep = lib.pairwise_repeat_metrics(
                    arrs[akey], k_val, explainer=explainer, zero_sign_tol=zero_sign_tol
                )
                n_calls = arrs[akey].shape[2] * arrs[akey].shape[3]  # J * n_inst
                sec_total = float(tmap.get(str(b), float("nan")))
                sweep_rows.append({
                    "dataset": ds,
                    "family": fam,
                    "explainer": explainer,
                    "budget": int(b),
                    "top_k": k_val,
                    "median_repeat_jaccard": round(rep["median_jaccard"], 6),
                    "median_repeat_spearman": round(rep["median_spearman"], 6),
                    "median_repeat_sign": round(rep["median_sign"], 6),
                    "wall_seconds": round(sec_total, 4),
                    "seconds_per_explanation": round(sec_total / max(n_calls, 1), 6),
                })

    sweep_df = pd.DataFrame(sweep_rows)
    selections: dict[str, Any] = {}
    if not sweep_df.empty:
        # Full run has 16 datasets x (3*25 + 5 = 80 models) x 100 inst x 3 repeats = 384,000 calls per explainer.
        # Project using mean seconds_per_explanation across pilot datasets & families for `workers` (= 7) jobs.
        for explainer, grid in (("kernelshap", ks_grid), ("lime", lm_grid)):
            sub = sweep_df[sweep_df["explainer"] == explainer]
            per_budget = []
            for b in grid:
                sb = sub[sub["budget"] == b]
                if sb.empty:
                    continue
                min_j = float(sb["median_repeat_jaccard"].min())
                n_cells_present = int(len(sb))
                ds_meds = sb.groupby("dataset")["median_repeat_jaccard"].median().to_dict()
                mean_sec_per_exp = float(sb["seconds_per_explanation"].mean())
                proj_1job_s = mean_sec_per_exp * 384_000.0
                proj_workers_s = proj_1job_s / float(workers)
                per_budget.append({
                    "budget": int(b),
                    "n_pilot_cells": n_cells_present,
                    "min_cell_repeat_jaccard": round(min_j, 6),
                    "dataset_median_repeat_jaccard": {k: round(float(v), 6) for k, v in ds_meds.items()},
                    "all_four_families_both_datasets_reach_target": bool(
                        n_cells_present >= expected_cells and min_j >= target_j
                    ),
                    "projected_full_1job_hours": round(proj_1job_s / 3600.0, 2),
                    "projected_full_7jobs_hours": round(proj_workers_s / 3600.0, 2),
                    "within_4day_ceiling_7jobs": bool(proj_workers_s <= ceiling_seconds),
                })
            # PI rule (2026-12-27): smallest budget where all 4 families reach 0.9 on both pilot datasets
            # within the 4-day ceiling (at 7 workers); otherwise largest budget within the ceiling.
            chosen = None
            shortfall = False
            for row in per_budget:
                if row["all_four_families_both_datasets_reach_target"] and row["within_4day_ceiling_7jobs"]:
                    chosen = row["budget"]
                    break
            if chosen is None:
                shortfall = True
                feasible = [r["budget"] for r in per_budget if r["within_4day_ceiling_7jobs"]]
                chosen = feasible[-1] if feasible else (per_budget[0]["budget"] if per_budget else None)
            selections[explainer] = {
                "selected_budget": chosen,
                "shortfall_below_target": shortfall,
                "projection_workers": workers,
                "grid_summary": per_budget,
            }

    return {
        "stage": "pilot",
        "n_shards": len(records),
        "target_repeat_jaccard": target_j,
        "compute_ceiling_days": ceiling_days,
        "projection_workers": workers,
        "auc_summary": auc_rows,
        "semantics_check": semantics_rows,
        "budget_sweep": sweep_rows,
        "budget_selection": selections,
    }


# --- confirmatory / smoke analysis (Plan Draft 2 Sec. 5) --------------------------------


def analyze_confirmatory(records: list[dict[str, Any]], cfg: dict[str, Any], stage: str) -> dict[str, Any]:
    hcfg = cfg["hypotheses"]
    z_var = float(hcfg["zero_variance_tol"])
    z_sign = float(hcfg["zero_sign_tol"])
    tau = float(hcfg["h3_tau"])

    cell_rows: list[dict[str, Any]] = []
    secondary_consensus_rows: list[dict[str, Any]] = []
    secondary_global_rows: list[dict[str, Any]] = []

    for rec in records:
        meta = rec["meta"]
        arrs = rec["arrays"]
        ds = meta["dataset"]
        fam = meta["family"]
        k_val = int(meta["top_k"])
        p_val = int(meta["encoded_p"])
        all_within_tol = bool(meta["n_within_tolerance"] == meta["n_models"])
        pred_proba = arrs["pred_proba"]
        cons_mask = lib.prediction_consensus_mask(pred_proba, threshold=0.5)

        for explainer in lib.explainers_for_family(fam):
            akey = f"attributions_{explainer}"
            if akey not in arrs:
                continue
            A = arrs[akey]
            vsplit = lib.per_instance_variance_split(
                A, family=fam, explainer=explainer, zero_var_tol=z_var
            )
            retr = lib.pairwise_retraining_metrics(
                A, k_val, explainer=explainer, zero_sign_tol=z_sign
            )
            rep = lib.pairwise_repeat_metrics(
                A, k_val, explainer=explainer, zero_sign_tol=z_sign
            )
            med = vsplit["dataset_medians"]
            cell_rows.append({
                "dataset": ds,
                "family": fam,
                "explainer": explainer,
                "encoded_p": p_val,
                "top_k": k_val,
                "median_test_auc": meta["median_test_auc"],
                "auc_spread": meta["auc_spread"],
                "all_within_auc_tolerance": all_within_tol,
                "n_convergence_warnings": meta["n_convergence_warnings"],
                "seed_share": med["seed"],
                "bootstrap_share": med["bootstrap"],
                "seed_x_bootstrap_share": med["seed_x_bootstrap"],
                "repeat_share": med["repeat"],
                "retraining_share": med["retraining"],
                "h1_diff": med["h1_diff"],
                "h2_diff": med["h2_diff"],
                "between_instance_var_weighted": vsplit["between_instance_variance_weighted"],
                "between_instance_var_mean": vsplit["between_instance_variance_mean"],
                "n_zero_var_feature_cells": vsplit["n_zero_var_feature_cells"],
                "n_total_feature_cells": vsplit["n_total_feature_cells"],
                "n_valid_instances": vsplit["n_valid_instances"],
                "n_excluded_zero_var_instances": int(meta["n_instances"]) - int(vsplit["n_valid_instances"]),
                "retraining_jaccard": retr["median_jaccard"],
                "retraining_spearman": retr["median_spearman"],
                "retraining_sign": retr["median_sign"],
                "repeat_jaccard": rep["median_jaccard"],
                "repeat_spearman": rep["median_spearman"],
                "repeat_sign": rep["median_sign"],
                "collinearity_median_abs_spearman": meta["collinearity"]["median_abs_spearman_r"],
                "collinearity_max_abs_spearman": meta["collinearity"]["max_abs_spearman_r"],
                "collinearity_condition_number": meta["collinearity"]["condition_number"],
            })

            # Secondary 6(a): prediction-consensus vs non-consensus instances (never true-label correctness)
            pj = retr["per_instance_mean_jaccard"]
            n_cons = int(np.sum(cons_mask))
            n_non = int(np.sum(~cons_mask))
            secondary_consensus_rows.append({
                "exploratory": True,
                "dataset": ds,
                "family": fam,
                "explainer": explainer,
                "n_consensus": n_cons,
                "n_non_consensus": n_non,
                "consensus_median_jaccard": float(np.nanmedian(pj[cons_mask])) if n_cons > 0 else float("nan"),
                "non_consensus_median_jaccard": float(np.nanmedian(pj[~cons_mask])) if n_non > 0 else float("nan"),
            })

            # Secondary 6(b): global importance stability & global ANOVA
            g_res = lib.global_importance_analysis(
                A, family=fam, explainer=explainer, zero_var_tol=z_var
            )
            secondary_global_rows.append({
                "exploratory": True,
                "dataset": ds,
                "family": fam,
                "explainer": explainer,
                "global_median_spearman": g_res["global_median_spearman"],
                **{f"global_{k}_share": v for k, v in g_res["global_anova_shares"].items()},
            })

    df = pd.DataFrame(cell_rows)

    def _run_hypotheses(sub_df: pd.DataFrame) -> dict[str, Any]:
        if sub_df.empty:
            return {"H1": [], "H2": [], "H3": [], "H4": {}}

        # H1: retraining share > repeat share (KernelSHAP & LIME, 4 families => 8 tests, one-sided greater, Holm)
        h1_rows = []
        for explainer in ("kernelshap", "lime"):
            for fam in cfg["families"]:
                g = sub_df[(sub_df["explainer"] == explainer) & (sub_df["family"] == fam)]
                stat = exact_wilcoxon_signed_rank(
                    g["h1_diff"].to_numpy(dtype=np.float64), alternative=str(hcfg["h1_sidedness"])
                )
                h1_rows.append({"family": fam, "explainer": explainer, **stat})
        h1_adj = holm_adjust([r["p_value"] for r in h1_rows])
        for r, pa in zip(h1_rows, h1_adj):
            r["p_holm"] = pa

        # H2: bootstrap share > seed share (RF/XGB on TreeSHAP, MLP on KernelSHAP => 3 tests, one-sided greater, Holm)
        h2_rows = []
        for fam, explainer in (("rf", "treeshap"), ("xgb", "treeshap"), ("mlp", "kernelshap")):
            g = sub_df[(sub_df["explainer"] == explainer) & (sub_df["family"] == fam)]
            stat = exact_wilcoxon_signed_rank(
                g["h2_diff"].to_numpy(dtype=np.float64), alternative=str(hcfg["h2_sidedness"])
            )
            h2_rows.append({"family": fam, "explainer": explainer, **stat})
        h2_adj = holm_adjust([r["p_value"] for r in h2_rows])
        for r, pa in zip(h2_rows, h2_adj):
            r["p_holm"] = pa

        # H3: exact TreeSHAP median between-retraining top-k Jaccard < 0.8 on >= half of datasets (no sidedness)
        h3_rows = []
        for fam in ("rf", "xgb"):
            g = sub_df[(sub_df["explainer"] == "treeshap") & (sub_df["family"] == fam)]
            vals = g["retraining_jaccard"].to_numpy(dtype=np.float64)
            vals = vals[np.isfinite(vals)]
            n_ds = int(len(vals))
            n_below = int(np.sum(vals < tau))
            ci_lo, ci_hi = dataset_median_bootstrap_ci(
                vals,
                n_resamples=int(hcfg["bootstrap_resamples"]),
                seed=int(hcfg["bootstrap_seed"]),
            )
            h3_rows.append({
                "family": fam,
                "explainer": "treeshap",
                "tau": tau,
                "n_datasets": n_ds,
                "n_below_tau": n_below,
                "share_below_tau": float(n_below / n_ds) if n_ds > 0 else float("nan"),
                "meets_half_rule": bool(n_ds > 0 and n_below >= math.ceil(n_ds / 2)),
                "median_across_datasets": float(np.median(vals)) if n_ds > 0 else float("nan"),
                "bootstrap_ci95_low": ci_lo,
                "bootstrap_ci95_high": ci_hi,
                "sidedness": "none (count against tau)",
            })

        # H4: KernelSHAP between-retraining top-k Jaccard differs across RF, XGB, MLP (two-sided Friedman + paired Wilcoxon-Holm)
        ks_df = sub_df[(sub_df["explainer"] == "kernelshap") & (sub_df["family"].isin(["rf", "xgb", "mlp"]))]
        piv = ks_df.pivot_table(index="dataset", columns="family", values="retraining_jaccard", aggfunc="first")
        for col in ("rf", "xgb", "mlp"):
            if col not in piv.columns:
                piv[col] = np.nan
        piv = piv[["rf", "xgb", "mlp"]].dropna()
        n_h4 = int(len(piv))
        if n_h4 >= 2:
            f_stat, f_p = friedmanchisquare(piv["rf"].to_numpy(), piv["xgb"].to_numpy(), piv["mlp"].to_numpy())
            friedman = {"n_datasets": n_h4, "statistic": float(f_stat), "p_value": float(f_p), "sidedness": "two-sided"}
        else:
            friedman = {"n_datasets": n_h4, "statistic": float("nan"), "p_value": float("nan"), "sidedness": "two-sided", "note": "n < 2 datasets (smoke)"}

        pairs = [("rf", "xgb"), ("rf", "mlp"), ("xgb", "mlp")]
        h4_pairs = []
        for f1, f2 in pairs:
            diffs = (piv[f1] - piv[f2]).to_numpy(dtype=np.float64) if n_h4 > 0 else np.array([])
            stat = exact_wilcoxon_signed_rank(diffs, alternative=str(hcfg["h4_sidedness"]))
            h4_pairs.append({"pair": f"{f1}_vs_{f2}", **stat})
        h4_adj = holm_adjust([r["p_value"] for r in h4_pairs])
        for r, pa in zip(h4_pairs, h4_adj):
            r["p_holm"] = pa

        return {"H1": h1_rows, "H2": h2_rows, "H3": h3_rows, "H4": {"friedman": friedman, "pairwise": h4_pairs}}

    primary = _run_hypotheses(df)
    sensitivity_within_tol = _run_hypotheses(df[df["all_within_auc_tolerance"]]) if not df.empty else {}

    # Exploratory cross-dataset correlations: AUC spread, encoded width p, and collinearity
    exploratory_corrs = []
    if not df.empty:
        for (fam, exp), g in df.groupby(["family", "explainer"]):
            if len(g) < 3:
                continue
            for cov_col, target_col, label in (
                ("auc_spread", "retraining_jaccard", "auc_spread_vs_retraining_jaccard"),
                ("encoded_p", "retraining_jaccard", "encoded_p_vs_retraining_jaccard"),
                ("collinearity_median_abs_spearman", "seed_share", "collinearity_median_r_vs_seed_share"),
                ("collinearity_max_abs_spearman", "seed_share", "collinearity_max_r_vs_seed_share"),
                ("collinearity_condition_number", "seed_share", "collinearity_cond_vs_seed_share"),
            ):
                x = g[cov_col].to_numpy(dtype=np.float64)
                y = g[target_col].to_numpy(dtype=np.float64)
                mask = np.isfinite(x) & np.isfinite(y)
                if int(np.sum(mask)) >= 3 and np.std(x[mask]) > 0 and np.std(y[mask]) > 0:
                    rho, pval = spearmanr(x[mask], y[mask])
                    exploratory_corrs.append({
                        "exploratory": True,
                        "relation": label,
                        "family": fam,
                        "explainer": exp,
                        "n_datasets": int(np.sum(mask)),
                        "spearman_rho": float(rho),
                        "p_value": float(pval),
                    })

    return {
        "stage": stage,
        "n_shards": len(records),
        "n_cells": len(cell_rows),
        "primary_hypotheses": primary,
        "sensitivity_within_auc_tolerance": sensitivity_within_tol,
        "exploratory_secondary": {
            "prediction_consensus": secondary_consensus_rows,
            "global_importance": secondary_global_rows,
            "cross_dataset_correlations": exploratory_corrs,
        },
        "cell_summary": cell_rows,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Paper I (RI-002 / G3) analysis CLI.")
    parser.add_argument("--stage", choices=("smoke", "pilot", "full"), required=True)
    parser.add_argument("--work-dir", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args(argv)

    cfg = lib.load_config()
    base_dir = args.work_dir.resolve() if args.work_dir is not None else (lib.ROOT / cfg["run"]["work_dir"])
    out_dir = (
        args.out_dir.resolve()
        if args.out_dir is not None
        else (base_dir / args.stage / "analysis" if args.stage == "smoke" else lib.ROOT / cfg["run"]["output_dir"] / args.stage)
    )
    records = load_stage_shards(base_dir, args.stage)
    if not records:
        raise SystemExit(f"No completed shards found under {base_dir / args.stage}")

    if args.stage == "pilot":
        summary = analyze_pilot(records, cfg)
    else:
        summary = analyze_confirmatory(records, cfg, args.stage)

    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = out_dir / f"{args.stage}_summary.json"
    out_json.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    if "cell_summary" in summary and summary["cell_summary"]:
        pd.DataFrame(summary["cell_summary"]).to_csv(out_dir / f"{args.stage}_cells.csv", index=False)
    print(f"[paper_i_analyze] wrote {out_json} ({len(records)} shards)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
