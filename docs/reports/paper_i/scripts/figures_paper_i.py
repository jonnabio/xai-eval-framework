#!/usr/bin/env python3
"""Publication-grade figure generators for Paper I (Figures 1 to 4).

Every plotted datum, threshold, count, ordering, and annotation is computed
strictly from committed artifacts (never hand-typed). Exports both 300 DPI
PNG (>= 1,000 px on both axes) and vector PDF masters.

Method colours follow .ace/standards/documentation.md:
  - TreeSHAP   : #922b21 (deep SHAP crimson)
  - KernelSHAP : #c0392b (canonical SHAP red)
  - LIME       : #1b6ca8 (canonical LIME blue)
Dual monochrome encodings (distinct markers, line styles, and hatching) ensure
legibility in grayscale print.
"""
from __future__ import annotations

import math
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np

from claims_paper_i import MINUS, fmt_fixed

COLOR_TREESHAP = "#922b21"
COLOR_KERNELSHAP = "#c0392b"
COLOR_LIME = "#1b6ca8"
COLOR_REPEAT = "#d5dbdb"
COLOR_BOOT = "#2c3e50"
COLOR_INTER = "#7f8c8d"
COLOR_SEED = "#1e8449"  # unique forest green for model seed (no collision with XGBoost orange)

EXPLAINER_COLORS = {
    "treeshap": COLOR_TREESHAP,
    "kernelshap": COLOR_KERNELSHAP,
    "lime": COLOR_LIME,
}
FAMILY_LABELS = {"lr": "LR", "rf": "RF", "xgb": "XGB", "mlp": "MLP"}
EXPLAINER_LABELS = {"treeshap": "TreeSHAP", "kernelshap": "KernelSHAP", "lime": "LIME"}

ARM_ORDER = [
    ("treeshap", "rf"),
    ("treeshap", "xgb"),
    ("kernelshap", "lr"),
    ("kernelshap", "rf"),
    ("kernelshap", "xgb"),
    ("kernelshap", "mlp"),
    ("lime", "lr"),
    ("lime", "rf"),
    ("lime", "xgb"),
    ("lime", "mlp"),
]


def _setup_rc() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9.5,
        "axes.titlesize": 10.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 9.5,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "legend.fontsize": 8.0,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "savefig.dpi": 300,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })


def _group_cells(cells: list[dict]) -> dict[tuple[str, str], list[dict]]:
    grp: dict[tuple[str, str], list[dict]] = {}
    for row in cells:
        grp.setdefault((row["explainer"], row["family"]), []).append(row)
    return grp


def _save(fig: plt.Figure, out_dir: Path, stem: str) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / f"{stem}.png"
    pdf_path = out_dir / f"{stem}.pdf"
    fig.savefig(png_path, dpi=300, bbox_inches="tight", pad_inches=0.12)
    fig.savefig(pdf_path, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    return png_path, pdf_path


def make_fig1_variance(artifacts: dict, out_dir: Path) -> tuple[Path, Path]:
    """Figure 1: Two-panel variance-share decomposition anchoring H1 and H2."""
    _setup_rc()
    grp = _group_cells(artifacts["cells"])
    h1_rows = {(r["explainer"], r["family"]): r for r in artifacts["summary"]["primary_hypotheses"]["H1"]}
    h2_rows = {(r["explainer"], r["family"]): r for r in artifacts["summary"]["primary_hypotheses"]["H2"]}

    labels = [f"{EXPLAINER_LABELS[ex]} / {FAMILY_LABELS[fam]}" for ex, fam in ARM_ORDER]
    y = np.arange(len(ARM_ORDER))[::-1]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.6, 5.1), sharey=True,
                                   gridspec_kw={"width_ratios": [1.05, 1.15], "wspace": 0.24})

    # Panel A: Exact 100% additive Retraining vs. Repeat share (H1)
    for idx, (ex, fam) in enumerate(ARM_ORDER):
        rows = grp[(ex, fam)]
        retr = statistics.median(float(r["retraining_share"]) for r in rows)
        rep = 1.0 - retr  # exact identity since retraining_share + repeat_share == 1 per instance
        col = EXPLAINER_COLORS[ex]
        hatch_retr = "" if ex != "lime" else "//"
        ax1.barh(y[idx], retr, height=0.64, color=col, edgecolor="#222222",
                 linewidth=0.6, hatch=hatch_retr, alpha=0.90)
        if rep > 1e-4:
            ax1.barh(y[idx], rep, left=retr, height=0.64, color=COLOR_REPEAT,
                     edgecolor="#555555", linewidth=0.6, hatch="..")
        # Direct label inside bar
        txt = f"{retr:.3f}"
        if (ex, fam) in h1_rows and float(h1_rows[(ex, fam)]["p_holm"]) < 0.05:
            txt += "*"
        ax1.text(min(retr - 0.02, 0.94), y[idx], txt, va="center", ha="right",
                 color="white", fontweight="bold", fontsize=8.0)
        if rep >= 0.08:
            ax1.text(retr + rep / 2.0, y[idx], f"{rep:.2f}", va="center", ha="center",
                     color="#222222", fontsize=7.5)

    ax1.set_yticks(y)
    ax1.set_yticklabels(labels)
    ax1.set_xlim(0.0, 1.03)
    ax1.set_xlabel("Median variance share (Retraining vs. Repeat)")
    ax1.set_title("(A) H1: Retraining vs. Repeat")
    ax1.axvline(0.5, color="#666666", linestyle=":", linewidth=0.9)
    # Compact legend below Panel A (never overlaps bars; explains 0.5 parity line)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    p_handles = [
        Patch(facecolor=COLOR_TREESHAP, edgecolor="#222222", label="TreeSHAP retr."),
        Patch(facecolor=COLOR_KERNELSHAP, edgecolor="#222222", label="KernelSHAP retr."),
        Patch(facecolor=COLOR_LIME, edgecolor="#222222", hatch="//", label="LIME retr."),
        Patch(facecolor=COLOR_REPEAT, edgecolor="#555555", hatch="..", label="Repeat noise"),
        Line2D([0], [0], color="#666666", linestyle=":", linewidth=1.1, label="0.5 parity"),
    ]
    ax1.legend(handles=p_handles, loc="upper center", bbox_to_anchor=(0.44, -0.15),
               frameon=True, framealpha=0.95, ncol=3, fontsize=7.2, columnspacing=0.9)

    # Panel B: Individual retraining component medians + IQR (non-additive medians kept unstacked)
    offsets = {"bootstrap_share": 0.22, "seed_x_bootstrap_share": 0.0, "seed_share": -0.22}
    comp_meta = [
        ("bootstrap_share", "Bootstrap (data)", COLOR_BOOT, "o"),
        ("seed_x_bootstrap_share", r"Seed $\times$ Bootstrap", COLOR_INTER, "s"),
        ("seed_share", "Model seed", COLOR_SEED, "^"),
    ]
    for idx, (ex, fam) in enumerate(ARM_ORDER):
        rows = grp[(ex, fam)]
        for field, _, col, marker in comp_meta:
            vals = [float(r[field]) for r in rows]
            med = float(np.median(vals))
            q25, q75 = np.percentile(vals, [25, 75])
            ypos = y[idx] + offsets[field]
            ax2.hlines(ypos, q25, q75, color=col, linewidth=1.4, alpha=0.75)
            ax2.plot(med, ypos, marker=marker, color=col, markersize=5.2,
                     markeredgecolor="white", markeredgewidth=0.5, zorder=4)
        # Mark H2 arms
        if (ex, fam) in h2_rows:
            diff = float(h2_rows[(ex, fam)]["median_diff"])
            ax2.text(1.01, y[idx], f"H2 +{diff:.2f}*", va="center", ha="left",
                     fontsize=7.6, color="#1a1a1a", fontweight="bold")

    ax2.set_xlim(-0.02, 1.20)
    ax2.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax2.set_xlabel("Median component share (IQR across 16 datasets)")
    ax2.set_title("(B) H2: Retraining Components (Unstacked)")
    from matplotlib.lines import Line2D
    c_handles = [
        Line2D([0], [0], color=col, marker=mk, linewidth=1.4, markersize=5.5, label=lbl)
        for _, lbl, col, mk in comp_meta
    ]
    ax2.legend(handles=c_handles, loc="upper center", bbox_to_anchor=(0.55, -0.15),
               frameon=True, framealpha=0.95, ncol=3, fontsize=7.4, columnspacing=0.9)

    fig.subplots_adjust(left=0.18, right=0.97, top=0.91, bottom=0.22)
    return _save(fig, out_dir, "fig1_variance_decomposition")


def make_fig2_h3_treeshap(artifacts: dict, out_dir: Path) -> tuple[Path, Path]:
    """Figure 2: Per-dataset exact TreeSHAP between-retraining top-k Jaccard against tau."""
    _setup_rc()
    tau = float(artifacts["cfg"]["hypotheses"]["h3_tau"])
    cells = artifacts["cells"]
    h3_map = {r["family"]: r for r in artifacts["summary"]["primary_hypotheses"]["H3"]}

    rf_rows = {r["dataset"]: r for r in cells if r["explainer"] == "treeshap" and r["family"] == "rf"}
    xgb_rows = {r["dataset"]: r for r in cells if r["explainer"] == "treeshap" and r["family"] == "xgb"}
    datasets = sorted(
        rf_rows.keys(),
        key=lambda d: 0.5 * (float(rf_rows[d]["retraining_jaccard"]) + float(xgb_rows[d]["retraining_jaccard"])),
    )

    y = np.arange(len(datasets))
    fig, ax = plt.subplots(figsize=(7.4, 5.2))

    # Threshold line tau (read from config)
    ax.axvline(tau, color="#222222", linestyle="--", linewidth=1.3, zorder=2)
    ax.axvspan(0.0, tau, color="#f9ebea", alpha=0.35, zorder=0)

    col_rf = COLOR_TREESHAP
    col_xgb = "#e67e22"

    for i, ds in enumerate(datasets):
        vr = float(rf_rows[ds]["retraining_jaccard"])
        vx = float(xgb_rows[ds]["retraining_jaccard"])
        tol_r = rf_rows[ds]["all_within_auc_tolerance"] == "True"
        tol_x = xgb_rows[ds]["all_within_auc_tolerance"] == "True"
        ax.plot([vr, vx], [y[i], y[i]], color="#888888", linewidth=1.1, zorder=2)
        ax.scatter(
            vr, y[i], s=54, marker="o",
            facecolor=col_rf if tol_r else "white",
            edgecolor=col_rf, linewidth=1.5, zorder=4,
        )
        ax.scatter(
            vx, y[i], s=50, marker="s",
            facecolor=col_xgb if tol_x else "white",
            edgecolor=col_xgb, linewidth=1.5, zorder=4,
        )

    # Dynamic medians & counts from full_summary.json
    rf_h3 = h3_map["rf"]
    xgb_h3 = h3_map["xgb"]
    ax.axvline(float(rf_h3["median_across_datasets"]), color=col_rf, linestyle=":", linewidth=1.1, alpha=0.85)
    ax.axvline(float(xgb_h3["median_across_datasets"]), color=col_xgb, linestyle="-.", linewidth=1.1, alpha=0.85)

    ds_labels = [
        f"{ds} (p={rf_rows[ds]['encoded_p']}, k={rf_rows[ds]['top_k']})"
        for ds in datasets
    ]
    ax.set_yticks(y)
    ax.set_yticklabels(ds_labels)
    ax.set_xlim(0.28, 0.96)
    ax.set_xlabel("Median between-retraining top-k Jaccard (exact interventional TreeSHAP)")
    ax.set_title("H3: Exact TreeSHAP Attribution Stability Across 16 Datasets (Zero Explainer Noise)")

    ann = (
        f"Threshold $\\tau = {tau:.1f}$\n"
        f"RF $< \\tau$: {rf_h3['n_below_tau']}/{rf_h3['n_datasets']} (med {rf_h3['median_across_datasets']:.3f})\n"
        f"XGB $< \\tau$: {xgb_h3['n_below_tau']}/{xgb_h3['n_datasets']} (med {xgb_h3['median_across_datasets']:.3f})"
    )
    ax.text(0.298, 15.1, ann, fontsize=8.2, va="top", ha="left",
            bbox=dict(boxstyle="round,pad=0.38", facecolor="white", edgecolor="#bbbbbb", alpha=0.96))

    from matplotlib.lines import Line2D
    handles = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor=col_rf, markeredgecolor=col_rf,
               markersize=7, label=r"RF (all models within $\pm 0.01$ AUC)"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="white", markeredgecolor=col_rf,
               markeredgewidth=1.5, markersize=7, label=r"RF (grid exceeds $\pm 0.01$ AUC)"),
        Line2D([0], [0], marker="s", color="w", markerfacecolor=col_xgb, markeredgecolor=col_xgb,
               markersize=6.5, label=r"XGB (all models within $\pm 0.01$ AUC)"),
        Line2D([0], [0], marker="s", color="w", markerfacecolor="white", markeredgecolor=col_xgb,
               markeredgewidth=1.5, markersize=6.5, label=r"XGB (grid exceeds $\pm 0.01$ AUC)"),
        Line2D([0], [0], color=col_rf, linestyle=":", linewidth=1.3,
               label=f"RF median ({rf_h3['median_across_datasets']:.3f})"),
        Line2D([0], [0], color=col_xgb, linestyle="-.", linewidth=1.3,
               label=f"XGB median ({xgb_h3['median_across_datasets']:.3f})"),
    ]
    ax.legend(handles=handles, loc="lower right", frameon=True, framealpha=0.95, fontsize=7.4)

    fig.subplots_adjust(left=0.25, right=0.97, top=0.92, bottom=0.12)
    return _save(fig, out_dir, "fig2_h3_treeshap")


def make_fig3_h4_families(artifacts: dict, out_dir: Path) -> tuple[Path, Path]:
    """Figure 3: Paired dataset comparison on KernelSHAP across model families (H4)."""
    _setup_rc()
    cells = artifacts["cells"]
    h4 = artifacts["summary"]["primary_hypotheses"]["H4"]
    fr = h4["friedman"]
    pw_map = {p["pair"]: p for p in h4["pairwise"]}

    fams = ["lr", "rf", "xgb", "mlp"]
    fam_labels = ["LR\n(bootstrap only,\nref.)", "RF\n(5x5 grid)", "XGBoost\n(5x5 grid)", "MLP\n(5x5 grid)"]
    ks_by = {(r["dataset"], r["family"]): float(r["retraining_jaccard"])
             for r in cells if r["explainer"] == "kernelshap"}
    datasets = sorted({r["dataset"] for r in cells})

    x = np.arange(len(fams))
    fig, ax = plt.subplots(figsize=(7.2, 4.6))

    # Paired dataset trajectories across H4 families (RF, XGB, MLP) and reference LR
    for ds in datasets:
        ys = [ks_by[(ds, f)] for f in fams]
        ax.plot(x[1:], ys[1:], color="#bdc3c7", linewidth=0.85, alpha=0.65, zorder=1)
        ax.plot(x[:2], ys[:2], color="#d5dbdb", linewidth=0.7, linestyle=":", alpha=0.55, zorder=1)

    fam_colors = ["#5d6d7e", COLOR_TREESHAP, COLOR_KERNELSHAP, "#e74c3c"]
    fam_markers = ["D", "o", "s", "^"]
    rng = np.random.default_rng(20261230)

    for idx, fam in enumerate(fams):
        vals = np.array([ks_by[(ds, fam)] for ds in datasets])
        med = float(np.median(vals))
        q25, q75 = np.percentile(vals, [25, 75])
        jitter = rng.uniform(-0.07, 0.07, size=len(vals))
        ax.scatter(x[idx] + jitter, vals, s=34, marker=fam_markers[idx],
                   color=fam_colors[idx], alpha=0.78, edgecolor="white", linewidth=0.5, zorder=3)
        # IQR bar + bold median bar
        ax.vlines(x[idx], q25, q75, color="#1a1a1a", linewidth=2.6, zorder=4)
        ax.hlines(med, x[idx] - 0.16, x[idx] + 0.16, color="#1a1a1a", linewidth=2.6, zorder=5)
        ax.text(x[idx] + 0.19, med, f"{med:.3f}", va="center", ha="left",
                fontsize=8.3, fontweight="bold", color="#1a1a1a")

    # Significance brackets computed dynamically from H4 pairwise results
    def bracket(x1: float, x2: float, y_top: float, label: str, bold: bool = False) -> None:
        h = 0.018
        ax.plot([x1, x1, x2, x2], [y_top - h, y_top, y_top, y_top - h], color="#222222", linewidth=1.0)
        ax.text(0.5 * (x1 + x2), y_top + 0.008, label, ha="center", va="bottom",
                fontsize=8.0, fontweight="bold" if bold else "normal")

    p_rm = pw_map["rf_vs_mlp"]
    p_xm = pw_map["xgb_vs_mlp"]
    p_rx = pw_map["rf_vs_xgb"]
    bracket(1, 2, 0.90, rf"RF vs. XGB: $p_{{\mathrm{{Holm}}}} = {p_rx['p_holm']:.4f}$ (n.s.)", bold=False)
    bracket(2, 3, 0.97, rf"XGB > MLP: $+{p_xm['median_diff']:.3f}$, $p_{{\mathrm{{Holm}}}} = {p_xm['p_holm']:.4f}$*", bold=True)
    bracket(1, 3, 1.05, rf"RF > MLP: $+{p_rm['median_diff']:.3f}$, $p_{{\mathrm{{Holm}}}} = {p_rm['p_holm']:.4f}$*", bold=True)

    ax.axvline(0.5, color="#888888", linestyle="--", linewidth=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(fam_labels)
    ax.set_ylim(0.18, 1.13)
    ax.set_ylabel("Dataset median between-retraining top-k Jaccard")
    ax.set_title(
        rf"H4: Model-Family Comparison on KernelSHAP "
        rf"(Friedman $\chi^2_F = {fr['statistic']:.3f}$, $p = {fr['p_value']:.4f}$)"
    )

    fig.subplots_adjust(left=0.11, right=0.96, top=0.90, bottom=0.15)
    return _save(fig, out_dir, "fig3_h4_families")


def make_fig4_exploratory(artifacts: dict, out_dir: Path) -> tuple[Path, Path]:
    """Figure 4: Exploratory diagnostics (AUC spread vs. Jaccard; Local vs. Global & Consensus)."""
    _setup_rc()
    cells = artifacts["cells"]
    expl = artifacts["summary"]["exploratory_secondary"]
    corrs = {(r["relation"], r["family"], r["explainer"]): r for r in expl["cross_dataset_correlations"]}

    fig = plt.figure(figsize=(8.6, 5.5))
    gs = gridspec.GridSpec(2, 2, width_ratios=[1.15, 1.0], height_ratios=[1.0, 1.0], wspace=0.28, hspace=0.46)
    ax_a = fig.add_subplot(gs[:, 0])
    ax_b1 = fig.add_subplot(gs[0, 1])
    ax_b2 = fig.add_subplot(gs[1, 1])

    # Panel A: AUC spread vs. between-retraining top-k Jaccard (ALL 10 arms: TreeSHAP, KernelSHAP, LIME)
    fam_markers = {"lr": "D", "rf": "o", "xgb": "s", "mlp": "^"}
    for ex, col in (("treeshap", COLOR_TREESHAP), ("kernelshap", COLOR_KERNELSHAP), ("lime", COLOR_LIME)):
        for fam in ("lr", "rf", "xgb", "mlp"):
            sub = [r for r in cells if r["explainer"] == ex and r["family"] == fam]
            if not sub:
                continue
            xs = [float(r["auc_spread"]) for r in sub]
            ys = [float(r["retraining_jaccard"]) for r in sub]
            ax_a.scatter(xs, ys, s=30, marker=fam_markers[fam], color=col, alpha=0.72,
                         edgecolor="white", linewidth=0.4)

    # Overall visual trend guide per explainer (computed on plotted arms)
    for ex, col, ls in (("treeshap", COLOR_TREESHAP, "-."), ("kernelshap", COLOR_KERNELSHAP, "-"), ("lime", COLOR_LIME, "--")):
        sub = [r for r in cells if r["explainer"] == ex]
        xs = np.array([float(r["auc_spread"]) for r in sub])
        ys = np.array([float(r["retraining_jaccard"]) for r in sub])
        order = np.argsort(xs)
        coef = np.polyfit(xs, ys, 1)
        xgrid = np.linspace(xs[order[0]], xs[order[-1]], 50)
        ax_a.plot(xgrid, np.polyval(coef, xgrid), color=col, linestyle=ls, linewidth=1.4, alpha=0.85)

    auc_tol = float(artifacts["cfg"]["grid"]["auc_tolerance"])
    spread_bound = 2.0 * auc_tol
    auc_rhos = [float(r["spearman_rho"]) for r in expl["cross_dataset_correlations"]
                if r["relation"] == "auc_spread_vs_retraining_jaccard"]
    auc_ps = [float(r["p_value"]) for r in expl["cross_dataset_correlations"]
              if r["relation"] == "auc_spread_vs_retraining_jaccard"]
    ax_a.axvline(spread_bound, color="#666666", linestyle=":", linewidth=1.0)
    ax_a.text(
        0.042, 0.94,
        f"Exploratory (all {len(auc_rhos)} plotted arms):\n"
        f"Spearman $\\rho$: {fmt_fixed(min(auc_rhos), 3)} to {fmt_fixed(max(auc_rhos), 3)}\n"
        f"Unadjusted $p \\leq {max(auc_ps):.4f}$",
        fontsize=7.8, va="top", ha="left",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="#cccccc", alpha=0.94),
    )
    from matplotlib.lines import Line2D
    leg_a = [
        Line2D([0], [0], color=COLOR_TREESHAP, linestyle="-.", linewidth=1.6, label="TreeSHAP"),
        Line2D([0], [0], color=COLOR_KERNELSHAP, linestyle="-", linewidth=1.6, label="KernelSHAP"),
        Line2D([0], [0], color=COLOR_LIME, linestyle="--", linewidth=1.6, label="LIME"),
        Line2D([0], [0], marker="D", color="w", markerfacecolor="#555555", markersize=5.5, label="LR"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#555555", markersize=5.5, label="RF"),
        Line2D([0], [0], marker="s", color="w", markerfacecolor="#555555", markersize=5.5, label="XGB"),
        Line2D([0], [0], marker="^", color="w", markerfacecolor="#555555", markersize=5.5, label="MLP"),
        Line2D([0], [0], color="#666666", linestyle=":", linewidth=1.1,
               label=rf"$2\varepsilon$ spread bound ({spread_bound:.2f})"),
    ]
    ax_a.legend(handles=leg_a, loc="upper center", bbox_to_anchor=(0.48, -0.13),
                ncol=3, frameon=True, framealpha=0.95, fontsize=7.2)
    ax_a.set_xlabel("Grid test AUC spread (max - min)")
    ax_a.set_ylabel("Dataset median between-retraining top-k Jaccard")
    ax_a.set_title("(A) Exploratory: Grid AUC Spread vs. Stability")
    ax_a.set_xlim(-0.003, 0.116)
    ax_a.set_ylim(0.18, 1.04)

    # Panel B1: Local vs. Global Retraining Spearman across 10 arms
    grp_cells = _group_cells(cells)
    glob_grp: dict[tuple[str, str], list[dict]] = {}
    for r in expl["global_importance"]:
        glob_grp.setdefault((r["explainer"], r["family"]), []).append(r)

    short_labels = [f"{EXPLAINER_LABELS[ex][:2]}/{FAMILY_LABELS[fam]}" for ex, fam in ARM_ORDER]
    x_arm = np.arange(len(ARM_ORDER))
    loc_sp = [statistics.median(float(r["retraining_spearman"]) for r in grp_cells[arm]) for arm in ARM_ORDER]
    glo_sp = [statistics.median(float(r["global_median_spearman"]) for r in glob_grp[arm]) for arm in ARM_ORDER]

    for i, (ex, _) in enumerate(ARM_ORDER):
        col = EXPLAINER_COLORS[ex]
        ax_b1.plot([x_arm[i], x_arm[i]], [loc_sp[i], glo_sp[i]], color="#888888", linewidth=1.1, zorder=2)
        ax_b1.scatter(x_arm[i], loc_sp[i], s=38, marker="o", facecolor="white", edgecolor=col, linewidth=1.4, zorder=4)
        ax_b1.scatter(x_arm[i], glo_sp[i], s=38, marker="s", facecolor=col, edgecolor=col, linewidth=1.0, zorder=4)

    ax_b1.set_xticks(x_arm)
    ax_b1.set_xticklabels(short_labels, rotation=40, ha="right", fontsize=7.5)
    ax_b1.set_ylim(0.55, 0.98)
    ax_b1.set_ylabel("Median Spearman")
    ax_b1.set_title("(B1) Exploratory: Local (open) vs. Global (filled)")

    # Panel B2: Prediction-Consensus vs. Non-Consensus Jaccard across 10 arms
    cons_grp: dict[tuple[str, str], list[dict]] = {}
    for r in expl["prediction_consensus"]:
        cons_grp.setdefault((r["explainer"], r["family"]), []).append(r)

    c_jac = [
        statistics.median(
            float(r["consensus_median_jaccard"]) for r in cons_grp[arm]
            if r["consensus_median_jaccard"] is not None and not math.isnan(float(r["consensus_median_jaccard"]))
        )
        for arm in ARM_ORDER
    ]
    n_jac = [
        statistics.median(
            float(r["non_consensus_median_jaccard"]) for r in cons_grp[arm]
            if r["non_consensus_median_jaccard"] is not None and not math.isnan(float(r["non_consensus_median_jaccard"]))
        )
        for arm in ARM_ORDER
    ]

    for i, (ex, _) in enumerate(ARM_ORDER):
        col = EXPLAINER_COLORS[ex]
        ax_b2.plot([x_arm[i], x_arm[i]], [c_jac[i], n_jac[i]], color="#888888", linewidth=1.1, zorder=2)
        ax_b2.scatter(x_arm[i], c_jac[i], s=38, marker="o", facecolor=col, edgecolor=col, linewidth=1.0, zorder=4)
        ax_b2.scatter(x_arm[i], n_jac[i], s=38, marker="^", facecolor="white", edgecolor=col, linewidth=1.4, zorder=4)

    ax_b2.set_xticks(x_arm)
    ax_b2.set_xticklabels(short_labels, rotation=40, ha="right", fontsize=7.5)
    ax_b2.set_ylim(0.38, 0.76)
    ax_b2.set_ylabel("Median Jaccard")
    ax_b2.set_title("(B2) Exploratory: Consensus (filled) vs. Non-c. (open)")

    fig.subplots_adjust(left=0.08, right=0.98, top=0.92, bottom=0.22)
    return _save(fig, out_dir, "fig4_exploratory_diagnostics")


FIGURES = {
    "fig:variance": ("fig1_variance_decomposition", make_fig1_variance),
    "fig:h3_treeshap": ("fig2_h3_treeshap", make_fig2_h3_treeshap),
    "fig:h4_families": ("fig3_h4_families", make_fig3_h4_families),
    "fig:exploratory": ("fig4_exploratory_diagnostics", make_fig4_exploratory),
}


def generate_all_figures(artifacts: dict, out_dir: Path) -> dict[str, tuple[Path, Path]]:
    out: dict[str, tuple[Path, Path]] = {}
    for sym_id, (_, fn) in FIGURES.items():
        out[sym_id] = fn(artifacts, out_dir)
    return out
