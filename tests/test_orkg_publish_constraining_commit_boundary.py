"""Tests for the ORKG publisher of Constraining the Commit Boundary arXiv v2."""
from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(
    str(ROOT / "scripts/orkg_publish_constraining_commit_boundary.py")
)


def atom_record(version: int = 2) -> bytes:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <id>http://arxiv.org/abs/2610.37407v{version}</id>
        <published>2026-10-27T15:22:00Z</published>
        <updated>2026-11-05T00:52:52Z</updated>
        <title>Constraining the Commit Boundary: A DIO/ODI-Informed Authorization Guardrail for Agentic Entity Resolution</title>
      </entry>
    </feed>
    """.encode("utf-8")


class ConstrainingCommitBoundaryPublicationTests(unittest.TestCase):
    def test_publication_identity_is_exactly_arxiv_v2(self):
        self.assertEqual(MODULE["ARXIV_ID"], "2610.37407")
        self.assertEqual(MODULE["ARXIV_DOI"], "10.48550/arXiv.2610.37407")
        self.assertEqual(MODULE["ARXIV_VERSION"], "v2")
        self.assertEqual(
            MODULE["ARXIV_VERSION_URL"],
            "https://arxiv.org/abs/2610.37407v2",
        )
        self.assertEqual(MODULE["FIRST_SUBMITTED_DATE"], "2026-10-27")
        self.assertEqual(MODULE["VERSION_DATE"], "2026-11-05")
        self.assertEqual(MODULE["PUBLICATION_DATE"], "2026-11-05")

    def test_atom_parser_extracts_the_versioned_identifier_and_dates(self):
        record = MODULE["parse_arxiv_record"](atom_record(2))
        self.assertEqual(record["version"], 2)
        self.assertEqual(record["published_date"], "2026-10-27")
        self.assertEqual(record["updated_date"], "2026-11-05")
        self.assertEqual(record["title"], MODULE["TITLE"])

    def test_arxiv_preflight_accepts_only_the_expected_v2_record(self):
        common = MODULE["common"]
        with patch.object(
            common, "request_bytes", return_value=(200, {}, atom_record(2))
        ):
            record = MODULE["verify_arxiv_v2"]
            verified = record()
        self.assertEqual(verified["version"], 2)
        self.assertEqual(verified["updated_date"], "2026-11-05")

    def test_arxiv_preflight_rejects_v1(self):
        common = MODULE["common"]
        with patch.object(
            common, "request_bytes", return_value=(200, {}, atom_record(1))
        ):
            with self.assertRaises(common.SafeFailure):
                MODULE["verify_arxiv_v2"]()

    def test_exact_37_references_from_v2_are_unique(self):
        references = MODULE["REFERENCES"]
        self.assertEqual(len(references), 37)
        self.assertEqual(len({item["uri"] for item in references}), 37)
        self.assertEqual(
            {item["existing_id"] for item in references if item.get("existing_id")},
            {"R2000464", "R2000463", "R2000442", "R2000482", "R2000524"},
        )
        self.assertEqual(
            {item["expected_class"] for item in references if item.get("expected_class")},
            {"Paper", "Dataset"},
        )

    def test_legacy_ayoola_reference_is_accepted_only_by_exact_id_uri_and_label(self):
        reference = next(
            item for item in MODULE["REFERENCES"]
            if item.get("existing_id") == "R2000464"
        )
        self.assertEqual(
            reference["uri"],
            "https://www.amazon.science/blog/improving-entity-linking-between-texts-and-knowledge-bases",
        )
        entity = {
            "id": "R2000464",
            "uri": reference["uri"],
            "label": reference["legacy_label"],
            "classes": [],
        }
        with patch.object(MODULE["common"], "get_json", return_value=entity):
            verified = MODULE["verify_reference_resource"]("token", reference)
        self.assertEqual(verified["id"], "R2000464")

    def test_legacy_manifest_dataset_is_accepted_only_by_exact_id_label_and_class(self):
        reference = next(
            item for item in MODULE["REFERENCES"]
            if item.get("existing_id") == "R2000442"
        )
        self.assertEqual(reference["uri"], "https://doi.org/10.5281/zenodo.21610934")
        self.assertIsNone(reference["legacy_resource_uri"])
        entity = {
            "id": "R2000442",
            "uri": None,
            "label": reference["legacy_label"],
            "classes": ["Dataset"],
        }
        with patch.object(MODULE["common"], "get_json", return_value=entity):
            verified = MODULE["verify_reference_resource"]("token", reference)
        self.assertEqual(verified["id"], "R2000442")

    def test_legacy_manifest_dataset_rejects_unexpected_label_or_class(self):
        reference = next(
            item for item in MODULE["REFERENCES"]
            if item.get("existing_id") == "R2000442"
        )
        for entity in (
            {
                "id": "R2000442",
                "uri": None,
                "label": "Unexpected Manifest label",
                "classes": ["Dataset"],
            },
            {
                "id": "R2000442",
                "uri": None,
                "label": reference["legacy_label"],
                "classes": [],
            },
            {
                "id": "R2000442",
                "uri": "https://doi.org/10.5281/zenodo.21610934",
                "label": reference["legacy_label"],
                "classes": ["Dataset"],
            },
        ):
            with self.subTest(entity=entity):
                with patch.object(MODULE["common"], "get_json", return_value=entity):
                    with self.assertRaises(MODULE["common"].SafeFailure):
                        MODULE["verify_reference_resource"]("token", reference)

    def test_legacy_crisis_reference_is_accepted_only_by_exact_id_label_and_class(self):
        reference = next(
            item for item in MODULE["REFERENCES"]
            if item.get("existing_id") == "R2000463"
        )
        self.assertEqual(reference["uri"], "https://doi.org/10.5281/zenodo.22257504")
        self.assertIsNone(reference["legacy_resource_uri"])
        entity = {
            "id": "R2000463",
            "uri": None,
            "label": reference["legacy_label"],
            "classes": ["Paper"],
        }
        with patch.object(MODULE["common"], "get_json", return_value=entity):
            verified = MODULE["verify_reference_resource"]("token", reference)
        self.assertEqual(verified["id"], "R2000463")

    def test_legacy_crisis_reference_rejects_unexpected_label_or_class(self):
        reference = next(
            item for item in MODULE["REFERENCES"]
            if item.get("existing_id") == "R2000463"
        )
        for entity in (
            {
                "id": "R2000463",
                "uri": None,
                "label": "Unexpected title",
                "classes": ["Paper"],
            },
            {
                "id": "R2000463",
                "uri": None,
                "label": reference["legacy_label"],
                "classes": [],
            },
        ):
            with self.subTest(entity=entity):
                with patch.object(MODULE["common"], "get_json", return_value=entity):
                    with self.assertRaises(MODULE["common"].SafeFailure):
                        MODULE["verify_reference_resource"]("token", reference)

    def test_legacy_ayoola_reference_rejects_uri_mismatch(self):
        reference = next(
            item for item in MODULE["REFERENCES"]
            if item.get("existing_id") == "R2000464"
        )
        entity = {
            "id": "R2000464",
            "uri": "https://example.org/not-the-source",
            "label": reference["legacy_label"],
            "classes": [],
        }
        with patch.object(MODULE["common"], "get_json", return_value=entity):
            with self.assertRaises(MODULE["common"].SafeFailure):
                MODULE["verify_reference_resource"]("token", reference)

    def test_legacy_ayoola_reference_rejects_unexpected_existing_label(self):
        reference = next(
            item for item in MODULE["REFERENCES"]
            if item.get("existing_id") == "R2000464"
        )
        entity = {
            "id": "R2000464",
            "uri": reference["uri"],
            "label": "Unexpected resource label",
            "classes": [],
        }
        with patch.object(MODULE["common"], "get_json", return_value=entity):
            with self.assertRaises(MODULE["common"].SafeFailure):
                MODULE["verify_reference_resource"]("token", reference)

    def test_prior_dio_odi_works_are_citations_not_derivation_sources(self):
        references = MODULE["REFERENCES"]
        by_id = {
            item.get("existing_id"): item
            for item in references
            if item.get("existing_id")
        }
        self.assertEqual(
            set(by_id),
            {"R2000464", "R2000463", "R2000442", "R2000482", "R2000524"},
        )
        self.assertEqual(
            MODULE["FORBIDDEN_PAPER_PREDICATES"],
            {"wikidata:P144", "P49028"},
        )
        self.assertNotIn("BASED_ON_PREDICATE", MODULE)

    def test_canonical_subjects_reuse_nineteen_reference_vocabulary_uris(self):
        subjects = MODULE["CANONICAL_SUBJECTS"]
        self.assertEqual(len(subjects), 19)
        self.assertEqual(len({local_id for _, local_id in subjects}), 19)
        uris = {
            MODULE["subject_uri"](label, local_id, MODULE["VOCAB_NAMESPACE"])
            for label, local_id in subjects
        }
        self.assertEqual(len(uris), 19)
        self.assertTrue(
            all(uri.startswith(MODULE["VOCAB_NAMESPACE"]) for uri in uris)
        )
        self.assertIn(
            "https://vocab.danielberanek.cz/dio-odi/#EntityOmission",
            uris,
        )

    def test_local_subjects_are_separate_from_the_canonical_vocabulary(self):
        subjects = MODULE["LOCAL_SUBJECTS"]
        self.assertEqual(len(subjects), 7)
        uris = {
            MODULE["subject_uri"](label, local_id, MODULE["MAPPING_NAMESPACE"])
            for label, local_id in subjects
        }
        self.assertEqual(len(uris), 7)
        self.assertTrue(
            all(uri.startswith(MODULE["MAPPING_NAMESPACE"]) for uri in uris)
        )
        self.assertNotEqual(
            MODULE["MAPPING_NAMESPACE"], MODULE["VOCAB_NAMESPACE"]
        )
        self.assertIn(
            "https://vocab.danielberanek.cz/mappings/agentic-er-architecture/#ApparentVerification",
            uris,
        )

    def test_companion_mapping_is_a_separate_versioned_creative_work(self):
        self.assertEqual(MODULE["MAPPING_CLASS_ID"], "CreativeWork")
        self.assertEqual(MODULE["MAPPING_VERSION"], "0.3.1")
        self.assertEqual(
            MODULE["MAPPING_URL"],
            "https://vocab.danielberanek.cz/mappings/agentic-er-architecture/",
        )
        self.assertTrue(MODULE["MAPPING_JSONLD_URL"].endswith(".jsonld"))
        self.assertTrue(MODULE["MAPPING_TURTLE_URL"].endswith(".ttl"))
        self.assertEqual(MODULE["RELATED_TO_PREDICATE"], "P15001")

    def test_research_fields_include_ai_information_science_and_semantic_web(self):
        self.assertEqual(
            MODULE["RESEARCH_FIELDS"],
            [
                ("R133", "Artificial Intelligence"),
                ("R278", "Information Science"),
                ("R141823", "Semantic Web"),
            ],
        )

    def test_mapping_subject_selection_does_not_promote_all_120_nodes_to_concepts(self):
        self.assertEqual(len(MODULE["LOCAL_SUBJECTS"]), 7)
        mapping_description = MODULE["MAPPING_DESCRIPTION"]
        self.assertIn("120 local", mapping_description)
        self.assertIn("206 qualified", mapping_description)
        self.assertIn("does not modify the Reference Vocabulary", mapping_description)


if __name__ == "__main__":
    unittest.main()
