# Paper I: Zenodo release of the raw shards and Supplementary Material S1

Status: **route changed by the author on 2026-12-31: the GitHub release route, as for the other
papers.** The author lifted the PI WP5 size rule for the 64 full-run shards (254.31 MiB; largest
file 20.9 MB) and they are committed under `experiments/exp_i/full/`, so the Zenodo snapshot of the
next GitHub release (0.20.0, concept DOI 10.5281/zenodo.19297723) archives them with the code, the
pilot shards, the meta files and S1. One record, no manual upload.

**Done 2026-12-31:** release `paper-i-aip-2026-12-31`, Zenodo 0.20.0, DOI
**10.5281/zenodo.25853673** (record 1,427.92 MiB; 0.19.0 was 1,169.33 MiB); DOI in Data Availability.

Order: commit the shards; bump `.zenodo.json` and `CITATION.cff` to 0.20.0; tag and release; read
the version DOI from `https://zenodo.org/api/records?q=conceptrecid:19297723&all_versions=true`;
put it into Data Availability (step 3 below; text approved); rebuild; register. As for Paper J, the
snapshot holds the manuscript before the DOI is printed in it.

The sections below are the first plan (a separate dataset record uploaded by the author). They are
kept as the fallback; `stage_zenodo_paper_i.py --check` still verifies the shards against the
manifest.

## 1. Stage the files (agent)

```
python docs/reports/paper_i/scripts/stage_zenodo_paper_i.py          # writes zenodo/staging/
python docs/reports/paper_i/scripts/stage_zenodo_paper_i.py --check  # verify only
```

The script stops if a shard differs from `experiments/exp_i/full/NPZ_SHA256_MANIFEST.csv` or if a
file it copies has an uncommitted change. The same commit always gives the same zip bytes.
`staging/` is ignored by git. Upload only the files of `staging/`.

## 2. Reserve the DOI and fill the record (author, zenodo.org)

1. Sign in, then **New upload**.
2. Drag in the six files of `docs/reports/paper_i/zenodo/staging/`.
3. **Digital Object Identifier:** "Do you already have a DOI?" No → **Get a DOI now!** Copy the
   reserved DOI.
4. Fill the fields below, then **Save draft**. Do not publish yet.
5. Give the reserved DOI to the agent.

| Field | Value |
| --- | --- |
| Resource type | Dataset |
| Title | Raw explanation shards and Supplementary Material S1 for "The Model or the Explainer? Sources of Variance in Tabular Feature Attributions" |
| Publication date | The day of publication |
| Creator | Herrera-Vásquez, Jonathan; ORCID 0000-0002-7149-6635; affiliation Universidad Americana de Europa |
| Description | Raw per-model feature attributions of the confirmatory run (16 OpenML binary datasets × 4 model families; 5 × 5 crossed model-seed by bootstrap grids; exact TreeSHAP, KernelSHAP and LIME on 100 fixed test instances), with their SHA-256 manifest, and Supplementary Material S1 of the article. The layout of the shards and the commands to check the files and reproduce the analysis are in README.md. Code, configuration, prespecified analysis plan and aggregated outputs: the XAI Evaluation Framework software record and https://github.com/jonnabio/xai-eval-framework. |
| Version | 1.0.0 |
| Language | English |
| Licence | Creative Commons Attribution 4.0 International |
| Keywords | Explainable Artificial Intelligence; Retraining Multiplicity; Feature Attribution Stability; SHAP; LIME; Variance Decomposition; Tabular Classification |
| Related works | 10.5281/zenodo.19297723, *Is supplement to*, Software; https://github.com/jonnabio/xai-eval-framework, *Is supplement to*, Software |

## 3. Put the DOI in the manuscript (agent)

On a `paper/i-*` branch, `front_matter.md`, Data Availability: replace the last sentence with the
reserved DOI. Text approved by the author (2026-12-31); only the DOI is to fill in:

> Supplementary Material S1 and the 64 raw explanation shard archives (254.31 MiB), verified
> against `experiments/exp_i/full/NPZ_SHA256_MANIFEST.csv`, are archived on Zenodo
> (https://doi.org/10.5281/zenodo.NNNNNNNN).

This removes "will be deposited ... prior to journal submission". Rebuild, then on a `pubs/*`
branch run `python scripts/pubs/register_paper_i.py` and merge. Record the DOI in
`docs/reports/paper_i/README.md` and `docs/context/ACTIVE_CONTEXT.md`.

## 4. Software snapshot 0.20.0 (agent, with the author's approval of the tag)

The release route of the repository: bump `.zenodo.json` and `CITATION.cff` to 0.20.0 on a
`pubs/*` branch and merge; `git tag paper-i-aip-<date> origin/main`; push the tag;
`gh release create <tag> --verify-tag --title ... --notes-file ...`; read the version DOI from
`https://zenodo.org/api/records?q=conceptrecid:19297723&all_versions=true`.

## 5. Publish (author)

1. Publish the dataset draft. Files cannot change after this; a later change needs a new version.
2. Edit the dataset record (metadata only, no new version): add the 0.20.0 version DOI as
   *Is supplement to*, Software. When the article has a DOI, add it as *Is supplement to*,
   Journal article.
3. Open the DOI link and check that it resolves and that the six files download.

Before step 1: the arXiv question to the AIP editor is about a preprint of the article. The
repository, with the full draft, is already public, so this record discloses no new text, but S1
becomes citable with a DOI.
