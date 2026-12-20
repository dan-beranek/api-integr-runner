import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from orkg_publish_seo_aio_dio_term_network import (
    BASE_CONCEPTS,
    NEW_CONCEPTS,
    PREDICATES,
    build_relation_plan,
)


class TermNetworkPlanTests(unittest.TestCase):
    def setUp(self):
        self.edges = build_relation_plan(
            seo_id="R2004566",
            aio_id="R2004567",
            dio_id="R2000483",
            geo_id="R2099001",
            aeo_id="R2099002",
        )

    def test_exactly_twelve_unique_edges(self):
        self.assertEqual(len(self.edges), 12)
        self.assertEqual(len({(s, p, o) for s, p, o, _ in self.edges}), 12)

    def test_paper_subjects_are_limited_to_three_compared_approaches(self):
        paper_subjects = {
            o for s, p, o, _ in self.edges
            if s == "R2000437" and p == PREDICATES["has_subject"][0]
        }
        self.assertEqual(paper_subjects, {"R2004566", "R2004567", "R2000483"})

    def test_comparison_subjects_include_all_five_terms(self):
        comparison_subjects = {
            o for s, p, o, _ in self.edges
            if s == "R2004571" and p == PREDICATES["has_subject"][0]
        }
        self.assertEqual(
            comparison_subjects,
            {"R2004566", "R2004567", "R2000483", "R2099001", "R2099002"},
        )

    def test_geo_aeo_are_included_by_scoped_aio_profile_not_canonical_aio(self):
        scoped = {
            o for s, p, o, _ in self.edges
            if s == "R2004569" and p == PREDICATES["includes_concept"][0]
        }
        canonical_aio_edges = {
            (s, o) for s, p, o, _ in self.edges
            if s == "R2004567" and p == PREDICATES["includes_concept"][0]
        }
        self.assertEqual(scoped, {"R2099001", "R2099002"})
        self.assertEqual(canonical_aio_edges, set())

    def test_no_taxonomic_generation_or_synonym_edges(self):
        generation_or_synonym = [
            (s, p, o) for s, p, o, _ in self.edges
            if p in {"skos:exactMatch", "P3", "P154055"}
        ]
        self.assertEqual(generation_or_synonym, [])

    def test_term_inventory(self):
        self.assertEqual(BASE_CONCEPTS["SEO"], ("Search Engine Optimization (SEO)", "R2004566"))
        self.assertEqual(BASE_CONCEPTS["AIO"], ("AI Optimization (AIO)", "R2004567"))
        self.assertEqual(BASE_CONCEPTS["DIO"], ("Digital Identity Optimization", "R2000483"))
        self.assertEqual(NEW_CONCEPTS["GEO"], "Generative Engine Optimization (GEO)")
        self.assertEqual(NEW_CONCEPTS["AEO"], "Answer Engine Optimization (AEO)")


if __name__ == "__main__":
    unittest.main()
