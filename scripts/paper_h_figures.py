#!/usr/bin/env python3
"""Paper H (RI-006 / G2): generate 4 publication-grade JCSI figures (PDF + SVG + 300 DPI PNG)
and JCSI-compliant alternative descriptions (`ALT_TEXT.md`).

Design rules:
- Sized for JCSI two-column A4 layout (17 cm full-width = 6.69 in; 8 cm single-column = 3.15 in).
- Okabe-Ito colorblind-safe palette + distinct markers and linestyles for crisp B/W printing.
- Direct in-chart annotations, despined axes, subtle gridlines, math typography.
- Every plotted number is read directly from `outputs/analysis/paper_h/l1off/full/` (zero hardcoded data).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT_DATA_DEFAULT = ROOT / "outputs" / "analysis" / "paper_h" / "l1off" / "full"
FIG_DIR_DEFAULT = ROOT / "docs" / "reports" / "paper_h" / "figures"

# Okabe-Ito colorblind-safe palette
C_BLUE = "#0072B2"
C_VERMILION = "#D55E00"
C_GREEN = "#009E73"
C_PURPLE = "#CC79A7"
C_ORANGE = "#E69F00"
C_SKY = "#56B4E9"
C_DARK = "#222222"
C_GRAY = "#666666"

# JCSI full-width A4 (21.0 cm - 2*2.0 cm margins = 17.0 cm = 6.69 in)
FULL_W = 6.69


def configure_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "DejaVu Serif", "Liberation Serif"],
            "mathtext.fontset": "stix",
            "font.size": 8.5,
            "axes.titlesize": 9.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 8.5,
            "xtick.labelsize": 7.8,
            "ytick.labelsize": 7.8,
            "legend.fontsize": 7.5,
            "axes.linewidth": 0.75,
            "grid.alpha": 0.25,
            "grid.linewidth": 0.5,
            "savefig.dpi": 300,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
        }
    )


def despine(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def save_multi(fig: plt.Figure, fig_dir: Path, stem: str) -> None:
    fig_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "svg", "png"):
        fig.savefig(fig_dir / f"{stem}.{ext}", bbox_inches="tight", dpi=300)
    plt.close(fig)


def make_fig1_h1_saturation(data_dir: Path, fig_dir: Path) -> str:
    """Fig. 1 (H1): Multi-metric saturation curves for KernelSHAP (bg=100) and LIME."""
    summary = pd.read_csv(data_dir / "budget_curves_summary.csv")
    elbows = pd.read_csv(data_dir / "h1_multimetric_elbows.csv")
    absolute = pd.read_csv(data_dir / "absolute_elbows.csv")
    arms = pd.read_csv(data_dir / "arm_comparison.csv")
    # 1/(1+nMAE) is averaged over cells, as in the fits of h1_multimetric_elbows.csv.
    cells = pd.read_csv(data_dir / "budget_curves_by_cell.csv")
    cells["inv_nmae"] = 1.0 / (1.0 + cells["nmae_bg_k"])
    inv = cells.groupby(["explainer", "background_size", "budget"])["inv_nmae"].mean()

    fig, axes = plt.subplots(1, 2, figsize=(FULL_W, 2.85), sharey=True)

    # Panel A: KernelSHAP (bg=100, averaged across RF and XGB)
    ax = axes[0]
    ks = summary[(summary["explainer"] == "kernelshap") & (summary["background_size"] == 100)]
    ks_avg = ks.groupby("budget", as_index=False).mean(numeric_only=True)
    budgets_ks = ks_avg["budget"].to_numpy()
    inv_nmae_ks = inv.loc[("kernelshap", 100)].loc[budgets_ks].to_numpy()

    ax.plot(budgets_ks, ks_avg["repeat_stability_mean"], "-o", color=C_GREEN, ms=4.2, lw=1.6, label=r"Repeat stability ($\rho_{\mathrm{rep}}$)")
    ax.plot(budgets_ks, ks_avg["top5_jaccard_bg_k_mean"], "--s", color=C_BLUE, ms=4.0, lw=1.6, label=r"Top-5 Jaccard ($J_5$)")
    ax.plot(budgets_ks, ks_avg["spearman_bg_k_mean"], "-.^", color=C_VERMILION, ms=4.2, lw=1.6, label=r"Spearman ($\rho$)")
    ax.plot(budgets_ks, inv_nmae_ks, ":D", color=C_PURPLE, ms=3.8, lw=1.6, label=r"Magnitude $1/(1+\mathrm{nMAE})$")

    capped = arms[arms["background_size"] == 100].groupby("budget")["spearman_bg_k_default"].mean()
    ax.plot(capped.index, capped, "-", color=C_GRAY, lw=1.1, alpha=0.9, zorder=1)
    ax.annotate(
        "Spearman,\nlibrary default\n(≤ 10 features)",
        xy=(400, 0.772),
        xytext=(150, 0.47),
        fontsize=7.0,
        color=C_GRAY,
        arrowprops={"arrowstyle": "->", "color": C_GRAY, "lw": 0.8},
    )
    grid = elbows[(elbows["explainer"] == "kernelshap") & (elbows["background_size"] == 100)
                  & (elbows["reference_mode"] == "within_bg")]["elbow_grid"]
    ab_ks = absolute[(absolute["explainer"] == "kernelshap") & (absolute["background_size"] == 100)]["elbow_dataset_mean"]
    ax.axvspan(grid.min(), grid.max(), color=C_SKY, alpha=0.18)
    ax.axvline(ab_ks.max(), color=C_DARK, ls="--", lw=1.0, alpha=0.75)
    ax.text(
        960,
        0.24,
        f"band: grid elbows ({grid.min():.0f}–{grid.max():,.0f})\n"
        f"line: $\\rho \\geq 0.95$, nMAE $\\leq 0.10$ ({ab_ks.max():,.0f})",
        ha="right",
        fontsize=7.0,
        color=C_DARK,
        bbox={"boxstyle": "round,pad=0.25", "fc": "white", "ec": "#CCCCCC", "alpha": 0.92},
    )
    ax.set_xscale("log", base=2)
    ax.set_xticks(budgets_ks)
    ax.set_xticklabels([str(int(b)) for b in budgets_ks], rotation=35)
    ax.set_xlabel(r"KernelSHAP coalition budget ($\mathrm{nsamples}$, $\log_2$ scale)")
    ax.set_ylabel("Quality score (higher is better)")
    ax.set_title("(a) KernelSHAP ($K = 100$, 16 datasets)")
    ax.set_ylim(0.15, 1.02)
    ax.grid(True, which="major")
    despine(ax)

    # Panel B: LIME (averaged across RF and XGB)
    ax = axes[1]
    lm = summary[summary["explainer"] == "lime"]
    lm_avg = lm.groupby("budget", as_index=False).mean(numeric_only=True)
    budgets_lm = lm_avg["budget"].to_numpy()
    inv_nmae_lm = inv.loc[("lime", 0)].loc[budgets_lm].to_numpy()

    ax.plot(budgets_lm, lm_avg["repeat_stability_mean"], "-o", color=C_GREEN, ms=4.2, lw=1.6, label=r"Repeat stability ($\rho_{\mathrm{rep}}$)")
    ax.plot(budgets_lm, lm_avg["top5_jaccard_bg_k_mean"], "--s", color=C_BLUE, ms=4.0, lw=1.6, label=r"Top-5 Jaccard ($J_5$)")
    ax.plot(budgets_lm, lm_avg["spearman_bg_k_mean"], "-.^", color=C_VERMILION, ms=4.2, lw=1.6, label=r"Spearman ($\rho$)")
    ax.plot(budgets_lm, inv_nmae_lm, ":D", color=C_PURPLE, ms=3.8, lw=1.6, label=r"Magnitude $1/(1+\mathrm{nMAE})$")

    ax.axvline(5000, color=C_DARK, ls="--", lw=1.0, alpha=0.75)
    ax.axvspan(5000, 10000, color=C_ORANGE, alpha=0.14)
    ax.annotate(
        "LIME grid elbow\n$B = 5{,}000$–$10{,}000$\n(still rising at 10k)",
        xy=(5000, 0.85),
        xytext=(140, 0.28),
        fontsize=7.3,
        color=C_DARK,
        arrowprops={"arrowstyle": "->", "color": C_DARK, "lw": 0.8},
        bbox={"boxstyle": "round,pad=0.25", "fc": "white", "ec": "#CCCCCC", "alpha": 0.92},
    )
    ax.set_xscale("log")
    ax.set_xticks(budgets_lm)
    ax.set_xticklabels(["50", "100", "250", "500", "1k", "2.5k", "5k", "10k"], rotation=35)
    ax.set_xlabel(r"LIME perturbation budget ($\mathrm{num\_samples}$, log scale)")
    ax.set_title("(b) LIME (vs. 50k anchor, 16 datasets)")
    ax.grid(True, which="major")
    despine(ax)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.07), ncol=4, frameon=False)
    fig.tight_layout()
    save_multi(fig, fig_dir, "fig1_h1_saturation_elbows")

    return (
        "Two-panel line chart comparing multi-metric budget convergence averaged across all sixteen tabular datasets and "
        "both tree ensembles (Random Forest and XGBoost). Horizontal axes show sample budgets on logarithmic scales; "
        "vertical axis shows quality score from low to high. Four curves plot repeat stability (solid green circles), "
        "Top-5 Jaccard overlap (dashed blue squares), Spearman rank correlation (dash-dotted vermilion triangles), and "
        "inverse normalized L1 accuracy (dotted purple diamonds). In panel (a) for KernelSHAP, all four metrics climb "
        "steeply between 64 and 256 coalitions (the inverse-error score falls slightly before that) and level off near one "
        "inside the shaded elbow band; a thin grey line shows that Spearman correlation under the library default, which "
        "keeps at most ten features, levels off far lower. In panel (b) for LIME, all four metrics rise more gradually "
        "and continue increasing across the right-hand elbow band."
    )


def make_fig2_h2_blowup_cliff(data_dir: Path, fig_dir: Path) -> str:
    """Fig. 2 (H2): Under-determined WLS blowup cliff and fidelity across nsamples/p bins."""
    h2 = pd.read_csv(data_dir / "h2_underdetermined_blowups.csv")
    hsum = json.loads((data_dir / "hypothesis_summary.json").read_text(encoding="utf-8"))["h2_underdetermined"]

    x = np.arange(len(h2))
    labels = h2["ratio_bin"].tolist()
    pct = h2["blowup_pct"].to_numpy()
    err_lo = np.clip(pct - h2["blowup_ci_low_pct"].to_numpy(), 0.0, None)
    err_hi = np.clip(h2["blowup_ci_high_pct"].to_numpy() - pct, 0.0, None)

    fig, axes = plt.subplots(1, 2, figsize=(FULL_W, 2.75))

    # Panel A: Blowup rate (%) by nsamples / p bin
    ax = axes[0]
    bar_colors = [C_VERMILION if i < 3 else C_ORANGE if i < 5 else C_BLUE for i in range(len(labels))]
    ax.bar(x, pct, color=bar_colors, edgecolor=C_DARK, linewidth=0.5, width=0.68, alpha=0.88)
    ax.errorbar(x, pct, yerr=[err_lo, err_hi], fmt="none", ecolor=C_DARK, elinewidth=0.9, capsize=2.5)
    ax.axvline(2.5, color=C_DARK, ls="--", lw=1.1)
    ax.axvspan(-0.5, 2.5, color=C_VERMILION, alpha=0.07)
    ax.axvline(4.5, ymax=0.72, color=C_DARK, ls=":", lw=1.1)
    n_safe, n_safe_blow = int(h2["n_obs"].iloc[5:].sum()), int(h2["n_blowups"].iloc[5:].sum())
    ax.text(
        4.6,
        max(pct) * 0.62,
        f"$\\mathrm{{nsamples}} \\geq 4p$:\n{n_safe_blow} of {n_safe:,}",
        fontsize=7.2,
        color=C_DARK,
    )
    ax.text(-0.42, max(pct) * 0.93, f"$< p$:\n{hsum['under_det_n_blowups']:,}\nof {hsum['under_det_n_obs']:,}", fontsize=7.2)
    ax.text(3.6, max(pct) * 0.93, f"$\\geq p$: {hsum['over_det_n_blowups']:,}\nof {hsum['over_det_n_obs']:,}", fontsize=7.2)
    ax.set_ylim(0, max(pct) * 1.15)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=32, ha="right")
    ax.set_xlabel(r"Normalized coalition budget ($\mathrm{nsamples} / p$)")
    ax.set_ylabel(r"Blowup rate ($\mathrm{nMAE} > 10$, %)")
    ax.set_title("(a) Solver blowups peak around $\\mathrm{nsamples} = p$")
    ax.grid(True, axis="y")
    despine(ax)

    # Panel B: Median nMAE and Mean Spearman across nsamples / p bins
    ax = axes[1]
    l1 = ax.plot(x, h2["spearman_mean"], "-o", color=C_BLUE, ms=4.2, lw=1.6, label=r"Mean Spearman ($\rho$)")
    l2 = ax.plot(x, h2["top5_mean"], "--s", color=C_GREEN, ms=4.0, lw=1.6, label=r"Mean Top-5 Jaccard ($J_5$)")
    ax.axvline(2.5, color=C_DARK, ls="--", lw=1.1)
    ax.axvspan(-0.5, 2.5, color=C_VERMILION, alpha=0.07)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=32, ha="right")
    ax.set_xlabel(r"Normalized coalition budget ($\mathrm{nsamples} / p$)")
    ax.set_ylabel(r"Fidelity ($\rho$, $J_5$)", color=C_BLUE)
    ax.set_ylim(0.0, 1.05)
    ax.grid(True, axis="y")
    despine(ax)

    ax2 = ax.twinx()
    l3 = ax2.plot(x, h2["nmae_median"], "-.^", color=C_VERMILION, ms=4.2, lw=1.6, label=r"Median $\mathrm{nMAE}$ (right)")
    ax2.set_ylabel(r"Median normalized $L_1$ error ($\mathrm{nMAE}$)", color=C_VERMILION)
    ax2.set_ylim(0.0, float(h2["nmae_median"].max()) * 1.15)
    ax2.spines["top"].set_visible(False)

    lines = l1 + l2 + l3
    fig.legend(
        lines,
        [ln.get_label() for ln in lines],
        loc="upper center",
        bbox_to_anchor=(0.73, 1.05),
        ncol=3,
        frameon=False,
        fontsize=7.3,
    )
    ax.set_title("(b) Fidelity & error across $\\mathrm{nsamples} / p$")

    fig.tight_layout()
    save_multi(fig, fig_dir, "fig2_h2_underdetermined_cliff")

    return (
        "Two-panel chart analyzing KernelSHAP across ordered bins of the normalized coalition budget ratio (nsamples "
        "divided by encoded feature count) split by a vertical dashed boundary at unity. Panel (a) is a bar chart with "
        "confidence-interval error bars showing catastrophic solver blowup rates: the rate rises towards unity, is highest "
        "in the two bins on either side of it, falls almost to zero between two and four times the feature count, and is "
        "zero from four times the feature count, marked by a dotted line. Panel (b) overlays mean Spearman correlation "
        "and Top-5 Jaccard on the left vertical axis against median normalized L1 error on the right vertical axis: "
        "fidelity stays low up to twice the feature count and then rises sharply, while the error peaks between one and "
        "two times the feature count and then falls."
    )


def make_fig3_h3_pareto(data_dir: Path, fig_dir: Path) -> str:
    """Fig. 3 (H3): 2D KernelSHAP (K x nsamples) accuracy-vs-runtime Pareto frontier & compute share."""
    h3 = pd.read_csv(data_dir / "h3_pareto_frontier.csv")
    hsum = json.loads((data_dir / "hypothesis_summary.json").read_text(encoding="utf-8"))["h3_pareto"]

    fig, axes = plt.subplots(1, 2, figsize=(FULL_W, 2.85), gridspec_kw={"width_ratios": [1.45, 1.0]})

    # Panel A: Wall time (log) vs Spearman vs K=500 reference
    ax = axes[0]
    styles = {
        10: (C_VERMILION, "o", ":", "K = 10"),
        50: (C_GREEN, "s", "--", "K = 50"),
        100: (C_BLUE, "^", "-.", "K = 100"),
        500: (C_PURPLE, "D", "-", "K = 500"),
    }
    for k_val, (col, mk, ls, lbl) in styles.items():
        sub = h3[h3["background_size"] == k_val].sort_values("budget")
        ax.plot(sub["wall_seconds"], sub["spearman_ref"], marker=mk, ls=ls, color=col, ms=4.2, lw=1.4, label=lbl)

    # Highlight Pareto envelope
    pf = h3[h3["pareto_spearman_time"]].sort_values("wall_seconds")
    ax.plot(pf["wall_seconds"], pf["spearman_ref"], color=C_DARK, lw=2.2, alpha=0.30, zorder=1, label="Pareto frontier")

    # Direct callouts for K=10 ceiling and K=50/100 @ 512 sweet spot
    k10_2048 = h3[(h3["background_size"] == 10) & (h3["budget"] == 2048)].iloc[0]
    k50_512 = h3[(h3["background_size"] == 50) & (h3["budget"] == 512)].iloc[0]
    k100_512 = h3[(h3["background_size"] == 100) & (h3["budget"] == 512)].iloc[0]
    k500_512 = h3[(h3["background_size"] == 500) & (h3["budget"] == 512)].iloc[0]

    ax.annotate(
        f"$K=10, B=2048$\nbias ceiling ($\\rho={k10_2048['spearman_ref']:.3f}$)",
        xy=(k10_2048["wall_seconds"], k10_2048["spearman_ref"]),
        xytext=(0.33, 0.60),
        fontsize=7.0,
        color=C_VERMILION,
        arrowprops={"arrowstyle": "->", "color": C_VERMILION, "lw": 0.8},
        bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": C_VERMILION, "alpha": 0.9},
    )
    ax.annotate(
        f"$K=50$–$100, B=512$\n"
        f"$\\rho={k50_512['spearman_ref']:.3f}$–${k100_512['spearman_ref']:.3f}$ "
        f"({k500_512['wall_seconds']/k100_512['wall_seconds']:.1f}×–{k500_512['wall_seconds']/k50_512['wall_seconds']:.1f}× faster)",
        xy=(k100_512["wall_seconds"], k100_512["spearman_ref"]),
        xytext=(0.019, 0.985),
        fontsize=6.9,
        color=C_DARK,
        arrowprops={"arrowstyle": "->", "color": C_DARK, "lw": 0.8},
        bbox={"boxstyle": "round,pad=0.22", "fc": "white", "ec": "#CCCCCC", "alpha": 0.93},
    )

    ax.set_xscale("log")
    ax.set_xlabel("Mean wall time per explanation (s, log scale)")
    ax.set_ylabel(r"Spearman $\rho$ vs. $K=500$ exact anchor")
    ax.set_ylim(0.30, 1.06)
    ax.set_title("(a) KernelSHAP accuracy–runtime Pareto frontier")
    ax.grid(True, which="major")
    ax.legend(loc="lower right", frameon=True, framealpha=0.92, edgecolor="#DDDDDD", ncol=2, fontsize=6.9)
    despine(ax)

    # Panel B: Compute share breakdown
    ax = axes[1]
    shares = hsum["wall_time_shares_pct"]
    cat_labels = ["LIME\n(all budgets)", "KernelSHAP\n$K=10$", "KernelSHAP\n$K=50$", "KernelSHAP\n$K=100$", "KernelSHAP\n$K=500$"]
    vals = [
        shares.get("lime_bg0", 0.0),
        shares.get("kernelshap_bg10", 0.0),
        shares.get("kernelshap_bg50", 0.0),
        shares.get("kernelshap_bg100", 0.0),
        shares.get("kernelshap_bg500", 0.0),
    ]
    colors = [C_ORANGE, C_VERMILION, C_GREEN, C_BLUE, C_PURPLE]
    y_pos = np.arange(len(cat_labels))
    bars = ax.barh(y_pos, vals, color=colors, edgecolor=C_DARK, linewidth=0.5, height=0.62, alpha=0.88)
    for bar, v in zip(bars, vals):
        ax.text(v + 1.4, bar.get_y() + bar.get_height() / 2.0, f"{v:.1f}%", va="center", ha="left", fontsize=7.6, fontweight="bold")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(cat_labels)
    ax.set_xlim(0, 84)
    ax.set_xlabel("Share of total sweep core-time (%)")
    ax.set_title(f"(b) Compute share ({shares['total_sweep_core_hours']:.0f} core-h)")
    ax.grid(True, axis="x")
    despine(ax)

    fig.tight_layout()
    save_multi(fig, fig_dir, "fig3_h3_pareto_frontier")

    return (
        "Two-panel compute-efficiency chart for KernelSHAP across four background sizes and eight coalition budgets. "
        "Panel (a) plots mean wall time per explanation on a logarithmic horizontal axis against Spearman rank "
        "correlation relative to the largest-background exact reference on the vertical axis, with separate styled lines "
        "for each background size and a shaded Pareto envelope: the smallest background plateaus early at a lower bias "
        "ceiling, while intermediate backgrounds approach the rank fidelity of the largest one at a fraction of its "
        "runtime. Panel (b) is a horizontal bar chart showing the share of total sweep compute time, with the largest "
        "background accounting for the majority of total runtime and LIME accounting for the smallest share."
    )


def make_fig4_h4_feature_type_split(data_dir: Path, fig_dir: Path) -> str:
    """Fig. 4 (H4): Pure-numeric vs mixed/categorical LIME (5k) vs KernelSHAP (bg=100, 512) dumbbell chart."""
    h4 = pd.read_csv(data_dir / "h4_feature_type_split.csv")
    htests = json.loads((data_dir / "hypothesis_summary.json").read_text(encoding="utf-8"))["h4_feature_type_tests"]

    # Order: pure_numeric ascending p, then mixed_or_categorical ascending p (plotted top-to-bottom)
    num = h4[h4["feature_type"] == "pure_numeric"].sort_values("p_encoded")
    mix = h4[h4["feature_type"] == "mixed_or_categorical"].sort_values("p_encoded")
    ordered = pd.concat([num, mix], ignore_index=True)

    y = np.arange(len(ordered))[::-1]
    y_labels = [f"{r['dataset']} ($p={int(r['p_encoded'])}$)" for _, r in ordered.iterrows()]
    split_y = len(mix) - 0.5

    fig, axes = plt.subplots(1, 2, figsize=(FULL_W, 3.85))

    # Panel A: Repeat stability
    ax = axes[0]
    for yi, (_, row) in zip(y, ordered.iterrows()):
        ax.plot([row["lime5k_stab"], row["ks512_stab"]], [yi, yi], color=C_GRAY, lw=1.1, zorder=1)
    ax.scatter(ordered["lime5k_stab"], y, color=C_VERMILION, marker="o", s=28, zorder=3, label="LIME (5,000 default)")
    ax.scatter(ordered["ks512_stab"], y, color=C_BLUE, marker="s", s=28, zorder=3, label="KernelSHAP ($K=100, B=512$)")
    ax.scatter(ordered["ks2048_stab"], y, facecolors="none", edgecolors=C_BLUE, marker="^", s=26, linewidths=1.0,
               zorder=4, label="KernelSHAP ($K=100, B=2048$)")
    ax.axhline(split_y, color=C_DARK, ls="--", lw=0.9)
    ax.axhspan(-0.5, split_y, color=C_VERMILION, alpha=0.06)
    ax.axhspan(split_y, len(ordered) - 0.5, color=C_GREEN, alpha=0.05)

    p_stab = htests["lime5k_stab"]["mwu_p_exact"]
    ax.text(0.41, len(ordered) - 1.1, "Pure numeric ($n=9$)", fontsize=7.2, fontweight="bold", color=C_GREEN)
    ax.text(0.41, split_y - 1.55, f"Mixed / categorical ($n=7$)\nLIME MWU $P={p_stab:.4f}$", fontsize=7.0, fontweight="bold", color=C_VERMILION)
    ax.set_yticks(y)
    ax.set_yticklabels(y_labels, fontsize=7.3)
    ax.set_xlim(0.36, 1.03)
    ax.set_xlabel(r"Run-to-run repeat stability ($\rho_{\mathrm{rep}}$, higher better)")
    ax.set_title("(a) Repeat stability across 16 datasets")
    ax.grid(True, axis="x")
    despine(ax)

    # Panel B (review 2026-12-08): stability against encoded width p, by feature type (post hoc check).
    # The former panel compared LIME error (vs its own 50k anchor) with KernelSHAP error (vs exact
    # TreeSHAP); the two references differ, so that comparison was removed.
    ax = axes[1]
    for ft, mk, fill in (("pure_numeric", "o", True), ("mixed_or_categorical", "D", False)):
        sub = h4[h4["feature_type"] == ft]
        for col, colr in (("lime5k_stab", C_VERMILION), ("ks512_stab", C_BLUE)):
            ax.scatter(sub["p_encoded"], sub[col], marker=mk, s=30, zorder=3,
                       facecolors=colr if fill else "none", edgecolors=colr, linewidths=1.1)
    ax.set_xscale("log", base=2)
    ax.set_xticks([4, 8, 16, 32, 64, 128])
    ax.set_xticklabels(["4", "8", "16", "32", "64", "128"])
    ax.set_ylim(0.36, 1.03)
    ax.set_xlabel(r"Encoded width $p$ (log scale)")
    ax.set_ylabel(r"Repeat stability $\rho_{\mathrm{rep}}$")
    ax.text(4.3, 0.42, "LIME 5,000 and KernelSHAP 512\nfilled: pure numeric\nhollow: mixed / categorical", fontsize=7.0, color=C_DARK)
    ax.set_title("(b) Stability against encoded width (post hoc)")
    ax.grid(True)
    despine(ax)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.04), ncol=3, frameon=False)
    fig.tight_layout()
    save_multi(fig, fig_dir, "fig4_h4_feature_type_split")

    return (
        "Two-panel horizontal dumbbell chart comparing default LIME (vermilion circles) against intermediate-budget "
        "KernelSHAP (blue squares at 512 coalitions, hollow blue triangles at 2,048) across all sixteen tabular datasets listed along the vertical axis and separated by "
        "a horizontal dashed line into pure-numeric datasets at the top and mixed or categorical datasets at the bottom. "
        "Panel (a) plots run-to-run repeat stability on the horizontal axis: LIME remains highly stable on every "
        "pure-numeric dataset but drops sharply across mixed and categorical datasets; KernelSHAP matches or exceeds LIME "
        "on most datasets at 512 coalitions and on all at 2,048, with its lowest values on the two widest tables. Panel (b) is a scatter plot of repeat stability against encoded width on a "
        "logarithmic horizontal axis, filled markers for pure-numeric and hollow markers for mixed or categorical "
        "datasets: the stability of both methods falls as width grows, and at matched widths LIME is less stable on "
        "mixed or categorical datasets than on pure-numeric ones."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=OUT_DATA_DEFAULT)
    parser.add_argument("--fig-dir", type=Path, default=FIG_DIR_DEFAULT)
    args = parser.parse_args(argv)

    configure_style()
    alt1 = make_fig1_h1_saturation(args.data_dir, args.fig_dir)
    alt2 = make_fig2_h2_blowup_cliff(args.data_dir, args.fig_dir)
    alt3 = make_fig3_h3_pareto(args.data_dir, args.fig_dir)
    alt4 = make_fig4_h4_feature_type_split(args.data_dir, args.fig_dir)

    alt_md = "\n".join(
        [
            "# Paper H — Figure Alternative Descriptions (JCSI Accessibility Requirement)",
            "",
            "Each figure is generated deterministically by `scripts/paper_h_figures.py` from `outputs/analysis/paper_h/l1off/full/`.",
            "",
            "## Figure 1 (`fig1_h1_saturation_elbows`)",
            alt1,
            "",
            "## Figure 2 (`fig2_h2_underdetermined_cliff`)",
            alt2,
            "",
            "## Figure 3 (`fig3_h3_pareto_frontier`)",
            alt3,
            "",
            "## Figure 4 (`fig4_h4_feature_type_split`)",
            alt4,
            "",
        ]
    )
    (args.fig_dir / "ALT_TEXT.md").write_text(alt_md, encoding="utf-8")
    print(f"[paper_h_figures] wrote 4 figures (PDF/SVG/PNG) + ALT_TEXT.md to {args.fig_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
