"""Offline tests for bounded traversal of the DIO-MF ORKG branch."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "orkg_dio_graph_audit.py"
SPEC = importlib.util.spec_from_file_location("orkg_dio_graph_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class DIOMFGraphAuditTraversalTests(unittest.TestCase):
    def test_metric_specification_class_is_expanded(self):
        node = {"id": "R2003216", "uri": None, "classes": ["C164000"]}
        self.assertTrue(MODULE.should_expand(node, "P232000"))

    def test_first_party_method_uri_is_expanded(self):
        node = {
            "id": "R2003228",
            "uri": "https://method.danielberanek.cz/methods/#method-euclidean-distance",
            "classes": ["Method"],
        }
        self.assertTrue(MODULE.should_expand(node, "P232002"))

    def test_generic_method_resource_is_not_expanded(self):
        node = {
            "id": "R999999",
            "uri": "https://example.org/methods/generic",
            "classes": ["Method"],
        }
        self.assertFalse(MODULE.should_expand(node, "P232002"))

    def test_citation_fanout_remains_excluded_for_contributions(self):
        node = {"id": "R999998", "uri": None, "classes": ["Contribution"]}
        self.assertFalse(MODULE.should_expand(node, "P121000"))

    def test_dio_mf_predicates_are_declared_as_structural(self):
        self.assertTrue(
            {"P232000", "P232001", "P232002", "P232003"}
            <= MODULE.STRUCTURAL_EXPANSION_PREDICATES
        )


class ORKGGraphAuditSeedTests(unittest.TestCase):
    def test_scope_and_history_note_predicates_are_default_seeds(self):
        self.assertTrue({"P232022", "P232023"} <= MODULE.SEEDS)

    def test_all_twelve_dio_mf_method_resources_are_default_seeds(self):
        expected = {
            "R182151", "R2003228", "R325619", "R691945", "R205032",
            "R2003229", "R2003230", "R2003231", "R285709", "R2003232",
            "R2003233", "R371149",
        }
        self.assertTrue(expected <= MODULE.SEEDS)

    def test_additional_predicate_and_resource_ids_are_accepted(self):
        result = MODULE.parse_additional_seed_ids("P232023,R2009999")
        self.assertEqual(result, {"P232023", "R2009999"})

    def test_empty_input_is_accepted(self):
        self.assertEqual(MODULE.parse_additional_seed_ids("  "), set())

    def test_duplicate_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            MODULE.parse_additional_seed_ids("P232023,P232023")

    def test_more_than_twenty_ids_are_rejected(self):
        values = ",".join(f"P{i}" for i in range(1, 22))
        with self.assertRaisesRegex(ValueError, "20 unique"):
            MODULE.parse_additional_seed_ids(values)

    def test_malformed_ids_are_rejected(self):
        for value in ("P1,history-note", "R2,,P3", "S6843009"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    MODULE.parse_additional_seed_ids(value)

    def test_additional_predicate_seed_is_expanded(self):
        node = {"id": "P232023", "uri": None, "classes": []}
        self.assertTrue(MODULE.should_expand(node, None, {"P232023"}))


if __name__ == "__main__":
    unittest.main()
