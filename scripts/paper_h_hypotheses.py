#!/usr/bin/env python3
"""Paper H (RI-006 / G2): formal confirmatory hypothesis tests (H1-H5) from full shards.

Reads the completed `experiments/exp_h/<stage>/` shards (640,000 rows for `full`) and
writes publication-ready hypothesis-test tables to `outputs/analysis/paper_h/<stage>/`:
    h1_multimetric_elbows.csv     Power-law saturation fits + 95% cluster-bootstrap CIs
                                  across Spearman, Top-3, Top-5, Repeat Stability, and 1/(1+nMAE)
    h2_underdetermined_blowups.csv Contingency test (nsamples < p vs >= p) + nsamples/p cliff bins
    h3_pareto_frontier.csv        All 32 KernelSHAP (K, nsamples) cells with Pareto flags & cost share
    h4_feature_type_split.csv     Per-dataset numeric vs mixed/categorical LIME vs KernelSHAP table
    h5_exactness_verification.csv Exhaustive phoneme (p=5) exactness verification across RF & XGB
    hypothesis_summary.json       Machine-readable headline statistics for RCA-001 claim registration
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact, mannwhitneyu, wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_h_analyze as analyze  # noqa: E402
import paper_h_lib as lib  # noqa: E402

PURE_NUMERIC_DATASETS = {
    "phoneme",
    "magic_telescope",
    "jm1",
    "kc1",
    "credit_default",
    "pc3",
    "pc4",
    "qsar_biodeg",
    "ozone_level",
}


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z / denom) * float(np.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)))
    return (max(0.0, center - half), min(1.0, center + half))


def permutation_diff_pvalue(a: np.ndarray, b: np.ndarray, n_resamples: int = 10000, seed: int = 20261208) -> float:
    """Two-sided exact/Monte Carlo permutation test for difference in means (mean(a) - mean(b))."""
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    obs = abs(float(np.mean(a) - np.mean(b)))
    pooled = np.concatenate([a, b])
    n_a = len(a)
    rng = np.random.default_rng(seed)
    count = 0
    for _ in range(n_resamples):
        perm = rng.permutation(pooled)
        diff = abs(float(np.mean(perm[:n_a]) - np.mean(perm[n_a:])))
        if diff >= obs - 1e-12:
            count += 1
    return float((count + 1) / (n_resamples + 1))


def compute_h1_multimetric_elbows(
    by_cell: pd.DataFrame,
    cfg: dict[str, Any],
    resamples: int,
) -> pd.DataFrame:
    """Fit saturation elbows + 95% cluster-bootstrap CIs across all H1 metrics."""
    mcfg = cfg["measures"]
    b_seed = int(mcfg["bootstrap_seed"])
    ceil_frac = float(mcfg["elbow_ceiling_fraction"])
    abs_thr = float(mcfg["elbow_spearman_threshold"])

    df_m = by_cell.copy()
    df_m["inv_nmae_bg_k"] = 1.0 / (1.0 + df_m["nmae_bg_k"].clip(lower=0.0))
    df_m["inv_nmae_ref"] = 1.0 / (1.0 + df_m["nmae_ref"].clip(lower=0.0))

    metrics = [
        ("spearman_bg_k", "spearman", "within_bg"),
        ("top3_jaccard_bg_k", "top3_jaccard", "within_bg"),
        ("top5_jaccard_bg_k", "top5_jaccard", "within_bg"),
        ("repeat_stability", "repeat_stability", "within_bg"),
        ("inv_nmae_bg_k", "inv_nmae", "within_bg"),
        ("spearman_ref", "spearman", "vs_max_ref"),
        ("top5_jaccard_ref", "top5_jaccard", "vs_max_ref"),
        ("inv_nmae_ref", "inv_nmae", "vs_max_ref"),
    ]

    rows: list[dict[str, Any]] = []
    # Fit for pooled (rf+xgb averaged per dataset) and per model at representative bg=100 (SHAP) and bg=0 (LIME)
    # Plus all background sizes for complete archive provenance
    for (exp, model, bg_k), grp in df_m.groupby(["explainer", "model", "background_size"], sort=True):
        if grp["budget"].nunique() < 3:
            continue
        for col, metric_name, ref_mode in metrics:
            if exp == "lime" and ref_mode == "vs_max_ref":
                continue
            ci = lib.bootstrap_elbow_ci(
                grp,
                budget_col="budget",
                quality_col=col,
                cluster_col="dataset",
                n_resamples=resamples,
                seed=b_seed,
                ceiling_fraction=ceil_frac,
                absolute_threshold=abs_thr,
            )
            rows.append(
                {
                    "explainer": exp,
                    "model": model,
                    "background_size": int(bg_k),
                    "metric": metric_name,
                    "reference_mode": ref_mode,
                    **{k: round(float(v), 6) for k, v in ci.items()},
                }
            )
    return pd.DataFrame(rows)


def compute_h2_blowups(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Analyze catastrophic WLS blowups (nMAE > 10) for nsamples < p vs nsamples >= p and by nsamples/p bin."""
    ks = df[df["explainer"] == "kernelshap"].copy()
    ks["blowup"] = ((ks["nmae_bg_k"] > 10.0) | (~np.isfinite(ks["nmae_bg_k"]))).astype(int)
    ks["under_det"] = ks["budget"] < ks["n_features"]
    ks["ratio"] = ks["budget"] / ks["n_features"].astype(float)

    u_df = ks[ks["under_det"]]
    o_df = ks[~ks["under_det"]]
    k_u, n_u = int(u_df["blowup"].sum()), int(len(u_df))
    k_o, n_o = int(o_df["blowup"].sum()), int(len(o_df))
    odds_ratio, p_fisher = fisher_exact([[k_u, n_u - k_u], [k_o, n_o - k_o]], alternative="two-sided")
    ci_u = wilson_ci(k_u, n_u)
    ci_o = wilson_ci(k_o, n_o)

    bins = [0.0, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, float("inf")]
    labels = ["<0.25", "0.25-0.5", "0.5-1.0", "1.0-2.0", "2.0-4.0", "4.0-8.0", "8.0-16.0", ">=16.0"]
    ks["ratio_bin"] = pd.cut(ks["ratio"], bins=bins, labels=labels, right=False)

    bin_rows: list[dict[str, Any]] = []
    for lbl in labels:
        sub = ks[ks["ratio_bin"] == lbl]
        if sub.empty:
            continue
        k_b = int(sub["blowup"].sum())
        n_b = int(len(sub))
        lo, hi = wilson_ci(k_b, n_b)
        bin_rows.append(
            {
                "ratio_bin": lbl,
                "n_obs": n_b,
                "n_datasets": int(sub["dataset"].nunique()),
                "n_blowups": k_b,
                "blowup_pct": round(100.0 * k_b / n_b, 4),
                "blowup_ci_low_pct": round(100.0 * lo, 4),
                "blowup_ci_high_pct": round(100.0 * hi, 4),
                "spearman_mean": round(float(sub["spearman_bg_k"].mean()), 6),
                "top5_mean": round(float(sub["top5_jaccard_bg_k"].mean()), 6),
                "nmae_median": round(float(sub["nmae_bg_k"].median()), 6),
                "stability_mean": round(float(sub["repeat_stability"].mean()), 6),
            }
        )

    # Dataset-clustered inference (review 2026-12-08): the 512,000 rows are nested in 16 datasets,
    # 5 seeds and 100 instances, so Fisher's test on rows is descriptive only. The inferential test
    # treats the dataset as the unit: per dataset with both regimes, the blowup rate below p minus
    # the rate at or above p, tested by the exact two-sided Wilcoxon signed-rank test, with a
    # 95% dataset cluster-bootstrap interval for the pooled rate difference.
    per_ds = (
        ks.groupby(["dataset", "under_det"])["blowup"].agg(["sum", "count"]).unstack("under_det")
    )
    both = per_ds.dropna()
    rate_u = both[("sum", True)] / both[("count", True)]
    rate_o = both[("sum", False)] / both[("count", False)]
    diff = (rate_u - rate_o).to_numpy()
    nonzero = diff[diff != 0]
    w_stat, w_p = (
        wilcoxon(nonzero, alternative="two-sided", method="exact") if len(nonzero) > 0 else (np.nan, np.nan)
    )
    rng = np.random.default_rng(20261208)
    k_u_ds = both[("sum", True)].to_numpy()
    n_u_ds = both[("count", True)].to_numpy()
    k_o_ds = both[("sum", False)].to_numpy()
    n_o_ds = both[("count", False)].to_numpy()
    boot = np.empty(2000)
    for b in range(2000):
        idx = rng.integers(0, len(both), len(both))
        boot[b] = k_u_ds[idx].sum() / n_u_ds[idx].sum() - k_o_ds[idx].sum() / n_o_ds[idx].sum()

    # Also check strict budget >= 128 blowups
    ge128 = ks[ks["budget"] >= 128]
    summary = {
        "under_det_n_obs": n_u,
        "under_det_n_blowups": k_u,
        "under_det_blowup_pct": round(100.0 * k_u / max(n_u, 1), 4),
        "under_det_ci_pct": [round(100.0 * ci_u[0], 4), round(100.0 * ci_u[1], 4)],
        "under_det_med_nmae": round(float(u_df["nmae_bg_k"].median()), 6),
        "under_det_mean_spearman": round(float(u_df["spearman_bg_k"].mean()), 6),
        "over_det_n_obs": n_o,
        "over_det_n_blowups": k_o,
        "over_det_blowup_pct": round(100.0 * k_o / max(n_o, 1), 6),
        "over_det_ci_pct": [round(100.0 * ci_o[0], 6), round(100.0 * ci_o[1], 6)],
        "over_det_med_nmae": round(float(o_df["nmae_bg_k"].median()), 6),
        "over_det_mean_spearman": round(float(o_df["spearman_bg_k"].mean()), 6),
        "total_blowups": k_u + k_o,
        "pct_blowups_in_under_det": round(100.0 * k_u / max(k_u + k_o, 1), 2),
        "fisher_odds_ratio": round(float(odds_ratio), 2),
        "fisher_p_value": float(p_fisher),
        "cluster_n_datasets_both_regimes": int(len(both)),
        "cluster_n_datasets_with_underdet_blowup": int((k_u_ds > 0).sum()),
        "cluster_n_datasets_rate_under_gt_over": int((diff > 0).sum()),
        "cluster_n_datasets_rate_under_lt_over": int((diff < 0).sum()),
        "cluster_wilcoxon_stat": float(w_stat),
        "cluster_wilcoxon_p_value": float(w_p),
        "cluster_rate_diff_pct": round(100.0 * (k_u_ds.sum() / n_u_ds.sum() - k_o_ds.sum() / n_o_ds.sum()), 4),
        "cluster_rate_diff_ci_pct": [
            round(100.0 * float(np.percentile(boot, 2.5)), 4),
            round(100.0 * float(np.percentile(boot, 97.5)), 4),
        ],
        "blowups_at_budget_ge_128": int(ge128["blowup"].sum()),
        "n_obs_at_budget_ge_128": int(len(ge128)),
    }
    return pd.DataFrame(bin_rows), summary


def _pareto_mask(cost: np.ndarray, quality: np.ndarray, higher_is_better: bool = True) -> np.ndarray:
    """Return boolean mask of non-dominated points (lower cost, better quality)."""
    n = len(cost)
    keep = np.ones(n, dtype=bool)
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            better_or_eq_cost = cost[j] <= cost[i]
            if higher_is_better:
                better_or_eq_q = quality[j] >= quality[i]
                strictly_better = (cost[j] < cost[i]) or (quality[j] > quality[i])
            else:
                better_or_eq_q = quality[j] <= quality[i]
                strictly_better = (cost[j] < cost[i]) or (quality[j] < quality[i])
            if better_or_eq_cost and better_or_eq_q and strictly_better:
                keep[i] = False
                break
    return keep


def compute_h3_pareto(df: pd.DataFrame, by_cell: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Compute KernelSHAP 2D (K x nsamples) Pareto frontier vs K=500 reference and wall-time share."""
    ks_cell = by_cell[by_cell["explainer"] == "kernelshap"].copy()
    agg = (
        ks_cell.groupby(["background_size", "budget"], as_index=False)
        .agg(
            spearman_ref=("spearman_ref", "mean"),
            top3_ref=("top3_jaccard_ref", "mean"),
            top5_ref=("top5_jaccard_ref", "mean"),
            nmae_ref=("nmae_ref", "mean"),
            repeat_stability=("repeat_stability", "mean"),
            wall_seconds=("wall_seconds", "mean"),
            model_rows=("model_rows", "mean"),
            spearman_bg_k=("spearman_bg_k", "mean"),
            nmae_bg_k=("nmae_bg_k", "mean"),
        )
        .sort_values(["background_size", "budget"])
        .reset_index(drop=True)
    )
    agg["pareto_spearman_time"] = _pareto_mask(agg["wall_seconds"].to_numpy(), agg["spearman_ref"].to_numpy(), True)
    agg["pareto_top5_time"] = _pareto_mask(agg["wall_seconds"].to_numpy(), agg["top5_ref"].to_numpy(), True)
    agg["pareto_nmae_time"] = _pareto_mask(agg["wall_seconds"].to_numpy(), agg["nmae_ref"].to_numpy(), False)
    agg["pareto_spearman_rows"] = _pareto_mask(agg["model_rows"].to_numpy(), agg["spearman_ref"].to_numpy(), True)
    agg["pareto_nmae_rows"] = _pareto_mask(agg["model_rows"].to_numpy(), agg["nmae_ref"].to_numpy(), False)

    # Exact wall-time share across full sweep (3 repeats per cell)
    wt = df.groupby(["explainer", "background_size"])["wall_seconds"].sum() * 3.0
    total_sec = float(wt.sum())
    shares = {f"{exp}_bg{bg}": round(100.0 * float(val) / total_sec, 2) for (exp, bg), val in wt.items()}
    shares["total_sweep_core_hours"] = round(total_sec / 3600.0, 2)

    # Key direct comparison: K=10/2048 vs K=50/256 vs K=50/512 vs K=100/512 vs K=500/512
    def _row(k: int, b: int) -> dict[str, Any]:
        r = agg[(agg["background_size"] == k) & (agg["budget"] == b)].iloc[0]
        return {
            "spearman_ref": round(float(r["spearman_ref"]), 4),
            "top5_ref": round(float(r["top5_ref"]), 4),
            "nmae_ref": round(float(r["nmae_ref"]), 4),
            "wall_seconds": round(float(r["wall_seconds"]), 4),
            "model_rows": int(round(float(r["model_rows"]))),
        }

    summary = {
        "wall_time_shares_pct": shares,
        "k10_b2048": _row(10, 2048),
        "k50_b256": _row(50, 256),
        "k50_b512": _row(50, 512),
        "k100_b512": _row(100, 512),
        "k500_b512": _row(500, 512),
        "k500_b2048": _row(500, 2048),
        "n_pareto_spearman_time": int(agg["pareto_spearman_time"].sum()),
        "n_pareto_nmae_time": int(agg["pareto_nmae_time"].sum()),
    }
    return agg, summary


def compute_h4_feature_type_split(df: pd.DataFrame, cfg: dict[str, Any]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Compare pure-numeric vs mixed/categorical datasets on LIME (5k, 10k) vs KernelSHAP (bg=100, 512 & 2048)."""
    stratum_map = {d["key"]: d["stratum"] for d in cfg["dataset"]}
    rows: list[dict[str, Any]] = []
    for ds, grp in df.groupby("dataset", sort=True):
        p_dim = int(grp["n_features"].iloc[0])
        ftype = "pure_numeric" if ds in PURE_NUMERIC_DATASETS else "mixed_or_categorical"
        k512 = grp[(grp["explainer"] == "kernelshap") & (grp["background_size"] == 100) & (grp["budget"] == 512)]
        k2048 = grp[(grp["explainer"] == "kernelshap") & (grp["background_size"] == 100) & (grp["budget"] == 2048)]
        l5k = grp[(grp["explainer"] == "lime") & (grp["budget"] == 5000)]
        l10k = grp[(grp["explainer"] == "lime") & (grp["budget"] == 10000)]

        entry = {
            "dataset": ds,
            "stratum": stratum_map.get(ds, "unknown"),
            "feature_type": ftype,
            "p_encoded": p_dim,
            "ks512_spearman": round(float(k512["spearman_bg_k"].mean()), 6),
            "ks512_top5": round(float(k512["top5_jaccard_bg_k"].mean()), 6),
            "ks512_nmae": round(float(k512["nmae_bg_k"].median()), 6),
            "ks512_stab": round(float(k512["repeat_stability"].mean()), 6),
            "ks2048_spearman": round(float(k2048["spearman_bg_k"].mean()), 6),
            "ks2048_top5": round(float(k2048["top5_jaccard_bg_k"].mean()), 6),
            "ks2048_nmae": round(float(k2048["nmae_bg_k"].median()), 6),
            "ks2048_stab": round(float(k2048["repeat_stability"].mean()), 6),
            "lime5k_spearman": round(float(l5k["spearman_bg_k"].mean()), 6),
            "lime5k_top5": round(float(l5k["top5_jaccard_bg_k"].mean()), 6),
            "lime5k_nmae": round(float(l5k["nmae_bg_k"].median()), 6),
            "lime5k_stab": round(float(l5k["repeat_stability"].mean()), 6),
            "lime10k_spearman": round(float(l10k["spearman_bg_k"].mean()), 6),
            "lime10k_top5": round(float(l10k["top5_jaccard_bg_k"].mean()), 6),
            "lime10k_nmae": round(float(l10k["nmae_bg_k"].median()), 6),
            "lime10k_stab": round(float(l10k["repeat_stability"].mean()), 6),
        }
        entry["delta_stab_ks512_minus_lime5k"] = round(entry["ks512_stab"] - entry["lime5k_stab"], 6)
        entry["delta_nmae_lime5k_minus_ks512"] = round(entry["lime5k_nmae"] - entry["ks512_nmae"], 6)
        rows.append(entry)

    out = pd.DataFrame(rows).sort_values(["feature_type", "p_encoded"]).reset_index(drop=True)
    num = out[out["feature_type"] == "pure_numeric"]
    mix = out[out["feature_type"] == "mixed_or_categorical"]

    tests: dict[str, Any] = {
        "n_pure_numeric": int(len(num)),
        "n_mixed_or_categorical": int(len(mix)),
    }
    for col in (
        "lime5k_stab",
        "lime10k_stab",
        "lime5k_nmae",
        "lime10k_nmae",
        "ks512_stab",
        "ks512_nmae",
        "delta_stab_ks512_minus_lime5k",
        "delta_nmae_lime5k_minus_ks512",
    ):
        a = num[col].to_numpy(dtype=np.float64)
        b = mix[col].to_numpy(dtype=np.float64)
        u_stat, p_mwu = mannwhitneyu(a, b, alternative="two-sided", method="exact")
        p_perm = permutation_diff_pvalue(a, b, n_resamples=10000, seed=20261208)
        tests[col] = {
            "pure_numeric_mean": round(float(np.mean(a)), 4),
            "pure_numeric_median": round(float(np.median(a)), 4),
            "mixed_cat_mean": round(float(np.mean(b)), 4),
            "mixed_cat_median": round(float(np.median(b)), 4),
            "mwu_u": round(float(u_stat), 2),
            "mwu_p_exact": round(float(p_mwu), 6),
            "perm_p_10k": round(float(p_perm), 6),
        }
    return out, tests


def compute_h5_exactness(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Verify exact machine-precision agreement on exhaustive phoneme (p=5, budget >= 32)."""
    ph = df[(df["dataset"] == "phoneme") & (df["explainer"] == "kernelshap") & (df["budget"] >= 32)]
    tab = (
        ph.groupby(["model", "background_size"], as_index=False)
        .agg(
            n_obs=("spearman_bg_k", "size"),
            min_spearman=("spearman_bg_k", "min"),
            max_nmae=("nmae_bg_k", "max"),
            max_eff_err=("efficiency_error", "max"),
            min_top5=("top5_jaccard_bg_k", "min"),
        )
        .sort_values(["model", "background_size"])
        .reset_index(drop=True)
    )
    summary = {
        "n_exhaustive_obs": int(len(ph)),
        "global_min_spearman": float(tab["min_spearman"].min()),
        "global_max_nmae": float(tab["max_nmae"].max()),
        "global_max_eff_err": float(tab["max_eff_err"].max()),
        "global_min_top5": float(tab["min_top5"].min()),
    }
    return tab, summary


def compute_h4_posthoc(h4_df: pd.DataFrame) -> dict[str, Any]:
    """Post hoc width checks for the H4 feature-type split (review 2026-12-08, labelled post hoc).

    The prespecified H4 is about encoded width p; the feature-type split was found afterwards and
    the two groups differ in width. Report (a) Spearman rho between p and stability within each
    group, and (b) the split restricted to the width range both groups cover.
    """
    from scipy.stats import spearmanr

    out: dict[str, Any] = {}
    for ft, grp in h4_df.groupby("feature_type"):
        for col in ("lime5k_stab", "ks512_stab"):
            rho, p = spearmanr(grp["p_encoded"], grp[col])
            out[f"{ft}_{col}_vs_p_rho"] = round(float(rho), 4)
            out[f"{ft}_{col}_vs_p_pvalue"] = round(float(p), 6)
        out[f"{ft}_p_median"] = float(grp["p_encoded"].median())
    num = h4_df[h4_df["feature_type"] == "pure_numeric"]
    mix = h4_df[h4_df["feature_type"] != "pure_numeric"]
    lo = max(num["p_encoded"].min(), mix["p_encoded"].min())
    hi = min(num["p_encoded"].max(), mix["p_encoded"].max())
    band = h4_df[h4_df["p_encoded"].between(lo, hi)]
    out["overlap_p_range"] = [int(lo), int(hi)]
    for ft, grp in band.groupby("feature_type"):
        out[f"overlap_{ft}_n"] = int(len(grp))
        out[f"overlap_{ft}_lime5k_stab_min"] = round(float(grp["lime5k_stab"].min()), 4)
        out[f"overlap_{ft}_lime5k_stab_max"] = round(float(grp["lime5k_stab"].max()), 4)
    a = band.loc[band["feature_type"] == "pure_numeric", "lime5k_stab"].to_numpy()
    b = band.loc[band["feature_type"] != "pure_numeric", "lime5k_stab"].to_numpy()
    res = mannwhitneyu(a, b, alternative="two-sided", method="exact")
    out["overlap_lime5k_stab_mwu_u"] = float(res.statistic)
    out["overlap_lime5k_stab_mwu_p"] = round(float(res.pvalue), 6)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stage", choices=("smoke", "pilot", "full"), default="full")
    parser.add_argument("--work-dir", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--bootstrap-resamples", type=int, default=2000)
    parser.add_argument("--config", type=Path, default=lib.CONFIG_PATH)
    args = parser.parse_args(argv)

    cfg = lib.load_config(args.config)
    work_dir = args.work_dir.resolve() if args.work_dir is not None else (lib.ROOT / cfg["run"]["work_dir"])
    out_root = args.out_dir.resolve() if args.out_dir is not None else (lib.ROOT / cfg["run"]["output_dir"])
    out_dir = out_root / args.stage
    out_dir.mkdir(parents=True, exist_ok=True)

    df = analyze.load_stage_rows(work_dir, args.stage)
    by_cell = pd.read_csv(out_dir / "budget_curves_by_cell.csv")

    h1_df = compute_h1_multimetric_elbows(by_cell, cfg, resamples=int(args.bootstrap_resamples))
    h2_df, h2_sum = compute_h2_blowups(df)
    h3_df, h3_sum = compute_h3_pareto(df, by_cell)
    h4_df, h4_sum = compute_h4_feature_type_split(df, cfg)
    h5_df, h5_sum = compute_h5_exactness(df)

    h1_df.to_csv(out_dir / "h1_multimetric_elbows.csv", index=False)
    h2_df.to_csv(out_dir / "h2_underdetermined_blowups.csv", index=False)
    h3_df.to_csv(out_dir / "h3_pareto_frontier.csv", index=False)
    h4_df.to_csv(out_dir / "h4_feature_type_split.csv", index=False)
    h5_df.to_csv(out_dir / "h5_exactness_verification.csv", index=False)

    # Extract concise H1 headline elbows (bg=100 for KernelSHAP, bg=0 for LIME)
    h1_headline = h1_df[
        ((h1_df["explainer"] == "kernelshap") & (h1_df["background_size"] == 100) & (h1_df["reference_mode"] == "within_bg"))
        | ((h1_df["explainer"] == "lime") & (h1_df["background_size"] == 0) & (h1_df["reference_mode"] == "within_bg"))
    ].to_dict(orient="records")

    payload = {
        "stage": args.stage,
        "n_raw_rows": int(len(df)),
        "n_datasets": int(df["dataset"].nunique()),
        "bootstrap_resamples": int(args.bootstrap_resamples),
        "h1_headline_elbows": h1_headline,
        "h2_underdetermined": h2_sum,
        "h3_pareto": h3_sum,
        "h4_feature_type_tests": h4_sum,
        "h4_posthoc_width_checks": compute_h4_posthoc(h4_df),
        "h5_exactness": h5_sum,
    }
    (out_dir / "hypothesis_summary.json").write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    print(f"[paper_h_hypotheses] wrote H1-H5 tables + hypothesis_summary.json to {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
