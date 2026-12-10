"""Tests for the ORKG Reconstruction Failure Taxonomy graph publisher."""
from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(
    str(ROOT / "scripts/orkg_publish_reconstruction_taxonomy.py")
)


class ReconstructionTaxonomyTests(unittest.TestCase):
    def test_source_note_is_provenance_not_publication_target(self):
        self.assertEqual(MODULE["SOURCE_ARTIFACT_DOI"], "10.5281/zenodo.23269323")
        self.assertEqual(MODULE["SOURCE_ARTIFACT_ROLE"], "provenance_only")
        self.assertEqual(MODULE["TAXONOMY_TITLE"], "Reconstruction Failure Modes")
        self.assertNotIn("NOTE_TITLE", MODULE)
        self.assertNotIn("ensure_paper", MODULE)

    def test_four_branches_and_eight_leaf_modes(self):
        branches = MODULE["BRANCHES"]
        self.assertEqual(len(branches), 4)
        self.assertEqual(sum(map(len, branches.values())), 8)
        self.assertEqual(branches["Referential Reconstruction Failure"],
                         ["Entity Substitution", "Merge Failure", "Split Failure", "Entity Omission"])
        self.assertEqual(branches["Semantic Coherence Failure"], ["Semantic Fragmentation"])
        self.assertEqual(branches["Temporal Reconstruction Failure"],
                         ["Temporal Discontinuity", "Temporal Misalignment"])
        self.assertEqual(branches["Contextual Adequacy Failure"], ["Contextual Displacement"])

    def test_published_concept_set_is_exactly_the_taxonomy_hierarchy(self):
        labels = MODULE["TAXONOMY_CONCEPT_LABELS"]
        self.assertEqual(len(labels), 13)
        self.assertEqual(len(set(labels)), 13)
        self.assertEqual(labels[0], "Reconstruction Failure Mode")
        self.assertNotIn("Entity Resolution Anomaly", labels)
        self.assertNotIn("Identity Collapse", labels)
        self.assertNotIn("Semantic Vulnerability", labels)
        self.assertNotIn("Semantic Robustness", labels)

    def test_all_taxonomy_concepts_use_canonical_vocabulary_uris(self):
        uris = MODULE["CONCEPT_URIS"]
        self.assertEqual(
            uris["Reconstruction Failure Mode"],
            "https://vocab.danielberanek.cz/dio-odi/#ReconstructionFailureMode",
        )
        self.assertEqual(
            uris["Entity Substitution"],
            "https://vocab.danielberanek.cz/dio-odi/#EntitySubstitution",
        )
        self.assertTrue(all(
            uri.startswith(MODULE["VOCAB_NAMESPACE"]) for uri in uris.values()
        ))

    def test_hierarchy_has_twelve_parent_to_child_edges(self):
        self.assertEqual(MODULE["HIERARCHY_EDGE_COUNT"], 12)
        hierarchy = [
            (MODULE["TAXONOMY_ROOT"], list(MODULE["BRANCHES"].keys())),
            *MODULE["BRANCHES"].items(),
        ]
        self.assertEqual(
            sum(len(children) for _, children in hierarchy), 12
        )

    def test_missing_hierarchy_predicate_is_allowed_only_for_creation_path(self):
        empty_result = (
            b'{"content":[],"page":{"size":100,"number":0,"total_elements":0,"total_pages":0}}'
        )
        with mock.patch.object(
            MODULE["common"], "request_bytes",
            return_value=(200, {}, empty_result),
        ):
            with self.assertRaisesRegex(MODULE["common"].SafeFailure, "found 0"):
                MODULE["predicate_by_label"]("token", "has subcategory")
            self.assertIsNone(
                MODULE["predicate_by_label"](
                    "token", "has subcategory", allow_missing=True
                )
            )

    def test_ambiguous_hierarchy_predicate_is_rejected(self):
        duplicate_result = (
            b'{"content":[{"id":"P1","label":"has subcategory"},'
            b'{"id":"P2","label":"has subcategory"}]}'
        )
        with mock.patch.object(
            MODULE["common"], "request_bytes",
            return_value=(200, {}, duplicate_result),
        ):
            with self.assertRaisesRegex(MODULE["common"].SafeFailure, "found 2"):
                MODULE["predicate_by_label"](
                    "token", "has subcategory", allow_missing=True
                )

    def test_custom_hierarchy_predicate_is_created_and_read_back_verified(self):
        common = MODULE["common"]
        with (
            mock.patch.object(common, "post_entity", return_value="P999") as post,
            mock.patch.object(common, "verify_entity") as verify,
        ):
            self.assertEqual(
                MODULE["create_predicate"]("token", "has subcategory"), "P999"
            )
        post.assert_called_once_with(
            "token",
            "predicates",
            {"label": "has subcategory"},
            "P",
            "Create ORKG predicate 'has subcategory'",
        )
        verify.assert_called_once_with(
            "token", "predicates", "P999", "has subcategory"
        )


if __name__ == "__main__":
    unittest.main()
