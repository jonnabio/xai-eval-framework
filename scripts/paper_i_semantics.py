#!/usr/bin/env python3
"""Paper I (RI-002 / G3): semantic contract for output spaces and LIME contributions (RCA-005).

Every model family declares its exact additive SHAP output space (`probability` for LR, RF, MLP;
`log_odds` margin for XGBoost), and every explainer declares its output kind. Raw LIME slopes
are refused from rank, sign, or variance comparisons until converted to contributions relative
to LIME's fitted training mean: c_j = w_j * (x_j - mu_j) / s_j.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

import numpy as np
from xgboost import XGBClassifier


class AttributionKind(Enum):
    SIGNED_CONTRIBUTION = "signed contribution relative to a declared reference"
    LOCAL_SURROGATE_SLOPE = "local linear surrogate coefficient on standardized encoded columns"


class OutputSpace(Enum):
    PROBABILITY = "probability"
    LOG_ODDS = "log_odds"


@dataclass(frozen=True)
class ExplainerDeclaration:
    name: str
    kind: AttributionKind
    reference: str | None
    coordinates: str


class IncompatibleSemanticsError(ValueError):
    """Raised when an undeclared or incompatible attribution representation is used (RCA-005)."""


FAMILY_OUTPUT_SPACE: dict[str, OutputSpace] = {
    "lr": OutputSpace.PROBABILITY,
    "rf": OutputSpace.PROBABILITY,
    "xgb": OutputSpace.LOG_ODDS,
    "mlp": OutputSpace.PROBABILITY,
}


EXPLAINERS: dict[str, ExplainerDeclaration] = {
    "treeshap": ExplainerDeclaration(
        name="treeshap",
        kind=AttributionKind.SIGNED_CONTRIBUTION,
        reference="fixed K-row background drawn from original training split",
        coordinates="encoded columns, model-native exact additive output (probability for RF, log-odds margin for XGB)",
    ),
    "kernelshap": ExplainerDeclaration(
        name="kernelshap",
        kind=AttributionKind.SIGNED_CONTRIBUTION,
        reference="fixed K-row background drawn from original training split",
        coordinates="encoded columns, model-native exact additive output (probability for LR/RF/MLP, log-odds margin for XGB)",
    ),
    "lime_raw": ExplainerDeclaration(
        name="lime_raw",
        kind=AttributionKind.LOCAL_SURROGATE_SLOPE,
        reference=None,
        coordinates="encoded columns standardized by LimeTabularExplainer (discretize_continuous=False)",
    ),
    "lime": ExplainerDeclaration(
        name="lime",
        kind=AttributionKind.SIGNED_CONTRIBUTION,
        reference="LIME training mean (w_j * (x_j - mu_j) / s_j in LIME's standardized coordinates)",
        coordinates="encoded columns, signed contribution to LIME's local linear surrogate",
    ),
}


def output_space_for(family: str) -> OutputSpace:
    if family not in FAMILY_OUTPUT_SPACE:
        raise IncompatibleSemanticsError(f"undeclared model family: {family!r}")
    return FAMILY_OUTPUT_SPACE[family]


def treeshap_model_output(family: str) -> str:
    """Return `shap.TreeExplainer(model_output=...)` matching `output_space_for(family)`."""
    if family == "rf":
        return "probability"
    if family == "xgb":
        return "raw"
    raise IncompatibleSemanticsError(f"TreeSHAP applies only to rf and xgb, not {family!r}")


def shap_target_values(model: Any, family: str, X: np.ndarray) -> np.ndarray:
    """Evaluate `model` in its declared additive SHAP target space (RCA-005)."""
    arr = np.asarray(X, dtype=np.float64)
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    space = output_space_for(family)
    if space is OutputSpace.LOG_ODDS:
        if not isinstance(model, XGBClassifier):
            raise IncompatibleSemanticsError(
                f"family={family!r} declares log_odds margin, expected XGBClassifier, got {type(model).__name__}"
            )
        return np.asarray(model.predict(arr, output_margin=True), dtype=np.float64).reshape(-1)
    return np.asarray(model.predict_proba(arr)[:, 1], dtype=np.float64).reshape(-1)


def assert_contribution_semantics(explainer_name: str) -> ExplainerDeclaration:
    """Refuse raw LIME slopes or undeclared explainers in rank, sign, or variance comparisons."""
    if explainer_name not in EXPLAINERS:
        raise IncompatibleSemanticsError(f"undeclared explainer: {explainer_name!r}")
    decl = EXPLAINERS[explainer_name]
    if decl.kind is not AttributionKind.SIGNED_CONTRIBUTION:
        raise IncompatibleSemanticsError(
            f"{explainer_name!r} outputs {decl.kind.name}; convert slopes to contributions "
            "relative to LIME's training mean before rank, sign, or ANOVA comparisons (RCA-005)."
        )
    return decl


def lime_kind_of(lime_explainer: Any) -> AttributionKind:
    """Inspect a live `LimeTabularExplainer` so code cannot drift from the RCA-005 contract."""
    if getattr(lime_explainer, "discretizer", None) is None:
        return AttributionKind.LOCAL_SURROGATE_SLOPE
    raise IncompatibleSemanticsError(
        "Paper I requires LimeTabularExplainer(discretize_continuous=False) (RCA-005)."
    )


def lime_slopes_to_contributions(
    slopes: np.ndarray,
    x: np.ndarray,
    lime_explainer: Any,
) -> np.ndarray:
    """Convert raw LIME slopes on standardized coordinates to signed contributions.

    `LimeTabularExplainer(discretize_continuous=False)` fits its local weighted linear surrogate
    on z_j = (x_j - mu_j) / s_j using `lime_explainer.scaler` (`mean_`, `scale_`). Therefore,
    the exact additive contribution relative to the training mean is c_j = w_j * (x_j - mu_j) / s_j,
    which satisfies `intercept + sum(c_j) == local_pred` to machine precision.
    """
    lime_kind_of(lime_explainer)
    w = np.asarray(slopes, dtype=np.float64).reshape(-1)
    xv = np.asarray(x, dtype=np.float64).reshape(-1)
    scaler = getattr(lime_explainer, "scaler", None)
    if scaler is None or getattr(scaler, "mean_", None) is None or getattr(scaler, "scale_", None) is None:
        raise IncompatibleSemanticsError("LimeTabularExplainer is missing fitted scaler mean_/scale_")
    mu = np.asarray(scaler.mean_, dtype=np.float64).reshape(-1)
    sc = np.asarray(scaler.scale_, dtype=np.float64).reshape(-1)
    if not (w.shape == xv.shape == mu.shape == sc.shape):
        raise IncompatibleSemanticsError(
            f"shape mismatch in LIME contribution conversion: w={w.shape}, x={xv.shape}, "
            f"mu={mu.shape}, sc={sc.shape}"
        )
    safe_sc = np.where(sc == 0.0, 1.0, sc)
    return w * (xv - mu) / safe_sc
