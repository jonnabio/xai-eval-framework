"""Paper I WP2 invariant tests: single-fit encoder, fixed test instances & background
(full TreeSHAP masker without silent row dropping), independent SeedSequence streams
(LR zero seed variance, XGB non-zero seed variance), balanced grid AUC flagging,
no shared explainer seeds across models, adaptive top-k rule, and RCA-006 / full-stage guards.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
import shap

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import paper_i_lib as lib  # noqa: E402
import paper_i_run as runner  # noqa: E402


def test_brief_invariant_1_and_2_single_fit_encoder_and_fixed_instances():
    """Brief invariants 1 & 2:
    - Encoder fitted once on original training split; every bootstrap slice shares identical columns.
    - Same test instances stratified by TRUE label across every repeated call and model.
    """
    cfg = lib.load_config()
    p1 = lib.prepare_dataset_once("adult", cfg, n_instances=100, background_size=100)
    p2 = lib.prepare_dataset_once("adult", cfg, n_instances=100, background_size=100)

    assert p1["encoded_p"] == 84
    assert p1["top_k"] == 5
    assert p1["feature_names"] == p2["feature_names"]
    np.testing.assert_array_equal(p1["explained_orig_indices"], p2["explained_orig_indices"])
    np.testing.assert_array_equal(p1["X_explain"], p2["X_explain"])
    assert len(p1["X_explain"]) == 100

    # Stratified by true label: positive rate in explained subset matches y_test within +/- 0.02
    test_rate = float(np.mean(p1["y_test"]))
    exp_rate = float(np.mean(p1["y_explain"]))
    assert abs(test_rate - exp_rate) <= 0.02

    # Bootstrap samples draw rows from already-encoded X_train (no refitting of encoder)
    for r in range(5):
        bs = lib.bootstrap_seed_for(p1["split_seed"], p1["openml_id"], r)
        idx = lib.draw_bootstrap_indices(p1["y_train"], bs)
        X_boot = p1["X_train"][idx]
        assert X_boot.shape == p1["X_train"].shape


def test_brief_invariant_3_fixed_background_and_full_treeshap_masker():
    """Brief invariant 3: single fixed K-row background; TreeSHAP uses Independent masker with
    max_samples=len(B) so no row is silently dropped even when K > 100.
    """
    cfg = lib.load_config()
    prep = lib.prepare_dataset_once("phoneme", cfg, n_instances=4, background_size=120)
    assert prep["background"].shape[0] == 120

    model = lib.make_model("rf", seed=7, cfg=cfg)
    model.fit(prep["X_train"], prep["y_train"])

    # Verify raw TreeExplainer with explicit Independent(bg, max_samples=120) keeps all 120 rows
    masker = shap.maskers.Independent(prep["background"], max_samples=len(prep["background"]))
    exp = shap.TreeExplainer(model, data=masker, feature_perturbation="interventional", model_output="probability")
    assert exp.data.shape[0] == 120

    # And verify our wrapper succeeds with K = 120 (it raises RuntimeError if any row were dropped)
    vals, _ = lib.explain_treeshap(model, "rf", prep["background"], prep["X_explain"])
    assert vals.shape == prep["X_explain"].shape


def test_brief_invariant_4_independent_streams_lr_zero_and_xgb_nonzero_seed_variance():
    """Brief invariant 4:
    - Model-seed and bootstrap-seed streams are disjoint.
    - LR under different model seeds on the same bootstrap produces identical coefficients (var == 0).
    - XGBoost with subsample=colsample_bytree=0.8 under different seeds produces different trees/SHAP.
    """
    cfg = lib.load_config()
    prep = lib.prepare_dataset_once("phoneme", cfg, n_instances=5, background_size=30)
    split_seed = prep["split_seed"]
    ds_id = prep["openml_id"]

    m_seeds = [lib.model_seed_for(split_seed, ds_id, "xgb", s) for s in range(5)]
    b_seeds = [lib.bootstrap_seed_for(split_seed, ds_id, r) for r in range(5)]
    assert len(set(m_seeds)) == 5
    assert len(set(b_seeds)) == 5
    assert set(m_seeds).isdisjoint(set(b_seeds))

    idx0 = lib.draw_bootstrap_indices(prep["y_train"], b_seeds[0])
    X_b, y_b = prep["X_train"][idx0], prep["y_train"][idx0]

    # LR deterministic across different model seeds
    lr_a = lib.make_model("lr", seed=m_seeds[0], cfg=cfg).fit(X_b, y_b)
    lr_b = lib.make_model("lr", seed=m_seeds[1], cfg=cfg).fit(X_b, y_b)
    np.testing.assert_allclose(lr_a.coef_, lr_b.coef_, rtol=0.0, atol=0.0)
    np.testing.assert_allclose(lr_a.intercept_, lr_b.intercept_, rtol=0.0, atol=0.0)

    # XGBoost non-zero seed variance on identical bootstrap sample
    xgb_a = lib.make_model("xgb", seed=m_seeds[0], cfg=cfg).fit(X_b, y_b)
    xgb_b = lib.make_model("xgb", seed=m_seeds[1], cfg=cfg).fit(X_b, y_b)
    ts_a, _ = lib.explain_treeshap(xgb_a, "xgb", prep["background"], prep["X_explain"])
    ts_b, _ = lib.explain_treeshap(xgb_b, "xgb", prep["background"], prep["X_explain"])
    assert float(np.max(np.abs(ts_a - ts_b))) > 1e-4


def test_brief_invariant_6_balanced_grid_auc_flags_never_drop_models():
    """Brief invariant 6: AUC tolerance flags models but preserves the balanced S x R grid."""
    aucs = np.array([[0.85, 0.852, 0.848], [0.851, 0.80, 0.89]], dtype=np.float64)
    flags, med, spread = lib.auc_within_tolerance_flags(aucs, epsilon=0.01)
    assert flags.shape == aucs.shape
    assert int(np.sum(flags)) == 4
    assert not flags[1, 1]
    assert not flags[1, 2]
    assert spread == pytest.approx(0.09)
    assert med == pytest.approx(float(np.median(aucs)))


def test_plan_sec10_ii_no_explainer_seed_shared_across_models_or_repeats():
    """Plan Sec. 10 (ii): every (dataset, family, s, r, explainer, repeat, budget, inst)
    gets a distinct SeedSequence-derived explainer seed.
    """
    cfg = lib.load_config()
    split_seed = int(cfg["split_seed"])
    seen: set[int] = set()
    total = 0
    for ds_entry in cfg["dataset"][:3]:
        ds_id = int(ds_entry["id"])
        for fam in cfg["families"]:
            S_eff = lib.family_seed_count(fam, 5)
            for s in range(S_eff):
                for r in range(5):
                    for exp in ("kernelshap", "lime"):
                        for j in range(3):
                            for inst in range(5):
                                seed = lib.explainer_seed_for(
                                    split_seed, ds_id, fam, s, r, exp, j, 1024, inst
                                )
                                seen.add(seed)
                                total += 1
    assert len(seen) == total


def test_plan_sec10_iii_top_k_rule_across_all_16_datasets():
    """Plan Sec. 10 (iii): k = min(5, floor(p/2)) holds for all 16 datasets in config,
    with phoneme (p = 5) receiving k = 2 and all other 15 datasets receiving k = 5.
    """
    assert lib.top_k_size(2) == 1
    assert lib.top_k_size(5) == 2
    assert lib.top_k_size(9) == 4
    assert lib.top_k_size(10) == 5
    assert lib.top_k_size(180) == 5
    with pytest.raises(ValueError):
        lib.top_k_size(1)

    cfg = lib.load_config()
    datasets = cfg["dataset"]
    assert len(datasets) == 16
    for entry in datasets:
        p = int(entry["encoded_p"])
        k = int(entry["top_k"])
        assert k == lib.top_k_size(p), f"{entry['key']}: p={p}, k={k}"
        if entry["key"] == "phoneme":
            assert p == 5 and k == 2
        else:
            assert k == 5


def test_rca006_no_exp2_runner_import_and_full_stage_requires_budgets():
    """Guard checks:
    - No Paper I script imports `src.experiment.runner` (RCA-006).
    - Prespecified budgets (4096 / 10000) are locked in config and `_stage_params("full", cfg)` succeeds.
    - Passing `ks_override=0` or `lime_override=0` still refuses the full stage.
    """
    for script in sorted(SCRIPTS_DIR.glob("paper_i_*.py")):
        text = script.read_text(encoding="utf-8")
        assert "from src.experiment.runner" not in text
        assert "import src.experiment.runner" not in text

    cfg = lib.load_config()
    assert cfg["explainers"]["kernelshap_nsamples"] == 4096
    assert cfg["explainers"]["lime_num_samples"] == 10000
    params = runner._stage_params("full", cfg)
    assert params["kernelshap_nsamples"] == 4096
    assert params["lime_num_samples"] == 10000

    with pytest.raises(ValueError, match="prespecified"):
        runner._stage_params("full", cfg, ks_override=0)
    with pytest.raises(ValueError, match="prespecified"):
        runner._stage_params("full", cfg, lime_override=0)


def test_full_stage_shard_order_deterministic_complete_and_seed_invariant():
    """PI decision (2026-12-28): `build_shards("full", ...)` sorts by descending `encoded_p`,
    then family `rf -> mlp -> xgb -> lr`, ties broken by dataset name; smoke and pilot keep
    config order; shard set and derived seeds are invariant to order.
    """
    cfg = lib.load_config()
    full_a = runner.build_shards("full", cfg)
    full_b = runner.build_shards("full", cfg)

    # (a) First full shard is amazon_employee/rf and order is deterministic
    assert full_a == full_b
    assert full_a[0] == {"stage": "full", "dataset": "amazon_employee", "family": "rf"}
    assert full_a[1] == {"stage": "full", "dataset": "amazon_employee", "family": "mlp"}
    assert full_a[2] == {"stage": "full", "dataset": "amazon_employee", "family": "xgb"}
    assert full_a[3] == {"stage": "full", "dataset": "amazon_employee", "family": "lr"}
    # Tie on encoded_p = 37 (pc3 vs pc4): family rf -> mlp -> xgb -> lr, ties broken by dataset name
    p37 = [(sh["dataset"], sh["family"]) for sh in full_a if sh["dataset"] in ("pc3", "pc4")]
    assert p37 == [
        ("pc3", "rf"), ("pc4", "rf"),
        ("pc3", "mlp"), ("pc4", "mlp"),
        ("pc3", "xgb"), ("pc4", "xgb"),
        ("pc3", "lr"), ("pc4", "lr"),
    ]
    # Smoke and pilot remain in config order (phoneme/lr first)
    assert runner.build_shards("smoke", cfg)[0] == {"stage": "smoke", "dataset": "phoneme", "family": "lr"}
    assert runner.build_shards("pilot", cfg)[0] == {"stage": "pilot", "dataset": "phoneme", "family": "lr"}

    # (b) Exact same set of 64 full shards before and after sorting
    expected_pairs = {(d["key"], f) for d in cfg["dataset"] for f in cfg["families"]}
    actual_pairs = {(sh["dataset"], sh["family"]) for sh in full_a}
    assert len(full_a) == 64
    assert actual_pairs == expected_pairs

    # (c) Derived model, bootstrap, and explainer seeds depend only on shard identity, not position
    split_seed = int(cfg["split_seed"])
    unsorted_full = [{"stage": "full", "dataset": d["key"], "family": f} for d in cfg["dataset"] for f in cfg["families"]]

    def _seeds_for_shard(sh: dict[str, str]) -> tuple[list[int], list[int], list[int]]:
        ds_id = int(lib.dataset_entry(sh["dataset"], cfg)["id"])
        fam = sh["family"]
        S_eff = lib.family_seed_count(fam, 5)
        m_seeds = [lib.model_seed_for(split_seed, ds_id, fam, s) for s in range(S_eff)]
        b_seeds = [lib.bootstrap_seed_for(split_seed, ds_id, r) for r in range(5)]
        e_seeds = [
            lib.explainer_seed_for(split_seed, ds_id, fam, s, r, exp, j, 4096, i)
            for s in range(S_eff)
            for r in range(2)
            for exp in ("kernelshap", "lime")
            for j in range(3)
            for i in range(3)
        ]
        return m_seeds, b_seeds, e_seeds

    for target in ({"stage": "full", "dataset": "amazon_employee", "family": "rf"}, {"stage": "full", "dataset": "phoneme", "family": "xgb"}):
        idx_sorted = full_a.index(target)
        idx_unsorted = unsorted_full.index(target)
        assert idx_sorted != idx_unsorted
        assert _seeds_for_shard(full_a[idx_sorted]) == _seeds_for_shard(unsorted_full[idx_unsorted])


def test_deviation_1_explainer_seed_check_refuses_within_group_duplicate():
    """Deviation 1 (PI-approved 2026-12-29) test (a): a repeated seed within one
    (explainer, instance) group across (s, r, repeat) is still refused.
    """
    calls = [
        {"s": 0, "r": 0, "explainer": "kernelshap", "repeat": 0, "instance": 7, "seed": 12345},
        {"s": 1, "r": 2, "explainer": "kernelshap", "repeat": 1, "instance": 7, "seed": 12345},
    ]
    with pytest.raises(RuntimeError, match="duplicate explainer seed within"):
        runner.check_explainer_seed_uniqueness(calls, "dummy/rf")


def test_deviation_1_explainer_seed_check_allows_and_records_cross_group_coincidence():
    """Deviation 1 (PI-approved 2026-12-29) test (b): a seed shared across different
    (explainer, instance) groups is accepted and recorded in `explainer_seed_coincidences`.
    """
    calls = [
        {"s": 2, "r": 1, "explainer": "kernelshap", "repeat": 2, "instance": 7, "seed": 1945181096},
        {"s": 4, "r": 4, "explainer": "lime", "repeat": 0, "instance": 0, "seed": 1945181096},
        {"s": 0, "r": 0, "explainer": "lime", "repeat": 0, "instance": 1, "seed": 999999},
    ]
    coinc = runner.check_explainer_seed_uniqueness(calls, "ozone_level/mlp")
    assert coinc["count"] == 1
    assert len(coinc["pairs"]) == 1
    a, b = coinc["pairs"][0]
    assert (a["s"], a["r"], a["explainer"], a["repeat"], a["instance"], a["seed"]) == (
        2, 1, "kernelshap", 2, 7, 1945181096
    )
    assert (b["s"], b["r"], b["explainer"], b["repeat"], b["instance"], b["seed"]) == (
        4, 4, "lime", 0, 0, 1945181096
    )


def test_deviation_1_full_run_seed_audit_exact_four_shards_and_all_pass():
    """Deviation 1 (PI-approved 2026-12-29) test (c): recomputing all 64 full-run shards'
    explainer seeds from config finds exactly the 4 cross-group coinciding shards, and all
    64 shards (including those 4) pass the per-(explainer, instance) uniqueness check.
    """
    cfg = lib.load_config()
    split_seed = int(cfg["split_seed"])
    n_seeds = int(cfg["grid"]["n_seeds"])
    n_boot = int(cfg["grid"]["n_bootstraps"])
    n_inst = int(cfg["n_instances"])
    J_ks = int(cfg["explainers"]["kernelshap_repeats"])
    J_lm = int(cfg["explainers"]["lime_repeats"])
    ks_ns = int(cfg["explainers"]["kernelshap_nsamples"])
    lm_ns = int(cfg["explainers"]["lime_num_samples"])

    coinciding_shards: set[str] = set()
    for d in cfg["dataset"]:
        ds_key, ds_id = d["key"], int(d["id"])
        for fam in cfg["families"]:
            S_eff = lib.family_seed_count(fam, n_seeds)
            calls = []
            for s in range(S_eff):
                for r in range(n_boot):
                    for exp, J, b in (("kernelshap", J_ks, ks_ns), ("lime", J_lm, lm_ns)):
                        for j in range(J):
                            for i in range(n_inst):
                                sd = lib.explainer_seed_for(split_seed, ds_id, fam, s, r, exp, j, b, i)
                                calls.append(
                                    {"s": s, "r": r, "explainer": exp, "repeat": j, "instance": i, "seed": sd}
                                )
            res = runner.check_explainer_seed_uniqueness(calls, f"{ds_key}/{fam}")
            if res["count"] > 0:
                coinciding_shards.add(f"{ds_key}/{fam}")

    assert coinciding_shards == {"ozone_level/mlp", "pc4/xgb", "phoneme/xgb", "electricity/rf"}


def test_deviation_1_explainer_seed_for_regression_fixed_inputs():
    """Deviation 1 (PI-approved 2026-12-29) test (d): `explainer_seed_for` is unchanged and
    returns the exact same integer seeds for fixed inputs.
    """
    assert lib.explainer_seed_for(20261220, 1487, "mlp", 2, 1, "kernelshap", 2, 4096, 7) == 1945181096
    assert lib.explainer_seed_for(20261220, 1049, "xgb", 3, 4, "kernelshap", 2, 4096, 69) == 783274960
    assert lib.explainer_seed_for(20261220, 1489, "xgb", 2, 3, "lime", 2, 10000, 66) == 328252347
    assert lib.explainer_seed_for(20261220, 151, "rf", 0, 3, "lime", 1, 10000, 1) == 1989784175
