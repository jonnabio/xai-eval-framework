#!/usr/bin/env python3
"""Unit tests for Paper I single-source build gates (DRAFT_INSTRUCTIONS.md Sec. 6)."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = ROOT / "docs" / "reports" / "paper_i" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import build_paper_i as bpi  # noqa: E402
from claims_paper_i import build_claims, load_artifacts  # noqa: E402


@pytest.fixture(scope="module")
def bundle():
    artifacts = load_artifacts()
    claims = build_claims(artifacts)
    source_raw = bpi.SOURCE_PATH.read_text(encoding="utf-8")
    fm_raw = bpi.FRONT_MATTER_PATH.read_text(encoding="utf-8")
    bib_entries = bpi.parse_bib_entries(bpi.BIB_PATH.read_text(encoding="utf-8"))
    meta, blocks = bpi.parse_source(source_raw)
    fig_paths = {
        sym_id: (bpi.FIGURES_DIR / f"{stem}.png", bpi.FIGURES_DIR / f"{stem}.pdf")
        for sym_id, (stem, _) in bpi.FIGURES.items()
    }
    supp_meta, supp_blocks = bpi.parse_source(bpi.SUPP_SOURCE_PATH.read_text(encoding="utf-8"))
    supp_res = bpi.assemble_supplement(supp_meta, supp_blocks, claims, artifacts)
    supp_numbers = supp_res[2]
    res = bpi.assemble_documents(meta, blocks, fm_raw, claims, artifacts, supp_numbers=supp_numbers)
    return {
        "artifacts": artifacts,
        "claims": claims,
        "source_raw": source_raw,
        "bib_entries": bib_entries,
        "meta": meta,
        "blocks": blocks,
        "fig_paths": fig_paths,
        "numbers": res[3],
        "supp_numbers": supp_numbers,
        "used_refs": res[6],
        "resolved_body_md": res[7],
        "resolved_abstract": res[8],
    }


def _run_gates(b, **overrides):
    kw = dict(
        source_raw=b["source_raw"],
        meta=dict(b["meta"]),
        blocks=list(b["blocks"]),
        claims=b["claims"],
        bib_entries=b["bib_entries"],
        numbers=b["numbers"],
        used_refs=set(b["used_refs"]),
        resolved_body_md=b["resolved_body_md"],
        resolved_abstract=b["resolved_abstract"],
        figure_paths=b["fig_paths"],
        artifacts=b["artifacts"],
    )
    kw.update(overrides)
    return bpi.check_gates(**kw)


def test_current_source_passes_all_gates(bundle):
    stats = _run_gates(bundle)
    assert stats["n_refs"] == 22
    assert stats["recency_pct"] >= 80.0
    assert stats["abstract_words"] <= 300
    assert 5 <= stats["n_keywords"] <= 10


def test_gate2_rejects_typed_figure_number(bundle):
    with pytest.raises(SystemExit, match="Gate 2"):
        _run_gates(bundle, source_raw=bundle["source_raw"] + "\nSee Figure 2 for details.\n")


def test_gate3_rejects_wrong_title(bundle):
    bad_meta = dict(bundle["meta"], title="Wrong Title")
    with pytest.raises(SystemExit, match="Gate 3"):
        _run_gates(bundle, meta=bad_meta)


def test_gate4_rejects_abstract_citation(bundle):
    bad_meta = dict(bundle["meta"], abstract=bundle["meta"]["abstract"] + " [@lundberg2017unified]")
    with pytest.raises(SystemExit, match="Gate 4"):
        _run_gates(bundle, meta=bad_meta)


def test_gate4_rejects_overlong_abstract(bundle):
    long_abs = bundle["resolved_abstract"] + (" word" * 305)
    with pytest.raises(SystemExit, match="Gate 4"):
        _run_gates(bundle, resolved_abstract=long_abs)


def test_gate5_rejects_too_few_keywords(bundle):
    bad_meta = dict(bundle["meta"], keywords="XAI; SHAP; LIME.")
    with pytest.raises(SystemExit, match="Gate 5"):
        _run_gates(bundle, meta=bad_meta)


def test_gate6_rejects_level4_heading(bundle):
    bad_blocks = list(bundle["blocks"]) + [("heading", (4, "Too Deep"))]
    with pytest.raises(SystemExit, match="Gate 6"):
        _run_gates(bundle, blocks=bad_blocks)


def test_gate7_rejects_disallowed_citation(bundle):
    with pytest.raises(SystemExit, match="Gate 7"):
        _run_gates(bundle, source_raw=bundle["source_raw"] + "\n[@donnelly2023rid]\n")


def test_gate9_rejects_same_accuracy_and_first_person(bundle):
    with pytest.raises(SystemExit, match="Gate 9"):
        _run_gates(bundle, resolved_body_md=bundle["resolved_body_md"] + "\nModels had same accuracy.")
    with pytest.raises(SystemExit, match="Gate 9"):
        _run_gates(bundle, resolved_body_md=bundle["resolved_body_md"] + "\nWe observed this pattern.")


def test_double_blind_rejects_commit_hash_and_github_url(bundle):
    with pytest.raises(SystemExit, match="Double-blind"):
        _run_gates(bundle, resolved_body_md=bundle["resolved_body_md"] + "\nCommit 030db449e.")
    with pytest.raises(SystemExit, match="Double-blind"):
        _run_gates(bundle, resolved_body_md=bundle["resolved_body_md"] + "\nhttps://github.com/jonnabio/xai-eval-framework")


def test_a1_exception_claims_match_full_cells(bundle):
    c = bundle["claims"]
    assert c["h1.exc.n_arms_clean"].text == "6"
    assert c["h1.exc.lime.rf.datasets"].text == "`adult` and `amazon_employee`"
    assert c["h1.exc.lime.xgb.datasets"].text == "`adult`"
    assert c["h1.exc.lime.xgb.adult.repeat_share"].text == "0.747"
    assert c["h1.exc.lime.rf.adult.repeat_share"].text == "0.516"
    assert c["h1.exc.lime.rf.amazon_employee.repeat_share"].text == "0.589"
    assert c["h2.exc.mlp.kernelshap.datasets"].text == "`adult`, `bank_marketing`, and `electricity`"
    assert c["h2.exc.rf.treeshap.n"].text == "0"
    assert c["h2.exc.xgb.treeshap.n"].text == "0"
    assert c["sens.h1.exc.lime.rf.datasets"].text == "`adult`"
    assert c["sens.h1.exc.lime.xgb.datasets"].text == "`adult`"
    assert c["sens.h1.pos_small_n.n_arms"].text == "3"
    assert c["sens.h1.pos_small_n.arms_list"].text == "KernelSHAP/RF (n = 6), KernelSHAP/MLP (n = 5), and LIME/MLP (n = 5)"
    assert c["sens.min_p_n5"].text == "0.03125"
    assert c["sens.min_p_n6"].text == "0.015625"


def test_a2_number_and_table_symbol_formats(bundle):
    c = bundle["claims"]
    assert c["h2.rf.treeshap.p_holm"].text == "4.58 \u00d7 10\u207b\u2075"
    assert "e\u2212" not in c["h1.kernelshap.lr.p_value"].text
    from tables_paper_i import table2_primary, table3_sensitivity, table4_exploratory
    _, r2 = table2_primary(bundle["artifacts"])
    _, r3 = table3_sensitivity(bundle["artifacts"])
    h4, _ = table4_exploratory(bundle["artifacts"])
    assert any("\u03c7\u00b2" in row[3] for row in r2)
    assert all("chi2" not in row[3] for row in r2)
    assert any("\u03c7\u00b2" in row[4] for row in r3)
    assert all("chi2" not in row[4] for row in r3)
    assert any("4.58 \u00d7 10\u207b\u2075" in row[5] for row in r2)
    assert all("e\u2212" not in cell for row in r2 + r3 for cell in row)
    assert sum("\u03c1" in col for col in h4) == 3
    assert all("rho" not in col for col in h4)


def test_d2a_table1_split_and_auc_claims(bundle):
    from tables_paper_i import TABLES, table1_datasets, table_s3_auc
    h1, r1 = table1_datasets(bundle["artifacts"])
    assert h1 == ["Dataset", "OpenML ID", "Stratum", "p", "k"]
    assert len(r1) == 16
    assert any(row[0] == "adult" and row[1] == "1590" and row[2] == "mixed-large" for row in r1)

    hs3, rs3 = table_s3_auc(bundle["artifacts"])
    assert hs3 == [
        "Dataset",
        "LR AUC (spread) [in]",
        "RF AUC (spread) [in]",
        "XGB AUC (spread) [in]",
        "MLP AUC (spread) [in]",
    ]
    assert len(rs3) == 16
    assert "tbl:auc_diagnostics" in TABLES

    c = bundle["claims"]
    for key in (
        "auc.min_median_auc", "auc.max_median_auc",
        "auc.min_spread", "auc.max_spread", "auc.median_spread",
        "auc.min_within_tol_pct", "auc.max_within_tol_pct",
    ):
        assert key in c


def test_supplement_s1_assembly_and_gates(bundle):
    supp_raw = bpi.SUPP_SOURCE_PATH.read_text(encoding="utf-8")
    supp_meta, supp_blocks = bpi.parse_source(supp_raw)
    res = bpi.assemble_supplement(supp_meta, supp_blocks, bundle["claims"], bundle["artifacts"])
    supp_md, supp_docx_md, supp_numbers, supp_captions, _, supp_used_refs, supp_body = res
    assert supp_numbers == {
        "tbl:sensitivity": 1,
        "tbl:exploratory": 2,
        "tbl:auc_diagnostics": 3,
        "fig:exploratory": 1,
    }
    assert "*Table S1:" in supp_md
    assert "*Table S2:" in supp_md
    assert "*Table S3:" in supp_md
    assert "*Figure S1:" in supp_md
    bpi.check_supplement_gates(
        supp_raw=supp_raw,
        supp_blocks=supp_blocks,
        supp_numbers=supp_numbers,
        supp_used_refs=supp_used_refs,
        supp_body_md=supp_body,
        figure_paths=bundle["fig_paths"],
    )
    # Gate 2 rejects typed Table S1 in both main and supplement sources
    with pytest.raises(SystemExit, match="Gate 2"):
        bpi.check_supplement_gates(
            supp_raw=supp_raw + "\nSee Table S1.\n",
            supp_blocks=supp_blocks,
            supp_numbers=supp_numbers,
            supp_used_refs=supp_used_refs,
            supp_body_md=supp_body,
            figure_paths=bundle["fig_paths"],
        )
    # Main-to-supplement cross-reference fallback works in md, docx, and latex modes
    for mode in ("md", "docx", "latex"):
        out = bpi.resolve_placeholders(
            "See <<ref:tbl:sensitivity>>, <<ref:supp:tbl:auc_diagnostics>>, and <<ref:fig:exploratory>>.",
            bundle["claims"],
            set(),
            {"tbl:datasets": 1},
            mode,
            set(),
            supp_numbers=supp_numbers,
        )
        assert out == "See Table S1, Table S3, and Figure S1."


def test_section_word_counts_and_page_gate(bundle):
    sec_words, cap_words = bpi.compute_section_word_counts(
        bundle["blocks"], bundle["claims"], bundle["numbers"], supp_numbers=bundle["supp_numbers"]
    )
    for sec_id, _, _ in bpi.SECTION_WORD_BUDGETS:
        assert sec_id in sec_words and sec_words[sec_id] > 0
    assert len(cap_words) >= 4
    bpi.check_page_gate(14, max_pages=14)
    with pytest.raises(SystemExit, match="Page gate"):
        bpi.check_page_gate(15, max_pages=14)
    with pytest.raises(SystemExit, match="Page gate"):
        bpi.check_page_gate(None, max_pages=14)
