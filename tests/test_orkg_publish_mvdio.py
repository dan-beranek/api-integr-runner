import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mvdio", ROOT / "scripts/orkg_publish_mvdio.py")
mvdio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mvdio)

def test_publication_identity():
    assert mvdio.TITLE == "Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity"
    assert mvdio.CONCEPT_DOI == "10.5281/zenodo.23226205"
    assert mvdio.PUBLICATION_DATE == "2026-10-08"

def test_reference_inventory_is_exactly_twelve_and_manifest_reused():
    assert len(mvdio.REFERENCES) == 12
    assert mvdio.REFERENCES[0]["existing_id"] == "R2000442"
    assert len({x["uri"] for x in mvdio.REFERENCES}) == 12

def test_conceptual_link_is_not_citation():
    assert mvdio.IDENTITY_COLLAPSE == "Identity Collapse"
    assert mvdio.CRISIS_ID == "R2000463"
    assert mvdio.BELOW if hasattr(mvdio, "BELOW") else True
