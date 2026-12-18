"""Tests for guarded publication of canonical DIO/ODI alternative labels."""
from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(str(ROOT / "scripts/orkg_publish_dio_odi_alt_labels.py"))

VALUES = [("DIO", "DIO"), ("ODI", "ODI"), ("MVDIO", "MVDIO")]


def sample_plan():
    concepts = []
    candidates = []
    for index in range(40):
        local_id = VALUES[index][0] if index < 3 else f"Concept{index}"
        label = VALUES[index][1] if index < 3 else f"Concept {index}"
        resource_id = f"R{1000 + index}"
        concept_uri = f"https://vocab.danielberanek.cz/dio-odi/#{local_id}"
        alt_labels = [{"value": label, "language": "en"}] if index < 3 else []
        concepts.append({
            "local_id": local_id,
            "concept_uri": concept_uri,
            "preferred_label": label,
            "orkg_resource_id": resource_id,
            "orkg_resource_uri": f"https://orkg.org/resource/{resource_id}",
            "alt_labels": alt_labels,
        })
        if index < 3:
            candidates.append({
                "local_id": local_id,
                "concept_uri": concept_uri,
                "preferred_label": label,
                "orkg_resource_id": resource_id,
                "source_property_uri": "http://www.w3.org/2004/02/skos/core#altLabel",
                "mapped_predicate": {"id": "P36018", "label": "alternative label"},
                "mapping_relation": "verified_semantic_correspondence",
                "formal_property_equivalence": False,
                "value": label,
                "source_language": "en",
                "projection_language": "en",
                "datatype": "xsd:string",
                "projection_status": "eligible_english_single_language_projection",
                "mapping_status": "verified_semantic_correspondence",
            })
    return {
        "summary": {
            "concept_count": 40,
            "alt_label_candidates": 3,
            "alt_label_mapping_status": "verified_semantic_correspondence",
        },
        "concepts": concepts,
        "alt_label_candidates": candidates,
        "predicate_mappings": {
            "alternative_label": {
                "id": "P36018",
                "label": "alternative label",
                "source_property_uri": "http://www.w3.org/2004/02/skos/core#altLabel",
                "mapping_relation": "semantic_correspondence",
                "formal_property_equivalence": False,
                "direction": "resource-to-literal",
                "object_kind": "literal",
                "datatype": "xsd:string",
                "status": "verified",
            }
        },
    }


class AltLabelPublisherTests(unittest.TestCase):
    def setUp(self):
        self.plan = sample_plan()
        self.resource_lookup = {
            concept["orkg_resource_id"]: {
                "id": concept["orkg_resource_id"],
                "label": concept["preferred_label"],
                "uri": concept["concept_uri"],
            }
            for concept in self.plan["concepts"]
        }
        self.literal_lookup = {}

        self.fetch_sources = patch.object(
            MODULE["planner"], "fetch_reference_sources", return_value=("ttl", {})
        )
        self.build_plan = patch.object(
            MODULE["planner"], "build_plan", return_value=self.plan
        )
        self.fetch_sources.start()
        self.build_plan.start()
        self.addCleanup(self.fetch_sources.stop)
        self.addCleanup(self.build_plan.stop)

        def start_mock(target, attribute, **kwargs):
            item = patch.object(target, attribute, **kwargs)
            active_mock = item.start()
            self.addCleanup(item.stop)
            return active_mock

        self.obtain_token = start_mock(MODULE["common"], "obtain_token", return_value="token")
        self.get_json = start_mock(MODULE["common"], "get_json", side_effect=self._get_json)
        self.find_literals = start_mock(
            MODULE["common"], "find_literals_by_exact_label",
            side_effect=lambda token, value, datatype: [],
        )
        self.get_statements = start_mock(
            MODULE["common"], "get_statements",
            side_effect=lambda token, subject, predicate: [],
        )
        self.post_entity = start_mock(
            MODULE["common"], "post_entity", side_effect=self._post_entity
        )
        self.verify_statement = start_mock(
            MODULE["common"], "verify_statement", return_value=None
        )

        self.created = []

    def _get_json(self, url, headers=None):
        if url.endswith("/api/user"):
            return {"id": "test-user"}
        if url.endswith("/api/predicates/P36018"):
            return {"id": "P36018", "label": "alternative label"}
        if "/api/resources/" in url:
            resource_id = url.rsplit("/", 1)[-1]
            return self.resource_lookup[resource_id]
        if "/api/literals/" in url:
            literal_id = url.rsplit("/", 1)[-1]
            return self.literal_lookup[literal_id]
        raise AssertionError(f"Unexpected GET URL: {url}")

    def _post_entity(self, token, endpoint, payload, prefix, description):
        next_id = f"{prefix}{200 + len(self.created)}"
        self.created.append((endpoint, next_id, payload))
        if endpoint == "literals":
            self.literal_lookup[next_id] = {
                "id": next_id,
                "label": payload["label"],
                "datatype": payload["datatype"],
            }
        return next_id

    def test_default_run_is_read_only_and_plans_exactly_three_labels(self):
        result = MODULE["run"]()
        self.assertEqual(result["mode"], "read_only_dry_run")
        self.assertEqual(result["alt_label_count"], 3)
        self.assertEqual(result["literal_creations_planned"], 3)
        self.assertEqual(result["statement_creations_planned"], 3)
        self.assertFalse(result["production_writes_performed"])
        self.post_entity.assert_not_called()

    def test_apply_requires_exact_confirmation_and_approval_reference(self):
        with self.assertRaisesRegex(MODULE["AltLabelPublicationError"], "exact confirmation"):
            MODULE["run"](apply=True, confirmation="wrong", approval_reference="approved")
        with self.assertRaisesRegex(MODULE["AltLabelPublicationError"], "exact confirmation"):
            MODULE["run"](
                apply=True,
                confirmation=MODULE["CONFIRMATION_PHRASE"],
                approval_reference=" ",
            )
        self.obtain_token.assert_not_called()
        self.post_entity.assert_not_called()

    def test_conflicting_existing_statement_blocks_dry_run_and_apply(self):
        self.get_statements.side_effect = lambda token, subject, predicate: (
            [{"id": "S999", "object": {"id": "L999"}}]
            if subject == self.plan["alt_label_candidates"][0]["orkg_resource_id"]
            else []
        )
        with self.assertRaisesRegex(MODULE["AltLabelPublicationError"], "conflicting"):
            MODULE["run"]()
        self.post_entity.assert_not_called()

    def test_duplicate_exact_literals_block_publication(self):
        self.find_literals.side_effect = lambda token, value, datatype: (
            [{"id": "L1"}, {"id": "L2"}] if value == "DIO" else []
        )
        with self.assertRaisesRegex(MODULE["AltLabelPublicationError"], "more than once"):
            MODULE["run"]()
        self.post_entity.assert_not_called()

    def test_approved_apply_creates_and_verifies_three_literals_and_statements(self):
        result = MODULE["run"](
            apply=True,
            confirmation=MODULE["CONFIRMATION_PHRASE"],
            approval_reference="Explicit production approval 2026-12-18",
        )
        self.assertEqual(result["mode"], "production_apply")
        self.assertTrue(result["production_writes_performed"])
        self.assertEqual(result["created_literal_count"], 3)
        self.assertEqual(result["created_statement_count"], 3)
        self.assertEqual(result["verification"], "VERIFIED")
        self.assertEqual(len(self.created), 6)
        self.assertEqual([x[0] for x in self.created], [
            "literals", "statements", "literals", "statements", "literals", "statements"
        ])

    def test_exact_existing_literal_and_statement_are_reused(self):
        candidate = self.plan["alt_label_candidates"][0]
        self.literal_lookup["L777"] = {
            "id": "L777", "label": "DIO", "datatype": "xsd:string"
        }
        self.find_literals.side_effect = lambda token, value, datatype: (
            [{"id": "L777"}] if value == "DIO" else []
        )
        self.get_statements.side_effect = lambda token, subject, predicate: (
            [{"id": "S777", "object": {"id": "L777"}}]
            if subject == candidate["orkg_resource_id"] else []
        )
        result = MODULE["run"]()
        row = next(item for item in result["candidates"] if item["value"] == "DIO")
        self.assertEqual(row["literal_id"], "L777")
        self.assertEqual(row["statement_id"], "S777")
        self.assertEqual(result["literal_reuses_planned"], 1)
        self.assertEqual(result["statement_reuses_planned"], 1)
        self.post_entity.assert_not_called()


if __name__ == "__main__":
    unittest.main()
