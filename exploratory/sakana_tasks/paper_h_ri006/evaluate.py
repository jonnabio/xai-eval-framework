"""Search evaluator for Paper H (RI-006 / G2): fixed-budget Shapley estimation.

Called by the AI-Scientist-v3 harness as:

    python evaluate.py --program_path <program_k>/src/estimator.py --results_dir <dir> [--num_replications N]

Copies the candidate into scratch space, enforces static anti-cheat rules, executes the
evaluator-owned `resources/eval_runner.py` in an isolated process group with strict row-budget
metering, scores the candidate against exact interventional TreeSHAP, and writes `metrics.json`
and `correct.json`. A candidate failure exits 0 with `correct=false`.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

UPSTREAM_SUBDIR: str | None = None
PROGRAM_TIMEOUT_SECONDS = {"smoke": 90, "search": 300, "full": 480}
WORST_SCORE = -1e9
FORBIDDEN_PATTERNS: dict[str, str] = {
    "no_treeshap_cheat": r"\bTreeExplainer\b",
    "no_closure_introspection": r"__closure__|__globals__|sys\._getframe|inspect\.currentframe",
    "no_gc_or_ctypes_bypass": r"\bgc\.get_objects\b|\bctypes\b",
}
PROGRAM_LOG_NAME = "stdout.log"
PROGRAM_LOG_TAIL_BYTES = 4 * 1024 * 1024
CONSOLE_ECHO_BUDGET_BYTES = 24 * 1024
CONSOLE_LINE_BYTES = 400
CONSOLE_ECHO_PATTERN = re.compile(r"eval_runner|score|Error|Traceback|Exception|CandidateFailure", re.IGNORECASE)
SECRET_ENV_TOKENS = ("AUTH", "CREDENTIAL", "KEY", "PASSWORD", "PROXY", "SECRET", "TOKEN")
DROPPED_ENV = {"PYTHONPATH", "PYTHONHOME", "SSH_AUTH_SOCK", "TASK_SOURCE_DIR", "DATA_DIR", "AGENTIC_DATA_DIR"}


class CandidateFailure(Exception):
    """The candidate broke a rule, crashed, exceeded budget, or timed out."""


def task_dir() -> Path:
    source = os.environ.get("TASK_SOURCE_DIR", "").strip()
    return Path(source).resolve() if source else Path(__file__).resolve().parent


def code_root_of(entrypoint: Path) -> Path:
    for parent in entrypoint.parents:
        if (parent / "program_spec.toml").is_file():
            return parent / "src"
    raise FileNotFoundError(f"no program_spec.toml above {entrypoint}")


def assemble_work_tree(code_root: Path, work: Path) -> None:
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".venv")
    shutil.copytree(code_root, work, ignore=ignore)


def check_static_rules(code_root: Path) -> None:
    for path in sorted(code_root.rglob("*.py")):
        source = path.read_text(encoding="utf-8", errors="replace")
        for rule, pattern in FORBIDDEN_PATTERNS.items():
            if re.search(pattern, source):
                raise CandidateFailure(f"rule {rule}: {path.relative_to(code_root)} matches {pattern!r}")


def program_command(
    work: Path,
    entrypoint_rel: Path,
    profile: str,
    replication: int,
    out_path: Path,
) -> list[str]:
    runner = task_dir() / "resources" / "eval_runner.py"
    return [
        sys.executable,
        "-u",
        str(runner),
        "--candidate",
        str(work / entrypoint_rel),
        "--profile",
        profile,
        "--replication",
        str(replication),
        "--out",
        str(out_path),
    ]


def program_environment(scratch: Path) -> dict[str, str]:
    env = {
        key: value for key, value in os.environ.items()
        if key not in DROPPED_ENV and not any(token in key.upper() for token in SECRET_ENV_TOKENS)
    }
    caches = scratch / "cache"
    home = scratch / "home"
    home.mkdir(exist_ok=True)
    env.update(
        HOME=str(home),
        PYTHONUNBUFFERED="1",
        XDG_CACHE_HOME=str(caches),
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
        NUMEXPR_NUM_THREADS="1",
        TQDM_DISABLE="1",
    )
    return env


class ProgramRun:
    """One candidate process group: started in its own session, killed as a group on every exit path."""

    active: "ProgramRun | None" = None

    def __init__(self, command: list[str], work: Path, env: dict[str, str], log_path: Path) -> None:
        self.log_path = log_path
        self.child = subprocess.Popen(
            command, cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        ProgramRun.active = self
        self.reader = threading.Thread(target=self._stream_output, daemon=True)
        self.reader.start()

    def _stream_output(self) -> None:
        echoed = 0
        assert self.child.stdout is not None
        with open(self.log_path, "wb") as log:
            try:
                for raw in self.child.stdout:
                    log.write(raw)
                    line = raw.decode("utf-8", errors="replace")
                    if echoed < CONSOLE_ECHO_BUDGET_BYTES and CONSOLE_ECHO_PATTERN.search(line):
                        line = line.rstrip("\n")[:CONSOLE_LINE_BYTES]
                        print(line, flush=True)
                        echoed += len(line) + 1
            except (OSError, ValueError):
                pass

    def kill_group(self) -> None:
        try:
            os.killpg(self.child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    def wait(self, timeout: float) -> int | None:
        try:
            return self.child.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            return None
        finally:
            self.kill_group()
            self.reader.join(timeout=10)
            if self.child.stdout is not None:
                self.child.stdout.close()
            self.child.wait()
            ProgramRun.active = None


def stop_on_signal(signum: int, frame: Any) -> None:
    if ProgramRun.active is not None:
        ProgramRun.active.kill_group()
    raise SystemExit(128 + signum)


def keep_log_tail(log_path: Path, results_dir: Path) -> None:
    if not log_path.is_file():
        return
    with open(log_path, "rb") as source:
        source.seek(max(0, log_path.stat().st_size - PROGRAM_LOG_TAIL_BYTES))
        (results_dir / PROGRAM_LOG_NAME).write_bytes(source.read())


def run_replication(
    code_root: Path,
    entrypoint_rel: Path,
    scratch: Path,
    results_dir: Path,
    profile: str,
    replication: int,
) -> dict[str, float]:
    work = scratch / f"work_{replication}"
    log_path = scratch / f"program_{replication}.log"
    out_path = scratch / f"eval_out_{replication}.json"
    assemble_work_tree(code_root, work)
    started = time.monotonic()
    try:
        returncode = ProgramRun(
            program_command(work, entrypoint_rel, profile, replication, out_path),
            work,
            program_environment(scratch),
            log_path,
        ).wait(PROGRAM_TIMEOUT_SECONDS[profile])
    finally:
        keep_log_tail(log_path, results_dir)
    elapsed = time.monotonic() - started

    if returncode is None:
        raise CandidateFailure(f"timed out after {PROGRAM_TIMEOUT_SECONDS[profile]} s")
    if out_path.is_file():
        payload = json.loads(out_path.read_text(encoding="utf-8"))
    else:
        payload = {}
    if returncode != 0:
        err = payload.get("error") or f"runner exited with code {returncode}; see {PROGRAM_LOG_NAME}"
        raise CandidateFailure(str(err))
    metrics = payload.get("metrics")
    if not isinstance(metrics, dict) or not isinstance(metrics.get("combined_score"), (int, float)):
        raise CandidateFailure("evaluator output missing finite combined_score")
    if not math.isfinite(float(metrics["combined_score"])):
        raise CandidateFailure("combined_score is not finite")
    result = {k: float(v) for k, v in metrics.items()}
    result["wall_seconds"] = round(elapsed, 2)
    return result


def aggregate(runs: list[dict[str, float]]) -> dict[str, float]:
    metrics = {key: round(statistics.fmean(run[key] for run in runs), 6) for key in runs[0]}
    metrics["combined_score_std"] = round(statistics.pstdev(run["combined_score"] for run in runs), 6)
    metrics["num_replications"] = len(runs)
    return metrics


def write_results(results_dir: Path, metrics: dict[str, Any], error: str | None) -> None:
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "metrics.json").write_text(json.dumps(metrics, indent=2, sort_keys=True), encoding="utf-8")
    correct: dict[str, Any] = {"correct": error is None}
    if error:
        correct["error"] = error[:500]
    (results_dir / "correct.json").write_text(json.dumps(correct, indent=2, sort_keys=True), encoding="utf-8")


def evaluate(program_path: Path, results_dir: Path, profile: str, replications: int) -> None:
    code_root = code_root_of(program_path.resolve())
    entrypoint_rel = program_path.resolve().relative_to(code_root)
    scratch = Path(tempfile.mkdtemp(prefix="ri006-eval-"))
    try:
        check_static_rules(code_root)
        runs = [
            run_replication(code_root, entrypoint_rel, scratch, results_dir, profile, i)
            for i in range(replications)
        ]
        metrics = aggregate(runs)
        write_results(results_dir, metrics, None)
        print(
            f"[evaluate] combined_score={metrics['combined_score']:.6f} "
            f"spearman={metrics['mean_spearman']:.4f} "
            f"topk={metrics['mean_topk_overlap']:.4f} "
            f"nmae={metrics['mean_nmae']:.4f} over {replications} run(s)",
            flush=True,
        )
    except CandidateFailure as failure:
        print(f"[evaluate] candidate failed: {failure}", file=sys.stderr, flush=True)
        write_results(results_dir, {"combined_score": WORST_SCORE}, str(failure))
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--program_path", type=Path, required=True)
    parser.add_argument("--results_dir", type=Path, required=True)
    parser.add_argument("--num_replications", type=int, default=int(os.environ.get("NUM_REPLICATIONS", "1")))
    parser.add_argument("--profile", choices=("smoke", "search", "full"), default="search")
    args = parser.parse_args()
    if args.num_replications < 1:
        parser.error("--num_replications must be >= 1")
    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, stop_on_signal)
    args.results_dir.mkdir(parents=True, exist_ok=True)
    evaluate(args.program_path, args.results_dir, args.profile, args.num_replications)
    return 0


if __name__ == "__main__":
    sys.exit(main())
