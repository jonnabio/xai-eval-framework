#!/usr/bin/env python3
"""Paper H (RI-006 / G2): resumable shard runner for KernelSHAP and LIME budget sweeps.

Usage:
    python scripts/paper_h_run.py --stage smoke [--jobs 1]
    python scripts/paper_h_run.py --stage pilot [--jobs 2]
    python scripts/paper_h_run.py --stage full  [--jobs 4] [--explainer all|shap|lime]
    python scripts/paper_h_run.py --stage full --list

Each shard is one `dataset x model x seed` written atomically to:
    <work_dir>/<stage>/<dataset>/<model>/seed_<seed>.jsonl.gz
followed by `<shard>.done` (JSON summary). Completed shards are never recomputed.
A shard that raises writes `<shard>.failed` and retries on the next launch.
"""
from __future__ import annotations

import os
import sys

# Enforce single-threaded BLAS/OpenMP per worker before importing numpy/sklearn/xgb.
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
import gzip  # noqa: E402
import json  # noqa: E402
import logging  # noqa: E402
import platform  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Any  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_h_lib as lib  # noqa: E402

STAGES = ("smoke", "pilot", "full")
EXPLAINER_CHOICES = ("all", "shap", "lime")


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


def resolve_work_dir(cfg: dict[str, Any], override: Path | None = None) -> Path:
    return override.resolve() if override is not None else (lib.ROOT / cfg["run"]["work_dir"])


def build_shards(stage: str, cfg: dict[str, Any]) -> list[dict[str, Any]]:
    model_list = cfg["model_names"]
    if stage == "smoke":
        return [
            {"stage": stage, "dataset": "breast_cancer_smoke", "model": m, "seed": cfg["seeds"][0]}
            for m in model_list
        ]
    if stage == "pilot":
        return [
            {"stage": stage, "dataset": d, "model": m, "seed": cfg["seeds"][0]}
            for d in cfg["run"]["pilot_datasets"]
            for m in model_list
        ]
    if stage == "full":
        return [
            {"stage": stage, "dataset": d["key"], "model": m, "seed": s}
            for s in cfg["seeds"]
            for d in cfg["dataset"]
            for m in model_list
        ]
    raise KeyError(f"unknown stage: {stage!r}")


def shard_rel(sh: dict[str, Any]) -> str:
    return f"{sh['dataset']}/{sh['model']}/seed_{sh['seed']}"


def shard_path(sh: dict[str, Any], base_dir: Path, suffix: str) -> Path:
    return base_dir / sh["stage"] / f"{shard_rel(sh)}{suffix}"


def shard_state(sh: dict[str, Any], base_dir: Path) -> str:
    if shard_path(sh, base_dir, ".done").exists():
        return "done"
    if shard_path(sh, base_dir, ".failed").exists():
        return "failed"
    return "todo"


def _make_logger(sh: dict[str, Any], base_dir: Path) -> logging.Logger:
    log_path = base_dir / "logs" / sh["stage"] / f"{shard_rel(sh)}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log = logging.getLogger(f"paper_h.{sh['stage']}.{shard_rel(sh)}")
    log.handlers.clear()
    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)
    log.propagate = False
    return log


def _stage_grids(stage: str, cfg: dict[str, Any]) -> dict[str, Any]:
    if stage == "smoke":
        return {
            "n_instances": int(cfg["run"]["smoke_instances"]),
            "shap_nsamples": [16, 64, 256],
            "shap_backgrounds": [10, 50],
            "shap_repeats": 2,
            "lime_samples": [50, 250, 1000],
            "lime_ref_samples": 4000,
            "lime_ref_repeats": 2,
            "lime_repeats": 2,
        }
    return {
        "n_instances": int(cfg["run"]["pilot_instances"] if stage == "pilot" else cfg["n_instances"]),
        "shap_nsamples": [int(x) for x in cfg["budgets"]["shap"]["nsamples"]],
        "shap_backgrounds": [int(x) for x in cfg["budgets"]["shap"]["background_sizes"]],
        "shap_repeats": int(cfg["budgets"]["shap"]["stability_repeats"]),
        "lime_samples": [int(x) for x in cfg["budgets"]["lime"]["num_samples"]],
        "lime_ref_samples": int(cfg["budgets"]["lime"]["reference_num_samples"]),
        "lime_ref_repeats": int(cfg["budgets"]["lime"]["reference_repeats"]),
        "lime_repeats": int(cfg["budgets"]["lime"]["stability_repeats"]),
    }


def compute_shard_rows(
    sh: dict[str, Any],
    cfg: dict[str, Any],
    explainer_mode: str,
    commit: str,
    log: logging.Logger,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    grids = _stage_grids(sh["stage"], cfg)
    top_ks = tuple(int(k) for k in cfg["measures"]["top_k"])
    eps = float(cfg["measures"]["zero_tolerance"])

    prep = lib.prepare_split_and_model(
        sh["dataset"], sh["model"], int(sh["seed"]), cfg, n_instances=grids["n_instances"]
    )
    X_train = prep["X_train"]
    y_train = prep["y_train"]
    X_explain = prep["X_explain"]
    orig_indices = prep["explained_orig_indices"]
    model = prep["model"]
    n_inst, n_feat = X_explain.shape
    log.info(
        "prepared %s/%s/seed_%d: train=%d test=%d explain=%d features=%d auc=%.4f",
        sh["dataset"], sh["model"], sh["seed"], len(X_train), len(prep["X_test"]),
        n_inst, n_feat, prep["test_auc"],
    )

    stamp = {
        "stage": sh["stage"],
        "dataset": sh["dataset"],
        "model": sh["model"],
        "seed": int(sh["seed"]),
        "n_features": int(n_feat),
        "test_auc": round(float(prep["test_auc"]), 6),
        "host": host_id(),
        "commit": commit,
    }
    l1_reg = lib.kernelshap_l1_reg(cfg)
    if explainer_mode in ("all", "shap"):
        stamp["kernelshap_l1_reg"] = str(l1_reg)
    rows: list[dict[str, Any]] = []

    if explainer_mode in ("all", "shap"):
        bg_sizes = sorted(grids["shap_backgrounds"])
        max_bg = bg_sizes[-1]
        bg_map: dict[int, np.ndarray] = {}
        exact_map: dict[int, np.ndarray] = {}
        exact_times: dict[int, float] = {}

        for bg_k in bg_sizes:
            bg_mat = lib.stratified_background(X_train, y_train, bg_k, seed=int(sh["seed"]) + bg_k)
            exact_vals, exact_s = lib.exact_interventional_treeshap(model, bg_mat, X_explain)
            bg_map[bg_k] = bg_mat
            exact_map[bg_k] = exact_vals
            exact_times[bg_k] = exact_s
            log.info("exact TreeSHAP bg=%d (effective=%d) in %.2fs", bg_k, len(bg_mat), exact_s)

        exact_ref_max = exact_map[max_bg]
        output_space = lib.shap_output_space(model)
        fx_all = lib.shap_target_values(model, X_explain)
        for bg_k in bg_sizes:
            bg_mat = bg_map[bg_k]
            exact_k = exact_map[bg_k]
            base_k = float(np.mean(lib.shap_target_values(model, bg_mat)))

            for ns in grids["shap_nsamples"]:
                for inst_pos in range(n_inst):
                    x_i = X_explain[inst_pos]
                    rep_vecs: list[np.ndarray] = []
                    rep_times: list[float] = []
                    rep_rows: list[int] = []
                    for r in range(grids["shap_repeats"]):
                        call_seed = int(sh["seed"]) * 100000 + bg_k * 1000 + ns * 10 + inst_pos * 7 + r
                        phi, wall_s, m_rows = lib.explain_kernelshap_one(
                            model, bg_mat, x_i, ns, call_seed, l1_reg=l1_reg
                        )
                        rep_vecs.append(phi)
                        rep_times.append(wall_s)
                        rep_rows.append(m_rows)

                    phi0 = rep_vecs[0]
                    metrics_k = lib.compare_against_reference(
                        phi0,
                        exact_k[inst_pos],
                        explainer_name="kernelshap",
                        reference_name="exact_treeshap_interventional",
                        top_ks=top_ks,
                        eps=eps,
                    )
                    metrics_max = lib.compare_against_reference(
                        phi0,
                        exact_ref_max[inst_pos],
                        explainer_name="kernelshap",
                        reference_name="exact_treeshap_interventional",
                        top_ks=top_ks,
                        eps=eps,
                    )
                    eff_err = abs(float(np.sum(phi0)) - (float(fx_all[inst_pos]) - base_k))
                    row = {
                        **stamp,
                        "explainer": "kernelshap",
                        "reference": "exact_treeshap_interventional",
                        "output_space": output_space,
                        "instance_pos": int(inst_pos),
                        "instance_orig_idx": int(orig_indices[inst_pos]),
                        "background_size": int(bg_k),
                        "background_effective": int(len(bg_mat)),
                        "budget": int(ns),
                        "spearman_bg_k": round(metrics_k["spearman"], 6),
                        "nmae_bg_k": round(metrics_k["nmae"], 6),
                        "top3_jaccard_bg_k": round(metrics_k["top3_jaccard"], 6),
                        "top5_jaccard_bg_k": round(metrics_k["top5_jaccard"], 6),
                        "spearman_ref": round(metrics_max["spearman"], 6),
                        "nmae_ref": round(metrics_max["nmae"], 6),
                        "top3_jaccard_ref": round(metrics_max["top3_jaccard"], 6),
                        "top5_jaccard_ref": round(metrics_max["top5_jaccard"], 6),
                        "efficiency_error": round(eff_err, 6),
                        "repeat_stability": round(lib.pairwise_repeat_stability(rep_vecs), 6),
                        "wall_seconds": round(float(np.mean(rep_times)), 6),
                        "model_rows": int(round(float(np.mean(rep_rows)))),
                        "treeshap_ref_seconds_per_inst": round(exact_times[bg_k] / max(n_inst, 1), 6),
                    }
                    rows.append(row)
                log.info("completed kernelshap bg=%d nsamples=%d (%d inst)", bg_k, ns, n_inst)

    if explainer_mode in ("all", "lime"):
        lime_exp = lib.build_lime_explainer(X_train, prep["feature_names"], cfg, seed=int(sh["seed"]))
        # Compute high-budget LIME reference per instance
        lime_refs: list[np.ndarray] = []
        ref_times: list[float] = []
        for inst_pos in range(n_inst):
            x_i = X_explain[inst_pos]
            r_vecs = []
            t_sum = 0.0
            for rr in range(grids["lime_ref_repeats"]):
                r_seed = int(sh["seed"]) * 100000 + 99000 + inst_pos * 13 + rr
                vec, w_s, _ = lib.explain_lime_one(model, lime_exp, x_i, grids["lime_ref_samples"], r_seed)
                r_vecs.append(vec)
                t_sum += w_s
            lime_refs.append(np.mean(r_vecs, axis=0))
            ref_times.append(t_sum / max(grids["lime_ref_repeats"], 1))
        log.info(
            "computed LIME high-budget reference (%d samples x %d repeats) for %d inst",
            grids["lime_ref_samples"], grids["lime_ref_repeats"], n_inst,
        )

        for ns in grids["lime_samples"]:
            for inst_pos in range(n_inst):
                x_i = X_explain[inst_pos]
                rep_vecs = []
                rep_times = []
                rep_rows = []
                for r in range(grids["lime_repeats"]):
                    call_seed = int(sh["seed"]) * 100000 + 50000 + ns * 3 + inst_pos * 7 + r
                    vec, wall_s, m_rows = lib.explain_lime_one(model, lime_exp, x_i, ns, call_seed)
                    rep_vecs.append(vec)
                    rep_times.append(wall_s)
                    rep_rows.append(m_rows)
                metrics_ref = lib.compare_against_reference(
                    rep_vecs[0],
                    lime_refs[inst_pos],
                    explainer_name="lime",
                    reference_name="lime_high_budget_reference",
                    top_ks=top_ks,
                    eps=eps,
                )
                row = {
                    **stamp,
                    "explainer": "lime",
                    "reference": "lime_high_budget_reference",
                    "output_space": "probability",
                    "instance_pos": int(inst_pos),
                    "instance_orig_idx": int(orig_indices[inst_pos]),
                    "background_size": 0,
                    "background_effective": 0,
                    "budget": int(ns),
                    "spearman_bg_k": round(metrics_ref["spearman"], 6),
                    "nmae_bg_k": round(metrics_ref["nmae"], 6),
                    "top3_jaccard_bg_k": round(metrics_ref["top3_jaccard"], 6),
                    "top5_jaccard_bg_k": round(metrics_ref["top5_jaccard"], 6),
                    "spearman_ref": round(metrics_ref["spearman"], 6),
                    "nmae_ref": round(metrics_ref["nmae"], 6),
                    "top3_jaccard_ref": round(metrics_ref["top3_jaccard"], 6),
                    "top5_jaccard_ref": round(metrics_ref["top5_jaccard"], 6),
                    "efficiency_error": float("nan"),
                    "repeat_stability": round(lib.pairwise_repeat_stability(rep_vecs), 6),
                    "wall_seconds": round(float(np.mean(rep_times)), 6),
                    "model_rows": int(round(float(np.mean(rep_rows)))),
                    "treeshap_ref_seconds_per_inst": round(ref_times[inst_pos], 6),
                }
                rows.append(row)
            log.info("completed lime num_samples=%d (%d inst)", ns, n_inst)

    meta_summary = {
        "dataset": sh["dataset"],
        "model": sh["model"],
        "seed": int(sh["seed"]),
        "n_instances": int(n_inst),
        "n_features": int(n_feat),
        "test_auc": round(float(prep["test_auc"]), 6),
        "n_rows": len(rows),
        "explainer_mode": explainer_mode,
        "kernelshap_l1_reg": str(l1_reg),
        "commit": commit,
        "host": host_id(),
    }
    return rows, meta_summary


def execute_shard(
    sh: dict[str, Any],
    cfg: dict[str, Any],
    base_dir: Path,
    explainer_mode: str,
    commit: str,
) -> dict[str, Any]:
    done_p = shard_path(sh, base_dir, ".done")
    fail_p = shard_path(sh, base_dir, ".failed")
    out_p = shard_path(sh, base_dir, ".jsonl.gz")
    tmp_p = shard_path(sh, base_dir, ".jsonl.gz.tmp")
    out_p.parent.mkdir(parents=True, exist_ok=True)
    if fail_p.exists():
        fail_p.unlink()

    log = _make_logger(sh, base_dir)
    t0 = time.monotonic()
    try:
        rows, summary = compute_shard_rows(sh, cfg, explainer_mode, commit, log)
        with gzip.open(tmp_p, "wt", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, sort_keys=True) + "\n")
        tmp_p.replace(out_p)
        summary["elapsed_seconds"] = round(time.monotonic() - t0, 2)
        summary["finished_at"] = now_utc()
        done_p.write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")
        log.info("shard done in %.1fs (%d rows)", summary["elapsed_seconds"], len(rows))
        return {"status": "done", "shard": shard_rel(sh), **summary}
    except Exception as exc:
        if tmp_p.exists():
            tmp_p.unlink(missing_ok=True)
        err_payload = {
            "shard": shard_rel(sh),
            "error": f"{exc.__class__.__name__}: {exc}",
            "traceback": traceback.format_exc(),
            "failed_at": now_utc(),
        }
        fail_p.write_text(json.dumps(err_payload, indent=2), encoding="utf-8")
        log.exception("shard failed")
        return {"status": "failed", **err_payload}


def write_heartbeat(base_dir: Path, stage: str, total: int, done: int, failed: int) -> None:
    hb = base_dir / "heartbeat.json"
    hb.parent.mkdir(parents=True, exist_ok=True)
    hb.write_text(
        json.dumps(
            {
                "stage": stage,
                "updated_at": now_utc(),
                "total": total,
                "done": done,
                "failed": failed,
                "host": host_id(),
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stage", choices=STAGES, required=True)
    parser.add_argument("--explainer", choices=EXPLAINER_CHOICES, default="all")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--list", action="store_true", help="List shards and their completion state.")
    parser.add_argument("--work-dir", type=Path, default=None, help="Override work directory.")
    parser.add_argument("--config", type=Path, default=lib.CONFIG_PATH)
    args = parser.parse_args(argv)

    cfg = lib.load_config(args.config)
    base_dir = resolve_work_dir(cfg, args.work_dir)
    all_shards = build_shards(args.stage, cfg)

    if args.list:
        counts = {"done": 0, "failed": 0, "todo": 0}
        for sh in all_shards:
            st = shard_state(sh, base_dir)
            counts[st] += 1
            print(f"{st:6s}  {shard_rel(sh)}")
        print(f"Summary ({args.stage}): {counts['done']} done, {counts['failed']} failed, {counts['todo']} todo")
        return 0

    pending = [sh for sh in all_shards if shard_state(sh, base_dir) != "done"]
    done_count = len(all_shards) - len(pending)
    failed_count = 0
    commit = git_commit()
    print(f"[paper_h_run] stage={args.stage} explainer={args.explainer} total={len(all_shards)} pending={len(pending)} jobs={args.jobs}")
    write_heartbeat(base_dir, args.stage, len(all_shards), done_count, failed_count)

    if not pending:
        print("[paper_h_run] all shards already completed.")
        return 0

    if args.jobs <= 1:
        for sh in pending:
            res = execute_shard(sh, cfg, base_dir, args.explainer, commit)
            if res["status"] == "done":
                done_count += 1
                print(f"  done   {res['shard']} ({res['n_rows']} rows, {res['elapsed_seconds']}s)")
            else:
                failed_count += 1
                print(f"  FAILED {res['shard']}: {res['error']}", file=sys.stderr)
            write_heartbeat(base_dir, args.stage, len(all_shards), done_count, failed_count)
    else:
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            pending_iter = iter(pending)
            in_flight: dict[Any, dict[str, Any]] = {}
            for _ in range(min(args.jobs, len(pending))):
                sh = next(pending_iter)
                fut = pool.submit(execute_shard, sh, cfg, base_dir, args.explainer, commit)
                in_flight[fut] = sh

            while in_flight:
                finished, _ = wait(in_flight.keys(), timeout=30.0, return_when=FIRST_COMPLETED)
                for fut in finished:
                    in_flight.pop(fut)
                    res = fut.result()
                    if res["status"] == "done":
                        done_count += 1
                        print(f"  done   {res['shard']} ({res['n_rows']} rows, {res['elapsed_seconds']}s)")
                    else:
                        failed_count += 1
                        print(f"  FAILED {res['shard']}: {res['error']}", file=sys.stderr)
                    nxt = next(pending_iter, None)
                    if nxt is not None:
                        nfut = pool.submit(execute_shard, nxt, cfg, base_dir, args.explainer, commit)
                        in_flight[nfut] = nxt
                write_heartbeat(base_dir, args.stage, len(all_shards), done_count, failed_count)

    print(f"[paper_h_run] finished: {done_count}/{len(all_shards)} done, {failed_count} failed")
    return 1 if failed_count else 0


if __name__ == "__main__":
    sys.exit(main())
