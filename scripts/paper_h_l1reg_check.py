"""Paper H: does shap's default KernelSHAP feature selection cap the measured fidelity?

shap 0.50 `KernelExplainer.shap_values` defaults to `l1_reg="num_features(10)"`: a LARS
step keeps at most 10 features with non-zero attributions, at every budget, before the
weighted least-squares solve. `paper_h_lib.explain_kernelshap_one` does not override it.
This check re-runs KernelSHAP on the pipeline of the confirmatory run (same split, model,
stratified background and exact interventional TreeSHAP reference) with the default and
with `l1_reg=False`, and writes outputs/analysis/paper_h/l1reg_check.json.

Usage: .venv\\Scripts\\python.exe scripts/paper_h_l1reg_check.py
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import shap

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_h_lib as lib  # noqa: E402

DATASETS = ["phoneme", "magic_telescope", "qsar_biodeg", "adult"]
MODELS = ["rf", "xgb"]
BUDGETS = [512, 2048]
SEED = 42
K = 100
N_INSTANCES = 10
OUT = Path("outputs/analysis/paper_h/l1reg_check.json")


def run_one(model, bg, x, nsamples, seed, l1_reg):
    meter = lib.MeteredPredict(model)
    np.random.seed(seed)
    kwargs = {} if l1_reg == "default" else {"l1_reg": l1_reg}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        explainer = shap.KernelExplainer(meter.predict_shap_target, bg)
        raw = explainer.shap_values(x.reshape(1, -1), nsamples=nsamples, silent=True, **kwargs)
    return np.asarray(raw, dtype=np.float64).reshape(-1)


def main() -> int:
    cfg = lib.load_config()
    rows = []
    for ds in DATASETS:
        for mname in MODELS:
            prep = lib.prepare_split_and_model(ds, mname, SEED, cfg, n_instances=N_INSTANCES)
            model, Xe = prep["model"], prep["X_explain"]
            bg = lib.stratified_background(prep["X_train"], prep["y_train"], K, seed=SEED + K)
            ref, _ = lib.exact_interventional_treeshap(model, bg, Xe)
            for b in BUDGETS:
                for l1 in ["default", False]:
                    rho, nmae, nz = [], [], []
                    for i in range(len(Xe)):
                        phi = run_one(model, bg, Xe[i], b, SEED * 1000 + i, l1)
                        rho.append(lib.spearman_rank(phi, ref[i]))
                        nmae.append(lib.normalized_l1(phi, ref[i]))
                        nz.append(int(np.sum(np.abs(phi) > 0)))
                    row = {
                        "dataset": ds, "model": mname, "p_encoded": int(Xe.shape[1]),
                        "background_k": K, "budget": b,
                        "l1_reg": "num_features(10) (default)" if l1 == "default" else "False",
                        "n_instances": int(len(Xe)),
                        "mean_spearman": round(float(np.mean(rho)), 4),
                        "median_nmae": round(float(np.median(nmae)), 4),
                        "mean_nonzero_attributions": round(float(np.mean(nz)), 2),
                        "mean_nonzero_reference": round(float(np.mean(np.sum(np.abs(ref) > 1e-12, axis=1))), 2),
                    }
                    rows.append(row)
                    print(row, flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "purpose": __doc__.strip().splitlines()[0],
        "shap_version": shap.__version__, "seed": SEED, "rows": rows,
    }, indent=2), encoding="utf-8")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
