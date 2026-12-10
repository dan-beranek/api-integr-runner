"""Tests for the ORKG Taxonomic Note Paper publisher."""
from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(str(ROOT / "scripts/orkg_publish_taxonomic_note.py"))


class TaxonomicNotePublicationTests(unittest.TestCase):
    def test_existing_paper_identity_and_publication_metadata(self):
        self.assertEqual(MODULE["PAPER_ID"], "R2000524")
        self.assertEqual(MODULE["PAPER_DOI"], "10.5281/zenodo.23269323")
        self.assertEqual(MODULE["PUBLICATION_DATE"], "2026-10-09")

    def test_required_predicate_labels_match_orkg_exact_case(self):
        labels = dict(MODULE["REQUIRED_PREDICATES"])
        self.assertEqual(labels["P121000"], "Cites")
        self.assertEqual(labels["wikidata:P144"], "based on")
        self.assertEqual(labels["hasSubject"], "has subject")

    def test_exact_three_references_and_two_derivation_sources(self):
        refs = MODULE["REFERENCES"]
        derived = MODULE["DERIVED_FROM"]
        self.assertEqual({item["id"] for item in refs}, {"R2000442", "R2000463", "R2000482"})
        self.assertEqual({item["id"] for item in derived}, {"R2000463", "R2000482"})
        self.assertEqual({item["doi"] for item in refs}, {
            "10.5281/zenodo.21610934",
            "10.5281/zenodo.22257503",
            "10.5281/zenodo.23226205",
        })

    def test_manifest_is_neither_derivation_source_nor_part_of(self):
        self.assertNotIn(MODULE["MANIFEST_ID"], {item["id"] for item in MODULE["DERIVED_FROM"]})
        self.assertEqual(MODULE["IS_PART_OF_PREDICATE"], "P49028")

    def test_seventeen_subjects_are_exact_and_uri_identified(self):
        concepts = MODULE["SUBJECT_CONCEPTS"]
        self.assertEqual(len(concepts), 17)
        self.assertEqual(len({item["id"] for item in concepts}), 17)
        self.assertEqual(len({item["local_id"] for item in concepts}), 17)
        self.assertEqual(
            MODULE["SUBJECT_URIS"]["Entity Omission"],
            "https://vocab.danielberanek.cz/dio-odi/#EntityOmission",
        )

    def test_taxonomy_structure_has_twelve_edges(self):
        hierarchy = MODULE["TAXONOMY_HIERARCHY"]
        self.assertEqual(len(hierarchy), 5)
        self.assertEqual(sum(len(children) for children in hierarchy.values()), 12)

    def test_tib_validation_checks_seventeen_terms_and_hierarchy(self):
        terms = []
        by_label = {}
        for concept in MODULE["SUBJECT_CONCEPTS"]:
            label = concept["label"]
            term = {
                "iri": MODULE["SUBJECT_URIS"][label],
                "label": label,
                "is_obsolete": False,
                "is_defining_ontology": True,
                "annotation": {
                    "preferred label": [label],
                    "is in scheme": [MODULE["VOCAB_SCHEME_URI"]],
                    "Source": ["https://doi.org/10.5281/zenodo.23269323"],
                },
            }
            terms.append(term)
            by_label[label] = term

        for parent, children in MODULE["TAXONOMY_HIERARCHY"].items():
            by_label[parent]["annotation"]["has narrower"] = [
                MODULE["SUBJECT_URIS"][child] for child in children
            ]
            for child in children:
                by_label[child]["annotation"]["has broader"] = [
                    MODULE["SUBJECT_URIS"][parent]
                ]

        result = MODULE["validate_tib_terms"](terms)
        self.assertEqual(result["verified_subject_count"], 17)
        self.assertEqual(result["verified_hierarchy_edge_count"], 12)

        by_label["Entity Omission"]["annotation"]["has broader"] = [
            MODULE["SUBJECT_URIS"]["Semantic Coherence Failure"]
        ]
        with self.assertRaises(MODULE["common"].SafeFailure):
            MODULE["validate_tib_terms"](terms)

    def test_tib_validation_rejects_missing_provenance(self):
        terms = []
        by_label = {}
        for concept in MODULE["SUBJECT_CONCEPTS"]:
            label = concept["label"]
            term = {
                "iri": MODULE["SUBJECT_URIS"][label],
                "label": label,
                "is_obsolete": False,
                "is_defining_ontology": True,
                "annotation": {
                    "preferred label": [label],
                    "is in scheme": [MODULE["VOCAB_SCHEME_URI"]],
                    "Source": [] if label == "Identity Collapse" else ["source"],
                },
            }
            terms.append(term)
            by_label[label] = term
        for parent, children in MODULE["TAXONOMY_HIERARCHY"].items():
            by_label[parent]["annotation"]["has narrower"] = [
                MODULE["SUBJECT_URIS"][child] for child in children
            ]
            for child in children:
                by_label[child]["annotation"]["has broader"] = [
                    MODULE["SUBJECT_URIS"][parent]
                ]
        with self.assertRaises(MODULE["common"].SafeFailure):
            MODULE["validate_tib_terms"](terms)

    def test_legacy_statement_update_is_in_place_and_uses_put(self):
        common = MODULE["common"]
        with (
            patch.object(common, "request_bytes", return_value=(204, {}, b"")) as request,
            patch.object(common, "verify_statement") as verify,
        ):
            MODULE["update_statement"]("token", "S6838576", "R2000525")

        args, kwargs = request.call_args
        self.assertEqual(args[0], f"{common.ORKG_BASE}/api/statements/S6838576")
        self.assertEqual(kwargs["method"], "PUT")
        self.assertEqual(
            kwargs["data"],
            b'{"subject_id": "R2000524", "predicate_id": "hasSubject", "object_id": "R2000525"}',
        )
        verify.assert_called_once_with(
            "token", "S6838576", "R2000524", "hasSubject", "R2000525"
        )

    def test_legacy_statement_update_rejects_non_success_status(self):
        common = MODULE["common"]
        with patch.object(common, "request_bytes", return_value=(403, {}, b"")):
            with self.assertRaises(common.SafeFailure):
                MODULE["update_statement"]("token", "S6838576", "R2000525")


if __name__ == "__main__":
    unittest.main()
