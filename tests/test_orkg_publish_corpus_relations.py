"""Tests for the typed DIO/ODI corpus relationship publisher."""
from __future__ import annotations

import runpy
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(
    str(ROOT / "scripts/orkg_publish_corpus_relations.py")
)

RELATIONS = [
    {"subject": "reference-model", "relation": "references", "object": "manifest-v1", "approved_for_zenodo": True},
    {"subject": "reference-model", "relation": "references", "object": "dio-conceptual-framework", "approved_for_zenodo": True},
    {"subject": "reference-model", "relation": "references", "object": "crisis-entity-resolution", "approved_for_zenodo": True},
    {"subject": "reference-model", "relation": "references", "object": "commit-boundary-paper", "approved_for_zenodo": True},
    {"subject": "reference-model", "relation": "references", "object": "external:hem-2026", "approved_for_zenodo": True},
    {"subject": "reference-model", "relation": "isDerivedFrom", "object": "mvdio", "approved_for_zenodo": True},
    {"subject": "reference-model", "relation": "isDerivedFrom", "object": "taxonomic-note", "approved_for_zenodo": True},
    {"subject": "reference-model", "relation": "isDocumentedBy", "object": "https://danielberanek.cz/manifest-dio/", "approved_for_zenodo": True},
    # A relation explicitly excluded from the automatic projection must remain excluded.
    {"subject": "reference-model", "relation": "isIdenticalTo", "object": "https://vocab.danielberanek.cz/dio-odi/#", "approved_for_zenodo": False},
]

METADATA = {"relations": {"relations": RELATIONS}}

RELEASE_IDS = {
    "0.5.0": "R-version-050",
    "0.8.0": "R-version-080",
    "0.9.0": "R-version-090",
}

RESOURCE_IDS = {
    "concept": "R-model-concept",
    "vocabulary_scheme": "R-vocabulary-scheme",
    "vocabulary_versions": {
        "0.2.0": "R-vocabulary-v020",
        "0.2.1": "R-vocabulary-v021",
        "0.2.2": "R-vocabulary-v022",
    },
    "release_vocabulary_versions": {
        "0.5.0": "0.2.0",
        "0.8.0": "0.2.1",
        "0.9.0": "0.2.2",
    },
    "hub": "R-hub",
    "internal": {
        "manifest-v1": "R-manifest",
        "dio-conceptual-framework": "R-framework",
        "crisis-entity-resolution": "R-crisis",
        "mvdio": "R-mvdio",
        "taxonomic-note": "R-taxonomy",
        "commit-boundary-paper": "R-commit-boundary",
    },
    "external": {
        "hem-2026": {"resource_id": "R-hem"},
        "opa-core-docs": {"resource_id": "R-opa"},
        "opa-decision-logs": {"resource_id": "R-opa-logs"},
        "opa-bundles": {"resource_id": "R-opa-bundles"},
        "cedar-authorization-guide": {"resource_id": "R-cedar-auth"},
        "cedar-policy-syntax": {"resource_id": "R-cedar-syntax"},
    },
}


class CorpusRelationPublisherTests(unittest.TestCase):
    def test_reference_model_concept_doi_and_current_release_doi_are_distinct(self):
        self.assertEqual(
            MODULE["REFERENCE_MODEL_CONCEPT_URI"],
            "https://doi.org/10.5281/zenodo.23272897",
        )
        self.assertEqual(
            MODULE["REFERENCE_MODEL_V050_DOI"],
            "10.5281/zenodo.23643845",
        )
        self.assertNotEqual(
            MODULE["REFERENCE_MODEL_CONCEPT_URI"],
            "https://doi.org/10.5281/zenodo.24085589",
        )

    def test_reference_model_relations_require_all_approved_typed_edges(self):
        selected = MODULE["reference_model_relations"](METADATA["relations"])
        keys = {(item["relation"], item["object"]) for item in selected}
        self.assertIn(("isDerivedFrom", "mvdio"), keys)
        self.assertIn(("isDerivedFrom", "taxonomic-note"), keys)
        self.assertIn(("references", "external:hem-2026"), keys)
        self.assertNotIn(
            ("isIdenticalTo", "https://vocab.danielberanek.cz/dio-odi/#"),
            keys,
        )

    def test_edge_projection_keeps_concept_doi_and_version_dois_as_separate_nodes(self):
        edges = MODULE["build_edge_specs"](
            METADATA, RELEASE_IDS, RESOURCE_IDS
        )
        edge_set = set(edges)

        self.assertIn(
            ("R-model-concept", "hasPublishedVersion", "R-version-050"),
            edge_set,
        )
        self.assertIn(
            ("R-model-concept", "hasPublishedVersion", "R-version-080"),
            edge_set,
        )
        self.assertIn(
            ("R-model-concept", "hasPublishedVersion", "R-version-090"),
            edge_set,
        )
        self.assertIn(
            ("R-version-090", "P184097", "R-version-080"),
            edge_set,
        )
        self.assertNotIn(
            ("R-version-090", "hasPublishedVersion", "R-model-concept"),
            edge_set,
        )

    def test_derived_from_is_mapped_to_based_on_and_references_to_cites(self):
        edge_set = set(
            MODULE["build_edge_specs"](METADATA, RELEASE_IDS, RESOURCE_IDS)
        )
        current = "R-version-090"
        self.assertIn((current, "wikidata:P144", "R-mvdio"), edge_set)
        self.assertIn((current, "wikidata:P144", "R-taxonomy"), edge_set)
        self.assertIn((current, "P121000", "R-manifest"), edge_set)
        self.assertIn((current, "P121000", "R-framework"), edge_set)
        self.assertIn((current, "P121000", "R-crisis"), edge_set)
        self.assertIn((current, "P121000", "R-commit-boundary"), edge_set)

    def test_external_references_point_to_resolved_source_resources(self):
        edge_set = set(
            MODULE["build_edge_specs"](METADATA, RELEASE_IDS, RESOURCE_IDS)
        )
        expected_external = {
            "R-hem",
            "R-opa",
            "R-opa-logs",
            "R-opa-bundles",
            "R-cedar-auth",
            "R-cedar-syntax",
        }
        actual_external = {
            object_id
            for subject, predicate, object_id in edge_set
            if subject == "R-version-090" and predicate == "P121000"
        } & expected_external
        self.assertEqual(actual_external, expected_external)

    def test_reference_model_versions_link_to_the_matching_vocabulary_versions(self):
        edge_set = set(
            MODULE["build_edge_specs"](METADATA, RELEASE_IDS, RESOURCE_IDS)
        )
        self.assertIn(
            ("R-version-050", "P17", "R-vocabulary-v020"),
            edge_set,
        )
        self.assertIn(
            ("R-version-080", "P17", "R-vocabulary-v021"),
            edge_set,
        )
        self.assertIn(
            ("R-version-090", "P17", "R-vocabulary-v022"),
            edge_set,
        )
        self.assertNotIn(
            ("R-version-080", "P17", "R-vocabulary-v020"),
            edge_set,
        )
        self.assertNotIn(
            ("R-version-090", "P17", "R-vocabulary-v020"),
            edge_set,
        )

    def test_vocabulary_concept_scheme_has_three_published_versions(self):
        edge_set = set(
            MODULE["build_edge_specs"](METADATA, RELEASE_IDS, RESOURCE_IDS)
        )
        for version in ("020", "021", "022"):
            self.assertIn(
                (
                    "R-vocabulary-scheme",
                    "hasPublishedVersion",
                    f"R-vocabulary-v{version}",
                ),
                edge_set,
            )
        self.assertIn(
            ("R-model-concept", "P17", "R-vocabulary-scheme"),
            edge_set,
        )

    def test_paper_cites_the_exact_vocabulary_version_not_the_concept_or_scheme(self):
        edge_set = set(
            MODULE["build_edge_specs"](METADATA, RELEASE_IDS, RESOURCE_IDS)
        )
        self.assertIn(
            ("R2001008", "P121000", "R-vocabulary-v020"),
            edge_set,
        )
        self.assertNotIn(
            ("R2001008", "P121000", "R-vocabulary-scheme"),
            edge_set,
        )
        self.assertNotIn(
            ("R2001008", "P121000", "R-model-concept"),
            edge_set,
        )

    def test_hub_documentation_link_is_not_misclassified_as_a_citation(self):
        edge_set = set(
            MODULE["build_edge_specs"](METADATA, RELEASE_IDS, RESOURCE_IDS)
        )
        self.assertIn(
            ("R-version-090", "P221074", "R-hub"),
            edge_set,
        )
        self.assertNotIn(
            ("R-version-090", "P121000", "R-hub"),
            edge_set,
        )


    def test_statement_deletion_uses_the_current_id_path_endpoint(self):
        token = "test-token"
        with patch.object(MODULE["common"], "request_bytes", return_value=(204, {}, b"")) as request:
            status = MODULE["delete_statement"](token, "S6839162")

        self.assertEqual(status, 204)
        request.assert_called_once_with(
            f'{MODULE["ORKG_BASE"]}/api/statements/S6839162',
            method="DELETE",
            headers=MODULE["common"].api_headers(token),
        )


    def test_statement_lookup_errors_include_graph_coordinates(self):
        failure = MODULE["common"].SafeFailure(
            "GET failed with HTTP 404 for https://orkg.org/api/statements."
        )
        with patch.object(MODULE["common"], "get_statements", side_effect=failure):
            with self.assertRaises(MODULE["CorpusRelationError"]) as error:
                MODULE["fetch_statements"](
                    "test-token",
                    context="diagnostic probe",
                    subject_id="R-subject",
                    predicate_id="P-predicate",
                    object_id="R-object",
                )

        message = str(error.exception)
        self.assertIn("diagnostic probe", message)
        self.assertIn("subject_id='R-subject'", message)
        self.assertIn("predicate_id='P-predicate'", message)
        self.assertIn("object_id='R-object'", message)



if __name__ == "__main__":
    unittest.main()
