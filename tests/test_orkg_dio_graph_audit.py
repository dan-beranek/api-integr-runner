"""Offline tests for bounded traversal of the DIO-MF ORKG branch."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "orkg_dio_graph_audit.py"
SPEC = importlib.util.spec_from_file_location("orkg_dio_graph_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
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


if __name__ == "__main__":
    unittest.main()
