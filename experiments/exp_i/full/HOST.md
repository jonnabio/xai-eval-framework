# Paper I WP5 full confirmatory run host

- **host:** `JonaAsusROG` (ASUS TUF Gaming A15 FA506IH)
- **cpu:** AMD Ryzen 5 4600H with Radeon Graphics (6 physical cores / 12 logical processors, 3.0 GHz base)
- **ram:** 31.4 GiB (`33,738,240,000` bytes)
- **os:** `Windows-10-10.0.26300-SP0`
- **python & packages:** Python `3.11.11`, NumPy `2.2.6`, SciPy `1.16.3`, scikit-learn `1.7.1`, XGBoost `3.1.2`, SHAP `0.50.0`, LIME `0.2.0.1`
- **power & sleep settings:** AC mains power (`BatteryStatus = 2`, 100% charged throughout); active scheme `ASUS Recommended` (`956322ba-a6e8-46e7-be17-4fa9faa967c4`); Windows Sleep (`STANDBYIDLE`) AC = `0x00000000` (off / never), DC = `0x00000000`; Windows Hibernate (`HIBERNATEIDLE`) AC = `0x00000000` (off / never), DC = `0x00000000`; no other heavy workload running
- **command:** `.venv\Scripts\python.exe scripts/paper_i_run.py --stage full --jobs 7` (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS`, `VECLIB_MAXIMUM_THREADS` = `1`)
- **prespecification commit:** `030db449e` (merged on `main` at `fca3bc473`, PR #216)

## Main run (code commit `fca3bc473` / `fca3bc4734a6`)

- **start:** `2026-12-29T00:19:13Z` (`2026-12-28 18:19:13` UTC-6)
- **stop:** `2026-12-30T13:42:46Z` (`2026-12-30 07:42:46` UTC-6) — active wall time **37 h 23 m 33 s** (`134,613 s`)
- **outcome:** **60 / 64 shards finished cleanly** (all 60 verified with intact `shard.done`, `meta.json`, and `shard.npz`; 0 convergence warnings), **3 shards failed** on the original shard-wide 31-bit explainer-seed uniqueness check (`ozone_level/mlp`, `pc4/xgb`, `phoneme/xgb`; each 15,000 calls vs 14,999 unique), and **1 shard stopped early** (`electricity/rf`)
- **stop reason & PI decision (2026-12-30):** Once `compas/rf` finished (`shard.done` written at `2026-12-30T13:42:27Z`), the only remaining shard was `electricity/rf`, which was one of the four pre-audited cross-group 31-bit seed coincidences and would certainly fail the old shard-wide check after ~10 additional hours. Per PI decision (2026-12-30), the main runner and its workers were stopped cleanly to save ~10 hours; `electricity/rf` counts as a failed shard of the main run (listed as **stopped**, not failed, in `ANALYSIS_PLAN.md` Deviation 1).

## Deviation 1 rerun (code commit `d5790324a` / `d5790324a931`)

- **preparation:** Deviation 1 fix (`check_explainer_seed_uniqueness` per `(explainer, instance)` group without changing seed derivation), four tests, and `ANALYSIS_PLAN.md` Deviation 1 record committed at `d5790324a` before rerunning. Partial directory `experiments/exp_i/full/electricity/rf/` was removed so it reran from scratch; the three `shard.failed` markers (`ozone_level/mlp`, `pc4/xgb`, `phoneme/xgb`) were retried automatically by `paper_i_run.py`, and all 60 finished shards were kept untouched.
- **rerun command:** `.venv\Scripts\python.exe scripts/paper_i_run.py --stage full --jobs 7`
- **rerun window:** `2026-12-30T13:47:23Z` to `2026-12-30T21:46:31Z` (`07:47:23` to `15:46:31` UTC-6) — active wall time **7 h 59 m 08 s** (`28,739.62 s` runner elapsed), **4 / 4 rerun shards done, 0 failed**

| Rerun Shard | Start (UTC) | End (UTC) | Wall Time (s) | Cross-Group Coincidence Logged |
| --- | --- | --- | ---: | --- |
| `phoneme/xgb` | `2026-12-30T13:47:36Z` | `2026-12-30T13:56:51Z` | 554.97 | 1 (`seed=328252347`, `(2,3,lime,2,66)` vs `(3,3,kernelshap,1,6)`) |
| `ozone_level/mlp` | `2026-12-30T13:47:36Z` | `2026-12-30T15:25:04Z` | 5,848.73 | 1 (`seed=1945181096`, `(2,1,kernelshap,2,7)` vs `(4,4,lime,0,0)`) |
| `pc4/xgb` | `2026-12-30T13:47:36Z` | `2026-12-30T15:53:02Z` | 7,526.20 | 1 (`seed=783274960`, `(3,4,kernelshap,2,69)` vs `(4,3,lime,0,91)`) |
| `electricity/rf` | `2026-12-30T13:47:36Z` | `2026-12-30T21:46:28Z` | 28,731.08 | 1 (`seed=1989784175`, `(0,3,lime,1,1)` vs `(4,1,lime,0,72)`) |

## Totals, Metadata Semantics, and Storage

- **combined active wall time:** **45 h 22 m 33 s** (`45.38 h`, `1.89 days`; total span including the 4 m 37 s Deviation 1 commit pause: `45.45 h`); cumulative single-core shard CPU time across all 64 shards: `896,592.92 s` (`249.05 CPU-h`)
- **final shard count:** **64 / 64 `done`**, **0 `failed`**, **0 convergence warnings** across all 1,280 fitted models (`60` shards stamped `fca3bc4734a6`, `4` shards stamped `d5790324a931`)
- **meaning of `"explainer_seeds_unique": true` in `meta.json`:** for the **60 main-run shards** (`fca3bc4734a6`), this field means **unique across the whole shard**; for the **4 rerun shards** (`d5790324a931`), this field means **unique within each `(explainer, instance)` group** (each of the 4 rerun shards records one cross-group coincidence in `explainer_seed_coincidences`). Existing shard files were not rewritten.
- **analysis:** `.venv\Scripts\python.exe scripts/paper_i_analyze.py --stage full` → `outputs/analysis/paper_i/full/full_summary.json` and `full_cells.csv` (1 h 26 m 39 s)
- **shard `.npz` storage rule (> 50 MiB):** all 64 `experiments/exp_i/full/*/*/shard.npz` files total **266,666,851 bytes (254.31 MiB)** (> 50 MiB), so `.npz` files are **not** committed to git and are retained locally on `JonaAsusROG`. Their exact paths, byte sizes, and SHA-256 hashes are committed in `experiments/exp_i/full/NPZ_SHA256_MANIFEST.csv`.
