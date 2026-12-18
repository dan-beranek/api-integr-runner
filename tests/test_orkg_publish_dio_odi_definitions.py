"""Tests for guarded DIO/ODI definition publication."""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
SPEC = importlib.util.spec_from_file_location(
    "orkg_publish_dio_odi_definitions",
    ROOT / "scripts" / "orkg_publish_dio_odi_definitions.py",
)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def sample_plan():
    concepts = []
    candidates = []
    for index in range(40):
        rid = f"R{1000 + index}"
        uri = f"https://vocab.danielberanek.cz/dio-odi/#Term{index}"
        concepts.append({
            "orkg_resource_id": rid,
            "concept_uri": uri,
            "preferred_label": f"Term {index}",
        })
        if index < 32:
            candidates.append({
                "orkg_resource_id": rid,
                "concept_uri": uri,
                "preferred_label": f"Term {index}",
                "candidate_predicate": {"id": "P24009", "label": "Has definition"},
                "source_language": "en",
                "projection_language": "en",
                "datatype": "xsd:string",
                "projection_status": "eligible_english_single_language_projection",
                "value": f"Definition {index}",
            })
    return {
        "summary": {"concept_count": 40, "definitions_available": 32},
        "concepts": concepts,
        "definition_candidates": candidates,
    }


class DefinitionPublisherTests(unittest.TestCase):
    def test_apply_requires_exact_confirmation_and_approval_reference(self):
        with self.assertRaisesRegex(MODULE.DefinitionPublicationError, "exact confirmation"):
            MODULE.run(apply=True, confirmation="wrong", approval_reference="ticket-1")
        with self.assertRaisesRegex(MODULE.DefinitionPublicationError, "exact confirmation"):
            MODULE.run(apply=True, confirmation=MODULE.CONFIRMATION_PHRASE)

    def test_dry_run_never_calls_write_helpers(self):
        plan = sample_plan()
        with (
            patch.object(MODULE.planner, "fetch_reference_sources", return_value=("ttl", {})),
            patch.object(MODULE.planner, "build_plan", return_value=plan),
            patch.object(MODULE.common, "obtain_token", return_value="token"),
            patch.object(MODULE.common, "get_json", side_effect=[
                {"id": "user-1"},
                {"id": "P24009", "label": "Has definition"},
                *[
                    {"id": c["orkg_resource_id"], "label": c["preferred_label"], "uri": c["concept_uri"]}
                    for c in plan["concepts"]
                ],
            ]),
            patch.object(MODULE.common, "find_literals_by_exact_label", return_value=[]),
            patch.object(MODULE.common, "get_statements", return_value=[]),
            patch.object(MODULE.common, "post_entity") as post_entity,
        ):
            result = MODULE.run()
        self.assertEqual(result["mode"], "read_only_dry_run")
        self.assertEqual(result["definition_count"], 32)
        self.assertEqual(result["statement_creations_planned"], 32)
        self.assertFalse(result["production_writes_performed"])
        post_entity.assert_not_called()

    def test_candidate_language_and_datatype_are_enforced(self):
        plan = sample_plan()
        plan["definition_candidates"][0]["source_language"] = "cs"
        with self.assertRaisesRegex(MODULE.DefinitionPublicationError, "English projection"):
            MODULE.preflight_candidates("token", plan)

    def test_conflicting_existing_definition_blocks_preflight(self):
        plan = sample_plan()
        with (
            patch.object(MODULE.common, "find_literals_by_exact_label", return_value=[]),
            patch.object(MODULE.common, "get_statements", return_value=[
                {"id": "S123", "object": {"id": "L999"}}
            ]),
        ):
            with self.assertRaisesRegex(MODULE.DefinitionPublicationError, "different Has definition"):
                MODULE.preflight_candidates("token", plan)

    def test_exact_and_conflicting_definition_statements_block_preflight(self):
        plan = sample_plan()
        literal = {"id": "L1", "label": "Definition 0", "datatype": "xsd:string"}
        with (
            patch.object(MODULE.common, "find_literals_by_exact_label", return_value=[literal]),
            patch.object(MODULE.common, "get_json", return_value=literal),
            patch.object(MODULE.common, "get_statements", return_value=[
                {"id": "S1", "object": {"id": "L1"}},
                {"id": "S2", "object": {"id": "L999"}},
            ]),
        ):
            with self.assertRaisesRegex(MODULE.DefinitionPublicationError, "different Has definition"):
                MODULE.preflight_candidates("token", plan)

    def test_duplicate_existing_definition_statement_blocks_preflight(self):
        plan = sample_plan()
        literal = {"id": "L1", "label": "Definition 0", "datatype": "xsd:string"}
        with (
            patch.object(MODULE.common, "find_literals_by_exact_label", return_value=[literal]),
            patch.object(MODULE.common, "get_json", return_value=literal),
            patch.object(MODULE.common, "get_statements", return_value=[
                {"id": "S1", "object": {"id": "L1"}},
                {"id": "S2", "object": {"id": "L1"}},
            ]),
        ):
            with self.assertRaisesRegex(MODULE.DefinitionPublicationError, "duplicate Has definition"):
                MODULE.preflight_candidates("token", plan)

    def test_publish_creates_literal_and_statement_then_verifies(self):
        rows = [{
            "subject_id": "R1",
            "value": "A definition",
            "literal_id": None,
            "statement_id": None,
        }]
        with (
            patch.object(MODULE.common, "post_entity", side_effect=["L1", "S1"]) as post,
            patch.object(MODULE.common, "get_json", return_value={
                "id": "L1", "label": "A definition", "datatype": "xsd:string"
            }),
            patch.object(MODULE.common, "verify_statement") as verify,
        ):
            result = MODULE.publish("token", rows)
        self.assertEqual(result["created_literal_count"], 1)
        self.assertEqual(result["created_statement_count"], 1)
        self.assertEqual(result["verification"], "VERIFIED")
        self.assertEqual(post.call_count, 2)
        verify.assert_called_once_with("token", "S1", "R1", "P24009", "L1")


if __name__ == "__main__":
    unittest.main()
