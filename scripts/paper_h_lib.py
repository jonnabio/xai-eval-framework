"""Paper H (RI-006 / G2): datasets, models, metered explainers, RCA-005 semantics, and elbow analysis.

Prespecified in docs/reports/paper_h/ANALYSIS_PLAN.md (version 1, 2026-12-03).
Settings are read from docs/reports/paper_h/paper_h_config.toml.

Invariants enforced by design:
- RCA-005: every explainer–reference pair declares its output kind and coordinate system;
  incompatible comparisons (e.g. LIME slopes directly against exact TreeSHAP) are refused.
- RCA-006: preprocessing and models are fitted strictly on each replicate seed's training split;
  explained instances are sampled exclusively from the held-out test split.
"""
from __future__ import annotations

import logging
import math
import os
import sys
import time
import tomllib
import warnings
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Callable

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
os.environ.setdefault("TQDM_DISABLE", "1")

import numpy as np
import pandas as pd
from lime.lime_tabular import LimeTabularExplainer
from scipy.optimize import least_squares
from scipy.stats import spearmanr
from sklearn.compose import ColumnTransformer
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
import shap
from xgboost import XGBClassifier

logging.getLogger("shap").setLevel(logging.ERROR)

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "docs" / "reports" / "paper_h" / "paper_h_config.toml"
MODELS = ("rf", "xgb")


# --- RCA-005: semantic contract ---------------------------------------------------------


class AttributionKind(Enum):
    SIGNED_CONTRIBUTION = "interventional Shapley contribution in model-native exact additive space"
    LOCAL_SURROGATE_SLOPE = "local linear surrogate coefficient on standardized encoded columns"


@dataclass(frozen=True)
class ExplainerDeclaration:
    name: str
    kind: AttributionKind
    reference_name: str
    coordinates: str


class IncompatibleEstimandError(ValueError):
    """Raised when an explainer output is compared against an incompatible reference."""


ESTIMANDS: dict[str, ExplainerDeclaration] = {
    "kernelshap": ExplainerDeclaration(
        name="kernelshap",
        kind=AttributionKind.SIGNED_CONTRIBUTION,
        reference_name="exact_treeshap_interventional",
        coordinates="encoded columns, model-native exact additive output (probability for RF, log-odds margin for XGB)",
    ),
    "exact_treeshap_interventional": ExplainerDeclaration(
        name="exact_treeshap_interventional",
        kind=AttributionKind.SIGNED_CONTRIBUTION,
        reference_name="exact_treeshap_interventional",
        coordinates="encoded columns, model-native exact additive output (probability for RF, log-odds margin for XGB)",
    ),
    "lime": ExplainerDeclaration(
        name="lime",
        kind=AttributionKind.LOCAL_SURROGATE_SLOPE,
        reference_name="lime_high_budget_reference",
        coordinates="encoded columns standardized by LimeTabularExplainer (discretize_continuous=False)",
    ),
    "lime_high_budget_reference": ExplainerDeclaration(
        name="lime_high_budget_reference",
        kind=AttributionKind.LOCAL_SURROGATE_SLOPE,
        reference_name="lime_high_budget_reference",
        coordinates="encoded columns standardized by LimeTabularExplainer (discretize_continuous=False)",
    ),
}


def validate_estimand_pair(explainer_name: str, reference_name: str) -> None:
    """Refuse comparing an explainer against a reference with a different output kind (RCA-005)."""
    if explainer_name not in ESTIMANDS or reference_name not in ESTIMANDS:
        raise IncompatibleEstimandError(f"undeclared estimand pair: ({explainer_name!r}, {reference_name!r})")
    exp_decl = ESTIMANDS[explainer_name]
    ref_decl = ESTIMANDS[reference_name]
    if exp_decl.kind is not ref_decl.kind:
        raise IncompatibleEstimandError(
            f"{explainer_name} ({exp_decl.kind.name}) cannot be scored against "
            f"{reference_name} ({ref_decl.kind.name})"
        )


def lime_kind_of(explainer: LimeTabularExplainer) -> AttributionKind:
    """Inspect a live LimeTabularExplainer so its declaration cannot drift from code (RCA-005)."""
    if getattr(explainer, "discretizer", None) is None:
        return AttributionKind.LOCAL_SURROGATE_SLOPE
    raise IncompatibleEstimandError(
        "Paper H requires LimeTabularExplainer(discretize_continuous=False) to match RCA-005"
    )


# --- configuration & data ---------------------------------------------------------------


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    with path.open("rb") as fh:
        return tomllib.load(fh)


def dataset_entry(key: str, cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    if key == "breast_cancer_smoke":
        return {"key": "breast_cancer_smoke", "id": -1, "stratum": "numeric-small"}
    for entry in (cfg or load_config())["dataset"]:
        if entry["key"] == key:
            return entry
    raise KeyError(f"unknown Paper H dataset: {key!r}")


def load_raw_dataset(key: str, cfg: dict[str, Any]) -> tuple[pd.DataFrame, pd.Series, dict[str, Any]]:
    """Load raw features and binary target (1 = minority class).

    For `breast_cancer_smoke`, loads offline sklearn Breast Cancer without network.
    For the 16 OpenML datasets, reuses `scripts/paper_f_lib.py` fetch/load_frame.
    """
    if key == "breast_cancer_smoke":
        bc = load_breast_cancer(as_frame=True)
        X = bc.data.copy()
        y_raw = pd.Series(bc.target, name="target")
        counts = y_raw.value_counts()
        minority = int(sorted(counts.index, key=lambda c: (counts[c], c))[0])
        y = (y_raw == minority).astype(int)
        meta = {"openml_id": -1, "name": "breast_cancer_smoke", "version": 1, "positive_class": str(minority)}
        return X, y, meta

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import paper_f_lib as pf  # noqa: E402

    entry = dataset_entry(key, cfg)
    pf.fetch(entry)
    return pf.load_frame(entry)


def _feature_types(X: pd.DataFrame) -> tuple[list[str], list[str]]:
    numeric = [
        c for c in X.columns
        if pd.api.types.is_numeric_dtype(X[c]) and not pd.api.types.is_bool_dtype(X[c])
    ]
    return numeric, [c for c in X.columns if c not in numeric]


def make_model(model_name: str, seed: int, cfg: dict[str, Any]) -> Any:
    mcfg = cfg["models"][model_name]
    if model_name == "rf":
        return RandomForestClassifier(
            n_estimators=int(mcfg["n_estimators"]),
            max_depth=int(mcfg["max_depth"]),
            random_state=seed,
            n_jobs=1,
        )
    if model_name == "xgb":
        return XGBClassifier(
            n_estimators=int(mcfg["n_estimators"]),
            max_depth=int(mcfg["max_depth"]),
            learning_rate=float(mcfg["learning_rate"]),
            random_state=seed,
            n_jobs=1,
            eval_metric="logloss",
            tree_method="hist",
        )
    raise KeyError(f"unsupported Paper H model: {model_name!r}")


def prepare_split_and_model(
    dataset_key: str,
    model_name: str,
    seed: int,
    cfg: dict[str, Any],
    n_instances: int | None = None,
) -> dict[str, Any]:
    """Fit preprocessing + tree model strictly on `seed`'s training split (RCA-006 compliant)."""
    X, y, meta = load_raw_dataset(dataset_key, cfg)
    numeric, categorical = _feature_types(X)
    X_clean = X.copy()
    for col in categorical:
        X_clean[col] = X_clean[col].astype(object).where(X_clean[col].notna(), np.nan)
        X_clean[col] = X_clean[col].map(
            lambda v: v if isinstance(v, float) and math.isnan(v) else str(v)
        )

    all_idx = np.arange(len(X_clean))
    train_idx, test_idx = train_test_split(
        all_idx, test_size=float(cfg["test_size"]), random_state=seed, stratify=y.to_numpy()
    )
    X_tr_df, X_te_df = X_clean.iloc[train_idx], X_clean.iloc[test_idx]
    y_tr, y_te = y.iloc[train_idx].to_numpy(dtype=int), y.iloc[test_idx].to_numpy(dtype=int)

    transformers: list[tuple[str, Any, list[str]]] = []
    if numeric:
        transformers.append(
            ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), numeric)
        )
    if categorical:
        transformers.append(
            (
                "cat",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        (
                            "onehot",
                            OneHotEncoder(
                                handle_unknown="infrequent_if_exist",
                                sparse_output=False,
                                max_categories=int(cfg["preprocessing"]["max_categories"]),
                            ),
                        ),
                    ]
                ),
                categorical,
            )
        )
    pre = ColumnTransformer(transformers, verbose_feature_names_out=False)
    X_train = np.asarray(pre.fit_transform(X_tr_df), dtype=np.float64)
    X_test = np.asarray(pre.transform(X_te_df), dtype=np.float64)
    feature_names = [str(name) for name in pre.get_feature_names_out()]

    model = make_model(model_name, seed, cfg)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model.fit(X_train, y_tr)
    test_probs = np.asarray(model.predict_proba(X_test)[:, 1], dtype=np.float64)
    auc = float(roc_auc_score(y_te, test_probs))

    # Sample explained instances strictly from X_test, stratified by predicted class
    target_n = int(n_instances if n_instances is not None else cfg["n_instances"])
    pred_class = (test_probs >= 0.5).astype(int)
    rng = np.random.default_rng(seed + 7919)
    if target_n >= len(X_test):
        chosen_pos = np.arange(len(X_test))
    elif len(np.unique(pred_class)) == 2 and min(np.bincount(pred_class)) >= 2:
        chosen_pos, _ = train_test_split(
            np.arange(len(X_test)),
            train_size=target_n,
            random_state=seed,
            stratify=pred_class,
        )
        chosen_pos = np.sort(chosen_pos)
    else:
        chosen_pos = np.sort(rng.choice(len(X_test), size=target_n, replace=False))

    return {
        "X_train": X_train,
        "y_train": y_tr,
        "X_test": X_test,
        "y_test": y_te,
        "train_indices": train_idx,
        "test_indices": test_idx,
        "explained_test_positions": chosen_pos,
        "explained_orig_indices": test_idx[chosen_pos],
        "X_explain": np.ascontiguousarray(X_test[chosen_pos], dtype=np.float64),
        "feature_names": feature_names,
        "model": model,
        "test_auc": auc,
        "meta": meta,
    }


# --- metered predictor & explainers -----------------------------------------------------


def shap_output_space(model: Any) -> str:
    """Return the exact additive TreeSHAP output space for `model` (RCA-005).

    Random forests average leaf probabilities linearly, so probability space is exact.
    XGBoost applies a nonlinear sigmoid to the sum of trees, so `model_output='probability'`
    in `shap.TreeExplainer` is only a linearized link approximation; exact interventional
    TreeSHAP and KernelSHAP match to machine precision in raw log-odds margin space.
    """
    return "log_odds" if isinstance(model, XGBClassifier) else "probability"


def shap_target_values(model: Any, X: np.ndarray) -> np.ndarray:
    """Evaluate `model` in its exact additive SHAP target space."""
    arr = np.asarray(X, dtype=np.float64)
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    if isinstance(model, XGBClassifier):
        return np.asarray(model.predict(arr, output_margin=True), dtype=np.float64).reshape(-1)
    return np.asarray(model.predict_proba(arr)[:, 1], dtype=np.float64).reshape(-1)


class MeteredPredict:
    """Wrap `model` prediction calls to count exact evaluated rows for every explanation."""

    def __init__(self, model: Any) -> None:
        self._model = model
        self.rows_evaluated = 0
        self.batch_calls = 0

    def reset(self) -> None:
        self.rows_evaluated = 0
        self.batch_calls = 0

    def predict_pos(self, X: np.ndarray) -> np.ndarray:
        arr = np.asarray(X, dtype=np.float64)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        self.rows_evaluated += int(arr.shape[0])
        self.batch_calls += 1
        return np.asarray(self._model.predict_proba(arr)[:, 1], dtype=np.float64)

    def predict_shap_target(self, X: np.ndarray) -> np.ndarray:
        arr = np.asarray(X, dtype=np.float64)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        self.rows_evaluated += int(arr.shape[0])
        self.batch_calls += 1
        return shap_target_values(self._model, arr)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        arr = np.asarray(X, dtype=np.float64)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        self.rows_evaluated += int(arr.shape[0])
        self.batch_calls += 1
        return np.asarray(self._model.predict_proba(arr), dtype=np.float64)


def stratified_background(
    X_train: np.ndarray,
    y_train: np.ndarray,
    size: int,
    seed: int,
) -> np.ndarray:
    """Draw a reproducible stratified background matrix of size `min(size, len(X_train))`."""
    n_bg = min(int(size), len(X_train))
    if n_bg >= len(X_train):
        return np.ascontiguousarray(X_train, dtype=np.float64)
    if len(np.unique(y_train)) == 2 and min(np.bincount(y_train)) >= 2 and n_bg >= 2:
        idx, _ = train_test_split(
            np.arange(len(X_train)), train_size=n_bg, random_state=seed, stratify=y_train
        )
        idx = np.sort(idx)
    else:
        rng = np.random.default_rng(seed)
        idx = np.sort(rng.choice(len(X_train), size=n_bg, replace=False))
    return np.ascontiguousarray(X_train[idx], dtype=np.float64)


def exact_interventional_treeshap(
    model: Any,
    background: np.ndarray,
    X_explain: np.ndarray,
) -> tuple[np.ndarray, float]:
    """Exact interventional TreeSHAP matching KernelSHAP's model-native additive estimand.

    Passes an explicit `shap.maskers.Independent(background, max_samples=len(background))`
    so `TreeExplainer` never silently subsamples backgrounds larger than 100 rows.
    """
    t0 = time.monotonic()
    bg = np.ascontiguousarray(background, dtype=np.float64)
    model_output = "raw" if isinstance(model, XGBClassifier) else "probability"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        masker = shap.maskers.Independent(bg, max_samples=len(bg))
        explainer = shap.TreeExplainer(
            model,
            data=masker,
            feature_perturbation="interventional",
            model_output=model_output,
        )
        if explainer.data is None or explainer.data.shape[0] != len(bg):
            raise RuntimeError(
                f"TreeExplainer silently altered background size: "
                f"expected {len(bg)}, got {None if explainer.data is None else explainer.data.shape[0]}"
            )
        raw = explainer.shap_values(X_explain, check_additivity=False)
    elapsed = time.monotonic() - t0
    if isinstance(raw, list):
        vals = np.asarray(raw[1], dtype=np.float64)
    else:
        arr = np.asarray(raw, dtype=np.float64)
        vals = arr[:, :, 1] if arr.ndim == 3 else arr
    if vals.shape != X_explain.shape:
        raise RuntimeError(f"TreeSHAP shape mismatch: {vals.shape} vs {X_explain.shape}")
    return vals, elapsed


def explain_kernelshap_one(
    model: Any,
    background: np.ndarray,
    x: np.ndarray,
    nsamples: int,
    seed: int,
    l1_reg: Any = False,
) -> tuple[np.ndarray, float, int]:
    """Run one metered KernelSHAP explanation; return `(phi, wall_seconds, model_rows)`.

    `l1_reg=False` solves the full weighted least-squares problem over all p features.
    shap 0.50 defaults to `l1_reg="num_features(10)"` (LARS keeps at most 10 non-zero
    attributions at every budget); the confirmatory run of commit acf5a27bc used that
    default. Deviation 7 of ANALYSIS_PLAN.md section 6 (2026-12-12).
    """
    meter = MeteredPredict(model)
    np.random.seed(int(seed) % (2**31 - 1))
    t0 = time.monotonic()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        explainer = shap.KernelExplainer(meter.predict_shap_target, background)
        raw = explainer.shap_values(
            x.reshape(1, -1), nsamples=int(nsamples), silent=True, l1_reg=l1_reg
        )
    elapsed = time.monotonic() - t0
    phi = np.asarray(raw, dtype=np.float64).reshape(-1)
    return phi, elapsed, meter.rows_evaluated


def kernelshap_l1_reg(cfg: dict[str, Any]) -> Any:
    """Read `budgets.shap.l1_reg` (TOML false -> False); missing means False (deviation 7)."""
    value = cfg["budgets"]["shap"].get("l1_reg", False)
    if value not in (False, 0) and not isinstance(value, str):
        raise ValueError(f"budgets.shap.l1_reg must be false or a shap string option, got {value!r}")
    return value


def build_lime_explainer(
    X_train: np.ndarray,
    feature_names: list[str],
    cfg: dict[str, Any],
    seed: int,
) -> LimeTabularExplainer:
    lcfg = cfg["budgets"]["lime"]
    explainer = LimeTabularExplainer(
        training_data=X_train,
        feature_names=feature_names,
        mode="classification",
        discretize_continuous=bool(lcfg["discretize_continuous"]),
        kernel_width=float(lcfg["kernel_width"]),
        random_state=int(seed),
    )
    lime_kind_of(explainer)  # RCA-005 runtime contract assertion
    return explainer


def explain_lime_one(
    model: Any,
    explainer: LimeTabularExplainer,
    x: np.ndarray,
    num_samples: int,
    seed: int,
) -> tuple[np.ndarray, float, int]:
    """Run one metered LIME explanation returning full `(d,)` slope vector."""
    n_features = int(x.shape[0])
    meter = MeteredPredict(model)
    explainer.random_state = np.random.RandomState(int(seed) % (2**31 - 1))
    t0 = time.monotonic()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        exp = explainer.explain_instance(
            x,
            meter.predict_proba,
            labels=(1,),
            num_features=n_features,
            num_samples=int(num_samples),
        )
    elapsed = time.monotonic() - t0
    vec = np.zeros(n_features, dtype=np.float64)
    for feat_idx, weight in exp.local_exp[1]:
        vec[int(feat_idx)] = float(weight)
    return vec, elapsed, meter.rows_evaluated


# --- metrics & saturation / elbow analysis ----------------------------------------------


def spearman_rank(a: np.ndarray, b: np.ndarray, tol: float = 1e-12) -> float:
    if np.all(np.abs(a - a[0]) <= tol) or np.all(np.abs(b - b[0]) <= tol):
        return 0.0
    rho, _ = spearmanr(a, b)
    if rho is None or not math.isfinite(float(rho)):
        return 0.0
    return float(rho)


def topk_jaccard(a: np.ndarray, b: np.ndarray, k: int) -> float:
    k_eff = min(int(k), len(a))
    if k_eff <= 0:
        return 1.0
    top_a = set(np.argsort(-np.abs(a))[:k_eff].tolist())
    top_b = set(np.argsort(-np.abs(b))[:k_eff].tolist())
    union = len(top_a | top_b)
    return float(len(top_a & top_b) / union) if union else 1.0


def normalized_l1(est: np.ndarray, ref: np.ndarray, eps: float = 1e-8) -> float:
    denom = float(np.sum(np.abs(ref))) + eps
    return float(np.sum(np.abs(est - ref)) / denom)


def pairwise_repeat_stability(vectors: list[np.ndarray]) -> float:
    """Mean pairwise Spearman rank correlation across repeated explanation draws."""
    if len(vectors) < 2:
        return float("nan")
    scores = [
        spearman_rank(vectors[i], vectors[j])
        for i in range(len(vectors))
        for j in range(i + 1, len(vectors))
    ]
    return float(np.mean(scores))


def compare_against_reference(
    est: np.ndarray,
    ref: np.ndarray,
    *,
    explainer_name: str,
    reference_name: str,
    top_ks: tuple[int, ...] = (3, 5),
    eps: float = 1e-8,
) -> dict[str, float]:
    """Compute RCA-005-validated convergence metrics between `est` and `ref`."""
    validate_estimand_pair(explainer_name, reference_name)
    out = {
        "spearman": spearman_rank(est, ref),
        "nmae": normalized_l1(est, ref, eps=eps),
    }
    for k in top_ks:
        out[f"top{k}_jaccard"] = topk_jaccard(est, ref, k)
    return out


def fit_saturation_elbow(
    budgets: np.ndarray,
    quality: np.ndarray,
    *,
    ceiling_fraction: float = 0.95,
    absolute_threshold: float | None = 0.95,
) -> dict[str, float]:
    """Fit saturating curve q(B) = a - b * B^(-c) and compute practical elbow budget.

    Returns asymptotic ceiling `a`, decay `b`, exponent `c`, R^2, `elbow_grid` (smallest tested
    budget reaching `ceiling_fraction * max_observed` or `absolute_threshold`), and
    `elbow_continuous` (interpolated budget on the fitted saturating curve).
    """
    B = np.asarray(budgets, dtype=np.float64)
    q = np.asarray(quality, dtype=np.float64)
    order = np.argsort(B)
    B, q = B[order], q[order]
    if len(B) < 3:
        raise ValueError("fit_saturation_elbow requires at least 3 budget levels")

    q_min, q_max = float(np.min(q)), float(np.max(q))
    target_frac = q_min + ceiling_fraction * max(q_max - q_min, 0.0)
    target_eff = target_frac if absolute_threshold is None else min(target_frac, absolute_threshold)

    # Discrete grid elbow: smallest budget where quality >= target_eff and stays >= target_eff - 0.01
    elbow_grid = float(B[-1])
    for i in range(len(B)):
        if q[i] >= target_eff and np.all(q[i:] >= target_eff - 0.01):
            elbow_grid = float(B[i])
            break

    # Nonlinear least squares fit: q(B) = a - b * B^(-c), with a in [q_max, 1.0], b >= 0, c in [0.05, 4.0]
    a_hi = max(1.0, q_max + 0.05)
    a0 = min(a_hi, max(q_max + 0.01, q_max))
    b0 = max(0.05, (a0 - q_min) * (B[0] ** 0.5))
    c0 = 0.5

    def residuals(params: np.ndarray) -> np.ndarray:
        a, b, c = params
        return (a - b * np.power(B, -c)) - q

    try:
        res = least_squares(
            residuals,
            x0=np.array([a0, b0, c0], dtype=np.float64),
            bounds=([q_max - 1e-6, 0.0, 0.05], [a_hi, 1e6, 4.0]),
            max_nfev=2000,
        )
        a, b, c = [float(v) for v in res.x]
        q_hat = a - b * np.power(B, -c)
        ss_res = float(np.sum((q - q_hat) ** 2))
        ss_tot = float(np.sum((q - np.mean(q)) ** 2))
        r2 = 1.0 - ss_res / ss_tot if ss_tot > 1e-12 else 1.0
        target_curve = ceiling_fraction * a
        if b <= 1e-12 or a <= target_curve:
            elbow_cont = float(B[0])
        else:
            ratio = (a - target_curve) / b
            elbow_cont = float(np.clip(ratio ** (-1.0 / c), B[0], B[-1] * 4.0))
    except Exception:
        a, b, c, r2, elbow_cont = q_max, 0.0, 0.0, float("nan"), elbow_grid

    return {
        "asymptote_a": a,
        "scale_b": b,
        "exponent_c": c,
        "fit_r2": r2,
        "elbow_grid": elbow_grid,
        "elbow_continuous": elbow_cont,
        "q_min": q_min,
        "q_max": q_max,
    }


def bootstrap_elbow_ci(
    df: pd.DataFrame,
    *,
    budget_col: str,
    quality_col: str,
    cluster_col: str = "dataset",
    n_resamples: int = 2000,
    seed: int = 20261205,
    ceiling_fraction: float = 0.95,
    absolute_threshold: float | None = 0.95,
) -> dict[str, float]:
    """Cluster bootstrap (resampling datasets with replacement) for 95% elbow CI."""
    clusters = sorted(df[cluster_col].unique().tolist())
    if not clusters:
        raise ValueError("empty dataframe passed to bootstrap_elbow_ci")

    # Point estimate over all clusters
    agg = df.groupby(budget_col, as_index=False)[quality_col].mean().sort_values(budget_col)
    point = fit_saturation_elbow(
        agg[budget_col].to_numpy(),
        agg[quality_col].to_numpy(),
        ceiling_fraction=ceiling_fraction,
        absolute_threshold=absolute_threshold,
    )

    if len(clusters) < 2:
        return {
            **point,
            "elbow_grid_ci_low": point["elbow_grid"],
            "elbow_grid_ci_high": point["elbow_grid"],
            "elbow_cont_ci_low": point["elbow_continuous"],
            "elbow_cont_ci_high": point["elbow_continuous"],
            "n_clusters": float(len(clusters)),
        }

    # Pre-aggregate per cluster x budget for fast vectorized bootstrap
    piv = df.pivot_table(index=cluster_col, columns=budget_col, values=quality_col, aggfunc="mean")
    budgets_arr = np.asarray(piv.columns.to_numpy(), dtype=np.float64)
    mat = piv.to_numpy(dtype=np.float64)
    n_c = mat.shape[0]
    rng = np.random.default_rng(seed)

    grid_samples = np.empty(n_resamples, dtype=np.float64)
    cont_samples = np.empty(n_resamples, dtype=np.float64)
    for r in range(n_resamples):
        draw = rng.integers(0, n_c, size=n_c)
        q_boot = np.nanmean(mat[draw], axis=0)
        fit_r = fit_saturation_elbow(
            budgets_arr,
            q_boot,
            ceiling_fraction=ceiling_fraction,
            absolute_threshold=absolute_threshold,
        )
        grid_samples[r] = fit_r["elbow_grid"]
        cont_samples[r] = fit_r["elbow_continuous"]

    return {
        **point,
        "elbow_grid_ci_low": float(np.percentile(grid_samples, 2.5)),
        "elbow_grid_ci_high": float(np.percentile(grid_samples, 97.5)),
        "elbow_cont_ci_low": float(np.percentile(cont_samples, 2.5)),
        "elbow_cont_ci_high": float(np.percentile(cont_samples, 97.5)),
        "n_clusters": float(n_c),
    }
