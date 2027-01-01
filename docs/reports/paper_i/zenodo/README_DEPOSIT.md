# Raw explanation shards and Supplementary Material S1: *The Model or the Explainer? Sources of Variance in Tabular Feature Attributions*

Jonathan Herrera-Vásquez, Universidad Americana de Europa (UNADE). ORCID 0000-0002-7149-6635.

This record holds the raw per-model attributions of the confirmatory run of the study and its
Supplementary Material S1. The code, the configuration, the prespecified analysis plan, the
pilot shards, the per-shard metadata and the aggregated analysis outputs are in the software
record of the XAI Evaluation Framework (concept DOI 10.5281/zenodo.19297723) and at
https://github.com/jonnabio/xai-eval-framework.

## Files

| File | Content |
| --- | --- |
| `paper_i_full_shards.zip` | The 64 shards of the full run (16 OpenML datasets × 4 model families), each with its `meta.json`, and the run's `HOST.md` and `NPZ_SHA256_MANIFEST.csv`, at their repository paths under `experiments/exp_i/full/`. Stored without compression (the `.npz` files are already compressed). |
| `NPZ_SHA256_MANIFEST.csv` | Path, size in bytes and SHA-256 of each of the 64 `shard.npz` files. The same file is committed in the repository. |
| `paper_i_supplement_S1.pdf`, `.docx` | Supplementary Material S1: within-tolerance sensitivity analysis (Table S1), exploratory secondary measures (Table S2, Figure S1), per-dataset predictive stability (Table S3). |
| `SHA256SUMS.txt` | SHA-256 of every file of this record, with the repository commit it was staged from. |

## Check the files

```
sha256sum -c SHA256SUMS.txt          # every file of the record
unzip paper_i_full_shards.zip        # from the root of a clone of the repository
python - <<'EOF'
import csv, hashlib
for row in csv.DictReader(open("experiments/exp_i/full/NPZ_SHA256_MANIFEST.csv")):
    h = hashlib.sha256(open(row["path"], "rb").read()).hexdigest()
    assert h == row["sha256"], row["path"]
print("64 shards match the manifest")
EOF
```

## Reproduce the analysis

Clone the repository at the commit named in `SHA256SUMS.txt`, unzip the archive at its root (the
`meta.json` and `HOST.md` files it contains are identical to the committed ones), install the
pinned environment, and run:

```
python scripts/paper_i_analyze.py --stage full
```

It writes `outputs/analysis/paper_i/full/`, from which the manuscript and S1 are built
(`docs/reports/paper_i/scripts/build_paper_i.py`).

## Shard layout

Each `experiments/exp_i/full/<dataset>/<family>/shard.npz` holds one dataset-by-family grid of
S model seeds × R = 5 bootstrap resamples of the training split. S = 5, except for logistic
regression (`lr`), which is deterministic and has S = 1. The 100 explained test instances, the
encoder and the background of K = 100 training rows are fixed across the grid. `p` is the encoded
feature width; columns follow the encoder of `scripts/paper_i_lib.py` (feature names are not
stored).

| Key | Shape | Content |
| --- | --- | --- |
| `test_auc` | (S, R) | Test AUC of each model |
| `within_tolerance` | (S, R) | Model within ±0.01 of the grid median test AUC |
| `convergence_warning` | (S, R) | A convergence warning was raised in the fit |
| `pred_proba` | (S, R, 100) | Positive-class probability of each explained instance |
| `y_explain` | (100,) | True class of each explained instance |
| `explained_orig_indices` | (100,) | Row index of each explained instance in the OpenML dataset |
| `model_seeds`, `bootstrap_seeds` | (S,), (R,) | Seeds of the grid |
| `attributions_treeshap` | (S, R, 1, 100, p) | Exact interventional TreeSHAP (`rf` and `xgb` only) |
| `attributions_kernelshap` | (S, R, 3, 100, p) | KernelSHAP, 3 repeats, `nsamples` = 4,096, `l1_reg=False` |
| `attributions_lime` | (S, R, 3, 100, p) | LIME, 3 repeats, `num_samples` = 10,000, as signed contributions (Equation 1 of the paper), not raw slopes |

TreeSHAP and KernelSHAP explain the positive-class probability for `lr`, `rf` and `mlp`, and the
log-odds margin for `xgb`. `meta.json` records the configuration, timings, library versions, the
code commit and the explainer-seed check of each shard.

The shards hold no feature values. They hold row indices, true labels, predicted probabilities and
attributions for public OpenML datasets; each dataset keeps its own OpenML licence.

## Licence and citation

MIT License, the licence of the repository (`LICENSE`) and of its Zenodo record: the shards and S1 are
archived in the XAI Evaluation Framework 0.20.0 record (10.5281/zenodo.25853673, release
`paper-i-aip-2026-12-31`), made from the GitHub release. Cite the article and that record.
