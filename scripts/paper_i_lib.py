#!/usr/bin/env python3
"""Paper I (RI-002 / G3): data, single-fit encoder, independent SeedSequence streams,
models, explainers, metrics, per-instance random-effects ANOVA, and secondary diagnostics.

Governing specification: docs/reports/paper_i/ANALYSIS_PLAN.md (Draft 2, 2026-12-22;
sidedness and zero-variance/weight rules confirmed 2026-12-26).
Config: docs/reports/paper_i/paper_i_config.toml.
Never imports or reuses `src/experiment/runner.py` (EXP2 runner, RCA-006).
"""
from __future__ import annotations

import logging
import math
import os
import sys
import time
import tomllib
import warnings
from pathlib import Path
from typing import Any

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
os.environ.setdefault("TQDM_DISABLE", "1")

import numpy as np
import pandas as pd
import shap
from lime.lime_tabular import LimeTabularExplainer
from scipy.stats import spearmanr
from sklearn.compose import ColumnTransformer
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_i_semantics as sem  # noqa: E402

logging.getLogger("shap").setLevel(logging.ERROR)

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "docs" / "reports" / "paper_i" / "paper_i_config.toml"

FAMILY_IDS = {"lr": 1, "rf": 2, "xgb": 3, "mlp": 4}
EXPLAINER_IDS = {"treeshap": 1, "kernelshap": 2, "lime": 3}
STREAM_MODEL_SEED = 1
STREAM_BOOTSTRAP = 2
STREAM_EXPLAINER = 3
STREAM_INSTANCES = 4
STREAM_BACKGROUND = 5


# --- configuration & top-k rule ---------------------------------------------------------


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    with path.open("rb") as fh:
        return tomllib.load(fh)


def top_k_size(encoded_p: int) -> int:
    """Adaptive top-k size per Plan Draft 2 Sec. 5: k = min(5, floor(p / 2))."""
    p = int(encoded_p)
    if p < 2:
        raise ValueError(f"encoded_p must be >= 2 for top-k calculation, got {p}")
    return min(5, p // 2)


def dataset_entry(key: str, cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    if key == "breast_cancer_smoke":
        return {"key": "breast_cancer_smoke", "id": 999901, "stratum": "numeric-small", "encoded_p": 30, "top_k": 5}
    for entry in (cfg or load_config())["dataset"]:
        if entry["key"] == key:
            return entry
    raise KeyError(f"unknown Paper I dataset: {key!r}")


def family_seed_count(family: str, n_seeds: int) -> int:
    """LR is convex and deterministic, so S_eff = 1; RF/XGB/MLP use S = n_seeds."""
    return 1 if family == "lr" else int(n_seeds)


def explainers_for_family(family: str) -> tuple[str, ...]:
    """TreeSHAP applies to RF and XGB; KernelSHAP and LIME apply to all four families."""
    if family in ("rf", "xgb"):
        return ("treeshap", "kernelshap", "lime")
    if family in ("lr", "mlp"):
        return ("kernelshap", "lime")
    raise KeyError(f"unknown family: {family!r}")


# --- independent SeedSequence streams ---------------------------------------------------


def derive_seed(split_seed: int, *tags: int) -> int:
    """Derive a deterministic 31-bit positive integer seed from `SeedSequence`."""
    seq = np.random.SeedSequence([int(split_seed), *(int(t) for t in tags)])
    val = int(seq.generate_state(1, dtype=np.uint32)[0]) & 0x7FFFFFFF
    return val if val > 0 else 1


def model_seed_for(split_seed: int, dataset_id: int, family: str, s_idx: int) -> int:
    return derive_seed(split_seed, dataset_id, FAMILY_IDS[family], STREAM_MODEL_SEED, int(s_idx))


def bootstrap_seed_for(split_seed: int, dataset_id: int, r_idx: int) -> int:
    """Bootstrap seed stream independent of model seed `s_idx` and shared across families on a dataset."""
    return derive_seed(split_seed, dataset_id, 0, STREAM_BOOTSTRAP, int(r_idx))


def explainer_seed_for(
    split_seed: int,
    dataset_id: int,
    family: str,
    s_idx: int,
    r_idx: int,
    explainer: str,
    repeat_idx: int,
    budget: int,
    inst_pos: int,
) -> int:
    """Unique `SeedSequence`-derived seed per (dataset, family, s, r, explainer, repeat, budget, inst).

    Guarantees no explainer seed is shared across models, repeat slots, budgets, or instances.
    """
    return derive_seed(
        split_seed,
        dataset_id,
        FAMILY_IDS[family],
        STREAM_EXPLAINER,
        int(s_idx),
        int(r_idx),
        EXPLAINER_IDS[explainer],
        int(repeat_idx),
        int(budget),
        int(inst_pos),
    )


# --- data loading, single-fit encoder, fixed instances & background ---------------------


def load_raw_dataset(key: str, cfg: dict[str, Any]) -> tuple[pd.DataFrame, pd.Series, dict[str, Any]]:
    """Load raw features and binary target (1 = minority class).

    Reuses `scripts/paper_f_lib.py` OpenML fetch/load_frame only; never reuses Paper F splits or results.
    """
    if key == "breast_cancer_smoke":
        bc = load_breast_cancer(as_frame=True)
        X = bc.data.copy()
        y_raw = pd.Series(bc.target, name="target")
        counts = y_raw.value_counts()
        minority = int(sorted(counts.index, key=lambda c: (counts[c], c))[0])
        y = (y_raw == minority).astype(int)
        meta = {"openml_id": 999901, "name": "breast_cancer_smoke", "version": 1, "positive_class": str(minority)}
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


def compute_collinearity_stats(X_train: np.ndarray) -> dict[str, float]:
    """Secondary measure 6(c): median/max pairwise |Spearman r| and standardized condition number."""
    X = np.asarray(X_train, dtype=np.float64)
    p = X.shape[1]
    if p < 2:
        return {"median_abs_spearman_r": 0.0, "max_abs_spearman_r": 0.0, "condition_number": 1.0}

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        corr = spearmanr(X, axis=0).statistic
    if np.ndim(corr) == 0:
        abs_pairs = np.array([abs(float(corr))]) if np.isfinite(corr) else np.array([0.0])
    else:
        cmat = np.asarray(corr, dtype=np.float64)
        tri = np.abs(cmat[np.triu_indices(p, k=1)])
        abs_pairs = tri[np.isfinite(tri)]
        if len(abs_pairs) == 0:
            abs_pairs = np.array([0.0])

    means = np.mean(X, axis=0)
    stds = np.std(X, axis=0)
    non_const = stds > 1e-12
    if int(np.sum(non_const)) < 2:
        cond = 1.0
    else:
        Z = (X[:, non_const] - means[non_const]) / stds[non_const]
        cond = float(np.linalg.cond(Z))
        if not math.isfinite(cond):
            cond = float("inf")

    return {
        "median_abs_spearman_r": float(np.median(abs_pairs)),
        "max_abs_spearman_r": float(np.max(abs_pairs)),
        "condition_number": cond,
    }


def prepare_dataset_once(
    dataset_key: str,
    cfg: dict[str, Any],
    *,
    n_instances: int | None = None,
    background_size: int | None = None,
) -> dict[str, Any]:
    """Create the single 80/20 split, fit encoder ONCE on X_train, sample fixed test instances
    stratified by TRUE label, and draw the single fixed K-row background from X_train.
    """
    entry = dataset_entry(dataset_key, cfg)
    split_seed = int(cfg["split_seed"])
    dataset_id = int(entry["id"])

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
        all_idx, test_size=float(cfg["test_size"]), random_state=split_seed, stratify=y.to_numpy()
    )
    X_tr_df, X_te_df = X_clean.iloc[train_idx], X_clean.iloc[test_idx]
    y_train = y.iloc[train_idx].to_numpy(dtype=int)
    y_test = y.iloc[test_idx].to_numpy(dtype=int)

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
    encoder = ColumnTransformer(transformers, verbose_feature_names_out=False)
    X_train = np.ascontiguousarray(encoder.fit_transform(X_tr_df), dtype=np.float64)
    X_test = np.ascontiguousarray(encoder.transform(X_te_df), dtype=np.float64)
    feature_names = [str(n) for n in encoder.get_feature_names_out()]
    encoded_p = int(X_train.shape[1])
    k_val = top_k_size(encoded_p)

    # Verify config k table matches computed encoded width when dataset is in config
    if "encoded_p" in entry and int(entry["encoded_p"]) != encoded_p:
        raise RuntimeError(
            f"{dataset_key}: config encoded_p={entry['encoded_p']} != observed {encoded_p}"
        )
    if "top_k" in entry and int(entry["top_k"]) != k_val:
        raise RuntimeError(
            f"{dataset_key}: config top_k={entry['top_k']} != computed {k_val}"
        )

    # Fixed test instances stratified by TRUE label y_test (Plan Sec. 2)
    target_n = int(n_instances if n_instances is not None else cfg["n_instances"])
    inst_seed = derive_seed(split_seed, dataset_id, 0, STREAM_INSTANCES)
    if target_n >= len(X_test):
        chosen_pos = np.arange(len(X_test), dtype=int)
    elif len(np.unique(y_test)) == 2 and min(np.bincount(y_test)) >= 2:
        chosen_pos, _ = train_test_split(
            np.arange(len(X_test)), train_size=target_n, random_state=inst_seed, stratify=y_test
        )
        chosen_pos = np.sort(chosen_pos.astype(int))
    else:
        rng = np.random.default_rng(inst_seed)
        chosen_pos = np.sort(rng.choice(len(X_test), size=target_n, replace=False).astype(int))

    # Single fixed K-row background from original training split (Plan Sec. 4)
    bg_target = int(background_size if background_size is not None else cfg["explainers"]["background_size"])
    bg_n = min(bg_target, len(X_train))
    bg_seed = derive_seed(split_seed, dataset_id, 0, STREAM_BACKGROUND)
    if bg_n >= len(X_train):
        bg_pos = np.arange(len(X_train), dtype=int)
    elif len(np.unique(y_train)) == 2 and min(np.bincount(y_train)) >= 2:
        bg_pos, _ = train_test_split(
            np.arange(len(X_train)), train_size=bg_n, random_state=bg_seed, stratify=y_train
        )
        bg_pos = np.sort(bg_pos.astype(int))
    else:
        rng = np.random.default_rng(bg_seed)
        bg_pos = np.sort(rng.choice(len(X_train), size=bg_n, replace=False).astype(int))

    return {
        "dataset_key": dataset_key,
        "openml_id": dataset_id,
        "split_seed": split_seed,
        "X_train": X_train,
        "y_train": y_train,
        "X_test": X_test,
        "y_test": y_test,
        "train_indices": train_idx,
        "test_indices": test_idx,
        "explained_test_positions": chosen_pos,
        "explained_orig_indices": test_idx[chosen_pos],
        "X_explain": np.ascontiguousarray(X_test[chosen_pos], dtype=np.float64),
        "y_explain": y_test[chosen_pos].copy(),
        "background_positions": bg_pos,
        "background": np.ascontiguousarray(X_train[bg_pos], dtype=np.float64),
        "feature_names": feature_names,
        "encoded_p": encoded_p,
        "top_k": k_val,
        "collinearity": compute_collinearity_stats(X_train),
        "meta": meta,
    }


def draw_bootstrap_indices(y_train: np.ndarray, bootstrap_seed: int) -> np.ndarray:
    """Draw a bootstrap sample of size `len(y_train)` with replacement (never unresampled)."""
    n = len(y_train)
    rng = np.random.default_rng(int(bootstrap_seed))
    for _ in range(32):
        idx = rng.integers(0, n, size=n)
        if len(np.unique(y_train[idx])) == 2:
            return idx
    raise RuntimeError(f"failed to draw a 2-class bootstrap sample from n={n}")


# --- models & fitting -------------------------------------------------------------------


def make_model(family: str, seed: int, cfg: dict[str, Any]) -> Any:
    mcfg = dict(cfg["models"][family])
    if family == "lr":
        return LogisticRegression(random_state=int(seed), **mcfg)
    if family == "rf":
        return RandomForestClassifier(random_state=int(seed), n_jobs=1, **mcfg)
    if family == "xgb":
        return XGBClassifier(random_state=int(seed), n_jobs=1, eval_metric="logloss", **mcfg)
    if family == "mlp":
        mcfg["hidden_layer_sizes"] = tuple(int(h) for h in mcfg["hidden_layer_sizes"])
        return MLPClassifier(random_state=int(seed), **mcfg)
    raise KeyError(f"unsupported Paper I model family: {family!r}")


def fit_model_cell(
    family: str,
    model_seed: int,
    X_boot: np.ndarray,
    y_boot: np.ndarray,
    X_test: np.ndarray,
    y_test: np.ndarray,
    X_explain: np.ndarray,
    cfg: dict[str, Any],
) -> dict[str, Any]:
    """Fit one model cell on already-encoded `X_boot`, log convergence warnings, compute test AUC and probs."""
    model = make_model(family, model_seed, cfg)
    t0 = time.monotonic()
    conv_warn = False
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ConvergenceWarning)
        warnings.simplefilter("ignore", UserWarning)
        model.fit(X_boot, y_boot)
        for w in caught:
            if issubclass(w.category, ConvergenceWarning):
                conv_warn = True
    fit_s = time.monotonic() - t0
    test_probs = np.asarray(model.predict_proba(X_test)[:, 1], dtype=np.float64)
    test_auc = float(roc_auc_score(y_test, test_probs))
    explain_probs = np.asarray(model.predict_proba(X_explain)[:, 1], dtype=np.float64)
    return {
        "model": model,
        "fit_seconds": fit_s,
        "test_auc": test_auc,
        "pred_proba_explain": explain_probs,
        "convergence_warning": conv_warn,
    }


def auc_within_tolerance_flags(test_aucs: np.ndarray, epsilon: float) -> tuple[np.ndarray, float, float]:
    """Flag models within `epsilon` of the grid median test AUC (never drops models)."""
    arr = np.asarray(test_aucs, dtype=np.float64)
    med = float(np.median(arr))
    spread = float(np.max(arr) - np.min(arr))
    flags = np.abs(arr - med) <= float(epsilon) + 1e-12
    return flags, med, spread


# --- explainers -------------------------------------------------------------------------


def explain_treeshap(
    model: Any,
    family: str,
    background: np.ndarray,
    X_explain: np.ndarray,
) -> tuple[np.ndarray, float]:
    """Exact interventional TreeSHAP passing full K-row masker so no row is silently dropped."""
    sem.assert_contribution_semantics("treeshap")
    model_output = sem.treeshap_model_output(family)
    bg = np.ascontiguousarray(background, dtype=np.float64)
    t0 = time.monotonic()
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
                f"TreeExplainer silently altered background size: expected {len(bg)}, "
                f"got {None if explainer.data is None else explainer.data.shape[0]}"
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
    family: str,
    background: np.ndarray,
    x: np.ndarray,
    nsamples: int,
    seed: int,
    *,
    l1_reg: Any = False,
) -> tuple[np.ndarray, float]:
    """One KernelSHAP explanation with `l1_reg=False` and declared additive target space."""
    sem.assert_contribution_semantics("kernelshap")
    if l1_reg not in (False, 0):
        raise ValueError(f"Paper I requires kernelshap l1_reg=False, got {l1_reg!r}")
    bg = np.ascontiguousarray(background, dtype=np.float64)
    np.random.seed(int(seed) % (2**31 - 1))
    t0 = time.monotonic()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        explainer = shap.KernelExplainer(
            lambda z: sem.shap_target_values(model, family, z),
            bg,
        )
        raw = explainer.shap_values(
            x.reshape(1, -1), nsamples=int(nsamples), silent=True, l1_reg=False
        )
    elapsed = time.monotonic() - t0
    phi = np.asarray(raw, dtype=np.float64).reshape(-1)
    return phi, elapsed


def build_lime_explainer(
    X_train: np.ndarray,
    feature_names: list[str],
    cfg: dict[str, Any],
    seed: int,
) -> LimeTabularExplainer:
    """Build LIME explainer on the original encoded training split (fixed reference mean/scale)."""
    ecfg = cfg["explainers"]
    explainer = LimeTabularExplainer(
        training_data=np.ascontiguousarray(X_train, dtype=np.float64),
        feature_names=feature_names,
        mode="classification",
        discretize_continuous=bool(ecfg["lime_discretize_continuous"]),
        kernel_width=float(ecfg["lime_kernel_width"]),
        random_state=int(seed) % (2**31 - 1),
    )
    sem.lime_kind_of(explainer)
    return explainer


def explain_lime_one_contributions(
    model: Any,
    lime_explainer: LimeTabularExplainer,
    x: np.ndarray,
    num_samples: int,
    seed: int,
) -> tuple[np.ndarray, float]:
    """Run one LIME explanation and return signed contributions relative to LIME's training mean."""
    sem.assert_contribution_semantics("lime")
    p = int(x.shape[0])
    lime_explainer.random_state = np.random.RandomState(int(seed) % (2**31 - 1))
    t0 = time.monotonic()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        exp = lime_explainer.explain_instance(
            x,
            model.predict_proba,
            labels=(1,),
            num_features=p,
            num_samples=int(num_samples),
        )
    elapsed = time.monotonic() - t0
    slopes = np.zeros(p, dtype=np.float64)
    for feat_idx, weight in exp.local_exp[1]:
        slopes[int(feat_idx)] = float(weight)
    contrib = sem.lime_slopes_to_contributions(slopes, x, lime_explainer)
    return contrib, elapsed


# --- pairwise agreement metrics (top-k Jaccard, Spearman, sign agreement) ---------------


def topk_indices(vec: np.ndarray, k: int) -> set[int]:
    k_eff = min(int(k), len(vec))
    if k_eff <= 0:
        return set()
    return set(np.argsort(-np.abs(vec), kind="mergesort")[:k_eff].tolist())


def topk_jaccard(a: np.ndarray, b: np.ndarray, k: int) -> float:
    ta, tb = topk_indices(a, k), topk_indices(b, k)
    union = len(ta | tb)
    return float(len(ta & tb) / union) if union else 1.0


def spearman_corr(a: np.ndarray, b: np.ndarray, tol: float = 1e-12) -> float:
    if np.all(np.abs(a - a[0]) <= tol) or np.all(np.abs(b - b[0]) <= tol):
        return 0.0
    rho, _ = spearmanr(a, b)
    return float(rho) if (rho is not None and math.isfinite(float(rho))) else 0.0


def sign_agreement_topk_union(a: np.ndarray, b: np.ndarray, k: int, tol: float = 1e-12) -> float:
    """Share of features in the union of the two top-k sets that share the same sign."""
    union = sorted(topk_indices(a, k) | topk_indices(b, k))
    if not union:
        return 1.0
    sa = np.where(np.abs(a[union]) <= tol, 0, np.sign(a[union]).astype(int))
    sb = np.where(np.abs(b[union]) <= tol, 0, np.sign(b[union]).astype(int))
    return float(np.mean(sa == sb))


def pairwise_retraining_metrics(
    attributions: np.ndarray,
    k: int,
    *,
    explainer: str,
    zero_sign_tol: float = 1e-12,
) -> dict[str, Any]:
    """Between-retraining metrics across model pairs at the same repeat index.

    `attributions` has shape `(S_eff, R, J, N_inst, p)`.
    Takes the MEAN over pairs within each instance, then the MEDIAN over instances
    (author, 2026-12-27).
    """
    sem.assert_contribution_semantics(explainer)
    S, R, J, N_inst, p = attributions.shape
    M = S * R
    flat = attributions.reshape(M, J, N_inst, p)
    inst_jacc = np.full(N_inst, np.nan, dtype=np.float64)
    inst_spear = np.full(N_inst, np.nan, dtype=np.float64)
    inst_sign = np.full(N_inst, np.nan, dtype=np.float64)
    if M < 2:
        return {
            "per_instance_mean_jaccard": inst_jacc,
            "per_instance_mean_spearman": inst_spear,
            "per_instance_mean_sign": inst_sign,
            "median_jaccard": float("nan"),
            "median_spearman": float("nan"),
            "median_sign": float("nan"),
        }

    for i in range(N_inst):
        js, sps, sgs = [], [], []
        for j in range(J):
            vecs = flat[:, j, i, :]
            for m1 in range(M):
                v1 = vecs[m1]
                for m2 in range(m1 + 1, M):
                    v2 = vecs[m2]
                    js.append(topk_jaccard(v1, v2, k))
                    sps.append(spearman_corr(v1, v2))
                    sgs.append(sign_agreement_topk_union(v1, v2, k, tol=zero_sign_tol))
        inst_jacc[i] = float(np.mean(js))
        inst_spear[i] = float(np.mean(sps))
        inst_sign[i] = float(np.mean(sgs))

    return {
        "per_instance_mean_jaccard": inst_jacc,
        "per_instance_mean_spearman": inst_spear,
        "per_instance_mean_sign": inst_sign,
        "median_jaccard": float(np.nanmedian(inst_jacc)),
        "median_spearman": float(np.nanmedian(inst_spear)),
        "median_sign": float(np.nanmedian(inst_sign)),
    }


def pairwise_repeat_metrics(
    attributions: np.ndarray,
    k: int,
    *,
    explainer: str,
    zero_sign_tol: float = 1e-12,
) -> dict[str, Any]:
    """Between-repeat (explainer noise) metrics on the same fitted model `(s, r)`.

    `attributions` has shape `(S_eff, R, J, N_inst, p)`.
    Takes the MEAN over pairs within each instance, then the MEDIAN over instances
    (author, 2026-12-27).
    """
    sem.assert_contribution_semantics(explainer)
    S, R, J, N_inst, p = attributions.shape
    M = S * R
    flat = attributions.reshape(M, J, N_inst, p)
    inst_jacc = np.full(N_inst, np.nan, dtype=np.float64)
    inst_spear = np.full(N_inst, np.nan, dtype=np.float64)
    inst_sign = np.full(N_inst, np.nan, dtype=np.float64)
    if J < 2:
        return {
            "per_instance_mean_jaccard": inst_jacc,
            "per_instance_mean_spearman": inst_spear,
            "per_instance_mean_sign": inst_sign,
            "median_jaccard": float("nan"),
            "median_spearman": float("nan"),
            "median_sign": float("nan"),
        }

    for i in range(N_inst):
        js, sps, sgs = [], [], []
        for m in range(M):
            for j1 in range(J):
                v1 = flat[m, j1, i, :]
                for j2 in range(j1 + 1, J):
                    v2 = flat[m, j2, i, :]
                    js.append(topk_jaccard(v1, v2, k))
                    sps.append(spearman_corr(v1, v2))
                    sgs.append(sign_agreement_topk_union(v1, v2, k, tol=zero_sign_tol))
        inst_jacc[i] = float(np.mean(js))
        inst_spear[i] = float(np.mean(sps))
        inst_sign[i] = float(np.mean(sgs))

    return {
        "per_instance_mean_jaccard": inst_jacc,
        "per_instance_mean_spearman": inst_spear,
        "per_instance_mean_sign": inst_sign,
        "median_jaccard": float(np.nanmedian(inst_jacc)),
        "median_spearman": float(np.nanmedian(inst_spear)),
        "median_sign": float(np.nanmedian(inst_sign)),
    }


# --- per-instance balanced random-effects ANOVA (Plan Draft 2 Sec. 5) -------------------


def l1_normalize(arr: np.ndarray, tol: float = 1e-18) -> np.ndarray:
    """Divide attribution vectors along the last axis by their L1 norm; all-zero stays zero."""
    a = np.asarray(arr, dtype=np.float64)
    norms = np.sum(np.abs(a), axis=-1, keepdims=True)
    return np.where(norms > tol, a / np.where(norms > tol, norms, 1.0), 0.0)


def balanced_anova_components(
    Y: np.ndarray,
    *,
    has_seed: bool,
    has_repeat: bool,
) -> dict[str, np.ndarray]:
    """Method-of-moments variance components for balanced random-effects designs.

    Parameters
    ----------
    Y : ndarray of shape `(S, R, J, ...)` (normalized values for one or many features/instances).
    has_seed : bool
        True for RF, XGB, MLP (`S >= 2`); False for LR (`S == 1`, bootstrap factor only).
    has_repeat : bool
        True for KernelSHAP and LIME (`J >= 2`); False for exact TreeSHAP (`J == 1`).

    Returns
    -------
    dict with arrays of shape `Y.shape[3:]`: `seed`, `bootstrap`, `seed_x_bootstrap`, `repeat`, `total`.
    Negative variance estimates are floored at 0.0 (Plan Draft 2 Sec. 5).
    """
    S, R, J = Y.shape[:3]
    out_shape = Y.shape[3:]
    zeros = np.zeros(out_shape, dtype=np.float64)

    if has_seed and has_repeat:
        if S < 2 or R < 2 or J < 2:
            raise ValueError(f"3-way balanced ANOVA requires S>=2, R>=2, J>=2; got {(S, R, J)}")
        grand = np.mean(Y, axis=(0, 1, 2))
        mean_s = np.mean(Y, axis=(1, 2))
        mean_r = np.mean(Y, axis=(0, 2))
        mean_sr = np.mean(Y, axis=2)

        ss_s = R * J * np.sum((mean_s - grand[None, ...]) ** 2, axis=0)
        ss_r = S * J * np.sum((mean_r - grand[None, ...]) ** 2, axis=0)
        ss_sr = J * np.sum(
            (mean_sr - mean_s[:, None, ...] - mean_r[None, :, ...] + grand[None, None, ...]) ** 2,
            axis=(0, 1),
        )
        ss_e = np.sum((Y - mean_sr[:, :, None, ...]) ** 2, axis=(0, 1, 2))

        ms_s = ss_s / (S - 1)
        ms_r = ss_r / (R - 1)
        ms_sr = ss_sr / ((S - 1) * (R - 1))
        ms_e = ss_e / (S * R * (J - 1))

        var_rep = np.maximum(0.0, ms_e)
        var_sr = np.maximum(0.0, (ms_sr - ms_e) / J)
        var_s = np.maximum(0.0, (ms_s - ms_sr) / (R * J))
        var_r = np.maximum(0.0, (ms_r - ms_sr) / (S * J))
    elif has_seed and not has_repeat:
        if S < 2 or R < 2 or J != 1:
            raise ValueError(f"TreeSHAP 2-way ANOVA requires S>=2, R>=2, J==1; got {(S, R, J)}")
        Y2 = Y[:, :, 0, ...]
        grand = np.mean(Y2, axis=(0, 1))
        mean_s = np.mean(Y2, axis=1)
        mean_r = np.mean(Y2, axis=0)

        ss_s = R * np.sum((mean_s - grand[None, ...]) ** 2, axis=0)
        ss_r = S * np.sum((mean_r - grand[None, ...]) ** 2, axis=0)
        ss_sr = np.sum(
            (Y2 - mean_s[:, None, ...] - mean_r[None, :, ...] + grand[None, None, ...]) ** 2,
            axis=(0, 1),
        )

        ms_s = ss_s / (S - 1)
        ms_r = ss_r / (R - 1)
        ms_sr = ss_sr / ((S - 1) * (R - 1))

        var_rep = zeros.copy()
        var_sr = np.maximum(0.0, ms_sr)
        var_s = np.maximum(0.0, (ms_s - ms_sr) / R)
        var_r = np.maximum(0.0, (ms_r - ms_sr) / S)
    elif not has_seed and has_repeat:
        if S != 1 or R < 2 or J < 2:
            raise ValueError(f"LR 1-way ANOVA requires S==1, R>=2, J>=2; got {(S, R, J)}")
        Y2 = Y[0, ...]  # shape (R, J, ...)
        grand = np.mean(Y2, axis=(0, 1))
        mean_r = np.mean(Y2, axis=1)

        ss_r = J * np.sum((mean_r - grand[None, ...]) ** 2, axis=0)
        ss_e = np.sum((Y2 - mean_r[:, None, ...]) ** 2, axis=(0, 1))

        ms_r = ss_r / (R - 1)
        ms_e = ss_e / (R * (J - 1))

        var_rep = np.maximum(0.0, ms_e)
        var_r = np.maximum(0.0, (ms_r - ms_e) / J)
        var_s = zeros.copy()
        var_sr = zeros.copy()
    else:
        raise ValueError("balanced ANOVA requires at least one of has_seed or has_repeat")

    total = var_s + var_r + var_sr + var_rep
    return {
        "seed": var_s,
        "bootstrap": var_r,
        "seed_x_bootstrap": var_sr,
        "repeat": var_rep,
        "total": total,
    }


def per_instance_variance_split(
    attributions: np.ndarray,
    *,
    family: str,
    explainer: str,
    zero_var_tol: float = 1e-18,
) -> dict[str, Any]:
    """Per-instance balanced random-effects ANOVA variance shares (Plan Draft 2 Sec. 5).

    Rules enforced (author, 2026-12-22 & 2026-12-26):
    1. L1-normalise every attribution vector before fitting the ANOVA.
    2. Negative variance estimates are floored at 0.
    3. A feature whose total variance at an instance is 0 (<= `zero_var_tol`) has an undefined
       share and is excluded from that instance's weighted average (weight = 0).
    4. Feature weights are mean |attribution| computed on the L1-normalised vectors used by the split.
    5. Retraining share = seed + bootstrap + seed_x_bootstrap (bootstrap only for LR).
    6. Between-instance variance is computed separately as a descriptive quantity.
    """
    sem.assert_contribution_semantics(explainer)
    Y = l1_normalize(attributions)  # shape (S, R, J, N_inst, p)
    S, R, J, N_inst, p = Y.shape
    has_seed = family != "lr"
    has_repeat = explainer != "treeshap"

    comps = balanced_anova_components(Y, has_seed=has_seed, has_repeat=has_repeat)
    total = comps["total"]  # shape (N_inst, p)
    valid = total > float(zero_var_tol)

    # Feature weights computed on the L1-normalised vectors used by the split
    raw_weights = np.mean(np.abs(Y), axis=(0, 1, 2))  # shape (N_inst, p)
    eff_weights = np.where(valid, raw_weights, 0.0)
    weight_sums = np.sum(eff_weights, axis=1)  # shape (N_inst,)

    safe_total = np.where(valid, total, 1.0)
    per_inst_shares: dict[str, np.ndarray] = {}
    for name in ("seed", "bootstrap", "seed_x_bootstrap", "repeat"):
        feat_share = np.where(valid, comps[name] / safe_total, 0.0)
        num = np.sum(eff_weights * feat_share, axis=1)
        per_inst_shares[name] = np.where(weight_sums > 0.0, num / np.where(weight_sums > 0.0, weight_sums, 1.0), np.nan)

    per_inst_shares["retraining"] = (
        per_inst_shares["seed"] + per_inst_shares["bootstrap"] + per_inst_shares["seed_x_bootstrap"]
    )
    per_inst_shares["h1_diff"] = per_inst_shares["retraining"] - per_inst_shares["repeat"]
    per_inst_shares["h2_diff"] = per_inst_shares["bootstrap"] - per_inst_shares["seed"]

    # Between-instance variance (descriptive): variance across instances of each instance's mean L1 vector
    inst_means = np.mean(Y, axis=(0, 1, 2))  # shape (N_inst, p)
    if N_inst >= 2:
        between_var_per_feat = np.var(inst_means, axis=0, ddof=1)
        feat_overall_w = np.mean(np.abs(inst_means), axis=0)
        w_sum = float(np.sum(feat_overall_w))
        between_var_weighted = (
            float(np.sum(feat_overall_w * between_var_per_feat) / w_sum) if w_sum > 0.0 else 0.0
        )
        between_var_mean = float(np.mean(between_var_per_feat))
    else:
        between_var_weighted = float("nan")
        between_var_mean = float("nan")

    medians = {
        k: float(np.nanmedian(v)) if np.any(np.isfinite(v)) else float("nan")
        for k, v in per_inst_shares.items()
    }
    return {
        "per_instance_shares": per_inst_shares,
        "dataset_medians": medians,
        "n_zero_var_feature_cells": int(np.sum(~valid)),
        "n_total_feature_cells": int(N_inst * p),
        "n_valid_instances": int(np.sum(weight_sums > 0.0)),
        "between_instance_variance_weighted": between_var_weighted,
        "between_instance_variance_mean": between_var_mean,
    }


# --- secondary measures (all labelled exploratory, Plan Draft 2 Sec. 5) -----------------


def prediction_consensus_mask(pred_proba: np.ndarray, threshold: float = 0.5) -> np.ndarray:
    """Boolean mask `(N_inst,)` where every model in the grid predicts the same class at `threshold`."""
    preds = np.asarray(pred_proba, dtype=np.float64) >= float(threshold)
    flat = preds.reshape(-1, preds.shape[-1])
    return np.all(flat == flat[0:1, :], axis=0)


def global_importance_analysis(
    attributions: np.ndarray,
    *,
    family: str,
    explainer: str,
    zero_var_tol: float = 1e-18,
) -> dict[str, Any]:
    """Secondary measure 6(b): global importance (mean |attribution| over instances),
    Spearman between models in a grid, and global ANOVA variance shares.
    """
    sem.assert_contribution_semantics(explainer)
    # Global importance per (s, r, j, f): mean |attribution| across instances
    G = np.mean(np.abs(attributions), axis=3)  # shape (S, R, J, p)
    S, R, J, p = G.shape
    M = S * R
    flat = G.reshape(M, J, p)
    spears = []
    if M >= 2:
        for j in range(J):
            for m1 in range(M):
                for m2 in range(m1 + 1, M):
                    spears.append(spearman_corr(flat[m1, j], flat[m2, j]))
    med_spear = float(np.median(spears)) if spears else float("nan")

    # Reuse the exact same balanced ANOVA routine on G[:, :, :, None, :]
    split = per_instance_variance_split(
        G[:, :, :, None, :], family=family, explainer=explainer, zero_var_tol=zero_var_tol
    )
    return {
        "global_median_spearman": med_spear,
        "global_anova_shares": {
            k: split["dataset_medians"][k]
            for k in ("seed", "bootstrap", "seed_x_bootstrap", "repeat", "retraining")
        },
    }
