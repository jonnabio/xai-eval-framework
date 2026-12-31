#!/usr/bin/env python3
"""Table generators for Paper I (Tables 1 to 4 and Supplement Table S3).

Every cell value is derived strictly from committed artifacts via the loaded
artifact dictionary (zero hand-typed numbers). Unicode minus U+2212 is used
for negative numbers (RCA-007).
"""
from __future__ import annotations

import math
import statistics

from claims_paper_i import MINUS, fmt_fixed, fmt_plain_int, fmt_pval_sci_plain

FAMILY_LABELS = {"lr": "LR", "rf": "RF", "xgb": "XGB", "mlp": "MLP"}
EXPLAINER_LABELS = {"treeshap": "TreeSHAP", "kernelshap": "KernelSHAP", "lime": "LIME"}
PAIR_LABELS = {"rf_vs_xgb": "RF vs. XGB", "rf_vs_mlp": "RF vs. MLP", "xgb_vs_mlp": "XGB vs. MLP"}


def table1_datasets(artifacts: dict) -> tuple[list[str], list[list[str]]]:
    """Table 1 (D2a): 16-dataset pool, OpenML ID, stratum, encoded width p, and top-k."""
    cfg = artifacts["cfg"]
    headers = ["Dataset", "OpenML ID", "Stratum", "p", "k"]
    rows: list[list[str]] = []
    for ds_entry in sorted(cfg["dataset"], key=lambda d: d["key"]):
        rows.append([
            ds_entry["key"],
            fmt_plain_int(ds_entry["id"]),
            ds_entry["stratum"],
            fmt_plain_int(ds_entry["encoded_p"]),
            fmt_plain_int(ds_entry["top_k"]),
        ])
    return headers, rows


def table_s3_auc(artifacts: dict) -> tuple[list[str], list[list[str]]]:
    """Table S3 (D2a): Per-family median test AUC, spread, and within-tolerance counts."""
    cfg = artifacts["cfg"]
    metas = {(m["dataset"], m["family"]): m for m in artifacts["metas"]}
    headers = [
        "Dataset",
        "LR AUC (spread) [in]",
        "RF AUC (spread) [in]",
        "XGB AUC (spread) [in]",
        "MLP AUC (spread) [in]",
    ]
    rows: list[list[str]] = []
    for ds_entry in sorted(cfg["dataset"], key=lambda d: d["key"]):
        ds = ds_entry["key"]
        row = [ds]
        for fam in ("lr", "rf", "xgb", "mlp"):
            m = metas[(ds, fam)]
            auc = fmt_fixed(float(m["median_test_auc"]), 3)
            spr = fmt_fixed(float(m["auc_spread"]), 3)
            nw = int(m["n_within_tolerance"])
            nm = int(m["n_models"])
            mark = "*" if nw == nm else ""
            row.append(f"{auc} ({spr}) [{nw}/{nm}{mark}]")
        rows.append(row)
    return headers, rows


def table2_primary(artifacts: dict) -> tuple[list[str], list[list[str]]]:
    """Table 2: Primary confirmatory results for H1, H2, H3, and H4 (n = 16 datasets)."""
    prim = artifacts["summary"]["primary_hypotheses"]
    headers = ["Hyp.", "Arm / Comparison", "Effect / Count", "Stat.", "Raw p", "Holm p", "Outcome"]
    rows: list[list[str]] = []

    for r in prim["H1"]:
        ex = EXPLAINER_LABELS[r["explainer"]]
        fam = FAMILY_LABELS[r["family"]]
        dec = "Supported" if float(r["p_holm"]) < 0.05 else "Not supported"
        rows.append([
            "H1", f"{ex} / {fam}",
            fmt_fixed(r["median_diff"], 4, signed=True),
            f"W = {fmt_fixed(r['statistic'], 1)}",
            fmt_pval_sci_plain(r["p_value"]),
            fmt_pval_sci_plain(r["p_holm"]),
            dec,
        ])

    for r in prim["H2"]:
        ex = EXPLAINER_LABELS[r["explainer"]]
        fam = FAMILY_LABELS[r["family"]]
        dec = "Supported" if float(r["p_holm"]) < 0.05 else "Not supported"
        rows.append([
            "H2", f"{ex} / {fam}",
            fmt_fixed(r["median_diff"], 4, signed=True),
            f"W = {fmt_fixed(r['statistic'], 1)}",
            fmt_pval_sci_plain(r["p_value"]),
            fmt_pval_sci_plain(r["p_holm"]),
            dec,
        ])

    for r in prim["H3"]:
        ex = EXPLAINER_LABELS[r["explainer"]]
        fam = FAMILY_LABELS[r["family"]]
        nb = int(r["n_below_tau"])
        nd = int(r["n_datasets"])
        pct = fmt_fixed(float(r["share_below_tau"]) * 100.0, 1)
        med = fmt_fixed(r["median_across_datasets"], 4)
        lo = fmt_fixed(r["bootstrap_ci95_low"], 4)
        hi = fmt_fixed(r["bootstrap_ci95_high"], 4)
        dec = "Supported" if r["meets_half_rule"] else "Not supported"
        rows.append([
            "H3", f"{ex} / {fam}",
            f"{nb}/{nd} ({pct}%); med {med} [{lo}, {hi}]",
            "\u2014", "\u2014", "\u2014", dec,
        ])

    h4 = prim["H4"]
    fr = h4["friedman"]
    rows.append([
        "H4", "KernelSHAP (RF, XGB, MLP)",
        "Omnibus Friedman (two-sided)",
        f"\u03c7\u00b2 = {fmt_fixed(fr['statistic'], 3)}",
        fmt_fixed(fr["p_value"], 4),
        "\u2014",
        "Supported" if float(fr["p_value"]) < 0.05 else "Not supported",
    ])
    for pw in h4["pairwise"]:
        dec = "Significant" if float(pw["p_holm"]) < 0.05 else "Not significant"
        rows.append([
            "H4", f"KernelSHAP ({PAIR_LABELS[pw['pair']]})",
            fmt_fixed(pw["median_diff"], 4, signed=True),
            f"W = {fmt_fixed(pw['statistic'], 1)}",
            fmt_fixed(pw["p_value"], 4),
            fmt_fixed(pw["p_holm"], 4),
            dec,
        ])
    return headers, rows


def table3_sensitivity(artifacts: dict) -> tuple[list[str], list[list[str]]]:
    """Table 3: Within-AUC-tolerance (+/-0.01) sensitivity analysis for H1-H4."""
    sens = artifacts["summary"]["sensitivity_within_auc_tolerance"]
    headers = ["Hyp.", "Arm / Comparison", "n", "Effect / Count", "Stat.", "Raw p", "Holm p"]
    rows: list[list[str]] = []

    for r in sens["H1"]:
        ex = EXPLAINER_LABELS[r["explainer"]]
        fam = FAMILY_LABELS[r["family"]]
        rows.append([
            "H1", f"{ex} / {fam}", fmt_plain_int(r["n"]),
            fmt_fixed(r["median_diff"], 4, signed=True),
            f"W = {fmt_fixed(r['statistic'], 1)}",
            fmt_pval_sci_plain(r["p_value"]),
            fmt_pval_sci_plain(r["p_holm"]),
        ])

    for r in sens["H2"]:
        ex = EXPLAINER_LABELS[r["explainer"]]
        fam = FAMILY_LABELS[r["family"]]
        rows.append([
            "H2", f"{ex} / {fam}", fmt_plain_int(r["n"]),
            fmt_fixed(r["median_diff"], 4, signed=True),
            f"W = {fmt_fixed(r['statistic'], 1)}",
            fmt_fixed(r["p_value"], 4),
            fmt_fixed(r["p_holm"], 4),
        ])

    for r in sens["H3"]:
        ex = EXPLAINER_LABELS[r["explainer"]]
        fam = FAMILY_LABELS[r["family"]]
        nb = int(r["n_below_tau"])
        nd = int(r["n_datasets"])
        pct = fmt_fixed(float(r["share_below_tau"]) * 100.0, 1)
        med = fmt_fixed(r["median_across_datasets"], 4)
        lo = fmt_fixed(r["bootstrap_ci95_low"], 4)
        hi = fmt_fixed(r["bootstrap_ci95_high"], 4)
        rows.append([
            "H3", f"{ex} / {fam}", fmt_plain_int(nd),
            f"{nb}/{nd} ({pct}%); med {med} [{lo}, {hi}]",
            "\u2014", "\u2014", "\u2014",
        ])

    h4 = sens["H4"]
    fr = h4["friedman"]
    rows.append([
        "H4", "KernelSHAP (RF, XGB, MLP)", fmt_plain_int(fr["n_datasets"]),
        "Omnibus Friedman (two-sided)",
        f"\u03c7\u00b2 = {fmt_fixed(fr['statistic'], 2)}",
        fmt_fixed(fr["p_value"], 4),
        "\u2014",
    ])
    for pw in h4["pairwise"]:
        rows.append([
            "H4", f"KernelSHAP ({PAIR_LABELS[pw['pair']]})", fmt_plain_int(pw["n"]),
            fmt_fixed(pw["median_diff"], 4, signed=True),
            f"W = {fmt_fixed(pw['statistic'], 1)}",
            fmt_fixed(pw["p_value"], 3),
            fmt_fixed(pw["p_holm"], 3),
        ])
    return headers, rows


def table4_exploratory(artifacts: dict) -> tuple[list[str], list[list[str]]]:
    """Table 4: Exploratory secondary measures (unadjusted p across 44 correlations)."""
    expl = artifacts["summary"]["exploratory_secondary"]

    # Index medians by (explainer, family)
    cons_grp: dict[tuple[str, str], list[dict]] = {}
    for r in expl["prediction_consensus"]:
        cons_grp.setdefault((r["explainer"], r["family"]), []).append(r)

    glob_grp: dict[tuple[str, str], list[dict]] = {}
    for r in expl["global_importance"]:
        glob_grp.setdefault((r["explainer"], r["family"]), []).append(r)

    corr_idx = {
        (r["relation"], r["family"], r["explainer"]): r
        for r in expl["cross_dataset_correlations"]
    }

    order = [
        ("treeshap", "rf"), ("treeshap", "xgb"),
        ("kernelshap", "lr"), ("kernelshap", "rf"), ("kernelshap", "xgb"), ("kernelshap", "mlp"),
        ("lime", "lr"), ("lime", "rf"), ("lime", "xgb"), ("lime", "mlp"),
    ]
    headers = [
        "Arm",
        "Cons. / Non-c. Jaccard",
        "Global \u03c1 (Retr. sh.)",
        "AUC spr. \u03c1 (p)",
        "Width p \u03c1 (p)",
        "Collinearity (med / max / cond) vs. seed",
    ]
    rows: list[list[str]] = []
    for ex, fam in order:
        crows = cons_grp[(ex, fam)]
        cj_vals = [float(r["consensus_median_jaccard"]) for r in crows
                   if r["consensus_median_jaccard"] is not None and not math.isnan(float(r["consensus_median_jaccard"]))]
        nj_vals = [float(r["non_consensus_median_jaccard"]) for r in crows
                   if r["non_consensus_median_jaccard"] is not None and not math.isnan(float(r["non_consensus_median_jaccard"]))]
        cj = fmt_fixed(statistics.median(cj_vals), 3)
        nj = fmt_fixed(statistics.median(nj_vals), 3)

        grows = glob_grp[(ex, fam)]
        gsp = fmt_fixed(statistics.median(float(r["global_median_spearman"]) for r in grows), 3)
        grs = fmt_fixed(statistics.median(float(r["global_retraining_share"]) for r in grows), 3)

        ca = corr_idx[("auc_spread_vs_retraining_jaccard", fam, ex)]
        ca_s = f"{fmt_fixed(ca['spearman_rho'], 3, signed=True)} ({fmt_fixed(ca['p_value'], 4)})"

        cp = corr_idx[("encoded_p_vs_retraining_jaccard", fam, ex)]
        cp_s = f"{fmt_fixed(cp['spearman_rho'], 3, signed=True)} ({fmt_fixed(cp['p_value'], 3)})"

        if fam == "lr":
            col_s = "\u2014 (seed = 0)"
        else:
            c1 = corr_idx[("collinearity_median_r_vs_seed_share", fam, ex)]
            c2 = corr_idx[("collinearity_max_r_vs_seed_share", fam, ex)]
            c3 = corr_idx[("collinearity_cond_vs_seed_share", fam, ex)]
            col_s = (
                f"{fmt_fixed(c1['spearman_rho'], 3, signed=True)} ({fmt_fixed(c1['p_value'], 3)}) / "
                f"{fmt_fixed(c2['spearman_rho'], 3, signed=True)} ({fmt_fixed(c2['p_value'], 3)}) / "
                f"{fmt_fixed(c3['spearman_rho'], 3, signed=True)} ({fmt_fixed(c3['p_value'], 3)})"
            )
        rows.append([
            f"{EXPLAINER_LABELS[ex]} / {FAMILY_LABELS[fam]}",
            f"{cj} / {nj}",
            f"{gsp} ({grs})",
            ca_s,
            cp_s,
            col_s,
        ])
    return headers, rows


TABLES = {
    "tbl:datasets": table1_datasets,
    "tbl:primary": table2_primary,
    "tbl:sensitivity": table3_sensitivity,
    "tbl:exploratory": table4_exploratory,
    "tbl:auc_diagnostics": table_s3_auc,
}


def render_markdown_table(headers: list[str], rows: list[list[str]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for r in rows:
        lines.append("| " + " | ".join(r) + " |")
    return "\n".join(lines)
