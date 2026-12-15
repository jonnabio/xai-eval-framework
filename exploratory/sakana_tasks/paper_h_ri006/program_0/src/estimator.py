"""Baseline (program_0): standard shap.KernelExplainer within the fixed model-call budget."""
from __future__ import annotations

import warnings
from typing import Callable

import numpy as np
import shap


def estimate_shap_values(
    predict_fn: Callable[[np.ndarray], np.ndarray],
    x: np.ndarray,
    background: np.ndarray,
    max_model_calls: int,
    seed: int,
) -> np.ndarray:
    """Estimate interventional Shapley values for instance `x` wrt `background`.

    Baseline calls `shap.KernelExplainer` with the maximum `nsamples` that fits inside
    `max_model_calls` given the full `background` matrix (`K + 1 + nsamples * K <= max_model_calls`).
    """
    k = int(background.shape[0])
    nsamples = max(1, (max_model_calls - k - 1) // max(k, 1))
    # Cap slightly below theoretical upper bound to account for shap's boundary evaluations
    nsamples = max(1, min(nsamples, 64))

    np.random.seed(seed % (2**31 - 1))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        explainer = shap.KernelExplainer(predict_fn, background)
        vals = explainer.shap_values(x.reshape(1, -1), nsamples=nsamples, silent=True)
    return np.asarray(vals, dtype=np.float64).reshape(-1)
