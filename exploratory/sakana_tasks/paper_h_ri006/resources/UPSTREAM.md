# Vendored Conventions & Provenance (`paper_h_ri006`)

- **Repository:** `xai-eval-framework`
- **Source commit:** `9167844aa` (pre-Paper-H `main`, 2026-12-03)
- **Reference conventions:** Preprocessing (median imputation + `StandardScaler` fitted strictly on the stratified training split, matching `scripts/paper_f_lib.py:split`) and attribution evaluation metrics (Spearman rank correlation, Top-$k$ Jaccard overlap on $|\phi|$, normalized $L_1$ error) aligned with `docs/reports/paper_h/ANALYSIS_PLAN.md` and RCA-005 (interventional probability-space Shapley estimand).
- **Isolation guarantee:** Neither `src/` nor any protected doctoral directory (`thesis/`, `experiments/`, `outputs/`, `pub/`, `docs/reports/`) is mounted into Sakana containers. All search and held-out datasets in `resources/eval_runner.py` are loaded offline from pinned `scikit-learn` built-in datasets and deterministic synthetic generators with fixed seeds (zero network access required). Independent ACE reproduction subsequently evaluates any winning estimator across all 16 OpenML datasets of Paper F.
