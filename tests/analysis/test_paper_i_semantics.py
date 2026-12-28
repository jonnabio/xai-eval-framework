"""Paper I WP2 invariant tests: RCA-005 output spaces, LIME contribution conversion,
and exact TreeSHAP vs large-budget KernelSHAP parity on a small table (`phoneme`).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
from lime.lime_tabular import LimeTabularExplainer

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import paper_i_lib as lib  # noqa: E402
import paper_i_semantics as sem  # noqa: E402


def test_output_space_declarations_match_config():
    cfg = lib.load_config()
    assert sem.output_space_for("lr") is sem.OutputSpace.PROBABILITY
    assert sem.output_space_for("rf") is sem.OutputSpace.PROBABILITY
    assert sem.output_space_for("xgb") is sem.OutputSpace.LOG_ODDS
    assert sem.output_space_for("mlp") is sem.OutputSpace.PROBABILITY
    for fam in cfg["families"]:
        assert sem.output_space_for(fam).value == cfg["semantics"][fam]
    assert sem.treeshap_model_output("rf") == "probability"
    assert sem.treeshap_model_output("xgb") == "raw"
    with pytest.raises(sem.IncompatibleSemanticsError):
        sem.treeshap_model_output("mlp")
    with pytest.raises(sem.IncompatibleSemanticsError):
        sem.output_space_for("catboost")


def test_raw_lime_slopes_refused_by_contract_and_metrics():
    with pytest.raises(sem.IncompatibleSemanticsError):
        sem.assert_contribution_semantics("lime_raw")
    with pytest.raises(sem.IncompatibleSemanticsError):
        sem.assert_contribution_semantics("unknown_explainer")

    dummy = np.ones((2, 2, 2, 3, 4), dtype=np.float64)
    with pytest.raises(sem.IncompatibleSemanticsError):
        lib.pairwise_retraining_metrics(dummy, k=2, explainer="lime_raw")
    with pytest.raises(sem.IncompatibleSemanticsError):
        lib.pairwise_repeat_metrics(dummy, k=2, explainer="lime_raw")
    with pytest.raises(sem.IncompatibleSemanticsError):
        lib.per_instance_variance_split(dummy, family="rf", explainer="lime_raw")


def test_lime_discretized_explainer_refused():
    rng = np.random.default_rng(42)
    X = rng.normal(size=(40, 4))
    discretized = LimeTabularExplainer(
        X,
        feature_names=[f"f{i}" for i in range(4)],
        mode="classification",
        discretize_continuous=True,
        random_state=42,
    )
    with pytest.raises(sem.IncompatibleSemanticsError):
        sem.lime_kind_of(discretized)


def test_lime_slopes_to_contributions_exact_surrogate_additivity():
    cfg = lib.load_config()
    prep = lib.prepare_dataset_once("phoneme", cfg, n_instances=4, background_size=25)
    X_tr, y_tr = prep["X_train"], prep["y_train"]
    X_ex = prep["X_explain"]

    model = lib.make_model("lr", seed=123, cfg=cfg)
    model.fit(X_tr, y_tr)
    lime_exp = lib.build_lime_explainer(X_tr, prep["feature_names"], cfg, seed=7)

    p = X_ex.shape[1]
    for i in range(len(X_ex)):
        lime_exp.random_state = np.random.RandomState(100 + i)
        exp = lime_exp.explain_instance(
            X_ex[i], model.predict_proba, labels=(1,), num_features=p, num_samples=500
        )
        slopes = np.zeros(p, dtype=np.float64)
        for idx, w in exp.local_exp[1]:
            slopes[int(idx)] = float(w)
        contrib = sem.lime_slopes_to_contributions(slopes, X_ex[i], lime_exp)
        reconstructed = float(exp.intercept[1]) + float(np.sum(contrib))
        assert abs(reconstructed - float(exp.local_pred[0])) < 1e-10

        # Wrapper must produce identical contributions with the same seed
        contrib_wrapped, _ = lib.explain_lime_one_contributions(
            model, lime_exp, X_ex[i], num_samples=500, seed=100 + i
        )
        np.testing.assert_allclose(contrib_wrapped, contrib, rtol=0.0, atol=1e-12)


@pytest.mark.parametrize("family", ["rf", "xgb"])
def test_treeshap_vs_kernelshap_parity_on_phoneme(family: str):
    """Brief invariant 5: exact TreeSHAP and KernelSHAP (`l1_reg=False`) agree on `phoneme`
    (p = 5 -> 2^5 = 32 coalitions, exhaustive at nsamples=256) in the declared output space.
    """
    cfg = lib.load_config()
    prep = lib.prepare_dataset_once("phoneme", cfg, n_instances=3, background_size=30)
    model = lib.make_model(family, seed=2026, cfg=cfg)
    model.fit(prep["X_train"], prep["y_train"])

    ts_vals, _ = lib.explain_treeshap(model, family, prep["background"], prep["X_explain"])
    ks_vals = np.zeros_like(ts_vals)
    for i in range(len(prep["X_explain"])):
        phi, _ = lib.explain_kernelshap_one(
            model,
            family,
            prep["background"],
            prep["X_explain"][i],
            nsamples=256,
            seed=900 + i,
            l1_reg=False,
        )
        ks_vals[i] = phi

    np.testing.assert_allclose(ks_vals, ts_vals, rtol=1e-5, atol=1e-6)
