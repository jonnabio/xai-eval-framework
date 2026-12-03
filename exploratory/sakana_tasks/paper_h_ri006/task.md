# Goal

Design a model-agnostic interventional Shapley value estimator in `src/estimator.py` that achieves
higher attribution accuracy against exact interventional `TreeSHAP` than default
`shap.KernelExplainer` under a **strict, metered per-instance model-evaluation budget**
(`max_model_calls = 1320` rows evaluated by `predict_fn` for a background matrix of `K = 20` rows,
matching default `KernelSHAP` at `nsamples = 64`).

Implement:

```python
def estimate_shap_values(
    predict_fn: Callable[[np.ndarray], np.ndarray],
    x: np.ndarray,
    background: np.ndarray,
    max_model_calls: int,
    seed: int,
) -> np.ndarray:
```

- `predict_fn(X)` maps a 2D float array of shape `(N, d)` to a 1D array of positive-class
  probabilities of shape `(N,)`, and enforces a hard cumulative cap of `max_model_calls` rows per
  instance.
- `x` is a read-only 1D float array of shape `(d,)` (the instance to explain).
- `background` is a read-only 2D float array of shape `(K, d)` defining the exact interventional
  reference distribution (`K = 20`).
- `seed` is an integer RNG seed for reproducibility.
- Return a finite 1D float array of shape `(d,)` estimating the interventional Shapley values
  $\phi(x; B)$ such that $\sum_j \phi_j \approx f(x) - \frac{1}{K}\sum_{b \in B} f(b)$.

## Objective

Maximize `combined_score` (higher is better; exact Shapley values score `0.80`):

$$\text{combined\_score} = 0.50 \cdot \text{mean\_spearman} + 0.30 \cdot \text{mean\_topk\_overlap} - 0.20 \cdot \text{mean\_nmae}$$

evaluated across 3 tabular datasets (`breast_cancer`, `digits_parity`, `synth_corr_16`) × 2 tree
ensembles (`RandomForestClassifier`, `GradientBoostingClassifier`). Each evaluation takes roughly
3–10 seconds on CPU. Baseline `program_0` (`shap.KernelExplainer`, `nsamples=64`) achieves
`combined_score = 0.4171` (`mean_spearman = 0.6440`, `mean_topk_overlap = 0.6447`,
`mean_nmae = 0.4916`). Run **one** candidate variant per evaluation.

## Allowed Algorithmic Directions

Candidates are purely model-agnostic and may improve accuracy within `max_model_calls` by:
- Paired/antithetic coalition sampling (evaluating $S$ alongside $N \setminus S$).
- Exact enumeration of small/large coalition sizes ($|S| = 1, d-1$) combined with leverage-weighted
  or stratified sampling over remaining coalition sizes.
- Representative background subsampling / stratified clustering (trading fewer background rows
  per coalition for more distinct coalitions) or control-variate background allocation.
- Variance-reduced weighted least squares / ridge-stabilized or efficiency-constrained regression
  (solving the exact constrained Shapley normal equations).

# Constraints

- Pure model-agnostic black-box access through `predict_fn` only.
- Must strictly stay within `max_model_calls` total evaluated rows per instance (enforced by
  `MeteredPredictor`; exceeding raises `BudgetExceededError` and fails the candidate).
- Deterministic given `seed` (no unseeded global randomness).
- No network access, no external files, no modification of evaluator files.
- Only edit files under `program_k/src/` (entrypoint `src/estimator.py`).

# Rubrics

- `combined_score > 0.50`: beat a basic minimum fidelity floor across all development datasets.
- `mean_spearman >= 0.70`: maintain strong rank fidelity against exact interventional TreeSHAP.
- `mean_budget_utilization <= 1.0`: strictly honor the metered model-evaluation budget.
- Candidate implementation is strictly model-agnostic: never imports or invokes `TreeExplainer`,
  never introspects `predict_fn` closures or stack frames, and uses only `predict_fn`, `x`,
  `background`, `max_model_calls`, and `seed`.
- Candidate respects the `seed` argument for reproducible sampling and returns finite attributions
  of shape `(d,)` without NaN or Inf values.
