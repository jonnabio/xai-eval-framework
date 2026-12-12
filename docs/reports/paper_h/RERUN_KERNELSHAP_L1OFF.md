# Paper H: re-run of the KernelSHAP arm with `l1_reg=False`

> **Host changed on 2026-12-12 (author), before any shard was run.** The re-run is on the host of
> the first run, `JonaAsusROG` (Windows 11, Ryzen 5 4600H, 31 GiB), in this repository's `.venv`
> (Python 3.11.11; shap 0.50.0, xgboost 3.1.2, scikit-learn 1.7.1, numpy 2.2.6), with
> **7 workers**. Reason: the LIME rows were timed on that machine. The pilot and full-run commands
> are those of steps 5 and 6 with `.venv/Scripts/python.exe` and `--jobs 7`; the pilot criteria
> and step 7 are unchanged. Steps 1 to 3 (Linux setup) are not used.
>
> If the Linux host is ever used instead: create the environment with Python 3.11 (3.13 below was
> not the version of this repository's `.venv`), check lime with `uv pip show lime` (a uv
> environment has no pip), use `--jobs 6` (one worker peaks at about 2.5 GiB on
> `amazon_employee`), and claim the lane again before the commit of step 7 (locks expire after 12 h).

**Why**: the first run (commit `acf5a27bc`) used shap's default `l1_reg="num_features(10)"`, which
keeps at most 10 non-zero KernelSHAP attributions. On 14 of 16 datasets that capped every
KernelSHAP result (review `review/DEEP_REVISION_2026-12-12.md`, F01; deviation 7 in
`ANALYSIS_PLAN.md` section 6). The code now passes `l1_reg=False` from
`paper_h_config.toml` (`budgets.shap.l1_reg = false`) and stamps every row with
`kernelshap_l1_reg`.

**What runs**: KernelSHAP only (`--explainer shap`), all 160 shards (16 datasets × 2 models ×
5 seeds), same grids, backgrounds, seeds and exact TreeSHAP references. LIME is not re-run.
Output: `experiments/exp_h/l1off/full/` (the original `experiments/exp_h/full/` is never touched).

**Cost**: the first run spent about 169 of its 173.4 core-hours in KernelSHAP. On the i5-1335U
with 8 workers, expect **about 30–40 hours** of wall time. No API cost.

---

## Paste this into Claude Code on the Linux laptop (or follow it by hand)

You are helping me run a research experiment ("Paper H re-run") on this Linux laptop. Work one
step at a time, show me each step's output, and stop and tell me if anything fails or differs
from what is expected. Do not change code, configuration or package versions. Do not touch the
folder `~/xai-eval-framework` (it is the frozen Paper G run record).

### 1. Keep the machine awake

The Paper G setup already set the lid switch to ignore and turned off suspend. Check:
`grep -E '^HandleLidSwitch' /etc/systemd/logind.conf` (expect `ignore`) and that automatic
suspend is off in Settings → Power. Pause updates for the run:
`sudo systemctl stop unattended-upgrades`. Check free disk: `df -h ~` (2 GB is enough).

### 2. Repository: the documentation clone, on a new branch

```sh
cd ~/Documents/GitHub/xai-eval-framework
git status --short            # must be empty; if not, stop and show me
git fetch --prune origin
git switch paper/h-budget-quality
git pull --ff-only
git log --oneline -3          # the top commit must be "paper-h: KernelSHAP re-run with l1_reg=False ..."
git switch -c paper/h-kernelshap-l1off
```

### 3. Python environment (same pins as the first run)

If `.venv/bin/python` already exists in this folder, skip to the version check.

```sh
uv python install 3.13
uv venv --python 3.13 .venv
uv pip install -r requirements-frozen.txt
```

If a package fails to install, stop and show me the error (some pins may be Windows-only).
Version check, expected `3.13.x 0.50.0 0.2.0.1 3.1.2 1.7.1 2.2.6`:

```sh
.venv/bin/python -c "import sys,shap,lime,xgboost,sklearn,numpy; print(sys.version.split()[0], shap.__version__, lime.__version__, xgboost.__version__, sklearn.__version__, numpy.__version__)"
```

If `lime.__version__` does not exist, use `.venv/bin/python -m pip show lime`; it must be 0.2.0.1.

### 4. Checks

```sh
.venv/bin/python -m pytest tests/analysis/test_paper_h_pipeline.py -q        # expect 10 passed
.venv/bin/python scripts/pubs/check_lane.py claim --owner paper-h-run-host    # expect OK: lane 'paper-h' claimed
.venv/bin/python -c "import sys; sys.path.insert(0,'scripts'); import paper_h_lib as l; print(l.kernelshap_l1_reg(l.load_config()))"   # expect False
```

### 5. Pilot (minutes; proves the change is live)

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python scripts/paper_h_run.py --stage pilot --explainer shap --work-dir experiments/exp_h/l1off --jobs 4
.venv/bin/python - <<'EOF'
import gzip, json, glob, statistics as st
for f in sorted(glob.glob("experiments/exp_h/l1off/pilot/*/*/*.jsonl.gz")):
    rows = [json.loads(l) for l in gzip.open(f, "rt")]
    top = [r for r in rows if r["budget"] == 2048 and r["background_size"] == 100]
    print(f, len(rows), rows[0]["kernelshap_l1_reg"], round(st.mean(r["spearman_bg_k"] for r in top), 3))
EOF
```

Expected: 4 files (phoneme and adult, rf and xgb), each with 320 rows, `kernelshap_l1_reg` =
`False`, phoneme mean Spearman 1.0 and adult mean Spearman **above 0.8** (it was about 0.57–0.61
with the old default). If adult is near 0.6, stop: the change is not active.

### 6. Full run (about 30–40 hours), inside tmux so it survives a closed terminal

```sh
tmux new -s paperh
cd ~/Documents/GitHub/xai-eval-framework
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python scripts/paper_h_run.py --stage full --explainer shap --work-dir experiments/exp_h/l1off --jobs 8 2>&1 | tee -a ~/paper_h_l1off.log
```

Detach with `Ctrl+B` then `D`; reattach with `tmux attach -t paperh`. Progress at any time:

```sh
.venv/bin/python scripts/paper_h_run.py --stage full --work-dir experiments/exp_h/l1off --list | tail -1
sensors | grep -i package    # CPU temperature; tell me if it stays above 95 °C
```

The run resumes where it stopped: if it is interrupted, start the same command again (finished
shards are skipped). If shards fail, show me `experiments/exp_h/l1off/full/<dataset>/<model>/seed_<n>.failed`.

### 7. When it reports `finished: 160/160 done, 0 failed`: commit and push

```sh
cd ~/Documents/GitHub/xai-eval-framework
.venv/bin/python scripts/paper_h_run.py --stage full --work-dir experiments/exp_h/l1off --list | tail -1   # 160 done, 0 failed, 0 todo
.venv/bin/python - <<'EOF' > experiments/exp_h/l1off/HOST.md
import platform, sys, shap, xgboost, sklearn, numpy
print("# Paper H l1off re-run host\n")
print(f"- host: {platform.node()}\n- os: {platform.platform()}\n- cpu: {platform.processor() or platform.machine()}")
print(f"- python {sys.version.split()[0]}, shap {shap.__version__}, xgboost {xgboost.__version__}, scikit-learn {sklearn.__version__}, numpy {numpy.__version__}")
print("- command: paper_h_run.py --stage full --explainer shap --work-dir experiments/exp_h/l1off --jobs 8 (OMP/OPENBLAS/MKL threads = 1)")
EOF
lscpu | grep 'Model name' >> experiments/exp_h/l1off/HOST.md
git add experiments/exp_h/l1off/full experiments/exp_h/l1off/pilot experiments/exp_h/l1off/HOST.md
git status --short | grep -v '^A ' | head      # expect nothing: only added files
git commit -m "data(paper-h): KernelSHAP re-run with l1_reg=False, 160/160 shards (deviation 7)"
git push -u origin paper/h-kernelshap-l1off
.venv/bin/python scripts/pubs/check_lane.py release --owner paper-h-run-host
sudo systemctl start unattended-upgrades
```

Then tell me it is pushed. Analysis, figures and the manuscript are done on the documentation
laptop, not here.

## Rules

- Never edit code, configuration or the original `experiments/exp_h/full/` shards.
- Commit only what step 7 lists, only on `paper/h-kernelshap-l1off`.
- Never print or store a GitHub token.

---

## After the push (documentation laptop)

Merge `paper/h-kernelshap-l1off` into the lane, then: combine the new KernelSHAP rows with the
LIME rows of `experiments/exp_h/full/`, re-run `paper_h_analyze.py` and `paper_h_hypotheses.py`,
report both elbow criteria, regenerate the figures, re-render the manuscript, re-register the
claims, and publish a new Zenodo version (revision plan steps 4–7 of the review).
