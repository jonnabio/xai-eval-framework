# Paper H l1off re-run host

- host: JonaAsusROG (host of the first run)
- os: Windows-10-10.0.26300-SP0
- cpu: AMD Ryzen 5 4600H with Radeon Graphics; 31 GiB RAM
- python 3.11.11, shap 0.50.0, xgboost 3.1.2, scikit-learn 1.7.1, numpy 2.2.6
- command: paper_h_run.py --stage full --explainer shap --work-dir experiments/exp_h/l1off --jobs 7 (OMP/OPENBLAS/MKL threads = 1)
- code: commit 1d6f458ca (stamped on every row)
- run: 2026-12-12 14:30 to 2026-12-13 17:12 (UTC-6), one attempt, 160/160 shards, 0 failed
- check: 512,000 rows, none non-finite; instances, test AUC and model rows equal to the first run
