"""Static tests for MVDIO ORKG publication semantics."""
from __future__ import annotations
import runpy
import sys
import unittest
from unittest.mock import patch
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


    def test_canonical_uri_disambiguates_duplicate_concept_labels(self):
        common = MODULE["common"]
        uri = MODULE["CONCEPT_URIS"]["Entity"]
        canonical = {
            "id": "R_CANONICAL",
            "label": "Entity",
            "uri": uri,
            "classes": [common.CONCEPT_CLASS_ID],
        }
        with patch.object(common, "find_resources_by_uri", return_value=[canonical]) as by_uri:
            with patch.object(
                common,
                "find_resources_by_exact_label",
                side_effect=AssertionError(
                    "A matching canonical URI must take precedence over duplicate labels."
                ),
            ):
                self.assertEqual(
                    common.ensure_uri_resource("token", "Entity", uri),
                    ("R_CANONICAL", False),
                )
        by_uri.assert_called_once_with("token", uri)

    def test_label_duplicates_do_not_block_creation_of_uri_identified_concept(self):
        common = MODULE["common"]
        uri = MODULE["CONCEPT_URIS"]["Entity"]
        created = {
            "id": "R_NEW",
            "label": "Entity",
            "uri": uri,
            "classes": [common.CONCEPT_CLASS_ID],
        }
        with patch.object(common, "find_resources_by_uri", return_value=[]):
            with patch.object(
                common,
                "find_resources_by_exact_label",
                side_effect=AssertionError(
                    "Label-only resources must not be used for identity resolution."
                ),
            ):
                with patch.object(common, "post_entity", return_value="R_NEW"):
                    with patch.object(common, "get_json", return_value=created):
                        self.assertEqual(
                            common.ensure_uri_resource("token", "Entity", uri),
                            ("R_NEW", True),
                        )

    def test_uri_match_with_wrong_label_is_rejected(self):
        common = MODULE["common"]
        uri = MODULE["CONCEPT_URIS"]["Entity"]
        conflicting = {
            "id": "R_CONFLICT",
            "label": "Different concept",
            "uri": uri,
            "classes": [common.CONCEPT_CLASS_ID],
        }
        with patch.object(common, "find_resources_by_uri", return_value=[conflicting]):
            with self.assertRaises(common.SafeFailure):
                common.ensure_uri_resource("token", "Entity", uri)

    def test_secondary_identifiers_are_preserved(self):
        self.assertEqual(MODULE["SSRN_DOI"], "10.2139/ssrn.7582778")
        self.assertEqual(MODULE["RESEARCHGATE_DOI"], "10.13140/RG.2.2.10967.43682")
        self.assertEqual(MODULE["FIGSHARE_DOI"], "10.6084/m9.figshare.34231965")


if __name__ == "__main__":
    unittest.main()
