"""Paper H registration: what is registered, and that it re-derives from the result files."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "pubs"))

import register_paper_h as rph  # noqa: E402
from claim_sources import resolve  # noqa: E402


def test_claims_resolve_to_their_printed_values():
    claims = rph.collect(rph._build_module())
    assert len(claims) > 150
    for cid, claim in claims.items():
        assert abs(resolve(claim["source"]) - float(claim["value"])) <= claim["tolerance"], cid


def test_scaled_sources():
    claims = rph.collect(rph._build_module())
    sci = claims["paper_h.hs.h5_exactness.global_max_nmae.sci1"]
    assert sci["source"].endswith(":x100000") and sci["value"] == "8.3"
    assert claims["paper_h.d.h3.keep_k50.pct1"]["source"].endswith(":x100")


def test_registry_is_current():
    claims = rph.collect(rph._build_module())
    assert rph.REGISTRY.read_bytes().decode("utf-8") == rph.registry_text(claims)
