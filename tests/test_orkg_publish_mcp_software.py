"""Tests for the DIO/ODI MCP software publisher."""
from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
class ModuleNamespace(dict):
    """Expose runpy's module globals as both mapping and patchable attributes."""

    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    def __setattr__(self, name, value):
        self[name] = value

    def __delattr__(self, name):
        try:
            del self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc


MODULE = ModuleNamespace(runpy.run_path(str(ROOT / "scripts/orkg_publish_mcp_software.py")))

PUBLISHER_GLOBALS = MODULE["main"].__globals__
RELEASES = MODULE["RELEASES"]
ERROR = MODULE["MCPSoftwarePublicationError"]


def zenodo_fixture(release):
    return {
        "id": release["record_id"],
        "status": "published",
        "doi": release["doi"],
        "conceptdoi": MODULE["CONCEPT_DOI"],
        "conceptrecid": "24123228",
        "metadata": {
            "doi": release["doi"],
            "title": MODULE["ZENODO_TITLE"],
            "version": release["version"],
            "publication_date": release["publication_date"],
            "resource_type": {"type": "software"},
            "creators": [
                {"name": "Beránek, Daniel", "orcid": MODULE["AUTHOR_ORCID"]}
            ],
        },
    }


class MCPSoftwarePublisherTests(unittest.TestCase):
    def test_only_three_confirmed_archived_releases_are_projected(self):
        self.assertEqual(
            [(x["version"], x["doi"], x["record_id"]) for x in RELEASES],
            [
                ("0.1.1", "10.5281/zenodo.24123229", 24123229),
                ("0.1.5", "10.5281/zenodo.24883911", 24883911),
                ("0.1.6", "10.5281/zenodo.25073686", 25073686),
            ],
        )
        self.assertEqual(
            [x["publication_date"] for x in RELEASES],
            ["2026-11-11", "2026-12-06", "2026-12-10"],
        )

    def test_concept_doi_and_version_dois_are_separate_identities(self):
        concept_doi = MODULE["CONCEPT_DOI"]
        version_dois = [x["doi"] for x in RELEASES]
        self.assertNotIn(concept_doi, version_dois)
        self.assertEqual(len(version_dois), len(set(version_dois)))

    def test_project_and_release_labels_are_deterministic(self):
        self.assertEqual(MODULE["PROJECT_LABEL"], "DIO/ODI MCP (concept DOI)")
        self.assertEqual(
            [MODULE["release_label"](release) for release in RELEASES],
            [
                "Daniel Beránek (2026) — DIO/ODI MCP (Version 0.1.1, software release)",
                "Daniel Beránek (2026) — DIO/ODI MCP (Version 0.1.5, software release)",
                "Daniel Beránek (2026) — DIO/ODI MCP (Version 0.1.6, software release)",
            ],
        )

    def test_project_metadata_contains_repository_and_three_service_urls(self):
        specs = MODULE["project_metadata_specs"]()
        by_predicate = {item["predicate_id"]: item for item in specs}
        self.assertEqual(
            by_predicate[MODULE["CODE_REPOSITORY_PREDICATE"][0]]["objects"],
            [{
                "label": MODULE["CODE_REPOSITORY_URL"],
                "datatype": "xsd:anyURI",
            }],
        )
        self.assertEqual(
            {
                item["label"]
                for item in by_predicate[MODULE["URL_PREDICATE"][0]]["objects"]
            },
            {
                MODULE["SERVICE_HOME_URL"],
                MODULE["MCP_ENDPOINT_URL"],
                MODULE["API_CATALOG_URL"],
            },
        )
        self.assertTrue(by_predicate[MODULE["URL_PREDICATE"][0]]["allow_multiple"])
        self.assertEqual(
            by_predicate[MODULE["AUTHOR_PREDICATE"][0]]["objects"],
            [{"resource_id": MODULE["AUTHOR_ID"]}],
        )

    def test_release_metadata_has_version_doi_url_date_and_author(self):
        specs = MODULE["release_metadata_specs"](RELEASES[-1])
        by_predicate = {item["predicate_id"]: item["objects"] for item in specs}
        self.assertEqual(
            by_predicate[MODULE["VERSION_PREDICATE"][0]],
            [{"label": "0.1.6", "datatype": "xsd:string"}],
        )
        self.assertEqual(
            by_predicate[MODULE["DOI_PREDICATE"][0]],
            [{"label": "10.5281/zenodo.25073686", "datatype": "xsd:string"}],
        )
        self.assertEqual(
            by_predicate[MODULE["PUBLICATION_DATE_PREDICATE"][0]],
            [{"label": "2026-12-10", "datatype": "xsd:date"}],
        )
        self.assertEqual(
            by_predicate[MODULE["AUTHOR_PREDICATE"][0]],
            [{"resource_id": MODULE["AUTHOR_ID"]}],
        )

    def test_graph_projection_has_the_expected_19_typed_edges(self):
        ids = {
            "project": "R-project",
            "releases": {
                "0.1.1": "R-011",
                "0.1.5": "R-015",
                "0.1.6": "R-016",
            },
        }
        edges = set(MODULE["graph_edges"](ids))
        self.assertEqual(len(edges), 19)
        for release_id in ("R-011", "R-015", "R-016"):
            self.assertIn(
                ("R-project", "hasPublishedVersion", release_id),
                edges,
            )
            self.assertIn(
                (release_id, "P184113", MODULE["REFERENCE_MODEL_ID"]),
                edges,
            )
            for target in (
                MODULE["REFERENCE_MODEL_ID"],
                MODULE["TAXONOMY_NOTE_ID"],
                MODULE["COMMIT_BOUNDARY_PAPER_ID"],
            ):
                self.assertIn((release_id, "P121000", target), edges)
        self.assertIn(("R-015", "P184097", "R-011"), edges)
        self.assertIn(("R-016", "P184097", "R-015"), edges)
        self.assertIn(
            ("R-016", MODULE["RELATED_TO_PREDICATE"][0], MODULE["REFERENCE_VOCABULARY_ID"]),
            edges,
        )
        self.assertIn(
            ("R-016", MODULE["RELATED_TO_PREDICATE"][0], MODULE["AGENTIC_ER_MAPPING_ID"]),
            edges,
        )
        self.assertNotIn(
            ("R-011", MODULE["RELATED_TO_PREDICATE"][0], MODULE["REFERENCE_VOCABULARY_ID"]),
            edges,
        )
        self.assertNotIn(("R-project", "P184097", "R-016"), edges)

    def test_zenodo_release_preflight_accepts_matching_published_software(self):
        release = RELEASES[-1]
        result = MODULE["validate_zenodo_record"](zenodo_fixture(release), release)
        self.assertEqual(result["doi"], release["doi"])
        self.assertEqual(result["version"], release["version"])
        self.assertEqual(result["concept_doi"], MODULE["CONCEPT_DOI"])

    def test_zenodo_release_preflight_rejects_concept_doi_collapse(self):
        release = RELEASES[-1]
        record = zenodo_fixture(release)
        record["conceptdoi"] = release["doi"]
        with self.assertRaisesRegex(ERROR, "different Concept DOI"):
            MODULE["validate_zenodo_record"](record, release)

    def test_zenodo_release_preflight_rejects_unpublished_or_wrong_version(self):
        release = RELEASES[-1]
        record = zenodo_fixture(release)
        record["status"] = "draft"
        with self.assertRaisesRegex(ERROR, "not published"):
            MODULE["validate_zenodo_record"](record, release)

        record = zenodo_fixture(release)
        record["metadata"]["version"] = "0.1.5"
        with self.assertRaisesRegex(ERROR, "version metadata changed"):
            MODULE["validate_zenodo_record"](record, release)

    def test_zenodo_release_preflight_requires_author_orcid(self):
        release = RELEASES[-1]
        record = zenodo_fixture(release)
        record["metadata"]["creators"][0]["orcid"] = "0000-0000-0000-0000"
        with self.assertRaisesRegex(ERROR, "Expected ORCID"):
            MODULE["validate_zenodo_record"](record, release)

    def test_software_resource_is_reused_only_by_exact_uri_label_and_class(self):
        item = {
            "id": "R-existing",
            "label": MODULE["PROJECT_LABEL"],
            "uri": MODULE["CONCEPT_DOI_URI"],
            "classes": ["Software"],
        }
        with (
            patch.object(MODULE["common"], "find_resources_by_uri", return_value=[item]),
            patch.object(MODULE["common"], "find_resources_by_exact_label", return_value=[item]),
        ):
            resolved = MODULE["resolve_software_resource"](
                "token",
                label=MODULE["PROJECT_LABEL"],
                uri=MODULE["CONCEPT_DOI_URI"],
            )
        self.assertEqual(resolved["id"], "R-existing")

    def test_software_resource_resolution_rejects_ambiguous_or_conflicting_identity(self):
        item = {
            "id": "R-one",
            "label": MODULE["PROJECT_LABEL"],
            "uri": MODULE["CONCEPT_DOI_URI"],
            "classes": ["Software"],
        }
        with (
            patch.object(MODULE["common"], "find_resources_by_uri", return_value=[item, item]),
            patch.object(MODULE["common"], "find_resources_by_exact_label", return_value=[item]),
            self.assertRaisesRegex(ERROR, "Multiple ORKG resources"),
        ):
            MODULE["resolve_software_resource"](
                "token",
                label=MODULE["PROJECT_LABEL"],
                uri=MODULE["CONCEPT_DOI_URI"],
            )

        conflict = dict(item, label="Unrelated software")
        with (
            patch.object(MODULE["common"], "find_resources_by_uri", return_value=[conflict]),
            patch.object(MODULE["common"], "find_resources_by_exact_label", return_value=[]),
            self.assertRaisesRegex(ERROR, "conflicting label"),
        ):
            MODULE["resolve_software_resource"](
                "token",
                label=MODULE["PROJECT_LABEL"],
                uri=MODULE["CONCEPT_DOI_URI"],
            )

    def test_software_resource_resolution_does_not_adopt_label_only_match(self):
        item = {"id": "R-legacy", "label": MODULE["PROJECT_LABEL"], "uri": None, "classes": ["Software"]}
        with (
            patch.object(MODULE["common"], "find_resources_by_uri", return_value=[]),
            patch.object(MODULE["common"], "find_resources_by_exact_label", return_value=[item]),
            self.assertRaisesRegex(ERROR, "without the required canonical DOI URI"),
        ):
            MODULE["resolve_software_resource"](
                "token",
                label=MODULE["PROJECT_LABEL"],
                uri=MODULE["CONCEPT_DOI_URI"],
            )

    def test_property_preflight_accepts_expected_subset_and_rejects_conflicts(self):
        project_id = "R-project"
        predicate_id = MODULE["URL_PREDICATE"][0]
        specs = [
            {"label": MODULE["SERVICE_HOME_URL"], "datatype": "xsd:anyURI"},
            {"label": MODULE["MCP_ENDPOINT_URL"], "datatype": "xsd:anyURI"},
            {"label": MODULE["API_CATALOG_URL"], "datatype": "xsd:anyURI"},
        ]
        rows = [
            {"object": {"id": "L-home", "label": MODULE["SERVICE_HOME_URL"], "datatype": "xsd:anyURI"}},
            {"object": {"id": "L-mcp", "label": MODULE["MCP_ENDPOINT_URL"], "datatype": "xsd:anyURI"}},
        ]
        with patch.dict(PUBLISHER_GLOBALS, fetch_property_statements=Mock(return_value=rows)):
            MODULE["assert_property_state"](
                "token",
                subject_id=project_id,
                predicate_id=predicate_id,
                specs=specs,
                allow_multiple=True,
            )
            with self.assertRaisesRegex(ERROR, "incomplete"):
                MODULE["assert_property_state"](
                    "token",
                    subject_id=project_id,
                    predicate_id=predicate_id,
                    specs=specs,
                    allow_multiple=True,
                    require_complete=True,
                )

        conflicting = rows + [
            {"object": {"id": "L-other", "label": "https://example.org/other", "datatype": "xsd:anyURI"}}
        ]
        with patch.dict(PUBLISHER_GLOBALS, fetch_property_statements=Mock(return_value=conflicting)):
            with self.assertRaisesRegex(ERROR, "conflicting values"):
                MODULE["assert_property_state"](
                    "token",
                    subject_id=project_id,
                    predicate_id=predicate_id,
                    specs=specs,
                    allow_multiple=True,
                )

    def test_preflight_edge_skips_missing_endpoint_and_checks_resolved_edges(self):
        edges = [
            ("R-project", "hasPublishedVersion", "PENDING_RELEASE"),
            ("R-existing", "P121000", MODULE["REFERENCE_MODEL_ID"]),
        ]
        resolved = {"R-project", "R-existing"}
        fetch = Mock(return_value=[])
        with patch.dict(PUBLISHER_GLOBALS, fetch_exact_edge=fetch):
            MODULE["preflight_edges"]("token", edges, resolved)
        fetch.assert_called_once_with(
            "token",
            "R-existing",
            "P121000",
            MODULE["REFERENCE_MODEL_ID"],
        )

    def test_ensure_statement_reuses_existing_exact_edge(self):
        row = {"id": "S-existing"}
        with (
            patch.object(MODULE["common"], "get_statements", return_value=[row]),
            patch.object(MODULE["common"], "post_entity") as post,
        ):
            result = MODULE["ensure_statement"](
                "token", "R1", "P1", "R2"
            )
        self.assertEqual(result, ("S-existing", False))
        post.assert_not_called()

    def test_ensure_statement_rejects_duplicate_edges_without_writing(self):
        rows = [{"id": "S1"}, {"id": "S2"}]
        with (
            patch.dict(PUBLISHER_GLOBALS, fetch_exact_edge=Mock(return_value=rows)),
            patch.object(MODULE["common"], "post_entity") as post,
            self.assertRaisesRegex(ERROR, "Duplicate ORKG edge"),
        ):
            MODULE["ensure_statement"]("token", "R1", "P1", "R2")
        post.assert_not_called()

    def test_ensure_statement_creates_and_reads_back_a_missing_edge(self):
        with (
            patch.dict(PUBLISHER_GLOBALS, fetch_exact_edge=Mock(return_value=[])),
            patch.object(MODULE["common"], "post_entity", return_value="S-new") as post,
            patch.object(MODULE["common"], "verify_statement") as verify,
        ):
            result = MODULE["ensure_statement"]("token", "R1", "P1", "R2")
        self.assertEqual(result, ("S-new", True))
        post.assert_called_once()
        verify.assert_called_once_with("token", "S-new", "R1", "P1", "R2")


if __name__ == "__main__":
    unittest.main()
