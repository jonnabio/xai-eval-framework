"""Unit and integration tests for Paper H (RI-006 / G2) confirmatory pipeline.

Covers:
- RCA-005 semantic contract enforcement (valid estimand pairs, cross-kind refusal, live LIME check)
- RCA-006 strict train/test split separation (zero in-sample explanation leakage)
- Interventional TreeSHAP vs KernelSHAP convergence and MeteredPredict row accounting
- Saturation curve fitting and cluster-bootstrap 95% elbow confidence intervals
- End-to-end smoke runner (resumability + analyzer CSV/JSON outputs)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from lime.lime_tabular import LimeTabularExplainer
from sklearn.datasets import make_classification

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import paper_h_analyze as analyze  # noqa: E402
import paper_h_lib as lib  # noqa: E402
import paper_h_run as runner  # noqa: E402


def test_rca005_estimand_contract_accepts_aligned_and_refuses_mismatched() -> None:
    lib.validate_estimand_pair("kernelshap", "exact_treeshap_interventional")
    lib.validate_estimand_pair("lime", "lime_high_budget_reference")

    with pytest.raises(lib.IncompatibleEstimandError):
        lib.validate_estimand_pair("lime", "exact_treeshap_interventional")

    with pytest.raises(lib.IncompatibleEstimandError):
        lib.validate_estimand_pair("kernelshap", "lime_high_budget_reference")


def test_rca005_live_lime_discretizer_guard() -> None:
    rng = np.random.default_rng(7)
    X = rng.normal(size=(40, 5))
    names = [f"f{i}" for i in range(5)]

    good = LimeTabularExplainer(X, feature_names=names, discretize_continuous=False, random_state=42)
    assert lib.lime_kind_of(good) is lib.AttributionKind.LOCAL_SURROGATE_SLOPE

    bad = LimeTabularExplainer(X, feature_names=names, discretize_continuous=True, random_state=42)
    with pytest.raises(lib.IncompatibleEstimandError):
        lib.lime_kind_of(bad)


def test_rca006_no_in_sample_leakage_in_split() -> None:
    cfg = lib.load_config()
    prep = lib.prepare_split_and_model("breast_cancer_smoke", "rf", seed=42, cfg=cfg, n_instances=10)
    train_set = set(prep["train_indices"].tolist())
    explained_set = set(prep["explained_orig_indices"].tolist())
    assert len(explained_set) == 10
    assert train_set.isdisjoint(explained_set)
    assert 0.80 <= prep["test_auc"] <= 1.0


def test_kernelshap_converges_to_exact_interventional_treeshap_and_meters_rows() -> None:
    cfg = lib.load_config()
    prep = lib.prepare_split_and_model("breast_cancer_smoke", "rf", seed=42, cfg=cfg, n_instances=3)
    bg = lib.stratified_background(prep["X_train"], prep["y_train"], size=15, seed=42)
    exact, _ = lib.exact_interventional_treeshap(prep["model"], bg, prep["X_explain"])

    x0 = prep["X_explain"][0]
    phi_low, _, rows_low = lib.explain_kernelshap_one(prep["model"], bg, x0, nsamples=16, seed=101)
    phi_high, _, rows_high = lib.explain_kernelshap_one(prep["model"], bg, x0, nsamples=512, seed=101)

    m_low = lib.compare_against_reference(
        phi_low, exact[0], explainer_name="kernelshap", reference_name="exact_treeshap_interventional"
    )
    m_high = lib.compare_against_reference(
        phi_high, exact[0], explainer_name="kernelshap", reference_name="exact_treeshap_interventional"
    )
    assert rows_low > 0 and rows_high > rows_low
    assert m_high["nmae"] < m_low["nmae"]
    assert m_high["spearman"] > m_low["spearman"]
    assert m_high["spearman"] > 0.75


@pytest.mark.parametrize("model_name", ["rf", "xgb"])
def test_rca005_exact_treeshap_matches_exhaustive_kernelshap_at_bg500(model_name: str) -> None:
    """Guard against both shap.TreeExplainer silent 100-row subsampling and XGB probability-link drift."""
    cfg = lib.load_config()
    X, y = make_classification(
        n_samples=700, n_features=5, n_informative=4, n_redundant=0, random_state=42
    )
    X_tr, y_tr, X_te = X[:600], y[:600], X[600:602]
    model = lib.make_model(model_name, seed=42, cfg=cfg)
    model.fit(X_tr, y_tr)

    bg = lib.stratified_background(X_tr, y_tr, size=500, seed=42)
    assert len(bg) == 500
    exact, _ = lib.exact_interventional_treeshap(model, bg, X_te)

    # 2^5 - 2 = 30 coalitions -> nsamples=64 is 100% exhaustive
    phi, _, _ = lib.explain_kernelshap_one(model, bg, X_te[0], nsamples=64, seed=101)
    assert float(np.max(np.abs(phi - exact[0]))) < 1e-6
    m = lib.compare_against_reference(
        phi, exact[0], explainer_name="kernelshap", reference_name="exact_treeshap_interventional"
    )
    assert m["nmae"] < 1e-6
    assert m["spearman"] > 0.999999
    base = float(np.mean(lib.shap_target_values(model, bg)))
    fx = float(lib.shap_target_values(model, X_te[:1])[0])
    assert abs(float(np.sum(phi)) - (fx - base)) < 1e-6


def test_kernelshap_keeps_all_features_above_ten_deviation7() -> None:
    """Deviation 7: shap's default l1_reg="num_features(10)" zeroed every attribution beyond 10.

    With l1_reg=False (config budgets.shap.l1_reg = false) all p > 10 informative features keep a
    non-zero attribution; the shap default does not. Guards against the cap returning.
    """
    from sklearn.ensemble import RandomForestClassifier

    X, y = make_classification(n_samples=600, n_features=20, n_informative=20, n_redundant=0, random_state=3)
    model = RandomForestClassifier(n_estimators=50, max_depth=6, random_state=3).fit(X, y)
    bg = X[:50]
    cfg = lib.load_config()
    assert lib.kernelshap_l1_reg(cfg) is False
    phi_full, _, _ = lib.explain_kernelshap_one(model, bg, X[100], nsamples=2048, seed=7, l1_reg=lib.kernelshap_l1_reg(cfg))
    phi_cap, _, _ = lib.explain_kernelshap_one(model, bg, X[100], nsamples=2048, seed=7, l1_reg="num_features(10)")
    assert int(np.sum(np.abs(phi_full) > 0)) > 10
    assert int(np.sum(np.abs(phi_cap) > 0)) <= 10


def test_analyze_stage_uses_robust_median_and_tracks_wls_blowup_rate() -> None:
    cfg = lib.load_config()
    rows = []
    for inst in range(5):
        rows.append(
            {
                "explainer": "kernelshap",
                "dataset": "adult",
                "model": "rf",
                "background_size": 100,
                "budget": 16,
                "seed": 42,
                "spearman_bg_k": 0.4,
                "nmae_bg_k": 1e14 if inst == 0 else 0.5,
                "top3_jaccard_bg_k": 0.5,
                "top5_jaccard_bg_k": 0.5,
                "spearman_ref": 0.4,
                "nmae_ref": 1e14 if inst == 0 else 0.5,
                "top3_jaccard_ref": 0.5,
                "top5_jaccard_ref": 0.5,
                "repeat_stability": 0.3,
                "wall_seconds": 0.02,
                "model_rows": 1701,
            }
        )
    by_cell, _, _, _ = analyze.analyze_stage(pd.DataFrame(rows), cfg, n_resamples=20)
    assert len(by_cell) == 1
    assert by_cell.loc[0, "nmae_bg_k"] == pytest.approx(0.5)
    assert by_cell.loc[0, "nmae_blowup_rate"] == pytest.approx(0.2)


def test_saturation_elbow_and_cluster_bootstrap_ci() -> None:
    budgets = np.array([16, 32, 64, 128, 256, 512, 1024, 2048], dtype=float)
    rows = []
    rng = np.random.default_rng(123)
    for ds_idx in range(6):
        q = 0.99 - 0.90 * np.power(budgets, -0.55) + rng.normal(0.0, 0.005, size=len(budgets))
        q = np.clip(q, 0.0, 0.999)
        for b, val in zip(budgets, q):
            rows.append({"dataset": f"ds_{ds_idx}", "budget": int(b), "spearman_bg_k": float(val)})
    df = pd.DataFrame(rows)

    res = lib.bootstrap_elbow_ci(
        df,
        budget_col="budget",
        quality_col="spearman_bg_k",
        cluster_col="dataset",
        n_resamples=200,
        seed=42,
    )
    assert res["fit_r2"] > 0.95
    assert res["elbow_grid_ci_low"] <= res["elbow_grid"] <= res["elbow_grid_ci_high"]
    assert res["elbow_cont_ci_low"] <= res["elbow_cont_ci_high"]
    assert res["n_clusters"] == 6.0


def test_smoke_runner_and_analyzer_end_to_end(tmp_path: Path) -> None:
    work_dir = tmp_path / "work"
    out_dir = tmp_path / "out"

    rc1 = runner.main(["--stage", "smoke", "--explainer", "all", "--jobs", "1", "--work-dir", str(work_dir)])
    assert rc1 == 0
    done_files = list((work_dir / "smoke").rglob("*.done"))
    assert len(done_files) == 2  # rf + xgb

    # Second run skips completed shards immediately (resumability invariant)
    rc2 = runner.main(["--stage", "smoke", "--explainer", "all", "--jobs", "1", "--work-dir", str(work_dir)])
    assert rc2 == 0

    rc_a = analyze.main(
        [
            "--stage",
            "smoke",
            "--work-dir",
            str(work_dir),
            "--out-dir",
            str(out_dir),
            "--bootstrap-resamples",
            "50",
        ]
    )
    assert rc_a == 0
    assert (out_dir / "smoke" / "budget_curves_by_cell.csv").is_file()
    assert (out_dir / "smoke" / "budget_curves_summary.csv").is_file()
    assert (out_dir / "smoke" / "elbow_estimates.csv").is_file()
    summary = json.loads((out_dir / "smoke" / "summary.json").read_text(encoding="utf-8"))
    assert summary["datasets"] == ["breast_cancer_smoke"]
    assert set(summary["models"]) == {"rf", "xgb"}
    assert set(summary["explainers"]) == {"kernelshap", "lime"}
