"""Evaluator-owned benchmark runner for RI-006 (fixed-budget KernelSHAP optimization).

Runs inside a subprocess spawned by evaluate.py. Loads offline tabular datasets for the
requested profile (`smoke`, `search`, or `full`), fits tree ensembles, computes exact
interventional TreeSHAP ground truth in probability space, wraps `model.predict_proba` in a
tamper-proof row-counting predictor, invokes the candidate's `estimate_shap_values(...)`,
and writes evaluator-computed metrics JSON to `--out`.

Never exposes the underlying tree model or exact TreeSHAP values to the candidate.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import sys
import time
import warnings
from pathlib import Path
from typing import Any, Callable

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_var, "1")
os.environ.setdefault("TQDM_DISABLE", "1")

import numpy as np
from scipy.stats import spearmanr
from sklearn.datasets import load_breast_cancer, load_digits, load_wine, make_classification
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import shap

BACKGROUND_SIZE = 20
BASELINE_NSAMPLES = 64
MAX_MODEL_CALLS = (BASELINE_NSAMPLES + 2) * BACKGROUND_SIZE  # 1320 row evaluations per instance
TOPK = 5


class BudgetExceededError(RuntimeError):
    """Raised when a candidate exceeds its per-instance model-evaluation budget."""


class CandidateContractError(RuntimeError):
    """Raised when a candidate violates the output or API contract."""


def _make_metered_predictor(
    model: Any,
    n_features: int,
    max_calls: int,
) -> tuple[Callable[[np.ndarray], np.ndarray], Callable[[], int]]:
    """Return a sealed predictor closure that counts rows and enforces `max_calls`."""
    state = {"rows": 0}

    def predict_fn(X: np.ndarray) -> np.ndarray:
        arr = np.asarray(X, dtype=np.float64)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        if arr.ndim != 2 or arr.shape[1] != n_features:
            raise CandidateContractError(
                f"predict_fn expected shape (N, {n_features}), got {arr.shape}"
            )
        if not np.all(np.isfinite(arr)):
            raise CandidateContractError("predict_fn received non-finite feature values")
        n_rows = int(arr.shape[0])
        state["rows"] += n_rows
        if state["rows"] > max_calls:
            raise BudgetExceededError(
                f"model evaluation budget exceeded: {state['rows']} > {max_calls} rows"
            )
        probs = model.predict_proba(arr)[:, 1]
        return np.asarray(probs, dtype=np.float64)

    def get_used() -> int:
        return int(state["rows"])

    return predict_fn, get_used


def _synthetic_correlated_dataset(
    seed: int,
    n_samples: int,
    n_features: int,
    n_informative: int,
    n_redundant: int,
    nonlinear_pairs: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Deterministic correlated tabular binary dataset with controlled interactions."""
    rng = np.random.default_rng(seed)
    X, y = make_classification(
        n_samples=n_samples,
        n_features=n_features,
        n_informative=n_informative,
        n_redundant=n_redundant,
        n_repeated=0,
        n_clusters_per_class=2,
        class_sep=1.1,
        flip_y=0.04,
        random_state=seed,
    )
    X = np.asarray(X, dtype=np.float64)
    # Inject deterministic pairwise nonlinear interactions into the target logits
    logits = 0.7 * (2 * y - 1)
    for k in range(nonlinear_pairs):
        a, b = 2 * k, 2 * k + 1
        logits = logits + 0.65 * np.tanh(X[:, a] * X[:, b])
    probs = 1.0 / (1.0 + np.exp(-logits))
    y_out = (rng.uniform(size=n_samples) < probs).astype(int)
    return X, y_out


def _load_profile_datasets(profile: str) -> list[tuple[str, np.ndarray, np.ndarray, int]]:
    """Return `(name, X, y, n_instances)` strictly separating search (dev) from full (held-out)."""
    if profile == "smoke":
        bc = load_breast_cancer()
        return [("breast_cancer", np.asarray(bc.data, dtype=np.float64), np.asarray(bc.target, dtype=int), 3)]

    if profile == "search":
        bc = load_breast_cancer()
        dig = load_digits()
        y_dig = (dig.target % 2 == 1).astype(int)
        # Keep non-constant columns of digits (about 61 features) for clean scaling
        keep = np.std(dig.data, axis=0) > 1e-8
        X_syn, y_syn = _synthetic_correlated_dataset(
            seed=202601, n_samples=700, n_features=16, n_informative=8, n_redundant=4, nonlinear_pairs=3
        )
        return [
            ("breast_cancer", np.asarray(bc.data, dtype=np.float64), np.asarray(bc.target, dtype=int), 6),
            ("digits_parity", np.asarray(dig.data[:, keep], dtype=np.float64), y_dig, 4),
            ("synth_corr_16", X_syn, y_syn, 6),
        ]

    if profile == "full":
        # Held-out datasets never seen during `--profile search`
        wine = load_wine()
        y_wine = (wine.target == 0).astype(int)
        X_hd, y_hd = _synthetic_correlated_dataset(
            seed=909101, n_samples=900, n_features=24, n_informative=10, n_redundant=6, nonlinear_pairs=4
        )
        X_sp, y_sp = _synthetic_correlated_dataset(
            seed=909202, n_samples=900, n_features=32, n_informative=6, n_redundant=4, nonlinear_pairs=2
        )
        return [
            ("wine_binary_heldout", np.asarray(wine.data, dtype=np.float64), y_wine, 8),
            ("synth_highdim_24_heldout", X_hd, y_hd, 8),
            ("synth_sparse_32_heldout", X_sp, y_sp, 8),
        ]

    raise ValueError(f"unknown profile: {profile!r}")


def _exact_interventional_treeshap(
    model: Any,
    background: np.ndarray,
    X_eval: np.ndarray,
) -> np.ndarray:
    """Exact interventional TreeSHAP in positive-class probability space."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        explainer = shap.TreeExplainer(
            model,
            data=background,
            feature_perturbation="interventional",
            model_output="probability",
        )
        raw = explainer.shap_values(X_eval, check_additivity=False)
    if isinstance(raw, list):
        vals = np.asarray(raw[1], dtype=np.float64)
    else:
        arr = np.asarray(raw, dtype=np.float64)
        vals = arr[:, :, 1] if arr.ndim == 3 else arr
    if vals.shape != X_eval.shape:
        raise RuntimeError(f"TreeSHAP shape mismatch: {vals.shape} vs {X_eval.shape}")
    return vals


def _spearman(a: np.ndarray, b: np.ndarray) -> float:
    if np.allclose(a, a[0]) or np.allclose(b, b[0]):
        return 0.0
    rho, _ = spearmanr(a, b)
    if rho is None or not math.isfinite(float(rho)):
        return 0.0
    return float(rho)


def _topk_jaccard(a: np.ndarray, b: np.ndarray, k: int) -> float:
    k_eff = min(k, len(a))
    top_a = set(np.argsort(-np.abs(a))[:k_eff].tolist())
    top_b = set(np.argsort(-np.abs(b))[:k_eff].tolist())
    union = len(top_a | top_b)
    return float(len(top_a & top_b) / union) if union else 1.0


def _normalized_l1(est: np.ndarray, ref: np.ndarray) -> float:
    denom = float(np.sum(np.abs(ref))) + 1e-8
    return float(np.sum(np.abs(est - ref)) / denom)


def _load_candidate_fn(candidate_path: Path) -> Callable[..., np.ndarray]:
    spec = importlib.util.spec_from_file_location("candidate_estimator", candidate_path)
    if spec is None or spec.loader is None:
        raise CandidateContractError(f"cannot import candidate module from {candidate_path}")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(candidate_path.parent))
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise CandidateContractError(f"import failed: {exc.__class__.__name__}: {exc}") from exc
    fn = getattr(module, "estimate_shap_values", None)
    if not callable(fn):
        raise CandidateContractError("candidate must define callable `estimate_shap_values`")
    return fn


def run_benchmark(candidate_path: Path, profile: str, replication: int) -> dict[str, float]:
    estimate_fn = _load_candidate_fn(candidate_path)
    datasets = _load_profile_datasets(profile)
    models_to_run = ("rf",) if profile == "smoke" else ("rf", "gbdt")

    spearmans: list[float] = []
    topks: list[float] = []
    nmaes: list[float] = []
    eff_errs: list[float] = []
    budget_fracs: list[float] = []
    inst_times: list[float] = []

    for ds_idx, (ds_name, X, y, n_instances) in enumerate(datasets):
        split_seed = 42 + ds_idx * 17
        X_tr, X_te, y_tr, y_te = train_test_split(
            X, y, test_size=0.25, random_state=split_seed, stratify=y
        )
        scaler = StandardScaler()
        X_tr_s = np.asarray(scaler.fit_transform(X_tr), dtype=np.float64)
        X_te_s = np.asarray(scaler.transform(X_te), dtype=np.float64)

        rng = np.random.default_rng(1000 + replication * 97 + ds_idx * 13)
        bg_idx = rng.choice(len(X_tr_s), size=min(BACKGROUND_SIZE, len(X_tr_s)), replace=False)
        background = np.ascontiguousarray(X_tr_s[bg_idx], dtype=np.float64)
        te_idx = rng.choice(len(X_te_s), size=min(n_instances, len(X_te_s)), replace=False)
        X_eval = np.ascontiguousarray(X_te_s[te_idx], dtype=np.float64)

        for m_idx, model_name in enumerate(models_to_run):
            model_seed = 100 + ds_idx * 7 + m_idx
            if model_name == "rf":
                model = RandomForestClassifier(
                    n_estimators=40, max_depth=6, random_state=model_seed, n_jobs=1
                )
            else:
                model = GradientBoostingClassifier(
                    n_estimators=40, max_depth=3, random_state=model_seed
                )
            model.fit(X_tr_s, y_tr)

            exact_vals = _exact_interventional_treeshap(model, background, X_eval)
            base_val = float(np.mean(model.predict_proba(background)[:, 1]))
            fx_vals = model.predict_proba(X_eval)[:, 1]

            for i in range(len(X_eval)):
                x_i = X_eval[i].copy()
                bg_copy = background.copy()
                x_i.setflags(write=False)
                bg_copy.setflags(write=False)

                predict_fn, get_used = _make_metered_predictor(model, X_eval.shape[1], MAX_MODEL_CALLS)
                call_seed = int(5000 + replication * 1009 + ds_idx * 101 + m_idx * 37 + i)

                t0 = time.monotonic()
                try:
                    raw_est = estimate_fn(predict_fn, x_i, bg_copy, MAX_MODEL_CALLS, call_seed)
                except (BudgetExceededError, CandidateContractError):
                    raise
                except Exception as exc:
                    raise CandidateContractError(
                        f"candidate crashed on {ds_name}/{model_name}[{i}]: {exc.__class__.__name__}: {exc}"
                    ) from exc
                elapsed = time.monotonic() - t0

                est = np.asarray(raw_est, dtype=np.float64)
                if est.shape != (X_eval.shape[1],):
                    raise CandidateContractError(
                        f"expected attribution shape ({X_eval.shape[1]},), got {est.shape}"
                    )
                if not np.all(np.isfinite(est)):
                    raise CandidateContractError("candidate returned NaN or infinite attributions")

                used = get_used()
                if used == 0:
                    raise CandidateContractError("candidate made 0 model evaluations")
                if used > MAX_MODEL_CALLS:
                    raise BudgetExceededError(f"budget exceeded: {used} > {MAX_MODEL_CALLS}")

                ref = exact_vals[i]
                spearmans.append(_spearman(est, ref))
                topks.append(_topk_jaccard(est, ref, TOPK))
                nmaes.append(_normalized_l1(est, ref))
                eff_errs.append(abs(float(np.sum(est)) - (float(fx_vals[i]) - base_val)))
                budget_fracs.append(float(used) / float(MAX_MODEL_CALLS))
                inst_times.append(elapsed)

        print(
            f"[eval_runner] dataset={ds_name} profile={profile} "
            f"running_spearman={float(np.mean(spearmans)):.4f} "
            f"running_nmae={float(np.mean(nmaes)):.4f}",
            flush=True,
        )

    mean_spearman = float(np.mean(spearmans))
    mean_topk = float(np.mean(topks))
    mean_nmae = float(np.mean(nmaes))
    mean_eff_err = float(np.mean(eff_errs))
    mean_budget = float(np.mean(budget_fracs))
    mean_ms = float(np.mean(inst_times) * 1000.0)
    combined = 0.50 * mean_spearman + 0.30 * mean_topk - 0.20 * mean_nmae

    return {
        "combined_score": round(combined, 6),
        "mean_spearman": round(mean_spearman, 6),
        "mean_topk_overlap": round(mean_topk, 6),
        "mean_nmae": round(mean_nmae, 6),
        "mean_efficiency_error": round(mean_eff_err, 6),
        "mean_budget_utilization": round(mean_budget, 6),
        "mean_instance_ms": round(mean_ms, 3),
        "n_evaluations": float(len(spearmans)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--profile", choices=("smoke", "search", "full"), required=True)
    parser.add_argument("--replication", type=int, default=0)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    try:
        metrics = run_benchmark(args.candidate, args.profile, args.replication)
    except (BudgetExceededError, CandidateContractError) as exc:
        args.out.write_text(json.dumps({"error": str(exc)}), encoding="utf-8")
        print(f"CandidateFailure: {exc}", file=sys.stderr, flush=True)
        return 2

    args.out.write_text(json.dumps({"metrics": metrics}, indent=2, sort_keys=True), encoding="utf-8")
    print(f"[eval_runner] score={metrics['combined_score']:.6f}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
