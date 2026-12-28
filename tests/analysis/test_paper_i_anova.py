"""Paper I WP2 invariant tests: per-instance balanced random-effects ANOVA recovery,
negative variance flooring, zero-variance exclusion (weight 0), L1-normalised weighting,
secondary measures, and hypothesis test helpers.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import paper_i_analyze as an  # noqa: E402
import paper_i_lib as lib  # noqa: E402


def test_anova_3way_recovers_known_components_on_simulated_balanced_data():
    """Plan Sec. 10 (i): 3-way balanced random-effects ANOVA (seed x bootstrap x repeat)
    recovers true variance components in expectation over simulated balanced replicates.
    """
    rng = np.random.default_rng(20261227)
    true_vars = {
        "seed": 0.40,
        "bootstrap": 1.20,
        "seed_x_bootstrap": 0.25,
        "repeat": 0.15,
    }
    S, R, J, n_sim = 8, 8, 4, 400
    a_s = rng.normal(0.0, math.sqrt(true_vars["seed"]), size=(S, 1, 1, n_sim))
    b_r = rng.normal(0.0, math.sqrt(true_vars["bootstrap"]), size=(1, R, 1, n_sim))
    c_sr = rng.normal(0.0, math.sqrt(true_vars["seed_x_bootstrap"]), size=(S, R, 1, n_sim))
    e_srj = rng.normal(0.0, math.sqrt(true_vars["repeat"]), size=(S, R, J, n_sim))
    Y = 3.0 + a_s + b_r + c_sr + e_srj

    est = lib.balanced_anova_components(Y, has_seed=True, has_repeat=True)
    for k, v_true in true_vars.items():
        mean_est = float(np.mean(est[k]))
        assert abs(mean_est - v_true) < 0.08, f"{k}: mean_est={mean_est:.4f}, true={v_true:.4f}"


def test_anova_2way_treeshap_recovers_known_components_and_counts_residual_as_retraining():
    """Plan Sec. 10 (i) for TreeSHAP (J = 1): residual is seed x bootstrap and repeat == 0."""
    rng = np.random.default_rng(101)
    true_s, true_r, true_sr = 0.50, 1.50, 0.30
    S, R, n_sim = 8, 8, 400
    a_s = rng.normal(0.0, math.sqrt(true_s), size=(S, 1, 1, n_sim))
    b_r = rng.normal(0.0, math.sqrt(true_r), size=(1, R, 1, n_sim))
    c_sr = rng.normal(0.0, math.sqrt(true_sr), size=(S, R, 1, n_sim))
    Y = a_s + b_r + c_sr

    est = lib.balanced_anova_components(Y, has_seed=True, has_repeat=False)
    assert np.all(est["repeat"] == 0.0)
    assert abs(float(np.mean(est["seed"])) - true_s) < 0.09
    assert abs(float(np.mean(est["bootstrap"])) - true_r) < 0.12
    assert abs(float(np.mean(est["seed_x_bootstrap"])) - true_sr) < 0.06


def test_anova_1way_lr_recovers_known_components_and_sets_seed_zero():
    """Plan Sec. 10 (i) for LR (S = 1, bootstrap factor only): seed == seed_x_bootstrap == 0."""
    rng = np.random.default_rng(202)
    true_r, true_rep = 0.90, 0.20
    R, J, n_sim = 10, 5, 400
    b_r = rng.normal(0.0, math.sqrt(true_r), size=(1, R, 1, n_sim))
    e_rj = rng.normal(0.0, math.sqrt(true_rep), size=(1, R, J, n_sim))
    Y = b_r + e_rj

    est = lib.balanced_anova_components(Y, has_seed=False, has_repeat=True)
    assert np.all(est["seed"] == 0.0)
    assert np.all(est["seed_x_bootstrap"] == 0.0)
    assert abs(float(np.mean(est["bootstrap"])) - true_r) < 0.09
    assert abs(float(np.mean(est["repeat"])) - true_rep) < 0.04


def test_anova_negative_variance_estimates_floored_at_zero():
    """Pure repeat noise produces negative method-of-moments main-effect differences on some draws;
    every estimated variance component must be >= 0.0.
    """
    rng = np.random.default_rng(303)
    Y = rng.normal(0.0, 1.0, size=(5, 5, 3, 200))
    est = lib.balanced_anova_components(Y, has_seed=True, has_repeat=True)
    for k in ("seed", "bootstrap", "seed_x_bootstrap", "repeat", "total"):
        assert np.all(est[k] >= 0.0)


def test_zero_variance_feature_excluded_with_weight_zero():
    """Confirmed rule (author, 2026-12-26): a feature with total variance 0 at an instance
    has an undefined share and weight 0 (excluded from the instance weighted average).
    """
    S, R, J, N_inst, p = 5, 5, 3, 1, 3
    A = np.zeros((S, R, J, N_inst, p), dtype=np.float64)
    # Construct vectors already having constant L1 norm = 1.0:
    # Feature 0 is strictly constant 0.50 (total variance == 0, large |attribution|!).
    # Features 1 and 2 vary ONLY with bootstrap r so bootstrap share == 1.0, repeat share == 0.0.
    vals_r = np.linspace(0.10, 0.40, R)
    for r in range(R):
        A[:, r, :, 0, 0] = 0.50
        A[:, r, :, 0, 1] = vals_r[r]
        A[:, r, :, 0, 2] = 0.50 - vals_r[r]

    res = lib.per_instance_variance_split(A, family="rf", explainer="kernelshap")
    assert res["n_zero_var_feature_cells"] == 1
    assert res["n_valid_instances"] == 1
    # If feature 0 had been kept with weight 0.5 and share 0, bootstrap share would have been 0.5;
    # excluding it with weight 0 must give exact bootstrap share == 1.0.
    assert math.isclose(res["dataset_medians"]["bootstrap"], 1.0, rel_tol=0.0, abs_tol=1e-12)
    assert math.isclose(res["dataset_medians"]["retraining"], 1.0, rel_tol=0.0, abs_tol=1e-12)
    assert math.isclose(res["dataset_medians"]["repeat"], 0.0, rel_tol=0.0, abs_tol=1e-12)


def test_feature_weights_computed_on_l1_normalised_vectors():
    """Confirmed rule (author, 2026-12-26): feature weights are mean |attribution| on the
    L1-normalised vectors used by the split, NOT on raw unnormalised magnitudes.
    """
    S, R, J, N_inst, p = 1, 4, 2, 1, 2
    # Construct two features:
    # For r in {0, 1}, raw vector has L1 norm = 1000 and is mostly feature 0.
    # For r in {2, 3}, raw vector has L1 norm = 1 and is mostly feature 1.
    # On raw vectors, mean |feat 0| >> mean |feat 1|; on L1-normalised vectors, weights are symmetric!
    # Give feature 0 pure bootstrap variance (share_boot=1) and feature 1 pure repeat variance (share_rep=1)
    # by adding a 3rd dummy positive slack feature so L1 norm is preserved.
    A = np.zeros((S, R, J, N_inst, 3), dtype=np.float64)
    # Normalized targets Y (all entries >= 0, sum = 1):
    # Let feat 0 vary only with r around 0.25; feat 1 vary only with j around 0.25; feat 2 = 1 - f0 - f1.
    # Wait: feat 2 would mix r and j. Instead verify directly against explicit manual L1 calculation!
    rng = np.random.default_rng(77)
    base_dir = rng.uniform(0.1, 1.0, size=(S, R, J, N_inst, 3))
    scales = np.array([1000.0, 1000.0, 1.0, 1.0]).reshape(1, R, 1, 1, 1)
    A = base_dir * scales

    res = lib.per_instance_variance_split(A, family="lr", explainer="kernelshap")
    Y = lib.l1_normalize(A)
    comps = lib.balanced_anova_components(Y, has_seed=False, has_repeat=True)
    w_l1 = np.mean(np.abs(Y), axis=(0, 1, 2))[0]
    boot_shares = comps["bootstrap"][0] / comps["total"][0]
    expected_boot = float(np.sum(w_l1 * boot_shares) / np.sum(w_l1))

    assert math.isclose(res["dataset_medians"]["bootstrap"], expected_boot, rel_tol=0.0, abs_tol=1e-12)


def test_holm_and_exact_wilcoxon_sidedness():
    raw_p = [0.04, 0.01, 0.03]
    adj = an.holm_adjust(raw_p)
    assert adj == pytest.approx([0.06, 0.03, 0.06])

    diffs = np.array([0.2, 0.3, 0.15, 0.4, 0.25, 0.1])
    g = an.exact_wilcoxon_signed_rank(diffs, alternative="greater")
    t = an.exact_wilcoxon_signed_rank(diffs, alternative="two-sided")
    assert g["p_value"] < t["p_value"]
    assert math.isclose(t["p_value"], 2.0 * g["p_value"], rel_tol=1e-12)


def test_prediction_consensus_and_global_importance_secondary():
    # 2x2 models, 4 instances: inst 0 always >=0.5, inst 1 always <0.5, inst 2 flips, inst 3 always >=0.5
    probs = np.array(
        [
            [[0.8, 0.2, 0.6, 0.9], [0.7, 0.3, 0.4, 0.8]],
            [[0.9, 0.1, 0.55, 0.7], [0.6, 0.4, 0.45, 0.6]],
        ],
        dtype=np.float64,
    )
    mask = lib.prediction_consensus_mask(probs, threshold=0.5)
    assert mask.tolist() == [True, True, False, True]

    rng = np.random.default_rng(12)
    A = rng.normal(size=(3, 3, 2, 10, 5))
    g = lib.global_importance_analysis(A, family="rf", explainer="kernelshap")
    assert math.isfinite(g["global_median_spearman"])
    shares = g["global_anova_shares"]
    assert math.isclose(shares["retraining"] + shares["repeat"], 1.0, rel_tol=0.0, abs_tol=1e-9)


def test_all_zero_variance_instance_excluded_from_median_and_counted():
    """PI decision (2), 2026-12-27: an instance whose features all have zero total variance
    is left out of the dataset median and reported via `n_valid_instances`.
    """
    S, R, J, N_inst, p = 1, 4, 2, 2, 3
    A = np.zeros((S, R, J, N_inst, p), dtype=np.float64)
    # Instance 0: strictly constant across all (r, j) -> total variance == 0 for every feature
    A[:, :, :, 0, :] = np.array([0.5, 0.3, 0.2])
    # Instance 1: pure bootstrap variance on features 1 and 2 (bootstrap share == 1.0)
    vals_r = np.linspace(0.1, 0.4, R)
    for r in range(R):
        A[:, r, :, 1, 0] = 0.5
        A[:, r, :, 1, 1] = vals_r[r]
        A[:, r, :, 1, 2] = 0.5 - vals_r[r]

    res = lib.per_instance_variance_split(A, family="lr", explainer="kernelshap")
    assert res["n_valid_instances"] == 1
    assert math.isnan(res["per_instance_shares"]["bootstrap"][0])
    assert math.isclose(res["per_instance_shares"]["bootstrap"][1], 1.0, abs_tol=1e-12)
    assert math.isclose(res["dataset_medians"]["bootstrap"], 1.0, abs_tol=1e-12)


def test_pairwise_metrics_take_mean_over_pairs_then_median_over_instances():
    """PI decision (3), 2026-12-27: pairwise_retraining_metrics and pairwise_repeat_metrics
    take the MEAN over pairs within each instance (`per_instance_mean_*`), then the MEDIAN
    over instances (`median_*`).
    """
    # 3 models (S=1, R=3), J=3 repeats, N_inst=2, p=4, k=2:
    # Construct instance 0 with 3 models whose top-2 sets are {0,1}, {0,1}, {2,3}.
    # Pairwise top-2 Jaccards among the 3 pairs are [1.0, 0.0, 0.0]:
    #   MEAN = 1/3, MEDIAN = 0.0 -> clearly distinguishes mean from median!
    # Construct instance 1 with all 3 models having top-2 set {0,1}:
    #   Pairwise top-2 Jaccards are [1.0, 1.0, 1.0] -> MEAN = 1.0.
    # Dataset median across the 2 instances = median([1/3, 1.0]) = 2/3.
    v_a = np.array([10.0, 9.0, 1.0, 0.5])
    v_b = np.array([1.0, 0.5, 10.0, 9.0])
    A_retr = np.zeros((1, 3, 1, 2, 4), dtype=np.float64)
    A_retr[0, 0, 0, 0] = v_a
    A_retr[0, 1, 0, 0] = v_a
    A_retr[0, 2, 0, 0] = v_b
    A_retr[0, :, 0, 1] = v_a

    retr = lib.pairwise_retraining_metrics(A_retr, k=2, explainer="kernelshap")
    assert set(retr.keys()) == {
        "per_instance_mean_jaccard",
        "per_instance_mean_spearman",
        "per_instance_mean_sign",
        "median_jaccard",
        "median_spearman",
        "median_sign",
    }
    assert retr["per_instance_mean_jaccard"][0] == pytest.approx(1.0 / 3.0)
    assert retr["per_instance_mean_jaccard"][1] == pytest.approx(1.0)
    assert retr["median_jaccard"] == pytest.approx(2.0 / 3.0)

    # Same asymmetric test for pairwise_repeat_metrics across J=3 repeats on 1 model
    A_rep = np.zeros((1, 1, 3, 2, 4), dtype=np.float64)
    A_rep[0, 0, 0, 0] = v_a
    A_rep[0, 0, 1, 0] = v_a
    A_rep[0, 0, 2, 0] = v_b
    A_rep[0, 0, :, 1] = v_a

    rep = lib.pairwise_repeat_metrics(A_rep, k=2, explainer="lime")
    assert rep["per_instance_mean_jaccard"][0] == pytest.approx(1.0 / 3.0)
    assert rep["per_instance_mean_jaccard"][1] == pytest.approx(1.0)
    assert rep["median_jaccard"] == pytest.approx(2.0 / 3.0)


def test_pilot_budget_selection_all_four_families_both_datasets_and_7_workers():
    """PI decision (5), 2026-12-27: smallest grid value where all 4 families reach 0.9 on
    both pilot datasets within the 4-day ceiling projected at 7 workers; fallback to largest
    feasible value within the 7-worker ceiling when target is not met.
    """
    cfg = lib.load_config()
    assert int(cfg["pilot"]["workers"]) == 7
    assert int(cfg["run"]["workers"]) == 7

    # Synthetic pilot records for 2 datasets x 4 families = 8 shards
    v_good = np.array([10.0, 9.0, 8.0, 7.0, 6.0, 0.1, 0.1, 0.1, 0.1, 0.1])
    v_bad = np.array([0.1, 0.1, 0.1, 0.1, 0.1, 10.0, 9.0, 8.0, 7.0, 6.0])

    def _make_arr(reach_target: bool) -> np.ndarray:
        arr = np.zeros((1, 1, 3, 2, 10), dtype=np.float64)
        arr[0, 0, 0, :] = v_good
        arr[0, 0, 1, :] = v_good
        arr[0, 0, 2, :] = v_good if reach_target else v_bad
        return arr

    records = []
    for ds in cfg["pilot"]["datasets"]:
        for fam in cfg["families"]:
            arrays = {}
            ks_t = {}
            lm_t = {}
            # KernelSHAP: at 512, mlp on adult fails (<0.9); at 1024 all 8 cells reach 1.0 within 7-worker ceiling.
            for b in cfg["pilot"]["kernelshap_budget_grid"]:
                ok = not (b == 512 and ds == "adult" and fam == "mlp")
                arrays[f"pilot_kernelshap_b{b}"] = _make_arr(ok)
                # 6 calls per cell (J=3 * n_inst=2); 0.5s/call -> 384k*0.5/7/3600 = 7.6h <= 96h
                ks_t[str(b)] = 3.0 if b <= 2048 else 600.0  # 4096 exceeds 4-day ceiling
            # LIME: never reaches 0.9; 10000 exceeds 7-worker 4-day ceiling -> fallback to 5000 with shortfall
            for b in cfg["pilot"]["lime_budget_grid"]:
                arrays[f"pilot_lime_b{b}"] = _make_arr(False)
                # For 10000: 100s/call -> 384k*100/7/3600 = 1523.8h > 96h; for <=5000: 1s/call -> 15.2h <= 96h
                lm_t[str(b)] = 6.0 if b <= 5000 else 600.0
            meta = {
                "dataset": ds,
                "family": fam,
                "top_k": 5,
                "median_test_auc": 0.9,
                "auc_spread": 0.002,
                "n_within_tolerance": 25,
                "n_models": 25,
                "n_convergence_warnings": 0,
                "timings": {
                    "fit_seconds": 1.0,
                    "pilot_kernelshap_seconds_by_budget": ks_t,
                    "pilot_lime_seconds_by_budget": lm_t,
                },
            }
            records.append({"meta": meta, "arrays": arrays})

    out = an.analyze_pilot(records, cfg)
    assert out["projection_workers"] == 7
    ks_sel = out["budget_selection"]["kernelshap"]
    assert ks_sel["selected_budget"] == 1024
    assert ks_sel["shortfall_below_target"] is False
    assert ks_sel["projection_workers"] == 7

    lm_sel = out["budget_selection"]["lime"]
    assert lm_sel["selected_budget"] == 5000
    assert lm_sel["shortfall_below_target"] is True
    assert lm_sel["projection_workers"] == 7
