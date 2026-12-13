"""Offline contract tests for the DIO-MF ORKG relation enrichment."""
from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
MODULE = runpy.run_path("scripts/orkg_enrich_dio_mf_relations.py")

build_edge_plan = MODULE["build_edge_plan"]
BIBLIOGRAPHY = MODULE["BIBLIOGRAPHY"]
WEB_RESOURCES = MODULE["WEB_RESOURCES"]
PAPER_ID = MODULE["PAPER_ID"]
METHOD_URI = MODULE["METHOD_URI"]


class DIOMFORKGRelationPlanTests(unittest.TestCase):
    def setUp(self) -> None:
        self.resource_ids = {
            item["key"]: f"R{index + 1000}"
            for index, item in enumerate([*BIBLIOGRAPHY, *WEB_RESOURCES])
        }
        self.predicate_ids = {
            "cites": "P121000",
            "based on": "wikidata:P144",
            "is documented by": "P221074",
            "is identical to": "P990001",
            "is supplemented by": "P990002",
        }

    def test_exactly_nine_bibliographic_targets_are_present(self) -> None:
        self.assertEqual(len(BIBLIOGRAPHY), 9)
        self.assertEqual(
            BIBLIOGRAPHY[-1]["uri"],
            "https://doi.org/10.5281/zenodo.24085589",
        )

    def test_eight_external_references_have_unique_canonical_uris(self) -> None:
        external = BIBLIOGRAPHY[:-1]
        self.assertEqual(len(external), 8)
        self.assertEqual(len({x["uri"] for x in external}), 8)
        self.assertTrue(all(x["uri"].startswith(("https://doi.org/", "https://")) for x in external))

    def test_reference_model_is_cited_and_separately_used_as_foundation(self) -> None:
        edges = build_edge_plan(self.resource_ids, self.predicate_ids)
        target_id = self.resource_ids["reference-model-v0.9.0"]
        self.assertIn((PAPER_ID, "P121000", target_id), edges)
        self.assertIn((PAPER_ID, "wikidata:P144", target_id), edges)

    def test_web_relations_preserve_distinct_semantics(self) -> None:
        edges = build_edge_plan(self.resource_ids, self.predicate_ids)
        by_relation = {(predicate, obj) for _, predicate, obj in edges}
        self.assertIn(
            ("P221074", self.resource_ids["project-homepage"]),
            by_relation,
        )
        self.assertIn(
            ("P990001", self.resource_ids["full-text-html"]),
            by_relation,
        )
        self.assertIn(
            ("P990002", self.resource_ids["structured-overview"]),
            by_relation,
        )
        self.assertIn(
            ("P990002", self.resource_ids["source-repository"]),
            by_relation,
        )

    def test_edge_plan_has_fourteen_unique_triples(self) -> None:
        edges = build_edge_plan(self.resource_ids, self.predicate_ids)
        self.assertEqual(len(edges), 14)
        self.assertEqual(len(set(edges)), 14)
        self.assertTrue(all(subject == PAPER_ID for subject, _, _ in edges))

    def test_method_overview_is_the_existing_versioned_resource_uri(self) -> None:
        overview = next(x for x in WEB_RESOURCES if x["key"] == "structured-overview")
        self.assertEqual(overview["uri"], METHOD_URI)
        self.assertEqual(overview["uri"], "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/")

    def test_all_web_resources_are_independently_addressable(self) -> None:
        self.assertEqual(len(WEB_RESOURCES), 4)
        self.assertEqual(len({x["uri"] for x in WEB_RESOURCES}), 4)

    def test_edge_plan_rejects_duplicate_or_missing_relations(self) -> None:
        del self.resource_ids["source-repository"]
        with self.assertRaises((KeyError, RuntimeError)):
            build_edge_plan(self.resource_ids, self.predicate_ids)


if __name__ == "__main__":
    unittest.main()
