#!/usr/bin/env python3
"""Paper I (RI-002 / G3): resumable sharded runner for smoke, pilot, and full stages.

Usage:
    python scripts/paper_i_run.py --stage smoke [--jobs 1]
    python scripts/paper_i_run.py --stage pilot [--jobs 7]     # requires PI approval
    python scripts/paper_i_run.py --stage full  [--jobs 7]     # requires PI approval & prespecification
    python scripts/paper_i_run.py --stage full --list

Shards are indexed by `dataset x family` and written atomically to:
    <work_dir>/<stage>/<dataset>/<family>/shard.npz
    <work_dir>/<stage>/<dataset>/<family>/meta.json
    <work_dir>/<stage>/<dataset>/<family>/shard.done
Completed shards are never recomputed unless `--force` is passed.
Never imports or reuses `src/experiment/runner.py` (RCA-006).
"""
from __future__ import annotations

import os
import sys

for _v in (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
):
    os.environ.setdefault(_v, "1")
os.environ.setdefault("TQDM_DISABLE", "1")

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import logging  # noqa: E402
import platform  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
from collections import defaultdict  # noqa: E402
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Any  # noqa: E402

import numpy as np  # noqa: E402
import scipy  # noqa: E402
import shap  # noqa: E402
import sklearn  # noqa: E402
import xgboost  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_i_lib as lib  # noqa: E402
import paper_i_semantics as sem  # noqa: E402

STAGES = ("smoke", "pilot", "full")


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def git_commit() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short=12", "HEAD"],
            cwd=lib.ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except Exception:
        return "unknown"


def host_id() -> str:
    return platform.node() or "unknown"


def library_versions() -> dict[str, str]:
    try:
        import importlib.metadata as md
        lime_ver = md.version("lime")
    except Exception:
        lime_ver = "unknown"
    return {
        "python": sys.version.split()[0],
        "os": f"{platform.system()} {platform.release()}",
        "numpy": numpy_version(),
        "scipy": scipy.__version__,
        "scikit_learn": sklearn.__version__,
        "xgboost": xgboost.__version__,
        "shap": shap.__version__,
        "lime": lime_ver,
    }


def numpy_version() -> str:
    return np.__version__


def resolve_work_dir(cfg: dict[str, Any], override: Path | None = None) -> Path:
    return override.resolve() if override is not None else (lib.ROOT / cfg["run"]["work_dir"])


FULL_FAMILY_PRIORITY = {"rf": 0, "mlp": 1, "xgb": 2, "lr": 3}


def build_shards(
    stage: str,
    cfg: dict[str, Any],
    *,
    datasets_filter: list[str] | None = None,
    families_filter: list[str] | None = None,
) -> list[dict[str, Any]]:
    families = list(cfg["families"])
    if stage == "smoke":
        datasets = list(cfg["smoke"]["datasets"])
    elif stage == "pilot":
        datasets = list(cfg["pilot"]["datasets"])
    elif stage == "full":
        datasets = [d["key"] for d in cfg["dataset"]]
    else:
        raise KeyError(f"unknown stage: {stage!r}")

    if datasets_filter:
        datasets = [d for d in datasets if d in set(datasets_filter)]
    if families_filter:
        families = [f for f in families if f in set(families_filter)]

    shards = [{"stage": stage, "dataset": d, "family": f} for d in datasets for f in families]
    if stage == "full":
        # Largest expected cost first: descending encoded_p, then rf -> mlp -> xgb -> lr,
        # ties broken by dataset name for determinism (PI decision, 2026-12-28).
        p_by_ds = {d["key"]: int(d["encoded_p"]) for d in cfg["dataset"]}
        shards.sort(
            key=lambda sh: (
                -p_by_ds[sh["dataset"]],
                FULL_FAMILY_PRIORITY[sh["family"]],
                sh["dataset"],
            )
        )
    return shards


def shard_dir(sh: dict[str, Any], base_dir: Path) -> Path:
    return base_dir / sh["stage"] / sh["dataset"] / sh["family"]


def shard_state(sh: dict[str, Any], base_dir: Path) -> str:
    sdir = shard_dir(sh, base_dir)
    if (sdir / "shard.done").exists():
        return "done"
    if (sdir / "shard.failed").exists():
        return "failed"
    return "todo"


def _make_logger(sh: dict[str, Any], base_dir: Path) -> logging.Logger:
    log_path = base_dir / "logs" / sh["stage"] / sh["dataset"] / f"{sh['family']}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log = logging.getLogger(f"paper_i.{sh['stage']}.{sh['dataset']}.{sh['family']}")
    log.handlers.clear()
    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)
    log.propagate = False
    return log


def _stage_params(
    stage: str,
    cfg: dict[str, Any],
    *,
    ks_override: int | None = None,
    lime_override: int | None = None,
) -> dict[str, Any]:
    if stage == "smoke":
        sc = cfg["smoke"]
        return {
            "n_instances": int(sc["n_instances"]),
            "n_seeds": int(sc["n_seeds"]),
            "n_bootstraps": int(sc["n_bootstraps"]),
            "background_size": int(sc["background_size"]),
            "kernelshap_repeats": int(sc["kernelshap_repeats"]),
            "lime_repeats": int(sc["lime_repeats"]),
            "kernelshap_nsamples": int(ks_override if ks_override is not None else sc["kernelshap_nsamples"]),
            "lime_num_samples": int(lime_override if lime_override is not None else sc["lime_num_samples"]),
            "run_budget_sweep": False,
            "run_semantics_check": True,
            "semantics_check_nsamples": 256,
        }
    if stage == "pilot":
        pc = cfg["pilot"]
        return {
            "n_instances": int(pc["n_instances"]),
            "n_seeds": int(cfg["grid"]["n_seeds"]),
            "n_bootstraps": int(cfg["grid"]["n_bootstraps"]),
            "background_size": int(cfg["explainers"]["background_size"]),
            "kernelshap_repeats": int(cfg["explainers"]["kernelshap_repeats"]),
            "lime_repeats": int(cfg["explainers"]["lime_repeats"]),
            "kernelshap_budget_grid": [int(x) for x in pc["kernelshap_budget_grid"]],
            "lime_budget_grid": [int(x) for x in pc["lime_budget_grid"]],
            "run_budget_sweep": True,
            "run_semantics_check": True,
            "semantics_check_nsamples": int(pc["semantics_check_nsamples"]),
        }
    if stage == "full":
        ks_ns = int(ks_override if ks_override is not None else cfg["explainers"]["kernelshap_nsamples"])
        lm_ns = int(lime_override if lime_override is not None else cfg["explainers"]["lime_num_samples"])
        if ks_ns <= 0 or lm_ns <= 0:
            raise ValueError(
                "Full stage requires prespecified positive kernelshap_nsamples and lime_num_samples "
                f"(got kernelshap={ks_ns}, lime={lm_ns}). Complete WP3 pilot and WP4 prespecification first."
            )
        return {
            "n_instances": int(cfg["n_instances"]),
            "n_seeds": int(cfg["grid"]["n_seeds"]),
            "n_bootstraps": int(cfg["grid"]["n_bootstraps"]),
            "background_size": int(cfg["explainers"]["background_size"]),
            "kernelshap_repeats": int(cfg["explainers"]["kernelshap_repeats"]),
            "lime_repeats": int(cfg["explainers"]["lime_repeats"]),
            "kernelshap_nsamples": ks_ns,
            "lime_num_samples": lm_ns,
            "run_budget_sweep": False,
            "run_semantics_check": False,
        }
    raise KeyError(f"unknown stage: {stage!r}")


def check_explainer_seed_uniqueness(
    call_records: list[dict[str, Any]],
    shard_label: str,
) -> dict[str, Any]:
    """Verify the prespecified Sec. 4 rule (Deviation 1, PI-approved 2026-12-29):

    - Within each `(explainer, instance)` group, all explainer seeds across
      `(s, r, repeat)` MUST be unique (otherwise raises RuntimeError).
    - Seeds shared across different `(explainer, instance)` groups are allowed
      and returned for recording in `meta.json` (`explainer_seed_coincidences`).
    """
    by_group: dict[tuple[str, int], dict[int, dict[str, Any]]] = defaultdict(dict)
    by_seed: dict[int, list[dict[str, Any]]] = defaultdict(list)

    for rec in call_records:
        grp = (str(rec["explainer"]), int(rec["instance"]))
        sd = int(rec["seed"])
        if sd in by_group[grp]:
            prev = by_group[grp][sd]
            raise RuntimeError(
                f"duplicate explainer seed within (explainer, instance)={grp} in {shard_label}: "
                f"seed={sd} shared by {prev} and {rec}"
            )
        by_group[grp][sd] = rec
        by_seed[sd].append(rec)

    pairs: list[list[dict[str, Any]]] = []
    for sd, recs in by_seed.items():
        if len(recs) < 2:
            continue
        for idx_a in range(len(recs)):
            for idx_b in range(idx_a + 1, len(recs)):
                a, b = recs[idx_a], recs[idx_b]
                pairs.append([
                    {
                        "s": int(a["s"]),
                        "r": int(a["r"]),
                        "explainer": str(a["explainer"]),
                        "repeat": int(a["repeat"]),
                        "instance": int(a["instance"]),
                        "seed": int(sd),
                    },
                    {
                        "s": int(b["s"]),
                        "r": int(b["r"]),
                        "explainer": str(b["explainer"]),
                        "repeat": int(b["repeat"]),
                        "instance": int(b["instance"]),
                        "seed": int(sd),
                    },
                ])

    return {"count": len(pairs), "pairs": pairs}


def execute_shard(
    sh: dict[str, Any],
    cfg: dict[str, Any],
    base_dir: Path,
    commit: str,
    *,
    ks_override: int | None = None,
    lime_override: int | None = None,
) -> dict[str, Any]:
    """Run one `(dataset, family)` shard and write `shard.npz`, `meta.json`, and `shard.done` atomically."""
    t_start = time.monotonic()
    stage = sh["stage"]
    dataset_key = sh["dataset"]
    family = sh["family"]
    sdir = shard_dir(sh, base_dir)
    sdir.mkdir(parents=True, exist_ok=True)
    failed_flag = sdir / "shard.failed"
    if failed_flag.exists():
        failed_flag.unlink()

    log = _make_logger(sh, base_dir)
    params = _stage_params(stage, cfg, ks_override=ks_override, lime_override=lime_override)

    try:
        prep = lib.prepare_dataset_once(
            dataset_key,
            cfg,
            n_instances=params["n_instances"],
            background_size=params["background_size"],
        )
        split_seed = int(prep["split_seed"])
        dataset_id = int(prep["openml_id"])
        X_train = prep["X_train"]
        y_train = prep["y_train"]
        X_test = prep["X_test"]
        y_test = prep["y_test"]
        X_explain = prep["X_explain"]
        y_explain = prep["y_explain"]
        background = prep["background"]
        feature_names = prep["feature_names"]
        n_inst, p = X_explain.shape
        k_val = int(prep["top_k"])
        S_eff = lib.family_seed_count(family, params["n_seeds"])
        R = int(params["n_bootstraps"])
        J_ks = int(params["kernelshap_repeats"])
        J_lm = int(params["lime_repeats"])

        log.info(
            "start %s/%s/%s: train=%d test=%d explain=%d p=%d k=%d K=%d grid=%dx%d",
            stage, dataset_key, family, len(X_train), len(X_test), n_inst, p, k_val, len(background), S_eff, R,
        )

        # Draw R independent bootstrap index sets (balanced: all R cells are bootstrap resamples)
        boot_seeds = [lib.bootstrap_seed_for(split_seed, dataset_id, r) for r in range(R)]
        boot_indices = [lib.draw_bootstrap_indices(y_train, bs) for bs in boot_seeds]
        model_seeds = [lib.model_seed_for(split_seed, dataset_id, family, s) for s in range(S_eff)]

        # Fit S_eff x R models on the single-encoded X_train[boot_idx]
        models: list[list[Any]] = [[None for _ in range(R)] for _ in range(S_eff)]
        test_aucs = np.zeros((S_eff, R), dtype=np.float64)
        pred_proba = np.zeros((S_eff, R, n_inst), dtype=np.float64)
        conv_warnings = np.zeros((S_eff, R), dtype=bool)
        fit_seconds_total = 0.0

        for s in range(S_eff):
            for r in range(R):
                idx = boot_indices[r]
                res = lib.fit_model_cell(
                    family,
                    model_seeds[s],
                    X_train[idx],
                    y_train[idx],
                    X_test,
                    y_test,
                    X_explain,
                    cfg,
                )
                models[s][r] = res["model"]
                test_aucs[s, r] = res["test_auc"]
                pred_proba[s, r] = res["pred_proba_explain"]
                conv_warnings[s, r] = res["convergence_warning"]
                fit_seconds_total += res["fit_seconds"]

        within_tol, median_auc, auc_spread = lib.auc_within_tolerance_flags(
            test_aucs, float(cfg["grid"]["auc_tolerance"])
        )
        log.info(
            "fitted %d models in %.2fs: median_auc=%.4f spread=%.4f within_tol=%d/%d conv_warn=%d",
            S_eff * R, fit_seconds_total, median_auc, auc_spread, int(np.sum(within_tol)),
            S_eff * R, int(np.sum(conv_warnings)),
        )

        # Build LIME explainer ONCE on the original encoded training split (fixed training-mean reference)
        lime_init_seed = lib.derive_seed(split_seed, dataset_id, lib.FAMILY_IDS[family], 99)
        lime_exp = lib.build_lime_explainer(X_train, feature_names, cfg, seed=lime_init_seed)

        arrays: dict[str, np.ndarray] = {
            "test_auc": test_aucs,
            "within_tolerance": within_tol,
            "convergence_warning": conv_warnings,
            "pred_proba": pred_proba,
            "y_explain": y_explain,
            "explained_orig_indices": prep["explained_orig_indices"],
            "model_seeds": np.asarray(model_seeds, dtype=np.int64),
            "bootstrap_seeds": np.asarray(boot_seeds, dtype=np.int64),
        }

        used_explainer_calls: list[dict[str, Any]] = []
        timings: dict[str, float] = {"fit_seconds": round(fit_seconds_total, 4)}
        semantics_check: dict[str, Any] = {}

        # 1. Exact interventional TreeSHAP (RF, XGB) across full S_eff x R grid
        if family in ("rf", "xgb"):
            ts_arr = np.zeros((S_eff, R, 1, n_inst, p), dtype=np.float64)
            ts_sec = 0.0
            for s in range(S_eff):
                for r in range(R):
                    vals, dt = lib.explain_treeshap(models[s][r], family, background, X_explain)
                    ts_arr[s, r, 0] = vals
                    ts_sec += dt
            arrays["attributions_treeshap"] = ts_arr
            timings["treeshap_seconds"] = round(ts_sec, 4)
            log.info("TreeSHAP complete for %d models in %.2fs", S_eff * R, ts_sec)

            # Semantics parity check (cell 0,0): KernelSHAP at large budget vs exact TreeSHAP
            if params["run_semantics_check"]:
                chk_ns = int(params["semantics_check_nsamples"])
                ks_chk = np.zeros((n_inst, p), dtype=np.float64)
                chk_sec = 0.0
                for i in range(n_inst):
                    c_seed = lib.explainer_seed_for(
                        split_seed, dataset_id, family, 0, 0, "kernelshap", 99, chk_ns, i
                    )
                    used_explainer_calls.append(
                        {"s": 0, "r": 0, "explainer": "kernelshap", "repeat": 99, "instance": i, "seed": c_seed}
                    )
                    phi, dt = lib.explain_kernelshap_one(
                        models[0][0], family, background, X_explain[i], chk_ns, c_seed, l1_reg=False
                    )
                    ks_chk[i] = phi
                    chk_sec += dt
                ref_ts = ts_arr[0, 0, 0]
                max_abs = float(np.max(np.abs(ks_chk - ref_ts)))
                nmae = float(np.sum(np.abs(ks_chk - ref_ts)) / (np.sum(np.abs(ref_ts)) + 1e-12))
                spears = [lib.spearman_corr(ks_chk[i], ref_ts[i]) for i in range(n_inst)]
                semantics_check = {
                    "output_space": sem.output_space_for(family).value,
                    "nsamples": chk_ns,
                    "max_abs_diff": round(max_abs, 6),
                    "nmae": round(nmae, 6),
                    "median_spearman": round(float(np.median(spears)), 6),
                    "wall_seconds": round(chk_sec, 4),
                }
                timings["semantics_check_seconds"] = round(chk_sec, 4)
                log.info("semantics check %s: %s", family, semantics_check)

        # 2. Pilot budget sweep (cell 0,0 across all candidate budgets) OR smoke/full grid explanations
        if params["run_budget_sweep"]:
            ks_grid = params["kernelshap_budget_grid"]
            lm_grid = params["lime_budget_grid"]
            ks_sweep_timings: dict[str, float] = {}
            for ns in ks_grid:
                arr = np.zeros((1, 1, J_ks, n_inst, p), dtype=np.float64)
                dt_sum = 0.0
                for j in range(J_ks):
                    for i in range(n_inst):
                        c_seed = lib.explainer_seed_for(
                            split_seed, dataset_id, family, 0, 0, "kernelshap", j, ns, i
                        )
                        used_explainer_calls.append(
                            {"s": 0, "r": 0, "explainer": "kernelshap", "repeat": j, "instance": i, "seed": c_seed}
                        )
                        phi, dt = lib.explain_kernelshap_one(
                            models[0][0], family, background, X_explain[i], ns, c_seed, l1_reg=False
                        )
                        arr[0, 0, j, i] = phi
                        dt_sum += dt
                arrays[f"pilot_kernelshap_b{ns}"] = arr
                ks_sweep_timings[str(ns)] = round(dt_sum, 4)
                log.info("pilot kernelshap budget=%d complete in %.2fs", ns, dt_sum)

            lm_sweep_timings: dict[str, float] = {}
            for ns in lm_grid:
                arr = np.zeros((1, 1, J_lm, n_inst, p), dtype=np.float64)
                dt_sum = 0.0
                for j in range(J_lm):
                    for i in range(n_inst):
                        c_seed = lib.explainer_seed_for(
                            split_seed, dataset_id, family, 0, 0, "lime", j, ns, i
                        )
                        used_explainer_calls.append(
                            {"s": 0, "r": 0, "explainer": "lime", "repeat": j, "instance": i, "seed": c_seed}
                        )
                        vec, dt = lib.explain_lime_one_contributions(
                            models[0][0], lime_exp, X_explain[i], ns, c_seed
                        )
                        arr[0, 0, j, i] = vec
                        dt_sum += dt
                arrays[f"pilot_lime_b{ns}"] = arr
                lm_sweep_timings[str(ns)] = round(dt_sum, 4)
                log.info("pilot lime budget=%d complete in %.2fs", ns, dt_sum)

            timings["pilot_kernelshap_seconds_by_budget"] = ks_sweep_timings
            timings["pilot_lime_seconds_by_budget"] = lm_sweep_timings
        else:
            ks_ns = int(params["kernelshap_nsamples"])
            lm_ns = int(params["lime_num_samples"])
            ks_arr = np.zeros((S_eff, R, J_ks, n_inst, p), dtype=np.float64)
            lm_arr = np.zeros((S_eff, R, J_lm, n_inst, p), dtype=np.float64)
            ks_sec = 0.0
            lm_sec = 0.0

            for s in range(S_eff):
                for r in range(R):
                    m = models[s][r]
                    for j in range(J_ks):
                        for i in range(n_inst):
                            c_seed = lib.explainer_seed_for(
                                split_seed, dataset_id, family, s, r, "kernelshap", j, ks_ns, i
                            )
                            used_explainer_calls.append(
                                {"s": s, "r": r, "explainer": "kernelshap", "repeat": j, "instance": i, "seed": c_seed}
                            )
                            phi, dt = lib.explain_kernelshap_one(
                                m, family, background, X_explain[i], ks_ns, c_seed, l1_reg=False
                            )
                            ks_arr[s, r, j, i] = phi
                            ks_sec += dt
                    for j in range(J_lm):
                        for i in range(n_inst):
                            c_seed = lib.explainer_seed_for(
                                split_seed, dataset_id, family, s, r, "lime", j, lm_ns, i
                            )
                            used_explainer_calls.append(
                                {"s": s, "r": r, "explainer": "lime", "repeat": j, "instance": i, "seed": c_seed}
                            )
                            vec, dt = lib.explain_lime_one_contributions(
                                m, lime_exp, X_explain[i], lm_ns, c_seed
                            )
                            lm_arr[s, r, j, i] = vec
                            lm_sec += dt

            arrays["attributions_kernelshap"] = ks_arr
            arrays["attributions_lime"] = lm_arr
            timings["kernelshap_seconds"] = round(ks_sec, 4)
            timings["lime_seconds"] = round(lm_sec, 4)
            log.info("KernelSHAP (%.2fs) and LIME (%.2fs) complete", ks_sec, lm_sec)

        # Invariant check (Deviation 1, PI-approved 2026-12-29):
        # unique per (explainer, instance) across (s, r, repeat); cross-group coincidences logged.
        seed_coincidences = check_explainer_seed_uniqueness(
            used_explainer_calls, f"{dataset_key}/{family}"
        )
        used_explainer_seeds = [int(c["seed"]) for c in used_explainer_calls]
        seed_digest = hashlib.sha256(
            ",".join(str(x) for x in used_explainer_seeds).encode("utf-8")
        ).hexdigest()

        total_wall = round(time.monotonic() - t_start, 4)
        timings["total_wall_seconds"] = total_wall

        meta = {
            "stage": stage,
            "dataset": dataset_key,
            "openml_id": dataset_id,
            "family": family,
            "output_space": sem.output_space_for(family).value,
            "split_seed": split_seed,
            "n_train": int(len(X_train)),
            "n_test": int(len(X_test)),
            "n_instances": int(n_inst),
            "background_size": int(len(background)),
            "encoded_p": int(p),
            "top_k": int(k_val),
            "grid_S_eff": int(S_eff),
            "grid_R": int(R),
            "kernelshap_repeats": int(J_ks),
            "lime_repeats": int(J_lm),
            "kernelshap_l1_reg": False,
            "kernelshap_nsamples": params.get("kernelshap_nsamples"),
            "lime_num_samples": params.get("lime_num_samples"),
            "pilot_kernelshap_budget_grid": params.get("kernelshap_budget_grid"),
            "pilot_lime_budget_grid": params.get("lime_budget_grid"),
            "median_test_auc": round(median_auc, 6),
            "auc_spread": round(auc_spread, 6),
            "n_within_tolerance": int(np.sum(within_tol)),
            "n_models": int(S_eff * R),
            "n_convergence_warnings": int(np.sum(conv_warnings)),
            "collinearity": prep["collinearity"],
            "semantics_check": semantics_check,
            "n_explainer_seeds": len(used_explainer_seeds),
            "explainer_seeds_unique": True,
            "explainer_seed_coincidences": seed_coincidences,
            "explainer_seeds_sha256": seed_digest,
            "timings": timings,
            "host": host_id(),
            "commit": commit,
            "versions": library_versions(),
            "completed_utc": now_utc(),
        }

        # Atomic writes: npz -> meta.json -> shard.done
        npz_tmp = sdir / "shard.tmp.npz"
        npz_final = sdir / "shard.npz"
        np.savez_compressed(npz_tmp, **arrays)
        npz_tmp.replace(npz_final)

        meta_tmp = sdir / "meta.tmp.json"
        meta_final = sdir / "meta.json"
        meta_tmp.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        meta_tmp.replace(meta_final)

        done_tmp = sdir / "shard.tmp.done"
        done_final = sdir / "shard.done"
        done_tmp.write_text(
            json.dumps({"completed_utc": meta["completed_utc"], "total_wall_seconds": total_wall}, indent=2),
            encoding="utf-8",
        )
        done_tmp.replace(done_final)
        log.info("DONE %s/%s/%s in %.2fs", stage, dataset_key, family, total_wall)
        return meta
    except Exception as exc:
        tb = traceback.format_exc()
        log.error("FAILED %s/%s/%s: %s\n%s", stage, dataset_key, family, exc, tb)
        failed_flag.write_text(
            json.dumps({"failed_utc": now_utc(), "error": str(exc), "traceback": tb}, indent=2),
            encoding="utf-8",
        )
        raise


def write_heartbeat(base_dir: Path, stage: str, total: int, done: int, failed: int, commit: str) -> None:
    hb = {
        "stage": stage,
        "updated_utc": now_utc(),
        "host": host_id(),
        "commit": commit,
        "shards_total": total,
        "shards_done": done,
        "shards_failed": failed,
    }
    p = base_dir / f"heartbeat_{stage}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(hb, indent=2), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Paper I (RI-002 / G3) sharded experiment runner.")
    parser.add_argument("--stage", choices=STAGES, required=True)
    parser.add_argument("--datasets", nargs="*", default=None)
    parser.add_argument("--families", nargs="*", default=None)
    parser.add_argument("--jobs", type=int, default=None, help="Worker processes (default: 1 for smoke, 7 for pilot/full).")
    parser.add_argument("--work-dir", type=Path, default=None)
    parser.add_argument("--kernelshap-nsamples", type=int, default=None)
    parser.add_argument("--lime-num-samples", type=int, default=None)
    parser.add_argument("--list", action="store_true", help="List shards and exit.")
    parser.add_argument("--force", action="store_true", help="Re-run completed shards.")
    args = parser.parse_args(argv)

    cfg = lib.load_config()
    jobs = int(args.jobs) if args.jobs is not None else (1 if args.stage == "smoke" else int(cfg["run"].get("workers", 7)))
    base_dir = resolve_work_dir(cfg, args.work_dir)
    shards = build_shards(
        args.stage, cfg, datasets_filter=args.datasets, families_filter=args.families
    )
    if args.list:
        for sh in shards:
            print(f"{sh['stage']:5s} {sh['dataset']:18s} {sh['family']:4s} {shard_state(sh, base_dir)}")
        print(f"Total: {len(shards)} shards")
        return 0

    # Validate stage parameters before launching workers
    _stage_params(
        args.stage, cfg, ks_override=args.kernelshap_nsamples, lime_override=args.lime_num_samples
    )

    todo = [sh for sh in shards if args.force or shard_state(sh, base_dir) != "done"]
    commit = git_commit()
    done_count = len(shards) - len(todo)
    failed_count = 0
    write_heartbeat(base_dir, args.stage, len(shards), done_count, failed_count, commit)
    print(
        f"[paper_i_run] stage={args.stage} total={len(shards)} todo={len(todo)} "
        f"jobs={jobs} commit={commit} host={host_id()}",
        flush=True,
    )

    t0 = time.monotonic()
    if jobs <= 1:
        for sh in todo:
            try:
                meta = execute_shard(
                    sh,
                    cfg,
                    base_dir,
                    commit,
                    ks_override=args.kernelshap_nsamples,
                    lime_override=args.lime_num_samples,
                )
                done_count += 1
                print(
                    f"  DONE {sh['dataset']:16s} {sh['family']:4s} "
                    f"auc={meta['median_test_auc']:.4f} spread={meta['auc_spread']:.4f} "
                    f"wall={meta['timings']['total_wall_seconds']:.2f}s",
                    flush=True,
                )
            except Exception as exc:
                failed_count += 1
                print(f"  FAIL {sh['dataset']:16s} {sh['family']:4s}: {exc}", flush=True)
            write_heartbeat(base_dir, args.stage, len(shards), done_count, failed_count, commit)
    else:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            pending = {
                pool.submit(
                    execute_shard,
                    sh,
                    cfg,
                    base_dir,
                    commit,
                    ks_override=args.kernelshap_nsamples,
                    lime_override=args.lime_num_samples,
                ): sh
                for sh in todo
            }
            while pending:
                finished, _ = wait(pending, return_when=FIRST_COMPLETED)
                for fut in finished:
                    sh = pending.pop(fut)
                    try:
                        meta = fut.result()
                        done_count += 1
                        print(
                            f"  DONE {sh['dataset']:16s} {sh['family']:4s} "
                            f"auc={meta['median_test_auc']:.4f} spread={meta['auc_spread']:.4f} "
                            f"wall={meta['timings']['total_wall_seconds']:.2f}s",
                            flush=True,
                        )
                    except Exception as exc:
                        failed_count += 1
                        print(f"  FAIL {sh['dataset']:16s} {sh['family']:4s}: {exc}", flush=True)
                    write_heartbeat(base_dir, args.stage, len(shards), done_count, failed_count, commit)

    elapsed = time.monotonic() - t0
    print(
        f"[paper_i_run] finished stage={args.stage} done={done_count}/{len(shards)} "
        f"failed={failed_count} elapsed={elapsed:.2f}s",
        flush=True,
    )
    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
