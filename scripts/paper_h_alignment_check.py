#!/usr/bin/env python3
"""Reproduce the two estimand mismatches of the Paper H pilot and write their discrepancies.

The pilot (commit d0fc17453) printed four discrepancies to the console and kept no artifact:
2.74e-2 -> 3.10e-9 (TreeSHAP background subsampling) and 2.65e-2 -> 5.19e-8 (XGBoost
probability link). This script re-runs both comparisons on the pilot shard (`phoneme`,
p = 5, seed 42, the pilot's 10 instances, K = 500) and writes
outputs/analysis/paper_h/alignment_check.json.

Each comparison scores exhaustive KernelSHAP (nsamples = 2,048 > 2^5, so every coalition
is enumerated) against TreeSHAP on the same background, in two settings:

1. Masker (random forest, probability output): TreeSHAP given the raw background array,
   which shap 0.50 wraps in Independent(Z, max_samples=100), against an explicit
   Independent(Z, max_samples=len(Z)).
2. XGBoost link: TreeSHAP with model_output="probability" against KernelSHAP on the
   probability, versus both in the raw log-odds margin (the configuration of the run).

Reported per setting: the maximum absolute attribution difference over instances and
features, and the maximum and median nMAE (Eq. 2 of the paper). The paper does not say
which measure its four values used; the JSON keeps both.

    .venv/Scripts/python.exe scripts/paper_h_alignment_check.py
"""
from __future__ import annotations

import json
import platform
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np
import shap
import sklearn
import xgboost
from xgboost import XGBClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_h_lib as lib  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "analysis" / "paper_h" / "alignment_check.json"
DATASET, SEED, K, NSAMPLES = "phoneme", 42, 500, 2048


def tree_shap(model, background: np.ndarray, X: np.ndarray, *, explicit_masker: bool,
              output: str) -> tuple[np.ndarray, int]:
    """TreeSHAP values and the number of background rows the explainer actually used."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        data = (shap.maskers.Independent(background, max_samples=len(background))
                if explicit_masker else background)
        explainer = shap.TreeExplainer(model, data=data, feature_perturbation="interventional",
                                       model_output=output)
        raw = explainer.shap_values(X, check_additivity=False)
    arr = np.asarray(raw[1] if isinstance(raw, list) else raw, dtype=np.float64)
    vals = arr[:, :, 1] if arr.ndim == 3 else arr
    used = -1 if explainer.data is None else int(np.asarray(explainer.data).shape[0])
    return vals, used


def kernel_shap(target, background: np.ndarray, X: np.ndarray) -> np.ndarray:
    out = []
    for i, x in enumerate(X):
        np.random.seed(SEED + i)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            explainer = shap.KernelExplainer(target, background)
            raw = explainer.shap_values(x.reshape(1, -1), nsamples=NSAMPLES, silent=True)
        out.append(np.asarray(raw, dtype=np.float64).reshape(-1))
    return np.vstack(out)


def discrepancy(kernel: np.ndarray, tree: np.ndarray) -> dict:
    nmae = [lib.normalized_l1(k, t) for k, t in zip(kernel, tree)]
    return {"max_abs_diff": float(np.max(np.abs(kernel - tree))),
            "max_nmae": float(np.max(nmae)), "median_nmae": float(np.median(nmae))}


def shard(model_name: str, cfg: dict) -> tuple:
    sh = lib.prepare_split_and_model(DATASET, model_name, SEED, cfg,
                                     n_instances=int(cfg["run"]["pilot_instances"]))
    # The run draws the background with seed + K (scripts/paper_h_run.py).
    bg = lib.stratified_background(sh["X_train"], sh["y_train"], K, seed=SEED + K)
    return sh["model"], bg, sh["X_explain"]


def main() -> int:
    cfg = lib.load_config()
    result: dict = {
        "dataset": DATASET, "seed": SEED, "background_size": K, "kernel_nsamples": NSAMPLES,
        "versions": {"shap": shap.__version__, "xgboost": xgboost.__version__,
                     "scikit-learn": sklearn.__version__, "python": platform.python_version()},
        "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                                 text=True).stdout.strip(),
        "pilot_console_values": {"masker_before": 2.74e-2, "masker_after": 3.10e-9,
                                 "xgb_link_before": 2.65e-2, "xgb_link_after": 5.19e-8},
    }

    rf, bg, X = shard("rf", cfg)
    assert X.shape[1] == 5, X.shape
    kernel = kernel_shap(lambda A: rf.predict_proba(A)[:, 1], bg, X)
    before, used_before = tree_shap(rf, bg, X, explicit_masker=False, output="probability")
    after, used_after = tree_shap(rf, bg, X, explicit_masker=True, output="probability")
    result["masker"] = {"model": "rf", "n_instances": len(X),
                        "before": {**discrepancy(kernel, before), "background_rows_used": used_before},
                        "after": {**discrepancy(kernel, after), "background_rows_used": used_after}}

    xgb, bg, X = shard("xgb", cfg)
    assert isinstance(xgb, XGBClassifier)
    k_prob = kernel_shap(lambda A: xgb.predict_proba(A)[:, 1], bg, X)
    k_raw = kernel_shap(lambda A: xgb.predict(A, output_margin=True), bg, X)
    t_prob, _ = tree_shap(xgb, bg, X, explicit_masker=True, output="probability")
    t_raw, _ = tree_shap(xgb, bg, X, explicit_masker=True, output="raw")
    result["xgb_link"] = {"model": "xgb", "n_instances": len(X),
                          "before": discrepancy(k_prob, t_prob),
                          "after": discrepancy(k_raw, t_raw)}

    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for name in ("masker", "xgb_link"):
        for when in ("before", "after"):
            r = result[name][when]
            print(f"{name:9s} {when:6s} max|diff| {r['max_abs_diff']:.3g}  "
                  f"max nMAE {r['max_nmae']:.3g}  median nMAE {r['median_nmae']:.3g}")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
