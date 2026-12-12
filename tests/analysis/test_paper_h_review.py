"""Tests for the Paper H review fixes of 2026-12-08.

- H2 is tested with the dataset as unit (exact Wilcoxon signed-rank on per-dataset rate differences).
- H4 post hoc width checks (within-group Spearman, width-matched comparison).
- The Word builder's number check (RCA-002 guard): signs become text, lost numbers fail the build.
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import paper_h_build_paper as build  # noqa: E402
import paper_h_hypotheses as hyp  # noqa: E402


def _ks_rows(dataset: str, p: int, under_blowups: int, over_blowups: int) -> pd.DataFrame:
    rows = []
    for budget, n_blow in ((max(p // 2, 1), under_blowups), (4 * p, over_blowups)):
        for i in range(100):
            rows.append({"explainer": "kernelshap", "dataset": dataset, "n_features": p, "budget": budget,
                         "nmae_bg_k": 50.0 if i < n_blow else 0.1, "spearman_bg_k": 0.5,
                         "top5_jaccard_bg_k": 0.5, "repeat_stability": 0.5})
    return pd.DataFrame(rows)


def test_h2_dataset_level_wilcoxon() -> None:
    df = pd.concat([_ks_rows(f"d{i}", 20 + i, under_blowups=3 + i, over_blowups=0) for i in range(6)])
    _, summary = hyp.compute_h2_blowups(df)
    assert summary["cluster_n_datasets_both_regimes"] == 6
    assert summary["cluster_n_datasets_rate_under_gt_over"] == 6
    # Exact two-sided signed-rank, all six differences positive: P = 2 / 2**6.
    assert summary["cluster_wilcoxon_p_value"] == pytest.approx(2 / 2**6)
    lo, hi = summary["cluster_rate_diff_ci_pct"]
    assert 0 < lo <= summary["cluster_rate_diff_pct"] <= hi


def test_h4_posthoc_width_checks() -> None:
    h4 = pd.DataFrame({
        "feature_type": ["pure_numeric"] * 4 + ["mixed_or_categorical"] * 4,
        "p_encoded": [5, 14, 30, 60, 14, 30, 60, 180],
        "lime5k_stab": [0.99, 0.97, 0.95, 0.90, 0.80, 0.75, 0.70, 0.50],
        "ks512_stab": [1.0, 0.95, 0.90, 0.80, 0.95, 0.90, 0.85, 0.70],
    })
    out = hyp.compute_h4_posthoc(h4)
    assert out["overlap_p_range"] == [14, 60]
    assert out["overlap_pure_numeric_n"] == 3 and out["overlap_mixed_or_categorical_n"] == 3
    assert out["pure_numeric_lime5k_stab_vs_p_rho"] == pytest.approx(-1.0)
    assert out["overlap_pure_numeric_lime5k_stab_min"] > out["overlap_mixed_or_categorical_lime5k_stab_max"]


def test_plain_signs_turns_signs_and_bare_numbers_into_text() -> None:
    out = build.plain_signs(r"gap $-0.063$ and $+0.205$, $2{,}048$ rows, $R^2 \ge 0.972$")
    assert "\u22120.063" in out and "+0.205" in out and "2,048" in out
    assert r"$R^2 \ge 0.972$" in out  # real mathematics stays mathematics


def _fake_docx(path: Path, text: str) -> Path:
    xml = f'<w:document><w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", xml)
    return path


def test_verify_numbers_passes_and_fails(tmp_path: Path) -> None:
    tex = "\section{Introduction}\nstability $-0.063$ and 0.950 against 0.650.\n"
    ok = _fake_docx(tmp_path / "ok.docx", "stability \u22120.063 and 0.950 against 0.650.")
    assert build.verify_numbers(ok, tex) == 3
    lost_sign = _fake_docx(tmp_path / "bad.docx", "stability 0.063 and 0.950 against 0.650.")
    with pytest.raises(RuntimeError, match="negative numbers"):
        build.verify_numbers(lost_sign, tex)
    lost_number = _fake_docx(tmp_path / "bad2.docx", "stability \u22120.063 and 0.950 against.")
    with pytest.raises(RuntimeError, match="0.650"):
        build.verify_numbers(lost_number, tex)
