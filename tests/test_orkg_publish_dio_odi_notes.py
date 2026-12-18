"""Tests for guarded publication of canonical SKOS note annotations."""
from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(str(ROOT / "scripts/orkg_publish_dio_odi_notes.py"))


def make_plan():
    concepts = []
    for index in range(40):
        concepts.append({
            "concept_uri": f"https://vocab.danielberanek.cz/dio-odi/#Term{index}",
            "preferred_label": f"Term {index}",
            "orkg_resource_id": f"R{1000 + index}",
            "orkg_resource_uri": f"https://orkg.org/resource/R{1000 + index}",
            "identity_mapping_status": "verified",
        })

    scope_notes = []
    history_notes = []
    for index in range(7):
        concept = concepts[index]
        scope_notes.append({
            "concept_uri": concept["concept_uri"],
            "preferred_label": concept["preferred_label"],
            "orkg_resource_id": concept["orkg_resource_id"],
            "source_property": "skos:scopeNote",
            "source_property_uri": "http://www.w3.org/2004/02/skos/core#scopeNote",
            "candidate_predicate": {
                "id": None,
                "uri": "http://www.w3.org/2004/02/skos/core#scopeNote",
                "mapping_relation": "exact_uri_identity",
                "status": "candidate",
            },
            "mapping_relation": "exact_uri_identity",
            "mapping_status": "exact_uri_identity_candidate",
            "formal_property_equivalence": False,
            "value": f"Scope boundary {index}.",
            "source_language": "en",
            "projection_language": "en",
            "datatype": "xsd:string",
            "projection_status": "blocked_pending_ols_import_and_read_back",
        })
    for index in range(3):
        concept = concepts[index + 7]
        history_notes.append({
            "concept_uri": concept["concept_uri"],
            "preferred_label": concept["preferred_label"],
            "orkg_resource_id": concept["orkg_resource_id"],
            "source_property": "skos:historyNote",
            "source_property_uri": "http://www.w3.org/2004/02/skos/core#historyNote",
            "candidate_predicate": {
                "id": None,
                "uri": "http://www.w3.org/2004/02/skos/core#historyNote",
                "mapping_relation": "exact_uri_identity",
                "status": "candidate",
            },
            "mapping_relation": "exact_uri_identity",
            "mapping_status": "exact_uri_identity_candidate",
            "formal_property_equivalence": False,
            "value": f"Historical note {index}.",
            "source_language": "en",
            "projection_language": "en",
            "datatype": "xsd:string",
            "projection_status": "blocked_pending_ols_import_and_read_back",
        })

    def mapping(property_name, label):
        uri = f"http://www.w3.org/2004/02/skos/core#{property_name}"
        return {
            "id": None,
            "uri": uri,
            "label": label,
            "source_property": f"skos:{property_name}",
            "source_property_uri": uri,
            "mapping_relation": "exact_uri_identity",
            "formal_property_equivalence": False,
            "direction": "resource-to-literal",
            "object_kind": "literal",
            "datatype": "xsd:string",
            "status": "candidate",
            "verified": False,
        }

    return {
        "summary": {
            "concept_count": 40,
            "verified_identity_mappings": 40,
            "scope_note_count": 7,
            "history_note_count": 3,
        },
        "concepts": concepts,
        "predicate_mappings": {
            "scope_note": mapping("scopeNote", "scope note"),
            "history_note": mapping("historyNote", "history note"),
        },
        "scope_note_candidates": scope_notes,
        "history_note_candidates": history_notes,
    }


class SKOSNotePublicationTests(unittest.TestCase):
    def test_validate_plan_accepts_exact_ten_candidate_notes(self):
        rows = MODULE["validate_plan"](make_plan())
        self.assertEqual(len(rows), 10)
        self.assertEqual(sum(row["source_property"] == "skos:scopeNote" for row in rows), 7)
        self.assertEqual(sum(row["source_property"] == "skos:historyNote" for row in rows), 3)
        self.assertEqual(len({row["subject_id"] for row in rows}), 10)
        self.assertTrue(all(row["datatype"] == "xsd:string" for row in rows))

    def test_validate_plan_rejects_changed_uri_verified_status_or_predicate_id(self):
        mutations = (
            lambda item: item.update(uri="http://example.org/not-skos"),
            lambda item: item.update(status="verified"),
            lambda item: item.update(id="P99999"),
            lambda item: item.update(formal_property_equivalence=True),
        )
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                plan = make_plan()
                mutate(plan["predicate_mappings"]["scope_note"])
                with self.assertRaises(MODULE["NotePublicationError"]):
                    MODULE["validate_plan"](plan)

    def test_validate_plan_rejects_a_note_candidate_with_an_unexpected_resource(self):
        plan = make_plan()
        plan["scope_note_candidates"][0]["orkg_resource_id"] = "R99999"
        with self.assertRaisesRegex(MODULE["NotePublicationError"], "canonical identity"):
            MODULE["validate_plan"](plan)

    def test_dry_run_is_read_only_and_plans_two_imports_and_ten_notes(self):
        plan = make_plan()
        by_id = {
            concept["orkg_resource_id"]: concept
            for concept in plan["concepts"]
        }

        def fake_get_json(url, headers=None):
            if url.endswith("/api/user"):
                return {"id": "test-user"}
            if "/api/resources/" in url:
                resource_id = url.rsplit("/", 1)[-1]
                concept = by_id[resource_id]
                return {
                    "id": resource_id,
                    "label": concept["preferred_label"],
                    "uri": concept["concept_uri"],
                }
            if "/api/predicates?" in url or "/api/statements?" in url:
                return {"content": [], "total_elements": 0}
            raise AssertionError(f"Unexpected GET during dry-run: {url}")

        with (
            patch.object(MODULE["planner"], "fetch_reference_sources", return_value=("ttl", {})),
            patch.object(MODULE["planner"], "build_plan", return_value=plan),
            patch.object(MODULE["common"], "obtain_token", return_value="token"),
            patch.object(MODULE["common"], "get_json", side_effect=fake_get_json),
            patch.object(MODULE["common"], "find_literals_by_exact_label", return_value=[]),
            patch.object(MODULE["common"], "post_entity") as post_entity,
        ):
            result = MODULE["run"]()

        self.assertEqual(result["mode"], "read_only_dry_run")
        self.assertEqual(result["predicate_imports_planned"], 2)
        self.assertEqual(result["note_count"], 10)
        self.assertEqual(result["literal_creations_planned"], 10)
        self.assertEqual(result["statement_creations_planned"], 10)
        self.assertFalse(result["production_writes_performed"])
        post_entity.assert_not_called()

    def test_apply_requires_exact_confirmation_before_any_network_call(self):
        with patch.object(MODULE["planner"], "fetch_reference_sources") as fetch_sources:
            with self.assertRaisesRegex(
                MODULE["NotePublicationError"], "exact confirmation phrase"
            ):
                MODULE["run"](
                    apply=True,
                    confirmation="wrong",
                    approval_reference="some-reference",
                )
        fetch_sources.assert_not_called()

    def test_predicate_readback_mismatch_reports_actual_metadata(self):
        expected = MODULE["PREDICATE_CONFIG"]["scope_note"]
        actual = {
            "id": "P90001",
            "uri": expected["uri"],
            "label": "scopeNote",
        }
        with patch.object(MODULE["common"], "get_json", return_value=actual):
            with self.assertRaisesRegex(
                MODULE["NotePublicationError"],
                "received id='P90001'.*label='scopeNote'",
            ):
                MODULE["_verify_predicate"]("token", "P90001", expected)

    def test_predicate_id_inspection_verifies_orkg_same_as_identity_read_only(self):
        scope_uri = "http://www.w3.org/2004/02/skos/core#scopeNote"
        statement = {
            "id": "S90001",
            "subject": {"id": "P232022", "_class": "predicate"},
            "predicate": {"id": "SAME_AS", "_class": "predicate"},
            "object": {"id": "L90001", "_class": "literal", "label": scope_uri},
        }

        def fake_get_json(url, headers=None):
            if url.endswith("/api/user"):
                return {"id": "test-user"}
            if url.endswith("/api/predicates/P232022"):
                return {
                    "id": "P232022",
                    "uri": None,
                    "label": "scope note",
                    "modifiable": True,
                    "extraction_method": "UNKNOWN",
                    "created_at": "2026-12-18T00:00:00Z",
                }
            if "/api/statements?" in url:
                query = parse_qs(urlsplit(url).query)
                if query.get("subject_id") == ["P232022"]:
                    return {"content": [statement], "total_elements": 1}
                return {"content": [], "total_elements": 0}
            if url.endswith("/api/literals/L90001"):
                return {
                    "id": "L90001",
                    "label": scope_uri,
                    "datatype": "xsd:anyURI",
                }
            raise AssertionError(f"Unexpected GET during Predicate inspection: {url}")

        with (
            patch.object(MODULE["common"], "obtain_token", return_value="token"),
            patch.object(MODULE["common"], "get_json", side_effect=fake_get_json),
            patch.object(MODULE["common"], "post_entity") as post_entity,
        ):
            result = MODULE["run"](inspect_predicate_ids=["P232022"])

        self.assertEqual(result["mode"], "read_only_predicate_inspection")
        self.assertFalse(result["production_writes_performed"])
        inspection = result["predicate_inspections"][0]
        self.assertEqual(inspection["returned_id"], "P232022")
        self.assertIsNone(inspection["uri"])
        self.assertEqual(inspection["label"], "scope note")
        self.assertTrue(inspection["modifiable"])
        self.assertEqual(
            inspection["external_uri_links"],
            [{
                "statement_id": "S90001",
                "literal_id": "L90001",
                "uri": scope_uri,
                "datatype": "xsd:anyURI",
                "verified": True,
            }],
        )
        self.assertIsNone(inspection["external_uri_links_error"])
        post_entity.assert_not_called()

    def test_predicate_id_inspection_rejects_invalid_ids_before_network_call(self):
        with patch.object(MODULE["common"], "obtain_token") as obtain_token:
            with self.assertRaisesRegex(
                MODULE["NotePublicationError"], "IDs in the form P followed by digits"
            ):
                MODULE["run"](inspect_predicate_ids=["not-a-predicate"])
        obtain_token.assert_not_called()

    def test_import_uses_original_skos_uris_and_ols_same_as_identity(self):
        expected_ids = {
            "scope_note": "P90001",
            "history_note": "P90002",
        }
        literal_ids = {
            "scope_note": "L90001",
            "history_note": "L90002",
        }
        uris = {
            key: config["uri"]
            for key, config in MODULE["PREDICATE_CONFIG"].items()
        }

        def fake_post_entity(token, endpoint, payload, prefix, context):
            self.assertEqual(endpoint, "import/predicates")
            self.assertEqual(payload["ontology"], "skos")
            if payload["uri"] == uris["scope_note"]:
                return expected_ids["scope_note"]
            if payload["uri"] == uris["history_note"]:
                return expected_ids["history_note"]
            self.fail("Unexpected predicate URI")

        def fake_statement(key):
            return {
                "id": f"S{90001 if key == 'scope_note' else 90002}",
                "subject": {"id": expected_ids[key], "_class": "predicate"},
                "predicate": {"id": "SAME_AS", "_class": "predicate"},
                "object": {
                    "id": literal_ids[key],
                    "_class": "literal",
                    "label": uris[key],
                },
            }

        def fake_get_json(url, headers=None):
            if "/api/predicates?" in url:
                return {"content": [], "total_elements": 0}
            if "/api/predicates/" in url:
                predicate_id = url.rsplit("/", 1)[-1]
                for key, known_id in expected_ids.items():
                    if predicate_id == known_id:
                        return {
                            "id": predicate_id,
                            "label": MODULE["PREDICATE_CONFIG"][key]["label"],
                            "uri": None,
                        }
            if "/api/statements?" in url:
                query = parse_qs(urlsplit(url).query)
                subject_id = query.get("subject_id", [None])[0]
                uri = query.get("object_label", [None])[0]
                for key in ("scope_note", "history_note"):
                    if (
                        (subject_id is None or subject_id == expected_ids[key])
                        and (uri is None or uri == uris[key])
                    ):
                        return {"content": [fake_statement(key)], "total_elements": 1}
                return {"content": [], "total_elements": 0}
            if "/api/literals/" in url:
                literal_id = url.rsplit("/", 1)[-1]
                for key, known_id in literal_ids.items():
                    if literal_id == known_id:
                        return {
                            "id": literal_id,
                            "label": uris[key],
                            "datatype": "xsd:anyURI",
                        }
            raise AssertionError(f"Unexpected predicate read-back: {url}")

        preflight = {
            "predicate_results": {
                "scope_note": {"predicate_id": None},
                "history_note": {"predicate_id": None},
            }
        }
        with (
            patch.object(MODULE["common"], "post_entity", side_effect=fake_post_entity) as post_entity,
            patch.object(MODULE["common"], "get_json", side_effect=fake_get_json),
        ):
            result = MODULE["import_predicates"]("token", preflight)

        self.assertEqual(result["scope_note"]["id"], "P90001")
        self.assertEqual(result["history_note"]["id"], "P90002")
        self.assertEqual(result["scope_note"]["_verified_external_uri_binding"], "ORKG SAME_AS -> xsd:anyURI Literal")
        self.assertEqual(result["history_note"]["_verified_external_uri_binding"], "ORKG SAME_AS -> xsd:anyURI Literal")
        self.assertEqual(post_entity.call_count, 2)

    def test_exact_predicate_lookup_resolves_ols_import_via_same_as_statement(self):
        uri = MODULE["PREDICATE_CONFIG"]["scope_note"]["uri"]
        statement = {
            "id": "S90001",
            "subject": {"id": "P232022", "_class": "predicate"},
            "predicate": {"id": "SAME_AS", "_class": "predicate"},
            "object": {"id": "L90001", "_class": "literal", "label": uri},
        }

        def fake_get_json(url, headers=None):
            if "/api/predicates?" in url:
                return {"content": [], "total_elements": 0}
            if "/api/statements?" in url:
                return {"content": [statement], "total_elements": 1}
            if url.endswith("/api/predicates/P232022"):
                return {"id": "P232022", "uri": None, "label": "scope note"}
            raise AssertionError(f"Unexpected GET during exact predicate lookup: {url}")

        with patch.object(MODULE["common"], "get_json", side_effect=fake_get_json):
            matches = MODULE["_exact_predicate_matches"]("token", uri)

        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["id"], "P232022")


if __name__ == "__main__":
    unittest.main()
