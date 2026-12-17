"""Tests for the read-only live DIO/ODI ORKG preflight."""
from __future__ import annotations

import json
import runpy
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(
    str(ROOT / "scripts/orkg_preflight_dio_odi_concepts.py")
)


class LivePreflightTests(unittest.TestCase):
    def test_statement_fields_preserve_resource_and_literal_identity(self):
        statement = {
            "id": "S1",
            "subject": {"id": "R1", "label": "Alpha"},
            "predicate": {"id": "P26", "label": "doi"},
            "object": {"id": "L1", "label": "10.5281/zenodo.11111111", "datatype": "xsd:string"},
        }
        result = MODULE["statement_fields"](statement)
        self.assertEqual(result["statement_id"], "S1")
        self.assertEqual(result["subject_id"], "R1")
        self.assertEqual(result["predicate_id"], "P26")
        self.assertEqual(result["object_id"], "L1")
        self.assertEqual(result["object_label"], "10.5281/zenodo.11111111")
        self.assertEqual(result["object_datatype"], "xsd:string")

    def test_relation_audit_reports_exact_match(self):
        edges = [
            {
                "subject_resource_id": "R1",
                "predicate_id": "P15001",
                "object_resource_id": "R2",
            }
        ]
        records = {
            "R1": {
                "statements": [{
                    "subject_id": "R1",
                    "predicate_id": "P15001",
                    "object_id": "R2",
                    "statement_id": "S1",
                }]
            },
            "R2": {"statements": []},
        }
        result = MODULE["relation_audit"](edges, {"R1", "R2"}, records)
        self.assertEqual(result["status"], "exact_match")
        self.assertEqual(result["expected_edge_count"], 1)
        self.assertEqual(result["actual_edge_count"], 1)
        self.assertEqual(result["missing_edges"], [])
        self.assertEqual(result["extra_edges"], [])
        self.assertEqual(result["duplicate_edges"], [])

    def test_relation_audit_reports_missing_extra_and_duplicate_edges(self):
        edges = [
            {
                "subject_resource_id": "R1",
                "predicate_id": "P15001",
                "object_resource_id": "R2",
            }
        ]
        records = {
            "R1": {
                "statements": [
                    {
                        "subject_id": "R1",
                        "predicate_id": "P15001",
                        "object_id": "R2",
                        "statement_id": "S1",
                    },
                    {
                        "subject_id": "R1",
                        "predicate_id": "P15001",
                        "object_id": "R2",
                        "statement_id": "S2",
                    },
                    {
                        "subject_id": "R1",
                        "predicate_id": "P17",
                        "object_id": "R3",
                        "statement_id": "S3",
                    },
                ]
            },
            "R2": {"statements": []},
        }
        result = MODULE["relation_audit"](edges, {"R1", "R2", "R3"}, records)
        self.assertEqual(result["status"], "drift_detected")
        self.assertEqual(len(result["duplicate_edges"]), 1)
        self.assertEqual(len(result["extra_edges"]), 1)
        self.assertEqual(result["missing_edges"], [])

    def test_identifier_projection_keeps_doi_and_url_only(self):
        records = {
            "R1": {
                "statements": [
                    {
                        "statement_id": "S1",
                        "predicate_id": "P26",
                        "predicate_label": "doi",
                        "object_label": "10.5281/zenodo.11111111",
                    },
                    {
                        "statement_id": "S2",
                        "predicate_id": "url",
                        "predicate_label": "url",
                        "object_label": "https://zenodo.org/records/11111111",
                    },
                    {
                        "statement_id": "S3",
                        "predicate_id": "P14",
                        "predicate_label": "description",
                        "object_label": "Not an identifier",
                    },
                ]
            }
        }
        result = MODULE["identifier_statements"](records, ["R1"])
        self.assertEqual(len(result["R1"]), 2)
        self.assertEqual(
            {item["value"] for item in result["R1"]},
            {
                "10.5281/zenodo.11111111",
                "https://zenodo.org/records/11111111",
            },
        )

    def test_resource_identity_requires_exact_id_label_uri_and_concept_class(self):
        mapping = {
            "orkg_resource_id": "R1",
            "preferred_label": "Alpha",
            "concept_uri": "https://vocab.danielberanek.cz/dio-odi/#Alpha",
        }
        with mock.patch.dict(
            MODULE["resource_identity"].__globals__,
            {"fetch_api": lambda path: {
                "id": "R1",
                "label": "Alpha",
                "uri": "https://vocab.danielberanek.cz/dio-odi/#Alpha",
                "classes": ["C139003"],
                "created_at": "2026-01-01",
            }},
        ):
            result = MODULE["resource_identity"](mapping)
        self.assertEqual(result["status"], "verified_live")
        self.assertEqual(result["errors"], [])

    def test_resource_identity_detects_wrong_class_and_canonical_uri(self):
        mapping = {
            "orkg_resource_id": "R1",
            "preferred_label": "Alpha",
            "concept_uri": "https://vocab.danielberanek.cz/dio-odi/#Alpha",
        }
        with mock.patch.dict(
            MODULE["resource_identity"].__globals__,
            {"fetch_api": lambda path: {
                "id": "R1",
                "label": "Alpha",
                "uri": "https://example.org/Alpha",
                "classes": ["C123"],
            }},
        ):
            result = MODULE["resource_identity"](mapping)
        self.assertEqual(result["status"], "mismatch")
        self.assertIn("canonical_uri_mismatch", result["errors"])
        self.assertIn("concept_class_missing", result["errors"])

    def test_legacy_p0_migration_plan_preserves_statement_ids_and_never_writes(self):
        statements = [
            {
                "statement_id": "S1",
                "subject_id": "R2000482",
                "predicate_id": "P0",
                "object_id": "R2000483",
                "object_label": "Digital Identity Optimization",
            },
            {
                "statement_id": "S2",
                "subject_id": "R2000482",
                "predicate_id": "P0",
                "object_id": "R_NOT_IN_VOCAB",
                "object_label": "Unknown resource",
            },
        ]
        predicate = {"id": "hasSubject", "actual_label": "has subject", "status": "verified"}
        plan = MODULE["plan_legacy_subject_migration"](
            statements, {"R2000483"}, predicate,
            source_paper_resource_id="R2000482",
            source_paper_title="Minimum Viable Digital Identity Optimization (DIO)",
        )
        self.assertEqual(plan["candidate_count"], 1)
        self.assertEqual(plan["excluded_count"], 1)
        self.assertEqual(plan["candidates"][0]["statement_id"], "S1")
        self.assertEqual(plan["candidates"][0]["proposed_operation"], "update_existing_statement_predicate_in_place")
        self.assertEqual(plan["candidates"][0]["proposed_predicate_id"], "hasSubject")
        self.assertFalse(plan["production_writes_performed"])
        self.assertFalse(plan["candidates"][0]["production_write_performed"])
        self.assertEqual(plan["excluded"][0]["statement_id"], "S2")

    def test_legacy_p0_migration_is_blocked_if_has_subject_is_not_verified(self):
        statements = [{
            "statement_id": "S1",
            "subject_id": "R2000482",
            "predicate_id": "P0",
            "object_id": "R2000483",
            "object_label": "Digital Identity Optimization",
        }]
        plan = MODULE["plan_legacy_subject_migration"](
            statements,
            {"R2000483"},
            {"id": "hasSubject", "actual_label": "incorrect", "status": "label_mismatch"},
            source_paper_resource_id="R2000482",
            source_paper_title="Minimum Viable Digital Identity Optimization (DIO)",
        )
        self.assertEqual(
            plan["candidates"][0]["decision"],
            "blocked_replacement_predicate_not_live_verified",
        )

    def test_p0_audit_covers_every_paper_and_keeps_migration_per_paper(self):
        statement_records = {
            "R2000482": {
                "statements": [
                    {
                        "statement_id": f"S{i}",
                        "subject_id": "R2000482",
                        "predicate_id": "P0",
                        "object_id": f"R{i}",
                        "object_label": f"Concept {i}",
                    }
                    for i in range(30)
                ] + [{
                    "statement_id": "S_EXISTING_SUBJECT",
                    "subject_id": "R2000482",
                    "predicate_id": "hasSubject",
                    "object_id": "R0",
                    "object_label": "Concept 0",
                }]
            },
            "R2000463": {
                "statements": [{
                    "statement_id": "S_CRI",
                    "subject_id": "R2000463",
                    "predicate_id": "P0",
                    "object_id": "R2000510",
                    "object_label": "Identity Collapse",
                }]
            },
            "R2000524": {"statements": []},
        }
        resource_payloads = {
            "R2000482": {"id": "R2000482", "label": "MVDIO", "classes": ["Paper"]},
            "R2000463": {"id": "R2000463", "label": "Crisis", "classes": ["Paper"]},
            "R2000524": {"id": "R2000524", "label": "Taxonomic Note", "classes": ["Paper"]},
            "R2001070": {"id": "R2001070", "label": "Contribution", "classes": ["Contribution"]},
        }
        result = MODULE["plan_legacy_p0_by_paper"](
            statement_records,
            resource_payloads,
            {f"R{i}" for i in range(30)} | {"R2000510"},
            {"id": "hasSubject", "actual_label": "has subject", "status": "verified"},
        )
        self.assertEqual(result["paper_count_with_P0"], 2)
        self.assertEqual(result["paper_ids_with_P0"], ["R2000463", "R2000482"])
        self.assertEqual(result["statement_count"], 31)
        self.assertEqual(result["candidate_count"], 31)
        self.assertEqual(result["existing_hasSubject_duplicate_count"], 1)
        self.assertEqual(result["clear_candidate_count"], 30)
        self.assertEqual(result["plans_by_paper"]["R2000482"]["candidate_count"], 30)
        self.assertEqual(result["plans_by_paper"]["R2000482"]["existing_hasSubject_duplicate_count"], 1)
        self.assertEqual(result["plans_by_paper"]["R2000463"]["candidate_count"], 1)
        crisis_candidate = result["plans_by_paper"]["R2000463"]["candidates"][0]
        self.assertEqual(crisis_candidate["statement_id"], "S_CRI")
        self.assertEqual(crisis_candidate["object_resource_id"], "R2000510")
        self.assertFalse(result["production_writes_performed"])
        duplicate = next(
            item for item in result["plans_by_paper"]["R2000482"]["candidates"]
            if item["statement_id"] == "S0"
        )
        self.assertEqual(duplicate["decision"], "blocked_existing_hasSubject_duplicate")
        self.assertEqual(duplicate["duplicate_statement_ids"], ["S_EXISTING_SUBJECT"])

    def test_paper_metadata_extracts_dois_without_reclassifying_them(self):
        payload = {
            "title": "Crisis of Entity Resolution",
            "identifiers": {
                "doi": ["10.5281/zenodo.22257503", "10.5281/zenodo.22257504"]
            },
            "related": [{"url": "https://doi.org/10.5281/zenodo.23269323"}],
        }
        with mock.patch.object(
            MODULE["common"],
            "request_bytes",
            return_value=(200, {}, json.dumps(payload).encode("utf-8")),
        ):
            result = MODULE["fetch_paper_metadata"]("R2000463")
        self.assertEqual(result["status"], "available")
        self.assertEqual(result["title"], "Crisis of Entity Resolution")
        self.assertEqual(
            result["doi_values"],
            [
                "10.5281/zenodo.22257503",
                "10.5281/zenodo.22257504",
            ],
        )
        self.assertEqual(result["identifiers"]["doi"], result["doi_values"])

    def test_predicate_identity_is_checked_by_id_and_exact_label(self):
        with mock.patch.dict(
            MODULE["verify_predicate"].__globals__,
            {"fetch_api": lambda path: {"id": "P24009", "label": "Has definition", "description": "Definition"}},
        ):
            result = MODULE["verify_predicate"]("P24009", "Has definition")
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["actual_label"], "Has definition")

        with mock.patch.dict(
            MODULE["verify_predicate"].__globals__,
            {"fetch_api": lambda path: {"id": "hasSubject", "label": "has subject", "description": "A resource is a subject of another resource."}},
        ):
            result = MODULE["verify_predicate"]("hasSubject", "has subject")
        self.assertEqual(result["status"], "verified")

        with mock.patch.dict(
            MODULE["verify_predicate"].__globals__,
            {"fetch_api": lambda path: {"id": "P24009", "label": "description", "description": "Generic"}},
        ):
            result = MODULE["verify_predicate"]("P24009", "Has definition")
        self.assertEqual(result["status"], "label_mismatch")



if __name__ == "__main__":
    unittest.main()
