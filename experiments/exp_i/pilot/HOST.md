# Paper I WP3 pilot host

- host: JonaAsusROG (ASUS TUF Gaming A15 FA506IH, AC mains power, 100% battery)
- os: Windows-10-10.0.26300-SP0
- cpu: AMD Ryzen 5 4600H with Radeon Graphics (6 cores / 12 logical processors); 31.4 GiB RAM
- python 3.11.11, numpy 2.2.6, scipy 1.16.3, scikit-learn 1.7.1, xgboost 3.1.2, shap 0.50.0, lime 0.2.0.1
- command: `.venv\Scripts\python.exe scripts/paper_i_run.py --stage pilot --jobs 7` (OMP/OPENBLAS/MKL/NUMEXPR/VECLIB threads = 1)
- code: commit `db1430ff4ac6` (stamped on every shard `meta.json`)
- run: 2026-12-28 09:52:43 to 10:21:14 UTC-6 (`2026-12-28T15:52:43Z` to `2026-12-28T16:21:14Z`), 1705.42 s (28m 25s), one attempt, 8/8 shards, 0 failed, 0 convergence warnings
- analysis: `.venv\Scripts\python.exe scripts/paper_i_analyze.py --stage pilot --out-dir experiments/exp_i/pilot/analysis`
- outputs: `experiments/exp_i/pilot/` only (8 `.npz` files = 815,008 bytes / 0.78 MiB; total pilot folder = 858,913 bytes / 0.82 MiB)
