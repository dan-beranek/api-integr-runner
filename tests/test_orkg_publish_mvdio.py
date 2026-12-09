"""Static tests for MVDIO ORKG publication semantics."""
from __future__ import annotations
import runpy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(str(ROOT / "scripts/orkg_publish_mvdio.py"))


class MVDIOPublicationTests(unittest.TestCase):
    def test_publication_identity(self):
        self.assertEqual(MODULE["CONCEPT_DOI"], "10.5281/zenodo.23226205")
        self.assertEqual(MODULE["PUBLICATION_DATE"], "2026-10-08")
        self.assertEqual(MODULE["AUTHOR_ID"], "R2000438")

    def test_exact_twelve_bibliographic_references(self):
        refs = MODULE["REFERENCES"]
        self.assertEqual(len(refs), 12)
        self.assertEqual(len({x["uri"] for x in refs}), 12)
        self.assertEqual(refs[0]["existing_id"], "R2000442")

    def test_full_mvdio_concept_set_uses_canonical_vocabulary_uris(self):
        concepts = MODULE["CONCEPT_URIS"]
        self.assertGreaterEqual(len(concepts), 28)
        self.assertEqual(concepts["Semantic Field"],
                         "https://vocab.danielberanek.cz/dio-odi/#SemanticField")
        self.assertEqual(concepts["K6 Semantic Connectome"],
                         "https://vocab.danielberanek.cz/dio-odi/#K6")
        self.assertEqual(concepts["Essential Vector"],
                         "https://vocab.danielberanek.cz/dio-odi/#EssentialVector")
        self.assertEqual(concepts["Reconstruction Capture"],
                         "https://vocab.danielberanek.cz/dio-odi/#ReconstructionCapture")
        self.assertEqual(concepts["Identity Collapse"],
                         "https://vocab.danielberanek.cz/dio-odi/#IdentityCollapse")
        self.assertTrue(all(uri.startswith(MODULE["VOCAB_NAMESPACE"]) for uri in concepts.values()))
        self.assertNotIn("Semantic Connector", concepts)
        self.assertNotIn("Latent Semantic Space", concepts)

    def test_mvdio_and_crisis_share_identity_collapse_concept(self):
        self.assertEqual(MODULE["IDENTITY_COLLAPSE"], "Identity Collapse")
        self.assertEqual(MODULE["CRISIS_ID"], "R2000463")
        self.assertEqual(MODULE["CRISIS_TITLE"], "The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions")

    def test_secondary_identifiers_are_preserved(self):
        self.assertEqual(MODULE["SSRN_DOI"], "10.2139/ssrn.7582778")
        self.assertEqual(MODULE["RESEARCHGATE_DOI"], "10.13140/RG.2.2.10967.43682")
        self.assertEqual(MODULE["FIGSHARE_DOI"], "10.6084/m9.figshare.34231965")


if __name__ == "__main__":
    unittest.main()
