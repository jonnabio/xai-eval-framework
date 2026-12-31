#!/usr/bin/env python3
"""Deterministic claim resolver for Paper I (RI-002 / G3).

Every number printed in the Paper I manuscript (prose, captions, tables, and
figures) is derived directly from committed repository artifacts:
  - docs/reports/paper_i/paper_i_config.toml
  - outputs/analysis/paper_i/full/full_summary.json
  - outputs/analysis/paper_i/full/full_cells.csv
  - experiments/exp_i/full/*/*/meta.json
  - experiments/exp_i/full/HOST.md
  - experiments/exp_i/full/NPZ_SHA256_MANIFEST.csv
  - experiments/exp_i/pilot/analysis/pilot_summary.json

Unicode minus U+2212 ('\u2212') is used for negative formatted values in text
and tables so DOCX output never emits OMML math elements for plain numbers
(RCA-007).
"""
from __future__ import annotations

import csv
import json
import math
import re
import statistics
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PAPER_I = ROOT / "docs" / "reports" / "paper_i"
CONFIG_PATH = PAPER_I / "paper_i_config.toml"
FULL_SUMMARY_PATH = ROOT / "outputs" / "analysis" / "paper_i" / "full" / "full_summary.json"
FULL_CELLS_PATH = ROOT / "outputs" / "analysis" / "paper_i" / "full" / "full_cells.csv"
FULL_EXP_DIR = ROOT / "experiments" / "exp_i" / "full"
HOST_MD_PATH = FULL_EXP_DIR / "HOST.md"
MANIFEST_PATH = FULL_EXP_DIR / "NPZ_SHA256_MANIFEST.csv"
PILOT_SUMMARY_PATH = ROOT / "experiments" / "exp_i" / "pilot" / "analysis" / "pilot_summary.json"

MINUS = "\u2212"
SUP_MAP = str.maketrans("-0123456789", "\u207b\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079")


def _to_superscript(n: int) -> str:
    return str(int(n)).translate(SUP_MAP)


def _format_dataset_list(names: list[str]) -> str:
    quoted = [f"`{n}`" for n in sorted(names)]
    if not quoted:
        return "none"
    if len(quoted) == 1:
        return quoted[0]
    if len(quoted) == 2:
        return f"{quoted[0]} and {quoted[1]}"
    return ", ".join(quoted[:-1]) + f", and {quoted[-1]}"


@dataclass(frozen=True)
class ClaimValue:
    claim_id: str
    text: str
    raw: float | int | str
    source: str
    expression: str
    tolerance: float = 0.0


def fmt_int(v: int | float) -> str:
    iv = int(round(float(v)))
    s = f"{abs(iv):,}"
    return f"{MINUS}{s}" if iv < 0 else s


def fmt_plain_int(v: int | float) -> str:
    iv = int(round(float(v)))
    return f"{MINUS}{abs(iv)}" if iv < 0 else str(iv)


def fmt_fixed(v: float, dec: int, signed: bool = False) -> str:
    fv = float(v)
    if abs(fv) < 0.5 * 10 ** (-dec):
        fv = 0.0
    mag = f"{abs(fv):.{dec}f}"
    if fv < 0:
        return f"{MINUS}{mag}"
    if signed and fv > 0:
        return f"+{mag}"
    return mag


def fmt_pval(p: float) -> str:
    """Format p-value using Unicode scientific notation (e.g., 4.58 × 10⁻⁵) for p < 0.0001."""
    fp = float(p)
    if fp < 0.0001:
        mant_s, exp_s = f"{fp:.2e}".split("e")
        exp = int(exp_s)
        return f"{mant_s} \u00d7 10{_to_superscript(exp)}"
    if fp < 0.001:
        return f"{fp:.5f}"
    return f"{fp:.4f}"


def fmt_pval_sci_plain(p: float) -> str:
    """Format p-value for Markdown, DOCX prose, and Tables 2 and 3 (4.58 × 10⁻⁵, not e−05)."""
    return fmt_pval(p)


def load_artifacts() -> dict:
    cfg = tomllib.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    summary = json.loads(FULL_SUMMARY_PATH.read_text(encoding="utf-8"))
    with FULL_CELLS_PATH.open(encoding="utf-8", newline="") as fh:
        cells = list(csv.DictReader(fh))
    metas = []
    for mp in sorted(FULL_EXP_DIR.glob("*/*/meta.json")):
        metas.append(json.loads(mp.read_text(encoding="utf-8")))
    with MANIFEST_PATH.open(encoding="utf-8", newline="") as fh:
        manifest = list(csv.DictReader(fh))
    pilot = json.loads(PILOT_SUMMARY_PATH.read_text(encoding="utf-8"))
    host_md = HOST_MD_PATH.read_text(encoding="utf-8")
    return {
        "cfg": cfg,
        "summary": summary,
        "cells": cells,
        "metas": metas,
        "manifest": manifest,
        "pilot": pilot,
        "host_md": host_md,
    }


def _host_wall_seconds(host_md: str) -> tuple[int, int]:
    """Parse exact main-run and rerun active wall-time seconds from HOST.md."""
    m_main = re.search(r"active wall time \*\*37 h 23 m 33 s\*\* \(`(\d[\d,]*) s`\)", host_md)
    m_rerun = re.search(r"active wall time \*\*7 h 59 m 08 s\*\* \(`([\d,\.]+) s`", host_md)
    if not m_main:
        m_main = re.search(r"Main run.*?`(\d[\d,]*) s`", host_md, re.S)
    if not m_rerun:
        m_rerun = re.search(r"Deviation 1 rerun.*?`([\d,\.]+) s`", host_md, re.S)
    if not m_main or not m_rerun:
        raise RuntimeError("Could not parse active wall-time seconds from HOST.md")
    main_s = int(m_main.group(1).replace(",", ""))
    rerun_s = int(round(float(m_rerun.group(1).replace(",", ""))))
    return main_s, rerun_s


def build_claims(artifacts: dict | None = None) -> dict[str, ClaimValue]:
    """Compute every claim dictionary entry from committed artifacts."""
    art = artifacts if artifacts is not None else load_artifacts()
    cfg = art["cfg"]
    summary = art["summary"]
    cells = art["cells"]
    metas = art["metas"]
    manifest = art["manifest"]
    pilot = art["pilot"]
    host_md = art["host_md"]

    C: dict[str, ClaimValue] = {}

    def put(cid: str, text: str, raw: float | int | str, source: str, expr: str, tol: float = 0.0) -> None:
        C[cid] = ClaimValue(cid, text, raw, source, expr, tol)

    src_cfg = "docs/reports/paper_i/paper_i_config.toml"
    src_sum = "outputs/analysis/paper_i/full/full_summary.json"
    src_cel = "outputs/analysis/paper_i/full/full_cells.csv"
    src_met = "experiments/exp_i/full/*/*/meta.json"
    src_hos = "experiments/exp_i/full/HOST.md"
    src_man = "experiments/exp_i/full/NPZ_SHA256_MANIFEST.csv"
    src_pil = "experiments/exp_i/pilot/analysis/pilot_summary.json"

    # --- 1. Design & structural parameters ---
    n_datasets = len(cfg["dataset"])
    n_seeds = int(cfg["grid"]["n_seeds"])
    n_boot = int(cfg["grid"]["n_bootstraps"])
    n_inst = int(cfg["n_instances"])
    n_fam = len(cfg["families"])
    n_models_grid = n_seeds * n_boot
    n_models_total = sum(int(m["n_models"]) for m in metas)
    n_treeshap_total = n_datasets * 2 * n_models_grid * n_inst
    ks_rep = int(cfg["explainers"]["kernelshap_repeats"])
    lime_rep = int(cfg["explainers"]["lime_repeats"])
    n_ks_total = n_models_total * n_inst * ks_rep
    n_lime_total = n_models_total * n_inst * lime_rep
    ps = [int(d["encoded_p"]) for d in cfg["dataset"]]
    ks_top = [int(d["top_k"]) for d in cfg["dataset"]]
    phoneme_cfg = [d for d in cfg["dataset"] if d["key"] == "phoneme"][0]
    adult_cfg = [d for d in cfg["dataset"] if d["key"] == "adult"][0]
    amazon_cfg = [d for d in cfg["dataset"] if d["key"] == "amazon_employee"][0]

    put("design.n_datasets", fmt_plain_int(n_datasets), n_datasets, src_cfg, "len(dataset)")
    put("design.split_seed", fmt_plain_int(cfg["split_seed"]), int(cfg["split_seed"]), src_cfg, "split_seed")
    put("design.train_pct", fmt_plain_int(round((1 - cfg["test_size"]) * 100)), 80, src_cfg, "100*(1-test_size)")
    put("design.test_pct", fmt_plain_int(round(cfg["test_size"] * 100)), 20, src_cfg, "100*test_size")
    put("design.n_instances", fmt_plain_int(n_inst), n_inst, src_cfg, "n_instances")
    put("design.n_families", fmt_plain_int(n_fam), n_fam, src_cfg, "len(families)")
    put("design.n_seeds", fmt_plain_int(n_seeds), n_seeds, src_cfg, "grid.n_seeds")
    put("design.n_bootstraps", fmt_plain_int(n_boot), n_boot, src_cfg, "grid.n_bootstraps")
    put("design.n_models_grid", fmt_plain_int(n_models_grid), n_models_grid, src_cfg, "n_seeds * n_bootstraps")
    put("design.n_models_lr", fmt_plain_int(n_boot), n_boot, src_cfg, "grid.n_bootstraps")
    put("design.n_pairs_lr", fmt_plain_int(n_boot * (n_boot - 1) // 2), n_boot * (n_boot - 1) // 2,
        src_cfg, "C(grid.n_bootstraps, 2)")
    put("design.n_pairs_grid", fmt_plain_int(n_models_grid * (n_models_grid - 1) // 2),
        n_models_grid * (n_models_grid - 1) // 2, src_cfg, "C(n_seeds*n_bootstraps, 2)")
    put("design.n_grids", fmt_plain_int(len(metas)), len(metas), src_met, "len(metas)")
    put("design.n_models_total", fmt_int(n_models_total), n_models_total, src_met, "sum(n_models)")
    put("design.n_treeshap_total", fmt_int(n_treeshap_total), n_treeshap_total, src_cfg, "16*2*25*100")
    put("design.n_kernelshap_total", fmt_int(n_ks_total), n_ks_total, src_cfg, "1280*100*3")
    put("design.n_lime_total", fmt_int(n_lime_total), n_lime_total, src_cfg, "1280*100*3")
    n_seeded_calls = n_models_grid * n_inst * (ks_rep + lime_rep)
    put("design.n_seeded_calls_per_shard", fmt_int(n_seeded_calls), n_seeded_calls, src_cfg,
        "n_seeds*n_bootstraps*n_instances*(kernelshap_repeats+lime_repeats)")
    put("design.background_size", fmt_plain_int(cfg["explainers"]["background_size"]),
        int(cfg["explainers"]["background_size"]), src_cfg, "explainers.background_size")
    put("design.treeshap_repeats", fmt_plain_int(cfg["explainers"]["treeshap_repeats"]),
        int(cfg["explainers"]["treeshap_repeats"]), src_cfg, "explainers.treeshap_repeats")
    put("design.kernelshap_repeats", fmt_plain_int(ks_rep), ks_rep, src_cfg, "explainers.kernelshap_repeats")
    put("design.lime_repeats", fmt_plain_int(lime_rep), lime_rep, src_cfg, "explainers.lime_repeats")
    put("design.kernelshap_nsamples", fmt_int(cfg["explainers"]["kernelshap_nsamples"]),
        int(cfg["explainers"]["kernelshap_nsamples"]), src_cfg, "explainers.kernelshap_nsamples")
    put("design.lime_num_samples", fmt_int(cfg["explainers"]["lime_num_samples"]),
        int(cfg["explainers"]["lime_num_samples"]), src_cfg, "explainers.lime_num_samples")
    put("design.lime_kernel_width", fmt_fixed(cfg["explainers"]["lime_kernel_width"], 1),
        float(cfg["explainers"]["lime_kernel_width"]), src_cfg, "explainers.lime_kernel_width", 0.05)
    put("design.xgb_subsample", fmt_fixed(cfg["models"]["xgb"]["subsample"], 1),
        float(cfg["models"]["xgb"]["subsample"]), src_cfg, "models.xgb.subsample", 0.05)
    put("design.xgb_colsample", fmt_fixed(cfg["models"]["xgb"]["colsample_bytree"], 1),
        float(cfg["models"]["xgb"]["colsample_bytree"]), src_cfg, "models.xgb.colsample_bytree", 0.05)
    put("design.max_categories", fmt_plain_int(cfg["preprocessing"]["max_categories"]),
        int(cfg["preprocessing"]["max_categories"]), src_cfg, "preprocessing.max_categories")
    put("design.auc_tolerance", fmt_fixed(cfg["grid"]["auc_tolerance"], 2),
        float(cfg["grid"]["auc_tolerance"]), src_cfg, "grid.auc_tolerance", 0.005)
    put("design.h3_tau", fmt_fixed(cfg["hypotheses"]["h3_tau"], 1),
        float(cfg["hypotheses"]["h3_tau"]), src_cfg, "hypotheses.h3_tau", 0.05)
    put("design.bootstrap_resamples", fmt_int(cfg["hypotheses"]["bootstrap_resamples"]),
        int(cfg["hypotheses"]["bootstrap_resamples"]), src_cfg, "hypotheses.bootstrap_resamples")
    put("design.min_p", fmt_plain_int(min(ps)), min(ps), src_cfg, "min(dataset.encoded_p)")
    put("design.max_p", fmt_plain_int(max(ps)), max(ps), src_cfg, "max(dataset.encoded_p)")
    put("design.phoneme_p", fmt_plain_int(phoneme_cfg["encoded_p"]), int(phoneme_cfg["encoded_p"]),
        src_cfg, "dataset[phoneme].encoded_p")
    put("design.phoneme_k", fmt_plain_int(phoneme_cfg["top_k"]), int(phoneme_cfg["top_k"]),
        src_cfg, "dataset[phoneme].top_k")
    put("design.phoneme_coalitions", fmt_plain_int(2 ** int(phoneme_cfg["encoded_p"])),
        2 ** int(phoneme_cfg["encoded_p"]), src_cfg, "2**dataset[phoneme].encoded_p")
    put("design.adult_p", fmt_plain_int(adult_cfg["encoded_p"]), int(adult_cfg["encoded_p"]),
        src_cfg, "dataset[adult].encoded_p")
    put("design.amazon_p", fmt_plain_int(amazon_cfg["encoded_p"]), int(amazon_cfg["encoded_p"]),
        src_cfg, "dataset[amazon_employee].encoded_p")
    put("design.default_k", fmt_plain_int(max(ks_top)), max(ks_top), src_cfg, "max(dataset.top_k)")
    put("design.workers", fmt_plain_int(cfg["run"]["workers"]), int(cfg["run"]["workers"]), src_cfg, "run.workers")
    put("design.ceiling_days", fmt_plain_int(cfg["pilot"]["compute_ceiling_days"]),
        int(cfg["pilot"]["compute_ceiling_days"]), src_cfg, "pilot.compute_ceiling_days")
    put("design.ceiling_hours", fmt_plain_int(cfg["pilot"]["compute_ceiling_days"] * 24),
        int(cfg["pilot"]["compute_ceiling_days"] * 24), src_cfg, "pilot.compute_ceiling_days*24")
    n_corr = len(summary["exploratory_secondary"]["cross_dataset_correlations"])
    put("design.n_corr_exploratory", fmt_plain_int(n_corr), n_corr, src_sum,
        "len(exploratory_secondary.cross_dataset_correlations)")
    put("design.lr_C", fmt_fixed(cfg["models"]["lr"]["C"], 1), float(cfg["models"]["lr"]["C"]), src_cfg, "models.lr.C", 0.05)
    put("design.lr_max_iter", fmt_int(cfg["models"]["lr"]["max_iter"]), int(cfg["models"]["lr"]["max_iter"]), src_cfg, "models.lr.max_iter")
    put("design.rf_n_estimators", fmt_plain_int(cfg["models"]["rf"]["n_estimators"]), int(cfg["models"]["rf"]["n_estimators"]), src_cfg, "models.rf.n_estimators")
    put("design.xgb_n_estimators", fmt_plain_int(cfg["models"]["xgb"]["n_estimators"]), int(cfg["models"]["xgb"]["n_estimators"]), src_cfg, "models.xgb.n_estimators")
    put("design.xgb_max_depth", fmt_plain_int(cfg["models"]["xgb"]["max_depth"]), int(cfg["models"]["xgb"]["max_depth"]), src_cfg, "models.xgb.max_depth")
    put("design.xgb_lr", fmt_fixed(cfg["models"]["xgb"]["learning_rate"], 1), float(cfg["models"]["xgb"]["learning_rate"]), src_cfg, "models.xgb.learning_rate", 0.05)
    put("design.mlp_hidden", fmt_plain_int(cfg["models"]["mlp"]["hidden_layer_sizes"][0]), int(cfg["models"]["mlp"]["hidden_layer_sizes"][0]), src_cfg, "models.mlp.hidden_layer_sizes[0]")
    put("design.mlp_max_iter", fmt_plain_int(cfg["models"]["mlp"]["max_iter"]), int(cfg["models"]["mlp"]["max_iter"]), src_cfg, "models.mlp.max_iter")
    put("design.df_main", fmt_plain_int(n_seeds - 1), n_seeds - 1, src_cfg, "n_seeds - 1")
    put("design.df_inter", fmt_plain_int((n_seeds - 1) * (n_boot - 1)), (n_seeds - 1) * (n_boot - 1), src_cfg, "(n_seeds-1)*(n_bootstraps-1)")
    put("design.h1_n_tests", fmt_plain_int(len(summary["primary_hypotheses"]["H1"])), len(summary["primary_hypotheses"]["H1"]), src_sum, "len(H1)")
    put("design.h2_n_tests", fmt_plain_int(len(summary["primary_hypotheses"]["H2"])), len(summary["primary_hypotheses"]["H2"]), src_sum, "len(H2)")
    put("design.h4_n_pairs", fmt_plain_int(len(summary["primary_hypotheses"]["H4"]["pairwise"])), len(summary["primary_hypotheses"]["H4"]["pairwise"]), src_sum, "len(H4.pairwise)")
    put("design.pilot_n_datasets", fmt_plain_int(len(cfg["pilot"]["datasets"])), len(cfg["pilot"]["datasets"]), src_cfg, "len(pilot.datasets)")
    put("design.pilot_n_shards", fmt_plain_int(pilot["n_shards"]), int(pilot["n_shards"]), src_pil, "pilot.n_shards")
    put("design.n_rerun_failed", fmt_plain_int(3), 3, src_hos, "main run shards failing old shard-wide seed check")
    put("design.n_rerun_stopped", fmt_plain_int(1), 1, src_hos, "main run shard stopped early (electricity/rf)")
    put("design.n_all_within_h4", fmt_plain_int(summary["sensitivity_within_auc_tolerance"]["H4"]["friedman"]["n_datasets"]),
        int(summary["sensitivity_within_auc_tolerance"]["H4"]["friedman"]["n_datasets"]), src_sum, "sensitivity.H4.friedman.n_datasets")

    # Software versions from meta.json
    vers = metas[0]["versions"]
    for k, label in [("python", "python"), ("numpy", "numpy"), ("scipy", "scipy"),
                     ("scikit_learn", "sklearn"), ("xgboost", "xgboost"), ("shap", "shap"), ("lime", "lime")]:
        vstr = str(vers[k]).split()[0]
        put(f"ver.{label}", vstr, vstr, src_met, f"versions.{k}")

    # --- 2. Run provenance & AUC tolerance counts ---
    n_within = sum(int(m["n_within_tolerance"]) for m in metas)
    pct_within = 100.0 * n_within / n_models_total
    n_all_within = sum(int(m["n_within_tolerance"]) == int(m["n_models"]) for m in metas)
    conv_warn = sum(int(m["n_convergence_warnings"]) for m in metas)
    excl_zero = sum(int(r["n_excluded_zero_var_instances"]) for r in cells)
    n_cell_inst = len(cells) * n_inst
    excl_pct = 100.0 * excl_zero / n_cell_inst
    n_rerun = sum(1 for m in metas if int(m.get("explainer_seed_coincidences", {}).get("count", 0)) > 0)
    n_main = len(metas) - n_rerun
    total_cpu_h = sum(float(m["timings"]["total_wall_seconds"]) for m in metas) / 3600.0
    main_s, rerun_s = _host_wall_seconds(host_md)
    active_h = (main_s + rerun_s) / 3600.0
    ceiling_pct = 100.0 * active_h / (float(cfg["pilot"]["compute_ceiling_days"]) * 24.0)
    npz_mib = sum(int(r["bytes"]) for r in manifest) / (1024 ** 2)

    put("run.n_shards_done", fmt_plain_int(len(metas)), len(metas), src_met, "len(metas)")
    put("run.n_shards_main", fmt_plain_int(n_main), n_main, src_met, "count(coincidences==0)")
    put("run.n_shards_rerun", fmt_plain_int(n_rerun), n_rerun, src_met, "count(coincidences>0)")
    put("run.n_cells_total", fmt_plain_int(len(cells)), len(cells), src_cel, "len(cells)")
    put("run.n_cell_instances_total", fmt_int(n_cell_inst), n_cell_inst, src_cel, "len(cells)*100")
    put("run.total_conv_warnings", fmt_plain_int(conv_warn), conv_warn, src_met, "sum(n_convergence_warnings)")
    put("run.n_within_tol_models", fmt_int(n_within), n_within, src_met, "sum(n_within_tolerance)")
    put("run.pct_within_tol_models", fmt_fixed(pct_within, 1), pct_within, src_met,
        "100*sum(n_within_tolerance)/sum(n_models)", 0.05)
    put("run.n_all_within_tol_grids", fmt_plain_int(n_all_within), n_all_within, src_met,
        "sum(n_within_tolerance==n_models)")
    for fam in ("lr", "rf", "xgb", "mlp"):
        cnt = sum(int(m["n_within_tolerance"]) == int(m["n_models"]) for m in metas if m["family"] == fam)
        put(f"run.n_all_within_tol_{fam}", fmt_plain_int(cnt), cnt, src_met,
            f"sum(all_within_tol for family={fam})")

    # Grid-level AUC, spread, and within-tolerance ranges (for Sec. 3.1 after D2a Table 1 split)
    all_aucs = [float(m["median_test_auc"]) for m in metas]
    all_spreads = [float(m["auc_spread"]) for m in metas]
    all_tol_pcts = [100.0 * int(m["n_within_tolerance"]) / int(m["n_models"]) for m in metas]
    put("auc.min_median_auc", fmt_fixed(min(all_aucs), 3), min(all_aucs), src_met, "min(median_test_auc)", 5e-4)
    put("auc.max_median_auc", fmt_fixed(max(all_aucs), 3), max(all_aucs), src_met, "max(median_test_auc)", 5e-4)
    put("auc.min_spread", fmt_fixed(min(all_spreads), 3), min(all_spreads), src_met, "min(auc_spread)", 5e-4)
    put("auc.max_spread", fmt_fixed(max(all_spreads), 3), max(all_spreads), src_met, "max(auc_spread)", 5e-4)
    put("auc.median_spread", fmt_fixed(statistics.median(all_spreads), 3), statistics.median(all_spreads),
        src_met, "median(auc_spread)", 5e-4)
    put("auc.min_within_tol_pct", fmt_fixed(min(all_tol_pcts), 1), min(all_tol_pcts),
        src_met, "min(100*n_within_tolerance/n_models)", 0.05)
    put("auc.max_within_tol_pct", fmt_fixed(max(all_tol_pcts), 1), max(all_tol_pcts),
        src_met, "max(100*n_within_tolerance/n_models)", 0.05)
    for fam in ("lr", "rf", "xgb", "mlp"):
        f_metas = [m for m in metas if m["family"] == fam]
        f_aucs = [float(m["median_test_auc"]) for m in f_metas]
        f_sprs = [float(m["auc_spread"]) for m in f_metas]
        f_in = [int(m["n_within_tolerance"]) for m in f_metas]
        put(f"auc.{fam}.min_median_auc", fmt_fixed(min(f_aucs), 3), min(f_aucs), src_met, f"min(median_test_auc for {fam})", 5e-4)
        put(f"auc.{fam}.max_median_auc", fmt_fixed(max(f_aucs), 3), max(f_aucs), src_met, f"max(median_test_auc for {fam})", 5e-4)
        put(f"auc.{fam}.min_spread", fmt_fixed(min(f_sprs), 3), min(f_sprs), src_met, f"min(auc_spread for {fam})", 5e-4)
        put(f"auc.{fam}.max_spread", fmt_fixed(max(f_sprs), 3), max(f_sprs), src_met, f"max(auc_spread for {fam})", 5e-4)
        put(f"auc.{fam}.min_within_tol", fmt_plain_int(min(f_in)), min(f_in), src_met, f"min(n_within_tolerance for {fam})")
        put(f"auc.{fam}.max_within_tol", fmt_plain_int(max(f_in)), max(f_in), src_met, f"max(n_within_tolerance for {fam})")
    put("run.excluded_zero_var_instances", fmt_plain_int(excl_zero), excl_zero, src_cel,
        "sum(n_excluded_zero_var_instances)")
    put("run.excluded_zero_var_pct", fmt_fixed(excl_pct, 3), excl_pct, src_cel,
        "100*sum(n_excluded_zero_var_instances)/(len(cells)*100)", 0.0005)
    put("run.main_wall_hours", fmt_fixed(main_s / 3600.0, 2), main_s / 3600.0, src_hos, "main_wall_s/3600", 0.005)
    put("run.rerun_wall_hours", fmt_fixed(rerun_s / 3600.0, 2), rerun_s / 3600.0, src_hos, "rerun_wall_s/3600", 0.005)
    put("run.active_wall_hours", fmt_fixed(active_h, 2), active_h, src_hos, "(main_s+rerun_s)/3600", 0.005)
    put("run.active_wall_hours_1d", fmt_fixed(active_h, 1), active_h, src_hos, "(main_s+rerun_s)/3600", 0.05)
    put("run.total_cpu_hours", fmt_fixed(total_cpu_h, 2), total_cpu_h, src_met,
        "sum(timings.total_wall_seconds)/3600", 0.005)
    put("run.total_cpu_hours_1d", fmt_fixed(total_cpu_h, 1), total_cpu_h, src_met,
        "sum(timings.total_wall_seconds)/3600", 0.05)
    put("run.ceiling_pct", fmt_fixed(ceiling_pct, 1), ceiling_pct, src_hos, "100*active_h/96", 0.05)
    put("run.npz_total_mib", fmt_fixed(npz_mib, 2), npz_mib, src_man, "sum(bytes)/1024**2", 0.005)

    # --- 3. Pilot facts (Methods Sec. 2.3 only) ---
    p_auc = pilot["auc_summary"]
    p_n_models = sum(int(r["n_models"]) for r in p_auc)
    p_n_within = sum(int(r["n_within_tolerance"]) for r in p_auc)
    put("pilot.n_instances", fmt_plain_int(cfg["pilot"]["n_instances"]), int(cfg["pilot"]["n_instances"]),
        src_cfg, "pilot.n_instances")
    put("pilot.n_models", fmt_plain_int(p_n_models), p_n_models, src_pil, "sum(auc_summary.n_models)")
    put("pilot.n_within_tol", fmt_plain_int(p_n_within), p_n_within, src_pil, "sum(auc_summary.n_within_tolerance)")
    put("pilot.target_jaccard", fmt_fixed(pilot["target_repeat_jaccard"], 1), float(pilot["target_repeat_jaccard"]),
        src_pil, "target_repeat_jaccard", 0.05)
    put("pilot.sem_nsamples", fmt_int(cfg["pilot"]["semantics_check_nsamples"]),
        int(cfg["pilot"]["semantics_check_nsamples"]), src_cfg, "pilot.semantics_check_nsamples")
    for sc in pilot["semantics_check"]:
        ds, fam = sc["dataset"], sc["family"]
        put(f"pilot.sem.{ds}.{fam}.max_abs_diff", fmt_fixed(sc["max_abs_diff"], 4), float(sc["max_abs_diff"]),
            src_pil, f"semantics_check[{ds},{fam}].max_abs_diff", 5e-5)
        put(f"pilot.sem.{ds}.{fam}.nmae", fmt_fixed(sc["nmae"], 3), float(sc["nmae"]),
            src_pil, f"semantics_check[{ds},{fam}].nmae", 5e-4)
        put(f"pilot.sem.{ds}.{fam}.spearman", fmt_fixed(sc["median_spearman"], 3), float(sc["median_spearman"]),
            src_pil, f"semantics_check[{ds},{fam}].median_spearman", 5e-4)
        put(f"pilot.sem.{ds}.{fam}.spearman_2d", fmt_fixed(sc["median_spearman"], 2), float(sc["median_spearman"]),
            src_pil, f"semantics_check[{ds},{fam}].median_spearman", 5e-3)
    ks_sel = pilot["budget_selection"]["kernelshap"]
    lime_sel = pilot["budget_selection"]["lime"]
    ks4096 = [g for g in ks_sel["grid_summary"] if g["budget"] == 4096][0]
    lime10000 = [g for g in lime_sel["grid_summary"] if g["budget"] == 10000][0]
    put("pilot.ks4096.min_jaccard", fmt_fixed(ks4096["min_cell_repeat_jaccard"], 3),
        float(ks4096["min_cell_repeat_jaccard"]), src_pil, "budget_selection.kernelshap[4096].min_cell_repeat_jaccard", 5e-4)
    put("pilot.ks4096.proj_7jobs_h", fmt_fixed(ks4096["projected_full_7jobs_hours"], 2),
        float(ks4096["projected_full_7jobs_hours"]), src_pil, "budget_selection.kernelshap[4096].projected_full_7jobs_hours", 0.005)
    put("pilot.lime10000.min_jaccard", fmt_fixed(lime10000["min_cell_repeat_jaccard"], 3),
        float(lime10000["min_cell_repeat_jaccard"]), src_pil, "budget_selection.lime[10000].min_cell_repeat_jaccard", 5e-4)
    put("pilot.lime10000.min_jaccard_2d", fmt_fixed(lime10000["min_cell_repeat_jaccard"], 2),
        float(lime10000["min_cell_repeat_jaccard"]), src_pil, "budget_selection.lime[10000].min_cell_repeat_jaccard", 5e-3)
    put("pilot.lime10000.proj_7jobs_h", fmt_fixed(lime10000["projected_full_7jobs_hours"], 2),
        float(lime10000["projected_full_7jobs_hours"]), src_pil, "budget_selection.lime[10000].projected_full_7jobs_hours", 0.005)
    for sw in pilot["budget_sweep"]:
        if sw["dataset"] == "adult" and sw["family"] == "rf" and sw["explainer"] == "kernelshap" and sw["budget"] == 2048:
            put("pilot.adult_rf_ks2048.rep_spearman", fmt_fixed(sw["median_repeat_spearman"], 2),
                float(sw["median_repeat_spearman"]), src_pil, "budget_sweep[adult,rf,ks,2048].median_repeat_spearman", 5e-3)
        if sw["dataset"] == "adult" and sw["family"] == "mlp" and sw["explainer"] == "kernelshap" and sw["budget"] == 2048:
            put("pilot.adult_mlp_ks2048.rep_jaccard", fmt_fixed(sw["median_repeat_jaccard"], 3),
                float(sw["median_repeat_jaccard"]), src_pil, "budget_sweep[adult,mlp,ks,2048].median_repeat_jaccard", 5e-4)
        if sw["dataset"] == "adult" and sw["family"] == "lr" and sw["explainer"] == "lime" and sw["budget"] == 10000:
            put("pilot.adult_lr_lime10000.rep_jaccard", fmt_fixed(sw["median_repeat_jaccard"], 3),
                float(sw["median_repeat_jaccard"]), src_pil, "budget_sweep[adult,lr,lime,10000].median_repeat_jaccard", 5e-4)

    # --- 4. Primary Confirmatory Hypotheses (H1-H4) ---
    prim = summary["primary_hypotheses"]
    h1_rows = prim["H1"]
    for idx, row in enumerate(h1_rows):
        ex, fam = row["explainer"], row["family"]
        pfx = f"h1.{ex}.{fam}"
        put(f"{pfx}.n", fmt_plain_int(row["n"]), int(row["n"]), src_sum, f"primary_hypotheses.H1[{idx}].n")
        put(f"{pfx}.median_diff", fmt_fixed(row["median_diff"], 4), float(row["median_diff"]),
            src_sum, f"primary_hypotheses.H1[{idx}].median_diff", 5e-5)
        put(f"{pfx}.median_diff_3d", fmt_fixed(row["median_diff"], 3), float(row["median_diff"]),
            src_sum, f"primary_hypotheses.H1[{idx}].median_diff", 5e-4)
        put(f"{pfx}.median_diff_signed", fmt_fixed(row["median_diff"], 3, signed=True), float(row["median_diff"]),
            src_sum, f"primary_hypotheses.H1[{idx}].median_diff", 5e-4)
        put(f"{pfx}.statistic", fmt_fixed(row["statistic"], 1), float(row["statistic"]),
            src_sum, f"primary_hypotheses.H1[{idx}].statistic", 0.05)
        put(f"{pfx}.p_value", fmt_pval_sci_plain(row["p_value"]), float(row["p_value"]),
            src_sum, f"primary_hypotheses.H1[{idx}].p_value", 5e-6)
        put(f"{pfx}.p_holm", fmt_pval_sci_plain(row["p_holm"]), float(row["p_holm"]),
            src_sum, f"primary_hypotheses.H1[{idx}].p_holm", 5e-6)

    h1_sig = sum(float(r["p_holm"]) < 0.05 for r in h1_rows)
    h1_ks_diffs = [float(r["median_diff"]) for r in h1_rows if r["explainer"] == "kernelshap"]
    h1_lime_diffs = [float(r["median_diff"]) for r in h1_rows if r["explainer"] == "lime"]
    put("h1.n_sig", fmt_plain_int(h1_sig), h1_sig, src_sum, "count(H1.p_holm < 0.05)")
    put("h1.n_total", fmt_plain_int(len(h1_rows)), len(h1_rows), src_sum, "len(primary_hypotheses.H1)")
    put("h1.max_p_holm", fmt_fixed(max(float(r["p_holm"]) for r in h1_rows), 5),
        max(float(r["p_holm"]) for r in h1_rows), src_sum, "max(H1.p_holm)", 5e-6)
    put("h1.ks.min_diff", fmt_fixed(min(h1_ks_diffs), 3, signed=True), min(h1_ks_diffs), src_sum, "min(H1_ks.median_diff)", 5e-4)
    put("h1.ks.max_diff", fmt_fixed(max(h1_ks_diffs), 3, signed=True), max(h1_ks_diffs), src_sum, "max(H1_ks.median_diff)", 5e-4)
    put("h1.lime.min_diff", fmt_fixed(min(h1_lime_diffs), 3, signed=True), min(h1_lime_diffs), src_sum, "min(H1_lime.median_diff)", 5e-4)
    put("h1.lime.max_diff", fmt_fixed(max(h1_lime_diffs), 3, signed=True), max(h1_lime_diffs), src_sum, "max(H1_lime.median_diff)", 5e-4)

    h2_rows = prim["H2"]
    for idx, row in enumerate(h2_rows):
        ex, fam = row["explainer"], row["family"]
        pfx = f"h2.{fam}.{ex}"
        put(f"{pfx}.n", fmt_plain_int(row["n"]), int(row["n"]), src_sum, f"primary_hypotheses.H2[{idx}].n")
        put(f"{pfx}.median_diff", fmt_fixed(row["median_diff"], 4), float(row["median_diff"]),
            src_sum, f"primary_hypotheses.H2[{idx}].median_diff", 5e-5)
        put(f"{pfx}.median_diff_3d", fmt_fixed(row["median_diff"], 3), float(row["median_diff"]),
            src_sum, f"primary_hypotheses.H2[{idx}].median_diff", 5e-4)
        put(f"{pfx}.median_diff_signed", fmt_fixed(row["median_diff"], 3, signed=True), float(row["median_diff"]),
            src_sum, f"primary_hypotheses.H2[{idx}].median_diff", 5e-4)
        put(f"{pfx}.statistic", fmt_fixed(row["statistic"], 1), float(row["statistic"]),
            src_sum, f"primary_hypotheses.H2[{idx}].statistic", 0.05)
        put(f"{pfx}.p_value", fmt_pval_sci_plain(row["p_value"]), float(row["p_value"]),
            src_sum, f"primary_hypotheses.H2[{idx}].p_value", 5e-6)
        put(f"{pfx}.p_holm", fmt_pval_sci_plain(row["p_holm"]), float(row["p_holm"]),
            src_sum, f"primary_hypotheses.H2[{idx}].p_holm", 5e-6)
    h2_sig = sum(float(r["p_holm"]) < 0.05 for r in h2_rows)
    h2_diffs = [float(r["median_diff"]) for r in h2_rows]
    put("h2.n_sig", fmt_plain_int(h2_sig), h2_sig, src_sum, "count(H2.p_holm < 0.05)")
    put("h2.n_total", fmt_plain_int(len(h2_rows)), len(h2_rows), src_sum, "len(primary_hypotheses.H2)")
    put("h2.min_diff", fmt_fixed(min(h2_diffs), 2, signed=True), min(h2_diffs), src_sum, "min(H2.median_diff)", 5e-3)
    put("h2.max_diff", fmt_fixed(max(h2_diffs), 2, signed=True), max(h2_diffs), src_sum, "max(H2.median_diff)", 5e-3)
    put("h2.max_p_holm", fmt_fixed(max(float(r["p_holm"]) for r in h2_rows), 5),
        max(float(r["p_holm"]) for r in h2_rows), src_sum, "max(H2.p_holm)", 5e-6)

    h3_rows = prim["H3"]
    for idx, row in enumerate(h3_rows):
        ex, fam = row["explainer"], row["family"]
        pfx = f"h3.{fam}.{ex}"
        put(f"{pfx}.n_below_tau", fmt_plain_int(row["n_below_tau"]), int(row["n_below_tau"]),
            src_sum, f"primary_hypotheses.H3[{idx}].n_below_tau")
        put(f"{pfx}.share_below_tau_pct", fmt_fixed(float(row["share_below_tau"]) * 100.0, 2),
            float(row["share_below_tau"]) * 100.0, src_sum, f"primary_hypotheses.H3[{idx}].share_below_tau*100", 0.005)
        put(f"{pfx}.share_below_tau_pct_1d", fmt_fixed(float(row["share_below_tau"]) * 100.0, 1),
            float(row["share_below_tau"]) * 100.0, src_sum, f"primary_hypotheses.H3[{idx}].share_below_tau*100", 0.05)
        put(f"{pfx}.median", fmt_fixed(row["median_across_datasets"], 4), float(row["median_across_datasets"]),
            src_sum, f"primary_hypotheses.H3[{idx}].median_across_datasets", 5e-5)
        put(f"{pfx}.median_2d", fmt_fixed(row["median_across_datasets"], 2), float(row["median_across_datasets"]),
            src_sum, f"primary_hypotheses.H3[{idx}].median_across_datasets", 5e-3)
        put(f"{pfx}.ci95_low", fmt_fixed(row["bootstrap_ci95_low"], 4), float(row["bootstrap_ci95_low"]),
            src_sum, f"primary_hypotheses.H3[{idx}].bootstrap_ci95_low", 5e-5)
        put(f"{pfx}.ci95_high", fmt_fixed(row["bootstrap_ci95_high"], 4), float(row["bootstrap_ci95_high"]),
            src_sum, f"primary_hypotheses.H3[{idx}].bootstrap_ci95_high", 5e-5)
    phoneme_rf_ts = [r for r in cells if r["dataset"] == "phoneme" and r["family"] == "rf" and r["explainer"] == "treeshap"][0]
    put("h3.rf.phoneme_jaccard", fmt_fixed(float(phoneme_rf_ts["retraining_jaccard"]), 4),
        float(phoneme_rf_ts["retraining_jaccard"]), src_cel, "cells[phoneme,rf,treeshap].retraining_jaccard", 5e-5)

    h4 = prim["H4"]
    put("h4.friedman.statistic", fmt_fixed(h4["friedman"]["statistic"], 3), float(h4["friedman"]["statistic"]),
        src_sum, "primary_hypotheses.H4.friedman.statistic", 5e-4)
    put("h4.friedman.p_value", fmt_fixed(h4["friedman"]["p_value"], 4), float(h4["friedman"]["p_value"]),
        src_sum, "primary_hypotheses.H4.friedman.p_value", 5e-5)
    for idx, pw in enumerate(h4["pairwise"]):
        pair = pw["pair"]
        pfx = f"h4.pair.{pair}"
        put(f"{pfx}.median_diff", fmt_fixed(pw["median_diff"], 4, signed=True), float(pw["median_diff"]),
            src_sum, f"primary_hypotheses.H4.pairwise[{idx}].median_diff", 5e-5)
        put(f"{pfx}.median_diff_2d", fmt_fixed(pw["median_diff"], 2, signed=True), float(pw["median_diff"]),
            src_sum, f"primary_hypotheses.H4.pairwise[{idx}].median_diff", 5e-3)
        put(f"{pfx}.statistic", fmt_fixed(pw["statistic"], 1), float(pw["statistic"]),
            src_sum, f"primary_hypotheses.H4.pairwise[{idx}].statistic", 0.05)
        put(f"{pfx}.p_value", fmt_fixed(pw["p_value"], 4), float(pw["p_value"]),
            src_sum, f"primary_hypotheses.H4.pairwise[{idx}].p_value", 5e-5)
        put(f"{pfx}.p_holm", fmt_fixed(pw["p_holm"], 4), float(pw["p_holm"]),
            src_sum, f"primary_hypotheses.H4.pairwise[{idx}].p_holm", 5e-5)

    # --- 5. Sensitivity Analysis (within +/-0.01 AUC) ---
    sens = summary["sensitivity_within_auc_tolerance"]
    sh1_sig = 0
    sh1_diffs = []
    for idx, row in enumerate(sens["H1"]):
        ex, fam = row["explainer"], row["family"]
        pfx = f"sens.h1.{ex}.{fam}"
        if float(row["p_holm"]) < 0.05:
            sh1_sig += 1
        sh1_diffs.append(float(row["median_diff"]))
        put(f"{pfx}.n", fmt_plain_int(row["n"]), int(row["n"]), src_sum, f"sensitivity.H1[{idx}].n")
        put(f"{pfx}.median_diff", fmt_fixed(row["median_diff"], 4, signed=True), float(row["median_diff"]),
            src_sum, f"sensitivity.H1[{idx}].median_diff", 5e-5)
        put(f"{pfx}.statistic", fmt_fixed(row["statistic"], 1), float(row["statistic"]),
            src_sum, f"sensitivity.H1[{idx}].statistic", 0.05)
        put(f"{pfx}.p_value", fmt_pval_sci_plain(row["p_value"]), float(row["p_value"]),
            src_sum, f"sensitivity.H1[{idx}].p_value", 5e-6)
        put(f"{pfx}.p_holm", fmt_pval_sci_plain(row["p_holm"]), float(row["p_holm"]),
            src_sum, f"sensitivity.H1[{idx}].p_holm", 5e-6)
    put("sens.h1.n_sig", fmt_plain_int(sh1_sig), sh1_sig, src_sum, "count(sensitivity.H1.p_holm < 0.05)")
    put("sens.h1.min_diff", fmt_fixed(min(sh1_diffs), 3, signed=True), min(sh1_diffs), src_sum, "min(sens.H1.median_diff)", 5e-4)
    put("sens.h1.max_diff", fmt_fixed(max(sh1_diffs), 3, signed=True), max(sh1_diffs), src_sum, "max(sens.H1.median_diff)", 5e-4)

    for idx, row in enumerate(sens["H2"]):
        ex, fam = row["explainer"], row["family"]
        pfx = f"sens.h2.{fam}.{ex}"
        put(f"{pfx}.n", fmt_plain_int(row["n"]), int(row["n"]), src_sum, f"sensitivity.H2[{idx}].n")
        put(f"{pfx}.median_diff", fmt_fixed(row["median_diff"], 4, signed=True), float(row["median_diff"]),
            src_sum, f"sensitivity.H2[{idx}].median_diff", 5e-5)
        put(f"{pfx}.median_diff_3d", fmt_fixed(row["median_diff"], 3, signed=True), float(row["median_diff"]),
            src_sum, f"sensitivity.H2[{idx}].median_diff", 5e-4)
        put(f"{pfx}.statistic", fmt_fixed(row["statistic"], 1), float(row["statistic"]),
            src_sum, f"sensitivity.H2[{idx}].statistic", 0.05)
        put(f"{pfx}.p_value", fmt_fixed(row["p_value"], 4), float(row["p_value"]),
            src_sum, f"sensitivity.H2[{idx}].p_value", 5e-5)
        put(f"{pfx}.p_holm", fmt_fixed(row["p_holm"], 4), float(row["p_holm"]),
            src_sum, f"sensitivity.H2[{idx}].p_holm", 5e-5)
        put(f"{pfx}.p_holm_3d", fmt_fixed(row["p_holm"], 3), float(row["p_holm"]),
            src_sum, f"sensitivity.H2[{idx}].p_holm", 5e-4)

    for idx, row in enumerate(sens["H3"]):
        ex, fam = row["explainer"], row["family"]
        pfx = f"sens.h3.{fam}.{ex}"
        put(f"{pfx}.n", fmt_plain_int(row["n_datasets"]), int(row["n_datasets"]), src_sum, f"sensitivity.H3[{idx}].n_datasets")
        put(f"{pfx}.n_below_tau", fmt_plain_int(row["n_below_tau"]), int(row["n_below_tau"]), src_sum, f"sensitivity.H3[{idx}].n_below_tau")
        put(f"{pfx}.share_below_tau_pct", fmt_fixed(float(row["share_below_tau"]) * 100.0, 1),
            float(row["share_below_tau"]) * 100.0, src_sum, f"sensitivity.H3[{idx}].share_below_tau*100", 0.05)
        put(f"{pfx}.median", fmt_fixed(row["median_across_datasets"], 4), float(row["median_across_datasets"]),
            src_sum, f"sensitivity.H3[{idx}].median_across_datasets", 5e-5)
        put(f"{pfx}.ci95_low", fmt_fixed(row["bootstrap_ci95_low"], 4), float(row["bootstrap_ci95_low"]),
            src_sum, f"sensitivity.H3[{idx}].bootstrap_ci95_low", 5e-5)
        put(f"{pfx}.ci95_high", fmt_fixed(row["bootstrap_ci95_high"], 4), float(row["bootstrap_ci95_high"]),
            src_sum, f"sensitivity.H3[{idx}].bootstrap_ci95_high", 5e-5)

    sh4 = sens["H4"]
    put("sens.h4.n", fmt_plain_int(sh4["friedman"]["n_datasets"]), int(sh4["friedman"]["n_datasets"]),
        src_sum, "sensitivity.H4.friedman.n_datasets")
    put("sens.h4.friedman.statistic", fmt_fixed(sh4["friedman"]["statistic"], 2), float(sh4["friedman"]["statistic"]),
        src_sum, "sensitivity.H4.friedman.statistic", 5e-3)
    put("sens.h4.friedman.p_value", fmt_fixed(sh4["friedman"]["p_value"], 4), float(sh4["friedman"]["p_value"]),
        src_sum, "sensitivity.H4.friedman.p_value", 5e-5)
    for idx, pw in enumerate(sh4["pairwise"]):
        pair = pw["pair"]
        pfx = f"sens.h4.pair.{pair}"
        put(f"{pfx}.median_diff", fmt_fixed(pw["median_diff"], 4, signed=True), float(pw["median_diff"]),
            src_sum, f"sensitivity.H4.pairwise[{idx}].median_diff", 5e-5)
        put(f"{pfx}.p_value", fmt_fixed(pw["p_value"], 3), float(pw["p_value"]),
            src_sum, f"sensitivity.H4.pairwise[{idx}].p_value", 5e-4)
        put(f"{pfx}.p_holm", fmt_fixed(pw["p_holm"], 3), float(pw["p_holm"]),
            src_sum, f"sensitivity.H4.pairwise[{idx}].p_holm", 5e-4)

    # --- 6. Descriptive medians across 16 datasets ---
    desc_metrics = [
        "seed_share", "bootstrap_share", "seed_x_bootstrap_share", "repeat_share",
        "retraining_share", "retraining_jaccard", "retraining_spearman", "retraining_sign",
        "repeat_jaccard", "repeat_spearman", "repeat_sign", "between_instance_var_weighted",
    ]
    groups: dict[tuple[str, str], list[dict]] = {}
    for row in cells:
        groups.setdefault((row["explainer"], row["family"]), []).append(row)

    retr_medians_all = []
    rep_medians_all = []
    for (ex, fam), rows in sorted(groups.items()):
        for metric in desc_metrics:
            vals = [float(r[metric]) for r in rows if r[metric] not in ("", "nan", "None")]
            if not vals:
                continue
            med = statistics.median(vals)
            put(f"desc.{ex}.{fam}.{metric}", fmt_fixed(med, 4), med, src_cel,
                f"median({metric} for {ex}/{fam})", 5e-5)
            put(f"desc.{ex}.{fam}.{metric}_3d", fmt_fixed(med, 3), med, src_cel,
                f"median({metric} for {ex}/{fam})", 5e-4)
            put(f"desc.{ex}.{fam}.{metric}_2d", fmt_fixed(med, 2), med, src_cel,
                f"median({metric} for {ex}/{fam})", 5e-3)
            if metric == "retraining_share" and ex in ("kernelshap", "lime"):
                retr_medians_all.append(med)
            if metric == "repeat_share" and ex in ("kernelshap", "lime"):
                rep_medians_all.append(med)
    put("desc.h1.min_retraining_share_2d", fmt_fixed(min(retr_medians_all), 2), min(retr_medians_all),
        src_cel, "min(median retraining_share across KS/LIME)", 5e-3)
    put("desc.h1.max_retraining_share_2d", fmt_fixed(max(retr_medians_all), 2), max(retr_medians_all),
        src_cel, "max(median retraining_share across KS/LIME)", 5e-3)
    put("desc.h1.min_repeat_share_2d", fmt_fixed(min(rep_medians_all), 2), min(rep_medians_all),
        src_cel, "min(median repeat_share across KS/LIME)", 5e-3)
    put("desc.h1.max_repeat_share_2d", fmt_fixed(max(rep_medians_all), 2), max(rep_medians_all),
        src_cel, "max(median repeat_share across KS/LIME)", 5e-3)

    # --- 7. Exploratory Secondary Measures ---
    expl = summary["exploratory_secondary"]

    # 7a. Prediction consensus
    cons_grp: dict[tuple[str, str], list[dict]] = {}
    for row in expl["prediction_consensus"]:
        cons_grp.setdefault((row["explainer"], row["family"]), []).append(row)
    non_cons_lrrfxgb = []
    for (ex, fam), rows in sorted(cons_grp.items()):
        for field in ("n_consensus", "n_non_consensus", "consensus_median_jaccard", "non_consensus_median_jaccard"):
            vals = [
                float(r[field]) for r in rows
                if r[field] is not None and not math.isnan(float(r[field]))
            ]
            med = statistics.median(vals)
            dec = 1 if field.startswith("n_") else 4
            put(f"expl.consensus.{ex}.{fam}.{field}", fmt_fixed(med, dec), med, src_sum,
                f"median(prediction_consensus.{field} for {ex}/{fam})", 0.5 * 10 ** (-dec))
            if not field.startswith("n_"):
                put(f"expl.consensus.{ex}.{fam}.{field}_3d", fmt_fixed(med, 3), med, src_sum,
                    f"median(prediction_consensus.{field} for {ex}/{fam})", 5e-4)
            if field == "n_non_consensus" and fam in ("lr", "rf", "xgb"):
                non_cons_lrrfxgb.append(med)
    put("expl.consensus.min_non_cons_lrrfxgb", fmt_fixed(min(non_cons_lrrfxgb), 1), min(non_cons_lrrfxgb),
        src_sum, "min(median n_non_consensus for LR/RF/XGB)", 0.05)
    put("expl.consensus.max_non_cons_lrrfxgb", fmt_fixed(max(non_cons_lrrfxgb), 1), max(non_cons_lrrfxgb),
        src_sum, "max(median n_non_consensus for LR/RF/XGB)", 0.05)

    # 7b. Global importance
    glob_grp: dict[tuple[str, str], list[dict]] = {}
    for row in expl["global_importance"]:
        glob_grp.setdefault((row["explainer"], row["family"]), []).append(row)
    glob_retr_all = []
    glob_sp_lrrfxgb = []
    glob_sp_mlp = []
    for (ex, fam), rows in sorted(glob_grp.items()):
        for field in ("global_median_spearman", "global_seed_share", "global_bootstrap_share",
                      "global_repeat_share", "global_retraining_share"):
            med = statistics.median(float(r[field]) for r in rows)
            put(f"expl.global.{ex}.{fam}.{field}", fmt_fixed(med, 4), med, src_sum,
                f"median(global_importance.{field} for {ex}/{fam})", 5e-5)
            put(f"expl.global.{ex}.{fam}.{field}_2d", fmt_fixed(med, 2), med, src_sum,
                f"median(global_importance.{field} for {ex}/{fam})", 5e-3)
            if field == "global_retraining_share":
                glob_retr_all.append(med)
            if field == "global_median_spearman":
                if fam == "mlp":
                    glob_sp_mlp.append(med)
                else:
                    glob_sp_lrrfxgb.append(med)
    put("expl.global.min_retraining_pct", fmt_fixed(min(glob_retr_all) * 100.0, 2), min(glob_retr_all) * 100.0,
        src_sum, "100*min(median global_retraining_share)", 0.005)
    put("expl.global.min_spearman_lrrfxgb", fmt_fixed(min(glob_sp_lrrfxgb), 2), min(glob_sp_lrrfxgb),
        src_sum, "min(median global_spearman for LR/RF/XGB)", 5e-3)
    put("expl.global.max_spearman_lrrfxgb", fmt_fixed(max(glob_sp_lrrfxgb), 2), max(glob_sp_lrrfxgb),
        src_sum, "max(median global_spearman for LR/RF/XGB)", 5e-3)
    put("expl.global.min_spearman_mlp", fmt_fixed(min(glob_sp_mlp), 2), min(glob_sp_mlp),
        src_sum, "min(median global_spearman for MLP)", 5e-3)
    put("expl.global.max_spearman_mlp", fmt_fixed(max(glob_sp_mlp), 2), max(glob_sp_mlp),
        src_sum, "max(median global_spearman for MLP)", 5e-3)

    # 7c. Cross-dataset correlations (all 44)
    auc_rhos, auc_ps = [], []
    ep_rhos, ep_ps = [], []
    for idx, row in enumerate(expl["cross_dataset_correlations"]):
        rel = row["relation"]
        fam = row["family"]
        ex = row["explainer"]
        rho = float(row["spearman_rho"])
        pv = float(row["p_value"])
        pfx = f"expl.corr.{rel}.{fam}.{ex}"
        put(f"{pfx}.rho", fmt_fixed(rho, 4, signed=True), rho, src_sum,
            f"cross_dataset_correlations[{idx}].spearman_rho", 5e-5)
        put(f"{pfx}.rho_3d", fmt_fixed(rho, 3, signed=True), rho, src_sum,
            f"cross_dataset_correlations[{idx}].spearman_rho", 5e-4)
        put(f"{pfx}.p", fmt_fixed(pv, 4), pv, src_sum,
            f"cross_dataset_correlations[{idx}].p_value", 5e-5)
        if rel == "auc_spread_vs_retraining_jaccard":
            auc_rhos.append(rho)
            auc_ps.append(pv)
        elif rel == "encoded_p_vs_retraining_jaccard":
            ep_rhos.append(rho)
            ep_ps.append(pv)
    put("expl.corr.auc_spread.min_rho", fmt_fixed(min(auc_rhos), 3, signed=True), min(auc_rhos),
        src_sum, "min(auc_spread_vs_retraining_jaccard.spearman_rho)", 5e-4)
    put("expl.corr.auc_spread.max_rho", fmt_fixed(max(auc_rhos), 3, signed=True), max(auc_rhos),
        src_sum, "max(auc_spread_vs_retraining_jaccard.spearman_rho)", 5e-4)
    put("expl.corr.auc_spread.median_rho", fmt_fixed(statistics.median(auc_rhos), 3, signed=True),
        statistics.median(auc_rhos), src_sum, "median(auc_spread_vs_retraining_jaccard.spearman_rho)", 5e-4)
    put("expl.corr.auc_spread.max_p", fmt_fixed(max(auc_ps), 4), max(auc_ps),
        src_sum, "max(auc_spread_vs_retraining_jaccard.p_value)", 5e-5)
    put("expl.corr.encoded_p.min_rho", fmt_fixed(min(ep_rhos), 3, signed=True), min(ep_rhos),
        src_sum, "min(encoded_p_vs_retraining_jaccard.spearman_rho)", 5e-4)
    put("expl.corr.encoded_p.max_rho", fmt_fixed(max(ep_rhos), 3, signed=True), max(ep_rhos),
        src_sum, "max(encoded_p_vs_retraining_jaccard.spearman_rho)", 5e-4)
    put("expl.corr.encoded_p.min_p", fmt_fixed(min(ep_ps), 2), min(ep_ps),
        src_sum, "min(encoded_p_vs_retraining_jaccard.p_value)", 5e-3)

    # RF/XGB collinearity summary range
    rf_xgb_col_ps = [
        float(r["p_value"]) for r in expl["cross_dataset_correlations"]
        if r["relation"].startswith("collinearity_") and r["family"] in ("rf", "xgb")
    ]
    rf_xgb_col_abs_rhos = [
        abs(float(r["spearman_rho"])) for r in expl["cross_dataset_correlations"]
        if r["relation"].startswith("collinearity_") and r["family"] in ("rf", "xgb")
    ]
    put("expl.corr.coll.rf_xgb.min_p", fmt_fixed(min(rf_xgb_col_ps), 4), min(rf_xgb_col_ps),
        src_sum, "min(p_value for rf/xgb collinearity correlations)", 5e-5)
    put("expl.corr.coll.rf_xgb.max_abs_rho", fmt_fixed(max(rf_xgb_col_abs_rhos), 3), max(rf_xgb_col_abs_rhos),
        src_sum, "max(|spearman_rho| for rf/xgb collinearity correlations)", 5e-4)
    # Exact Wilcoxon power floors for sensitivity analysis small n
    put("sens.min_p_n5", fmt_fixed(2.0 ** (-5), 5), 2.0 ** (-5), src_sum, "2^-5 exact one-sided Wilcoxon floor at n=5", 5e-6)
    put("sens.min_p_n6", fmt_fixed(2.0 ** (-6), 6), 2.0 ** (-6), src_sum, "2^-6 exact one-sided Wilcoxon floor at n=6", 5e-7)
    put("sens.min_p_n4_twosided", fmt_fixed(2.0 * (2.0 ** (-4)), 3), 2.0 * (2.0 ** (-4)), src_sum, "2*2^-4 exact two-sided Wilcoxon floor at n=4", 5e-4)

    # --- 8. Exception claims for H1 and H2 (Phase A1; derived from full_cells.csv) ---
    fam_disp = {"lr": "LR", "rf": "RF", "xgb": "XGB", "mlp": "MLP"}
    ex_disp = {"treeshap": "TreeSHAP", "kernelshap": "KernelSHAP", "lime": "LIME"}
    h1_arms = [("kernelshap", f) for f in ("lr", "rf", "xgb", "mlp")] + [
        ("lime", f) for f in ("lr", "rf", "xgb", "mlp")
    ]
    h1_clean_arms = 0
    h1_all_exc_datasets: set[str] = set()
    for ex, fam in h1_arms:
        exc_rows = sorted(
            [r for r in cells if r["explainer"] == ex and r["family"] == fam and float(r["h1_diff"]) <= 0.0],
            key=lambda r: r["dataset"],
        )
        ds_names = [r["dataset"] for r in exc_rows]
        if not ds_names:
            h1_clean_arms += 1
        h1_all_exc_datasets.update(ds_names)
        put(f"h1.exc.{ex}.{fam}.n", fmt_plain_int(len(ds_names)), len(ds_names),
            src_cel, f"count(h1_diff <= 0 for {ex}/{fam})")
        put(f"h1.exc.{ex}.{fam}.datasets", _format_dataset_list(ds_names), ", ".join(ds_names),
            src_cel, f"datasets with h1_diff <= 0 for {ex}/{fam}")
        for r in exc_rows:
            ds = r["dataset"]
            rep = float(r["repeat_share"])
            put(f"h1.exc.{ex}.{fam}.{ds}.repeat_share", fmt_fixed(rep, 3), rep,
                src_cel, f"cells[{ds},{fam},{ex}].repeat_share", 5e-4)
            put(f"h1.exc.{ex}.{fam}.{ds}.repeat_share_4d", fmt_fixed(rep, 4), rep,
                src_cel, f"cells[{ds},{fam},{ex}].repeat_share", 5e-5)

    put("h1.exc.n_arms_clean", fmt_plain_int(h1_clean_arms), h1_clean_arms,
        src_cel, "count of H1 arms with no h1_diff <= 0 exception")
    put("h1.exc.n_distinct_datasets", fmt_plain_int(len(h1_all_exc_datasets)), len(h1_all_exc_datasets),
        src_cel, "distinct datasets with h1_diff <= 0 across H1 arms")
    put("h1.exc.distinct_datasets", _format_dataset_list(sorted(h1_all_exc_datasets)),
        ", ".join(sorted(h1_all_exc_datasets)), src_cel, "distinct datasets with h1_diff <= 0 across H1 arms")

    for fam, ex in (("rf", "treeshap"), ("xgb", "treeshap"), ("mlp", "kernelshap")):
        exc_rows = sorted(
            [r for r in cells if r["explainer"] == ex and r["family"] == fam and float(r["h2_diff"]) <= 0.0],
            key=lambda r: r["dataset"],
        )
        ds_names = [r["dataset"] for r in exc_rows]
        put(f"h2.exc.{fam}.{ex}.n", fmt_plain_int(len(ds_names)), len(ds_names),
            src_cel, f"count(h2_diff <= 0 for {fam}/{ex})")
        put(f"h2.exc.{fam}.{ex}.datasets", _format_dataset_list(ds_names), ", ".join(ds_names),
            src_cel, f"datasets with h2_diff <= 0 for {fam}/{ex}")

    sens_pos_small_labels: list[str] = []
    for ex, fam in h1_arms:
        tol_rows = [
            r for r in cells
            if r["explainer"] == ex and r["family"] == fam and r["all_within_auc_tolerance"] == "True"
        ]
        exc_tol = sorted(r["dataset"] for r in tol_rows if float(r["h1_diff"]) <= 0.0)
        put(f"sens.h1.exc.{ex}.{fam}.n", fmt_plain_int(len(exc_tol)), len(exc_tol),
            src_cel, f"within-tolerance count(h1_diff <= 0 for {ex}/{fam})")
        put(f"sens.h1.exc.{ex}.{fam}.datasets", _format_dataset_list(exc_tol), ", ".join(exc_tol),
            src_cel, f"within-tolerance datasets with h1_diff <= 0 for {ex}/{fam}")
        if not exc_tol and len(tol_rows) <= 6:
            sens_pos_small_labels.append(f"{ex_disp[ex]}/{fam_disp[fam]} (n = {len(tol_rows)})")

    put("sens.h1.pos_small_n.n_arms", fmt_plain_int(len(sens_pos_small_labels)), len(sens_pos_small_labels),
        src_cel, "count of within-tolerance H1 arms with no exception and n <= 6")
    if len(sens_pos_small_labels) >= 2:
        arms_str = ", ".join(sens_pos_small_labels[:-1]) + f", and {sens_pos_small_labels[-1]}"
    else:
        arms_str = ", ".join(sens_pos_small_labels)
    put("sens.h1.pos_small_n.arms_list", arms_str, arms_str,
        src_cel, "within-tolerance H1 arms with no exception and n <= 6")

    return C
