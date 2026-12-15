import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "orkg_publish_dio_mf_graph.py"
SPEC = importlib.util.spec_from_file_location("orkg_publish_dio_mf_graph", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class DIOGraphSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source_root = Path(__file__).resolve().parents[1] / "dio-measurement-framework"
        if not source_root.is_dir():
            raise unittest.SkipTest(
                "The dedicated ORKG import workflow checks out the pinned DIO-MF source repository."
            )
        cls.source = MODULE.load_and_validate_source(source_root)

    def test_pinned_catalogues_contain_twelve_metrics_and_methods(self):
        self.assertEqual(len(self.source["metrics"]), 12)
        self.assertEqual(len(self.source["methods"]), 12)
        self.assertEqual(self.source["metric_catalogue_version"], "1.0.0")
        self.assertEqual(self.source["method_catalogue_version"], "1.0.0")

    def test_all_44_related_metric_assertions_are_directed_and_source_declared(self):
        self.assertEqual(len(self.source["relation_pairs"]), 44)
        self.assertEqual(len(set(self.source["relation_pairs"])), 44)
        self.assertTrue(all(source != target for source, target in self.source["relation_pairs"]))
        self.assertIn(("ABI", "IC"), self.source["relation_pairs"])
        self.assertNotIn(("IC", "ABI"), self.source["relation_pairs"])

    def test_method_use_assertions_follow_source_catalogue(self):
        expected = sum(len(metric["methods"]) for metric in self.source["metrics"])
        self.assertEqual(len(self.source["method_associations"]), expected)
        self.assertGreater(expected, 0)

    def test_only_the_five_published_application_vocabulary_terms_are_used(self):
        self.assertEqual(
            set(self.source["terms"]),
            {
                "MetricSpecification",
                "hasMetricSpecification",
                "hasSpecificationStatus",
                "usesMethod",
                "relatedMetric",
            },
        )

    def test_six_reviewed_method_resources_are_reused_without_relabeling(self):
        self.assertEqual(len(MODULE.REUSED_METHODS), 6)
        self.assertEqual(
            MODULE.REUSED_METHODS["cosine-similarity"]["id"], "R182151"
        )
        self.assertEqual(
            MODULE.REUSED_METHODS["personalized-pagerank"]["id"], "R205032"
        )
        self.assertEqual(
            MODULE.REUSED_METHODS["sensitivity-analysis"]["id"], "R371149"
        )

    def test_metric_resource_class_membership_uses_the_orkg_class_id(self):
        resource = {"classes": ["C_METRIC_SPEC"]}
        self.assertTrue(MODULE.resource_has_class(resource, "C_METRIC_SPEC"))
        self.assertFalse(MODULE.resource_has_class(resource, "Metric Specification"))
        self.assertFalse(MODULE.resource_has_class(resource, None))

    def test_existing_literal_statement_is_reused_by_value_and_datatype(self):
        statements = [
            {
                "id": "S200",
                "object": {"id": "L200", "label": "experimental", "datatype": "xsd:string"},
            },
            {
                "id": "S201",
                "object": {"id": "L201", "label": "candidate", "datatype": "xsd:string"},
            },
            {
                "id": "S202",
                "object": {"id": "L202", "label": "experimental", "datatype": "xsd:anyURI"},
            },
        ]
        selected, duplicates = MODULE.select_canonical_literal_statement(
            statements, "experimental", "xsd:string"
        )
        self.assertEqual(selected["id"], "S200")
        self.assertEqual(duplicates, 0)

    def test_duplicate_existing_literal_statements_choose_oldest_statement(self):
        statements = [
            {
                "id": "S6842172",
                "object": {"id": "L4130281", "label": "experimental", "datatype": "xsd:string"},
            },
            {
                "id": "S6842123",
                "object": {"id": "L4130266", "label": "experimental", "datatype": "xsd:string"},
            },
        ]
        selected, duplicates = MODULE.select_canonical_literal_statement(
            statements, "experimental", "xsd:string"
        )
        self.assertEqual(selected["id"], "S6842123")
        self.assertEqual(duplicates, 1)

    def test_existing_literal_statement_match_requires_exact_datatype(self):
        statements = [
            {
                "id": "S200",
                "object": {"id": "L200", "label": "experimental", "datatype": "xsd:string"},
            }
        ]
        selected, duplicates = MODULE.select_canonical_literal_statement(
            statements, "experimental", "xsd:anyURI"
        )
        self.assertIsNone(selected)
        self.assertEqual(duplicates, 0)

    def test_matching_literal_statement_requires_valid_orkg_ids(self):
        statements = [
            {
                "id": "not-a-statement",
                "object": {"id": "L200", "label": "experimental", "datatype": "xsd:string"},
            }
        ]
        with self.assertRaises(MODULE.common.SafeFailure):
            MODULE.select_canonical_literal_statement(
                statements, "experimental", "xsd:string"
            )

    def test_euclidean_vector_space_method_has_explicit_disambiguation(self):
        self.assertEqual(
            MODULE.RESOURCE_LABEL_OVERRIDES["euclidean-distance"],
            "Euclidean Distance (Vector Space)",
        )

    def test_immutable_metric_and_method_sources_are_pinned(self):
        metric = self.source["metrics"][0]
        method = self.source["methods"][0]
        self.assertIn(MODULE.SOURCE_COMMIT, MODULE.metric_source_uri(metric))
        self.assertTrue(MODULE.metric_page_url(metric).startswith(
            "https://method.danielberanek.cz/metrics/"
        ))
        self.assertTrue(MODULE.method_page_url(method).startswith(
            "https://method.danielberanek.cz/methods/#method-"
        ))

    def test_canonical_paper_anchor_uses_concept_doi_and_keeps_version_doi(self):
        self.assertEqual(MODULE.CONCEPT_DOI, "10.5281/zenodo.25141903")
        self.assertEqual(MODULE.VERSION_DOI, "10.5281/zenodo.25141904")
        self.assertEqual(MODULE.PAPER_ID, "R2003153")


if __name__ == "__main__":
    unittest.main()
