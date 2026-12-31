#!/usr/bin/env python3
"""Resolvers that re-derive manuscript numbers from committed analysis artifacts.

Each resolver maps a short source expression (used in pub/claim_registry.toml)
to a value computed from the artifact tree. Adding a new kind of claim means
adding a resolver here, not a new query language.
"""
from __future__ import annotations

import csv
import json
import math
import re
import statistics
import sys
from functools import lru_cache
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXP2_STATS = ROOT / "outputs" / "analysis" / "paper_a_exp2_stats"
EXP3_RESULTS = ROOT / "experiments" / "exp3_cross_dataset" / "results"
EXP3_LIME = ROOT / "outputs" / "analysis" / "exp3_lime_results.csv"
EXP4_DIR = ROOT / "outputs" / "analysis" / "exp4_llm_evaluation"
EXP4_COHORT2_DIR = ROOT / "outputs" / "analysis" / "exp4_cohort2"
EXP6_PAIRED = ROOT / "outputs" / "analysis" / "exp6_masking_sensitivity" / "exp6_paired_shap_lime.csv"
LIME_KW = ROOT / "outputs" / "analysis" / "lime_kernel_width_sensitivity.csv"
ADULT = ROOT / "data" / "adult.csv"
EXP1_MODELS = ROOT / "experiments" / "exp1_adult" / "models"
EXP1_REPRO = ROOT / "experiments" / "exp1_adult" / "reproducibility" / "reproducibility_report.csv"
EXP2_INVENTORY = EXP2_STATS / "exp2_run_inventory.csv"
EXP2_PAIRED = EXP2_STATS / "paired_cells_shap_lime_all_models.csv"
EXP4_COHORT2_SCORES = ROOT / "experiments" / "exp4_cohort2" / "parsed_scores" / "exp4_llm_scores.csv"
REVIEW_AUDIT = ROOT / "docs" / "reports" / "paper_bc" / "second_reviewer_audit_results.csv"

# Paper C result tables and their key columns, as in the SOURCES map of
# docs/reports/paper_c/scripts/build_paper_c.py (the build that prints the values).
_PAPER_C_RESULTS = ROOT / "docs" / "reports" / "paper_c" / "results"
_PAPER_C_TABLES = {
    "sum": (_PAPER_C_RESULTS / "summary.csv", ["metric"]),
    "orig": (EXP4_DIR / "icc_analysis.csv", ["dimension"]),
    "alpha": (EXP4_DIR / "krippendorff_alpha.csv", ["dimension"]),
    "view": (EXP4_COHORT2_DIR / "cohort2_reliability_by_view.csv", ["dimension", "view"]),
    "retest": (EXP4_COHORT2_DIR / "cohort2_test_retest.csv", ["prompt_condition", "judge_model"]),
    "post": (_PAPER_C_RESULTS / "posthoc_scores_vs_metrics.csv",
             ["explainer", "dimension", "metric"]),
    "reg": (_PAPER_C_RESULTS / "posthoc_rank_regression.csv", ["dimension", "metric"]),
    "rel": (_PAPER_C_RESULTS / "reliability_long.csv", ["condition", "scope", "dimension"]),
    "btw": (_PAPER_C_RESULTS / "variance_between.csv", ["dimension"]),
    "first": (_PAPER_C_RESULTS / "first_panel_interval.csv", ["dimension"]),
    "beh": (_PAPER_C_RESULTS / "judge_behaviour.csv", ["judge_model", "condition"]),
    "rsum": (_PAPER_C_RESULTS / "review_summary.csv", ["metric"]),
    "cshift": (_PAPER_C_RESULTS / "clean_shift.csv", ["judge_model", "dimension"]),
    "cfid": (_PAPER_C_RESULTS / "clean_fidelity.csv", ["condition", "explainer"]),
    "lnz": (_PAPER_C_RESULTS / "lime_nonzero_metrics.csv", ["condition", "metric"]),
    "pc": (_PAPER_C_RESULTS / "positive_control.csv", ["version", "judge_model", "dimension"]),
    "pci": (_PAPER_C_RESULTS / "positive_control_icc.csv", ["set", "scope", "dimension"]),
    "pcs": (_PAPER_C_RESULTS / "positive_control_summary.csv", ["metric"]),
    "chg": (_PAPER_C_RESULTS / "clean_icc_change.csv", ["dimension"]),
}

# Model-family groups used by the paired-cell resolvers. "nontree" is the
# KernelSHAP set the abstract and Tier 1 quote medians for.
_MODEL_GROUPS = {
    "all": ("logreg", "rf", "xgb", "svm", "mlp"),
    "nontree": ("logreg", "svm", "mlp"),
    "tree": ("rf", "xgb"),
}

# Two-sided 95% Student-t quantile at df = 74 (75 matched cells). stdlib has
# no t distribution; the paired-CI resolver refuses any other n rather than
# silently using the wrong quantile.
_T975_DF74 = 1.9925435


class MissingArtifact(Exception):
    """Raised when a claim's backing artifact is not present in the tree."""


def _rows(path: Path) -> list[dict]:
    if not path.exists():
        raise MissingArtifact(f"artifact not found: {path.relative_to(ROOT).as_posix()}")
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


@lru_cache(maxsize=None)
def _exp2_run_level() -> list[dict]:
    return _rows(EXP2_STATS / "exp2_run_level_metrics.csv")


def _exp2_values(method: str, metric: str, model: str | None = None) -> list[float]:
    out = []
    for row in _exp2_run_level():
        if row["method"] != method:
            continue
        if model is not None and row["model"] != model:
            continue
        raw = row[metric]
        if raw not in ("", "nan"):
            out.append(float(raw))
    if not out:
        raise MissingArtifact(f"no EXP2 rows for method={method} metric={metric} model={model}")
    return out


@lru_cache(maxsize=None)
def _exp3_shap() -> dict:
    """3-seed means per (dataset, model) for the committed EXP3 SHAP cohort."""
    buckets: dict[tuple[str, str], list[dict]] = {}
    for path in sorted(EXP3_RESULTS.glob("*/*_shap/*/*/results.json")):
        parts = path.relative_to(EXP3_RESULTS).as_posix().split("/")
        dataset, cell = parts[0], parts[1]
        model = cell.rsplit("_", 1)[0]
        payload = json.loads(path.read_text(encoding="utf-8"))
        buckets.setdefault((dataset, model), []).append(payload["aggregated_metrics"])
    if not buckets:
        raise MissingArtifact("no EXP3 SHAP results under experiments/exp3_cross_dataset/results/")
    return buckets


@lru_cache(maxsize=None)
def _exp3_anchors() -> dict:
    buckets: dict[tuple[str, str], list[dict]] = {}
    for path in sorted(EXP3_RESULTS.glob("*/*_anchors/*/*/results.json")):
        parts = path.relative_to(EXP3_RESULTS).as_posix().split("/")
        dataset, cell = parts[0], parts[1]
        model = cell.rsplit("_", 1)[0]
        payload = json.loads(path.read_text(encoding="utf-8"))
        buckets.setdefault((dataset, model), []).append(payload["aggregated_metrics"])
    if not buckets:
        raise MissingArtifact(
            "no EXP3 Anchors results committed -- see RCA-001; these live on the "
            "results/exp3-* branches unless imported"
        )
    return buckets


@lru_cache(maxsize=None)
def _adult() -> list[dict]:
    return _rows(ADULT)


def _cramers_v(col_a: str, col_b: str) -> float:
    """Cramer's V over pairwise-complete cases of the Adult dataset (Table S3).

    Rows missing either value are dropped. `workclass` and `occupation` are
    missing on the same records, so admitting missingness as its own category
    would manufacture a spurious association between them (V rises from 0.216
    to 0.400) -- see F03 in the 2026-08-28 supplementary verification.

    Implemented over the chi-square statistic directly so the verifier stays
    stdlib-only; no p-value is needed, so scipy is not required.
    """
    rows = _adult()
    table: dict[str, dict[str, int]] = {}
    row_tot: dict[str, int] = {}
    col_tot: dict[str, int] = {}
    n = 0
    for row in rows:
        a, b = row[col_a], row[col_b]
        if a == "" or b == "":
            continue
        table.setdefault(a, {})[b] = table.setdefault(a, {}).get(b, 0) + 1
        row_tot[a] = row_tot.get(a, 0) + 1
        col_tot[b] = col_tot.get(b, 0) + 1
        n += 1
    chi2 = 0.0
    for a, arow in table.items():
        for b, expected_b in col_tot.items():
            expected = row_tot[a] * expected_b / n
            observed = arow.get(b, 0)
            chi2 += (observed - expected) ** 2 / expected
    denom = n * (min(len(row_tot), len(col_tot)) - 1)
    return (chi2 / denom) ** 0.5


def _pearson_r(col_a: str, col_b: str) -> float:
    """Pearson r between two numeric Adult columns (Supplementary Table S3)."""
    xs, ys = [], []
    for row in _adult():
        try:
            xs.append(float(row[col_a]))
            ys.append(float(row[col_b]))
        except (TypeError, ValueError):
            continue
    mx, my = statistics.mean(xs), statistics.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = (
        sum((x - mx) ** 2 for x in xs) ** 0.5 * sum((y - my) ** 2 for y in ys) ** 0.5
    )
    return num / den


# ---------------------------------------------------------------------------
# EXP1 calibration cohort (Chapter 3 design tables)
# ---------------------------------------------------------------------------

# The thesis labels the gradient-boosting model "xgb" but its artifact
# directory is "xgboost". The manuscript cites the glob models/*/metrics.json,
# which resolves either way; the mapping only matters here.
_EXP1_DIRS = {"logreg": "logreg", "rf": "rf", "xgb": "xgboost", "svm": "svm", "mlp": "mlp"}


@lru_cache(maxsize=None)
def _exp1_metrics(model: str) -> dict:
    name = _EXP1_DIRS.get(model, model)
    path = EXP1_MODELS / name / "metrics.json"
    if not path.exists():
        raise MissingArtifact(f"artifact not found: {path.relative_to(ROOT).as_posix()}")
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def _exp1_confusion_totals() -> tuple[int, int]:
    """(test-set size, positive count) from any EXP1 model's confusion matrix.

    All five models are scored on the same held-out split, so the matrix
    totals are a property of the partition rather than of the model.
    """
    cm = _exp1_metrics("logreg")["confusion_matrix"]
    return sum(sum(row) for row in cm), sum(cm[1])


def _chi2_sf_df3(x: float) -> float:
    """P(chi^2_3 > x), closed form so the verifier stays stdlib-only.

    For df=3 the CDF is erf(sqrt(x/2)) - sqrt(2x/pi) e^{-x/2}; the survival
    function below is its complement. CI installs no packages, so scipy is
    not available to any resolver.
    """
    return math.erfc(math.sqrt(x / 2.0)) + math.sqrt(2.0 * x / math.pi) * math.exp(-x / 2.0)


def resolve(expr: str) -> float:
    """Resolve one source expression to a number derived from the artifacts."""
    kind, *args = expr.split(":")

    if kind == "exp2_mean":
        method, metric = args
        return statistics.mean(_exp2_values(method, metric))

    if kind == "exp2_median":
        method, metric = args
        return statistics.median(_exp2_values(method, metric))

    if kind == "exp2_model_mean":
        method, metric, model = args
        return statistics.mean(_exp2_values(method, metric, model))

    if kind in ("exp2_subset_mean", "exp2_subset_sd", "exp2_subset_cv"):
        # A single (model, N) stratum across its five seeds. This is the P1
        # reproducibility cell: the thesis reports it as "CV sobre EXP1" and
        # cites the EXP1 reproducibility report, but the printed values
        # re-derive exactly from the EXP2 run-level table and not from that
        # artifact (n_runs=9, different means). See review finding F14.
        method, metric, model, n = args
        values = [
            float(row[metric])
            for row in _exp2_run_level()
            if row["method"] == method
            and row["model"] == model
            and row["n"] == n
            and row[metric] not in ("", "nan")
        ]
        if not values:
            raise MissingArtifact(
                f"no EXP2 runs for {method}/{model}/N={n}/{metric}"
            )
        mean = statistics.mean(values)
        if kind == "exp2_subset_mean":
            return mean
        sd = statistics.stdev(values)  # sample SD: the printed values match it
        return sd if kind == "exp2_subset_sd" else 100.0 * sd / mean

    if kind in ("exp2_block_sd", "friedman_rank"):
        # Block-level dispersion and the Friedman mean ranks, both computed from
        # exp2_block_method_summary.csv over the 15 complete (g, N) blocks.
        metric = args[1] if kind == "exp2_block_sd" else args[0]
        rows = [
            row
            for row in _rows(EXP2_STATS / "exp2_block_method_summary.csv")
            if row[metric] not in ("", "nan")
        ]
        if kind == "exp2_block_sd":
            method = args[0]
            values = [float(r[metric]) for r in rows if r["method"] == method]
            if not values:
                raise MissingArtifact(f"no EXP2 blocks for {method}/{metric}")
            return statistics.stdev(values)

        target = args[1]
        blocks: dict[tuple[str, str], dict[str, float]] = {}
        for r in rows:
            blocks.setdefault((r["model"], r["n"]), {})[r["method"]] = float(r[metric])
        ranks: list[int] = []
        for cell in blocks.values():
            if len(cell) < 4:  # Friedman uses complete blocks only
                continue
            order = sorted(cell, key=lambda m: -cell[m])  # rank 1 = best
            ranks.append(order.index(target) + 1)
        if not ranks:
            raise MissingArtifact(f"no complete blocks for {metric}")
        return statistics.mean(ranks)

    if kind == "exp2_sd":
        method, metric = args
        values = [
            float(row[metric])
            for row in _exp2_run_level()
            if row["method"] == method and row[metric] not in ("", "nan")
        ]
        if not values:
            raise MissingArtifact(f"no EXP2 runs for {method}/{metric}")
        return statistics.stdev(values)

    if kind == "exp2_pooled_cv":
        # CV over every qualified run of a method, as a percentage. Distinct
        # from the per-stratum CV of the P1 cell; the thesis reports both and
        # had them the wrong way round for SHAP (F15).
        method, metric = args
        values = [
            float(row[metric])
            for row in _exp2_run_level()
            if row["method"] == method and row[metric] not in ("", "nan")
        ]
        if not values:
            raise MissingArtifact(f"no EXP2 runs for {method}/{metric}")
        return 100.0 * statistics.stdev(values) / statistics.mean(values)

    if kind == "exp2_n_mean":
        method, metric, n = args
        values = [
            float(row[metric])
            for row in _exp2_run_level()
            if row["method"] == method and row["n"] == n and row[metric] not in ("", "nan")
        ]
        if not values:
            raise MissingArtifact(f"no EXP2 runs for {method}/N={n}/{metric}")
        return statistics.mean(values)

    if kind in ("wilcoxon_meandiff", "wilcoxon_sd"):
        # The thesis reports the paired mean difference and its SD; the exported
        # table carries the two group means and d_z, from which both follow.
        comparison_set, metric = args
        name = "primary" if comparison_set == "primary" else "all_models"
        for row in _rows(EXP2_STATS / f"wilcoxon_shap_lime_{name}.csv"):
            if row["metric"] == metric:
                diff = float(row["shap_mean"]) - float(row["lime_mean"])
                if kind == "wilcoxon_meandiff":
                    return diff
                return diff / float(row["cohens_dz"])
        raise MissingArtifact(f"wilcoxon row not found: {comparison_set}/{metric}")

    if kind == "exp1_model_metric":
        model, metric = args
        return float(_exp1_metrics(model)[metric])

    if kind == "exp1_split":
        # "test" and "train" sizes of the canonical seed-42 partition, and the
        # positive-class rate as a percentage. The test size comes from the
        # confusion-matrix total; the training size from the dataset_shape
        # recorded when the model was fitted.
        (what,) = args
        n_test, n_pos = _exp1_confusion_totals()
        if what == "test":
            return float(n_test)
        if what == "positive_rate":
            return 100.0 * n_pos / n_test
        if what == "train":
            meta = json.loads(
                (EXP1_MODELS / "xgboost" / "xgb_metrics.json").read_text(encoding="utf-8")
            )
            return float(meta["training_metadata"]["dataset_shape"][0])
        raise ValueError(f"unknown exp1_split argument: {what}")

    if kind == "exp1_repro_cv_max":
        # Chapter 3 reports the EXP1 reproducibility profile as upper bounds
        # over the four cohort rows, so the resolver returns the maximum of the
        # column. The manuscript states each bound rounded up, so these claims
        # carry a tolerance rather than matching to the last digit.
        (metric,) = args
        rows = _rows(EXP1_REPRO)
        return max(float(row[f"{metric}_cv"]) for row in rows)

    if kind == "exp2_artifacts_present":
        # Rows in the run inventory: artifacts physically present, which is the
        # planned grid minus the one cell that was never written.
        return float(len(_rows(EXP2_INVENTORY)))

    if kind == "exp2_coverage_pct":
        # Analysable share of the planned grid. The complement of
        # exp2_missing_pct, stated directly because Chapter 3 tabulates it.
        planned = float(args[0]) if args else 300.0
        qualified = sum(
            len(_exp2_values(method, "fidelity"))
            for method in ("shap", "lime", "anchors", "dice")
        )
        return 100.0 * qualified / planned

    if kind == "exp2_method_coverage_pct":
        method, planned = args[0], float(args[1]) if len(args) > 1 else 75.0
        return 100.0 * len(_exp2_values(method, "fidelity")) / planned

    if kind == "exp2_block_replication":
        # Mean number of qualified seeds per (model, N) block for one method,
        # restricted to the |-separated models named. Chapter 3 uses the
        # worst-case models to bound the variance inflation of Anchors.
        method, models = args[0], args[1].split("|")
        counts: dict[tuple[str, str], int] = {}
        for row in _rows(EXP2_INVENTORY):
            if row["method"] != method or row["status"] != "ok_instance":
                continue
            if row["model"] not in models:
                continue
            counts[(row["model"], row["n"])] = counts.get((row["model"], row["n"]), 0) + 1
        grid = {(m, n) for m in models for n in {r["n"] for r in _rows(EXP2_INVENTORY)}}
        if not grid:
            raise MissingArtifact(f"no inventory rows for method={method}")
        return statistics.mean(counts.get(cell, 0) for cell in grid)

    if kind == "linear":
        # Composing resolver: "linear:<a>|<b>|<expr>" -> a * resolve(expr) + b.
        # Chapter 3's stress test is arithmetic performed inline on a registered
        # Friedman statistic; registering the results this way means they go red
        # if that statistic ever moves, which a structural declaration would not.
        rest = expr.split(":", 1)[1]
        a, b, sub = rest.split("|", 2)
        return float(a) * resolve(sub) + float(b)

    if kind == "chi2_sf3":
        # "chi2_sf3:<expr>" -> P(chi^2_3 > resolve(expr)).
        return _chi2_sf_df3(resolve(expr.split(":", 1)[1]))

    if kind == "diff":
        # Composing resolver: "diff:<exprA>|<exprB>" -> resolve(A) - resolve(B).
        # The operands are themselves colon-delimited, so they are separated by
        # "|" rather than ":". Chapters state gaps and ranges as differences of
        # quantities that are individually registered; without this they could
        # only be recorded as unbacked, which would be untrue -- they are
        # derivable, just not by a single lookup.
        left, sep, right = expr.split(":", 1)[1].partition("|")
        if not sep:
            raise ValueError(f"diff expects two |-separated expressions: {expr}")
        return resolve(left) - resolve(right)

    if kind == "exp2_missing_pct":
        # Share of the planned EXP2 grid with no analysable artifact, the
        # complement of the coverage percentage reported in Chapter 3.
        planned = float(args[0]) if args else 300.0
        qualified = sum(
            len(_exp2_values(method, "fidelity"))
            for method in ("shap", "lime", "anchors", "dice")
        )
        return 100.0 * (1.0 - qualified / planned)

    if kind == "exp2_runs":
        (method,) = args
        return float(len(_exp2_values(method, "fidelity")))

    if kind == "exp2_block_mean":
        # Block-level means differ from run-level means for Anchors and DiCE,
        # whose (g,s,N) coverage is incomplete. Paper A's global table is
        # block-level; the thesis per-method profile is run-level.
        method, metric = args
        values = [
            float(row[metric])
            for row in _rows(EXP2_STATS / "exp2_block_method_summary.csv")
            if row["method"] == method and row[metric] not in ("", "nan")
        ]
        if not values:
            raise MissingArtifact(f"no EXP2 blocks for method={method} metric={metric}")
        return statistics.mean(values)

    if kind == "friedman":
        metric, field = args
        for row in _rows(EXP2_STATS / "friedman_results.csv"):
            if row["metric"] == metric:
                return float(row[field])
        raise MissingArtifact(f"friedman metric not found: {metric}")

    if kind == "wilcoxon":
        comparison_set, metric, field = args
        name = "primary" if comparison_set == "primary" else "all_models"
        for row in _rows(EXP2_STATS / f"wilcoxon_shap_lime_{name}.csv"):
            if row["metric"] == metric:
                return float(row[field])
        raise MissingArtifact(f"wilcoxon row not found: {comparison_set}/{metric}")

    if kind in ("exp2_block_wilcoxon", "exp2_block_sign"):
        metric, field = args
        filename = (
            "wilcoxon_shap_lime_blocks.csv"
            if kind == "exp2_block_wilcoxon"
            else "sign_test_shap_lime_blocks.csv"
        )
        for row in _rows(EXP2_STATS / filename):
            if row["metric"] == metric:
                return float(row[field])
        raise MissingArtifact(f"EXP2 block contrast row not found: {metric}")

    if kind in ("exp3_shap", "exp3_anchors"):
        dataset, model, metric = args
        buckets = _exp3_shap() if kind == "exp3_shap" else _exp3_anchors()
        key = (dataset, model)
        if key not in buckets:
            raise MissingArtifact(f"EXP3 cell not found: {kind} {dataset}/{model}")
        return statistics.mean(agg[metric]["mean"] for agg in buckets[key])

    if kind == "exp3_lime":
        dataset, model, metric = args
        values = [
            float(row[f"{metric}_mean"])
            for row in _rows(EXP3_LIME)
            if row["dataset"] == dataset and row["model"] == model
        ]
        if not values:
            raise MissingArtifact(f"EXP3 LIME cell not found: {dataset}/{model}")
        return statistics.mean(values)

    if kind == "exp4":
        # stat: icc, icc_ci_upper (the ICC's upper 95% bound) or alpha.
        stat, dimension = args
        filename = "krippendorff_alpha.csv" if stat == "alpha" else "icc_analysis.csv"
        column = {"icc": "icc_2_1", "icc_ci_upper": "ci_upper", "alpha": "krippendorff_alpha"}[stat]
        for row in _rows(EXP4_DIR / filename):
            if row["dimension"] == dimension:
                return float(row[column])
        raise MissingArtifact(f"EXP4 {stat} not found for dimension {dimension}")

    if kind == "exp6_paired":
        # Supplementary Table S6. The two endpoints diverge: the top-k gap
        # attenuates monotonically under correlation-aware masking, the
        # drop-correlation delta does not (F03).
        scheme, metric = args
        for row in _rows(EXP6_PAIRED):
            if row["masking_scheme"] == scheme and row["metric"] == metric:
                return float(row["mean_delta_shap_minus_lime"])
        raise MissingArtifact(f"EXP6 pair not found: {scheme}/{metric}")

    if kind == "lime_kernel_width":
        # Supplementary Table S2.
        width, field = args
        for row in _rows(LIME_KW):
            if float(row["kernel_width"]) == float(width):
                return float(row[field])
        raise MissingArtifact(f"kernel_width not probed: {width}")

    if kind == "adult_cramers_v":
        return _cramers_v(*args)

    if kind == "adult_pearson_r":
        return _pearson_r(*args)

    if kind == "review_corpus_rows":
        paper = args[0] if args else "paper_c"
        path = {
            "paper_c": ROOT / "docs" / "reports" / "paper_c" / "paper_c_review_corpus.csv",
            "paper_bc": ROOT / "docs" / "reports" / "paper_bc" / "paper_bc_review_corpus.csv",
        }[paper]
        return float(len(_rows(path)))

    if kind == "exp4_n":
        (stat,) = args
        filename = "icc_analysis.csv" if stat == "icc" else "krippendorff_alpha.csv"
        rows = _rows(EXP4_DIR / filename)
        return float(rows[0]["n_cases"])

    if kind == "exp4c2":
        # EXP4 cohort 2 (re-run 2026-09-27; ADR-0017). view is a prompt
        # condition or "pooled_all_conditions" -- the standard pipeline's
        # default, which averages each case x judge over every condition and
        # replicate before the ICC is taken. stat: icc, ci_lower, ci_upper,
        # alpha, n.
        view, stat, dimension = args
        column = {"icc": "icc_1_1", "ci_lower": "ci_lower", "ci_upper": "ci_upper",
                  "alpha": "krippendorff_alpha", "n": "n_cases"}[stat]
        for row in _rows(EXP4_COHORT2_DIR / "cohort2_reliability_by_view.csv"):
            if row["view"] == view and row["dimension"] == dimension:
                return float(row[column])
        raise MissingArtifact(f"EXP4 cohort 2 row not found: {view}/{dimension}")

    if kind == "exp4c2_shift_maxabs":
        # Largest absolute mean score shift over judges and dimensions:
        # "label" = label_visible minus hidden_label, "rubric" = rubric_alt
        # minus label_visible, both paired on case and replicate.
        (contrast,) = args
        filename = {"label": "cohort2_label_bias.csv",
                    "rubric": "cohort2_rubric_sensitivity.csv"}[contrast]
        return max(abs(float(r["mean_shift"])) for r in _rows(EXP4_COHORT2_DIR / filename))

    if kind in ("exp2_paired", "exp2_paired_faster", "exp2_paired_quantile",
                "exp2_paired_ratio_median", "exp2_paired_ci"):
        # Paper B+C's matched SHAP-LIME cells (75 (g, s, N) coordinates), one
        # row per cell with both methods' run means and their difference.
        rows = _rows(EXP2_PAIRED)

        def group(name: str) -> list[dict]:
            models = _MODEL_GROUPS.get(name, (name,))
            picked = [r for r in rows if r["model"] in models]
            if not picked:
                raise MissingArtifact(f"no paired cells for group {name}")
            return picked

        if kind == "exp2_paired":
            # stat over one column of the cells in a model group.
            stat, column, name = args
            values = [float(r[column]) for r in group(name)]
            return statistics.mean(values) if stat == "mean" else statistics.median(values)
        if kind == "exp2_paired_faster":
            # Cells where SHAP is cheaper than LIME (the "SHAP-faster" count).
            (name,) = args
            return float(sum(float(r["shap_cost"]) < float(r["lime_cost"]) for r in group(name)))
        if kind == "exp2_paired_quantile":
            # Inclusive percentile of one column over all cells (P90/P95 cost).
            column, pct = args
            values = [float(r[column]) for r in rows]
            return statistics.quantiles(values, n=100, method="inclusive")[int(pct) - 1]
        if kind == "exp2_paired_ratio_median":
            # Median of the per-cell SHAP/LIME ratio -- not the ratio of the
            # medians, which is a different statistic (review F17).
            (metric,) = args
            return statistics.median(
                float(r[f"shap_{metric}"]) / float(r[f"lime_{metric}"]) for r in rows
            )
        # exp2_paired_ci: t-interval on the mean paired difference.
        metric, side = args
        diffs = [float(r[f"diff_{metric}"]) for r in rows]
        if len(diffs) != 75:
            raise MissingArtifact(f"paired CI expects 75 cells, found {len(diffs)}")
        half = _T975_DF74 * statistics.stdev(diffs) / math.sqrt(len(diffs))
        mean = statistics.mean(diffs)
        return mean - half if side == "lower" else mean + half

    if kind == "exp2_stratum_median":
        # Median over (model, N) strata of the across-seed SD or CV of one
        # method's metric. Table tab:cv_reproducibility reports the CV; the SD
        # is its replacement where the mean is near zero (review F08).
        stat, method, metric = args
        strata: dict[tuple[str, str], list[float]] = {}
        for row in _exp2_run_level():
            if row["method"] == method and row[metric] not in ("", "nan"):
                strata.setdefault((row["model"], row["n"]), []).append(float(row[metric]))
        values = []
        for cell in strata.values():
            if len(cell) < 2:
                continue
            sd = statistics.stdev(cell)
            values.append(sd if stat == "sd" else 100.0 * sd / statistics.mean(cell))
        if not values:
            raise MissingArtifact(f"no EXP2 strata for {method}/{metric}")
        return statistics.median(values)

    if kind == "review_audit":
        # Second-reviewer audit (Supplementary Table S4). exact_pct: share of
        # the 16 records whose two codings match as label sets; jaccard: mean
        # Jaccard on one axis, or over all four axes ("all"); adjudicated:
        # records flagged for adjudication.
        stat, axis = args
        rows = _rows(REVIEW_AUDIT)
        axes = ("evaluation_target", "evidence_source", "quality_property", "task_context")
        if stat == "exact_pct":
            same = sum(
                set(r[f"r1_{axis}"].split(";")) == set(r[f"r2_{axis}"].split(";")) for r in rows
            )
            return 100.0 * same / len(rows)
        if stat == "jaccard":
            if axis == "all":
                return statistics.mean(
                    statistics.mean(float(r[f"{a}_jaccard"]) for a in axes) for r in rows
                )
            return statistics.mean(float(r[f"{axis}_jaccard"]) for r in rows)
        if stat == "adjudicated":
            return float(sum(r["adjudication_required"].strip().lower() in ("yes", "true", "1")
                             for r in rows))
        raise ValueError(f"unknown review_audit stat: {stat}")

    if kind == "exp4c2_score_pct":
        # Share (%) of parsed cohort 2 judgments in one prompt condition that
        # give a dimension a particular score -- the actionability floor.
        condition, dimension, score = args
        values = [
            float(r[f"{dimension}_score"])
            for r in _rows(EXP4_COHORT2_SCORES)
            if r["prompt_condition"] == condition
            and r["parse_status"] == "parsed"
            and r[f"{dimension}_score"] != ""
        ]
        if not values:
            raise MissingArtifact(f"no cohort 2 scores for {condition}/{dimension}")
        return 100.0 * sum(v == float(score) for v in values) / len(values)

    if kind == "paper_d":
        # Paper D (explanation reliability on misclassified instances): metric,value
        # tables written by scripts/pubs/paper_d_analysis.py, e.g. paper_d:rq1:<metric>.
        # A percentage is expressed as paper_d:<file>:<numerator>/<denominator>.
        table, metric = args
        path = ROOT / "outputs" / "analysis" / "paper_d" / f"{table}.csv"
        if not path.exists():
            raise MissingArtifact(f"missing {path}")
        values = {r["metric"]: float(r["value"]) for r in _rows(path)}
        if "/" in metric:
            num, den = metric.split("/")
            return 100.0 * values[num] / values[den]
        if metric not in values:
            raise MissingArtifact(f"paper_d metric not found: {table}/{metric}")
        return values[metric]

    if kind == "paper_e":
        # Paper E (agreement between explainers): a cell or an aggregate of a result
        # table under outputs/analysis/paper_e/.
        #   paper_e:<csv path, no extension>:<col=value,...>:<column>
        #   paper_e:<csv path, no extension>:<col=value,...>:<op>(<column>[+<column>])
        # The filter may be empty. A plain column needs exactly one matching row.
        # Operations: sum, min, max, count (matching rows), empty (rows with no value).
        table, row_filter, target = args
        path = ROOT / "outputs" / "analysis" / "paper_e" / f"{table}.csv"
        wanted = dict(pair.split("=", 1) for pair in row_filter.split(",") if pair)
        rows = [r for r in _rows(path) if all(r.get(k) == v for k, v in wanted.items())]
        if "(" not in target:
            if len(rows) != 1:
                raise MissingArtifact(f"paper_e {table}[{row_filter}] matched {len(rows)} rows, expected 1")
            return float(rows[0][target])
        op, column = target.rstrip(")").split("(", 1)
        if op == "count":
            return float(len(rows))
        if op == "empty":
            return float(sum(r[column] == "" for r in rows))
        values = [sum(float(r[c]) for c in column.split("+")) for r in rows
                  if all(r[c] != "" for c in column.split("+"))]
        if not values or op not in ("sum", "min", "max"):
            raise MissingArtifact(f"paper_e cannot evaluate {target} on {table}[{row_filter}]")
        return {"sum": sum, "min": min, "max": max}[op](values)

    if kind == "paper_c":
        # Paper C (agreement among LLM judges): one cell of a result table, addressed as
        # the placeholders of paper_c_template.tex address it.
        #   paper_c:<table>:<key>[|<key>...]:<column>[:x100]
        # The keys are the values of the table's key columns, in order. x100 turns a
        # proportion into the percentage that is printed.
        table, key, column, *scale = args
        if table not in _PAPER_C_TABLES:
            raise MissingArtifact(f"paper_c table not known: {table}")
        path, key_columns = _PAPER_C_TABLES[table]
        wanted = key.split("|")
        rows = [r for r in _rows(path) if [r[c] for c in key_columns] == wanted]
        if len(rows) != 1 or rows[0].get(column, "") == "":
            raise MissingArtifact(f"paper_c {table}[{key}].{column}: {len(rows)} row(s) with a value")
        return float(rows[0][column]) * (100.0 if scale == ["x100"] else 1.0)

    if kind == "paper_f":
        # Paper F (rankings of explanation methods across datasets): one value of the
        # tables that docs/reports/paper_f/scripts/build_paper_f.py reads from
        # outputs/analysis/paper_f/, addressed as the placeholders of
        # paper_f_template.tex address it.
        #   paper_f:<alias>:<key>:<column>[:x100]
        alias, key, column, *scale = args
        try:
            value = float(_paper_f_tables()[alias][key][column])
        except (KeyError, ValueError) as exc:
            raise MissingArtifact(f"paper_f {alias}[{key}].{column}: {exc!r}") from exc
        return value * (100.0 if scale == ["x100"] else 1.0)

    if kind == "paper_g":
        # Paper G (agreement among faithfulness metrics): one value of the tables that
        # docs/reports/paper_g/scripts/build_paper_g.py reads from outputs/analysis/paper_g/,
        # addressed as the placeholders of paper_g_draft.md address it.
        #   paper_g:<alias>:<key>:<column>[:x100]
        alias, key, column, *scale = args
        try:
            value = float(_paper_g_tables()[alias][key][column])
        except (KeyError, ValueError) as exc:
            raise MissingArtifact(f"paper_g {alias}[{key}].{column}: {exc!r}") from exc
        return value * (100.0 if scale == ["x100"] else 1.0)

    if kind == "paper_h":
        # Paper H (compute budget against explanation quality): one value of the tables that
        # docs/reports/paper_h/scripts/build_paper_h.py reads from outputs/analysis/paper_h/l1off/full/
        # and paper_h_config.toml, addressed as the placeholders of paper_h_template.tex
        # address it. x<factor> scales to the printed unit (x100 percentage, x0.001 thousands,
        # x100000 the mantissa of 8.3 x 10^-5).
        #   paper_h:<alias>:<key>:<column>[:x<factor>]
        alias, key, column, *scale = args
        try:
            value = float(_paper_h_tables()[alias][key][column])
        except (KeyError, ValueError) as exc:
            raise MissingArtifact(f"paper_h {alias}[{key}].{column}: {exc!r}") from exc
        return value * (float(scale[0][1:]) if scale else 1.0)

    if kind == "paper_j":
        # Paper J (taxonomy of evaluation metrics): one count of the coding files in
        # docs/reports/paper_j/inventory/, as its build derives it, addressed as the
        # placeholders of paper_j_aair_source.md address it.
        #   paper_j:<name>
        try:
            number = paper_j_number(paper_j_build().compute_values()[0][args[0]][0])
        except KeyError as exc:
            raise MissingArtifact(f"paper_j {args[0]}: {exc!r}") from exc
        if number is None:
            raise MissingArtifact(f"paper_j {args[0]} is not a number")
        return number

    if kind == "paper_i":
        # Paper I (sources of variance in tabular feature attributions). The build
        # docs/reports/paper_i/scripts/build_paper_i.py prints claims from claims_paper_i.py and
        # tables from tables_paper_i.py; both read the committed result files only
        # (paper_i_config.toml, outputs/analysis/paper_i/full/, experiments/exp_i/full/ meta files,
        # HOST.md, the NPZ manifest, the pilot summary) with the standard library.
        #   paper_i:<claim_id>[:x<factor>]       the value behind placeholder <<claim_id>>, scaled
        #                                        to the printed unit (x100000: mantissa of 4.58 x 10^-5)
        #   paper_i:tbl:<table>:<row>:<col>:<k>  the k-th number with decimals printed in that cell,
        #                                        as the table generator computes it from the files
        try:
            claims_mod, tables_mod = paper_i_modules()
            if args[0] == "tbl":
                table, row, col, k = args[1:5]
                cell = tables_mod.TABLES[f"tbl:{table}"](claims_mod.load_artifacts())[1][int(row)][int(col)]
                return paper_i_cell_numbers(cell)[int(k)][1]
            cid, *scale = args
            value = float(_paper_i_claims()[cid].raw)
        except (KeyError, IndexError, ValueError) as exc:
            raise MissingArtifact(f"paper_i {':'.join(args)}: {exc!r}") from exc
        return value * (float(scale[0][1:]) if scale else 1.0)

    raise MissingArtifact(f"unknown source expression: {expr}")


_PAPER_I_MODULES = None
_PAPER_I_CLAIMS = None
_PAPER_I_NUMBER = re.compile(r"([\u2212+-]?)(\d[\d,]*\.\d+|\d{1,3}(?:,\d{3})+)")


def paper_i_modules():
    """claims_paper_i and tables_paper_i of the Paper I build, loaded once (standard library only)."""
    global _PAPER_I_MODULES
    if _PAPER_I_MODULES is None:
        scripts = ROOT / "docs" / "reports" / "paper_i" / "scripts"
        if str(scripts) not in sys.path:
            sys.path.insert(0, str(scripts))
        import claims_paper_i  # noqa: E402
        import tables_paper_i  # noqa: E402
        _PAPER_I_MODULES = (claims_paper_i, tables_paper_i)
    return _PAPER_I_MODULES


def _paper_i_claims() -> dict:
    global _PAPER_I_CLAIMS
    if _PAPER_I_CLAIMS is None:
        _PAPER_I_CLAIMS = paper_i_modules()[0].build_claims()
    return _PAPER_I_CLAIMS


def paper_i_cell_numbers(cell: str) -> list[tuple[str, float]]:
    """(printed literal, signed value) of every number with decimals or a thousands separator in a
    Paper I table cell, in order. A minus sign is U+2212 (RCA-007)."""
    out = []
    for m in _PAPER_I_NUMBER.finditer(cell):
        value = float(m.group(2).replace(",", ""))
        out.append((m.group(2), -value if m.group(1) in ("\u2212", "-") else value))
    return out


_PAPER_J_BUILD = None


def paper_j_build():
    """The Paper J build, loaded once. Its counts need the standard library only."""
    global _PAPER_J_BUILD
    if _PAPER_J_BUILD is None:
        import importlib.util
        path = ROOT / "docs" / "reports" / "paper_j" / "aair" / "scripts" / "build_paper_j_aair.py"
        spec = importlib.util.spec_from_file_location("build_paper_j_aair", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _PAPER_J_BUILD = module
    return _PAPER_J_BUILD


def paper_j_number(printed: str) -> float | None:
    """The number a printed value stands for ("42", "three"); None if it is not a count."""
    words = {w: n for n, w in paper_j_build().NUMBER_WORDS.items()}
    if printed.lower() in words:
        return float(words[printed.lower()])
    return float(printed) if printed.isdecimal() else None


_PAPER_H_TABLES: dict | None = None


def _paper_h_tables() -> dict:
    """The tables of the Paper H build, read once. The build uses the standard library only."""
    global _PAPER_H_TABLES
    if _PAPER_H_TABLES is None:
        import importlib.util
        path = ROOT / "docs" / "reports" / "paper_h" / "scripts" / "build_paper_h.py"
        spec = importlib.util.spec_from_file_location("build_paper_h", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _PAPER_H_TABLES = module.tables()
    return _PAPER_H_TABLES


_PAPER_G_TABLES: dict | None = None


def _paper_g_tables() -> dict:
    """The tables of the Paper G build, read once. The build uses the standard library only."""
    global _PAPER_G_TABLES
    if _PAPER_G_TABLES is None:
        import importlib.util
        path = ROOT / "docs" / "reports" / "paper_g" / "scripts" / "build_paper_g.py"
        spec = importlib.util.spec_from_file_location("build_paper_g", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _PAPER_G_TABLES = module.tables()
    return _PAPER_G_TABLES


_PAPER_F_TABLES: dict | None = None


def _paper_f_tables() -> dict:
    """The tables of the Paper F build, read once. The build uses the standard library only."""
    global _PAPER_F_TABLES
    if _PAPER_F_TABLES is None:
        import importlib.util
        path = ROOT / "docs" / "reports" / "paper_f" / "scripts" / "build_paper_f.py"
        spec = importlib.util.spec_from_file_location("build_paper_f", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _PAPER_F_TABLES = module.tables()
    return _PAPER_F_TABLES
