"""Paper H build: paper_h.tex is the template rendered from the result files (RCA-001)."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "build_paper_h", ROOT / "docs" / "reports" / "paper_h" / "scripts" / "build_paper_h.py")
bph = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bph)


def test_manuscript_is_rendered_from_result_files():
    current = bph.MANUSCRIPT.read_text(encoding="utf-8").replace("\r\n", "\n")
    assert current == bph.render_text()


@pytest.mark.parametrize("v, f, printed, lit", [
    (640000, "int", "640,000", "640,000"),
    (104000, "mint", "104{,}000", "104,000"),
    (512, "d", "512", None),
    (0.000175, "g2", "0.00017", "0.00017"),
    (8.3e-05, "sci1", r"8.3 \times 10^{-5}", "8.3"),
    (-0.0626, "s3", "-0.063", "0.063"),
    (0.2045, "s3", "+0.204", "0.204"),
    (0.9722, "pct1", "97.2", "97.2"),
    (18588, "k1", "18.6", "18.6"),
])
def test_literal(v, f, printed, lit):
    out = bph.literal(v, f)
    assert out[0] == printed and out[1] == lit


def test_every_placeholder_resolves():
    data = bph.tables()
    for alias, key, column, f in bph.placeholders():
        bph.literal(bph.value(data, alias, key, column), f)
