from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "orkg_plan_dio_mf_import.py"
spec = importlib.util.spec_from_file_location("orkg_plan_dio_mf_import", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


class DIOMFImportPreviewTests(unittest.TestCase):
    """Contract tests for the read-only, non-publishing import preview."""
    @classmethod
    def setUpClass(cls):
        cls.plan = json.loads((ROOT / "reports" / "orkg-dio-mf-import-plan.json").read_text(encoding="utf-8"))

    def test_preview_is_explicitly_non_writing(self):
        result = module.build_preview(self.plan)
        self.assertEqual(result["mode"], "dry_run_only")
        self.assertFalse(result["orkg_writes_performed"])
        self.assertFalse(result["authorization_to_publish"])

    def test_expected_graph_counts_are_preserved(self):
        result = module.build_preview(self.plan)
        self.assertEqual(result["summary"]["metric_specifications"], 12)
        self.assertEqual(result["summary"]["method_specifications"], 12)
        self.assertEqual(result["summary"]["methodology_to_metric_edges"], 12)
        self.assertEqual(result["summary"]["metric_to_method_edges"], 21)
        self.assertEqual(result["summary"]["cross_metric_edges"], 44)

    def test_existing_method_class_is_reused_not_duplicated(self):
        result = module.build_preview(self.plan)
        self.assertTrue(all(x["class_id"] == "Method" for x in result["resource_actions"]["methods"]))

    def test_predicates_and_metric_class_remain_unresolved(self):
        result = module.build_preview(self.plan)
        self.assertIsNone(result["relation_actions"]["methodology_to_metric"]["predicate_id"])
        self.assertIsNone(result["relation_actions"]["metric_to_method"]["predicate_id"])
        self.assertTrue(all(x["class_id"] is None for x in result["resource_actions"]["metric_specifications"]))


    def test_metric_uris_are_pinned_to_json_first_source_commit(self):
        result = module.build_preview(self.plan)
        metrics = result["resource_actions"]["metric_specifications"]
        commit = "558f8d76614641589ae791d9dda5a83b2ce8ed5b"
        self.assertEqual(len(metrics), 12)
        self.assertTrue(all(x["canonical_uri"] for x in metrics))
        self.assertTrue(all(f"/blob/{commit}/data/metrics/" in x["canonical_uri"] for x in metrics))
        self.assertTrue(all(x["source_uri"] == x["canonical_uri"] for x in metrics))
        self.assertEqual(len({x["canonical_uri"] for x in metrics}), 12)

    def test_custom_orkg_terms_require_published_external_uris_before_writes(self):
        result = module.build_preview(self.plan)
        contract = result["schema_api_contract"]
        gate = contract["external_term_uri_gate"]
        self.assertEqual(contract["documentation_version"], "0.104.1")
        self.assertEqual(gate["status"], "blocked_pending_publication_and_deployment_verification")
        self.assertFalse(gate["verified"])
        self.assertFalse(contract["writes_performed"])
        self.assertIn("publish and verify stable DIO-MF RDF term URIs for the custom class and predicates", result["blocked_on"])
        expected = {
            "resource_class": "https://method.danielberanek.cz/dio-mf/#MetricSpecification",
            "component_predicate": "https://method.danielberanek.cz/dio-mf/#hasMetricSpecification",
            "status_predicate": "https://method.danielberanek.cz/dio-mf/#hasSpecificationStatus",
            "method_predicate": "https://method.danielberanek.cz/dio-mf/#usesMethod",
            "related_metric_predicate": "https://method.danielberanek.cz/dio-mf/#relatedMetric",
        }
        for key, uri in expected.items():
            self.assertEqual(self.plan["schema_requirements"][key]["external_uri"], uri)
        self.assertEqual(
            self.plan["schema_requirements"]["method_predicate"]["range"],
            "schema:DefinedTerm",
        )

    def test_method_reuse_assignments_are_explicit_and_non_writing(self):
        result = module.build_preview(self.plan)
        self.assertEqual(result["summary"]["existing_method_reuse_candidates"], 6)
        self.assertEqual(result["summary"]["new_method_resources"], 6)
        self.assertEqual(result["summary"]["method_class_assignments_required"], 1)
        self.assertEqual(result["summary"]["method_uri_assignments_required"], 6)
        methods = {x["source_id"]: x for x in result["resource_actions"]["methods"]}
        self.assertEqual(methods["personalized-pagerank"]["candidate_orkg_resource_id"], "R205032")
        self.assertTrue(methods["personalized-pagerank"]["class_assignment_required"])
        self.assertTrue(methods["personalized-pagerank"]["uri_assignment_required"])
        self.assertFalse(methods["eigenvector-centrality"]["class_assignment_required"])
        self.assertTrue(methods["eigenvector-centrality"]["uri_assignment_required"])

    def test_minimal_metric_template_uses_only_validated_predicate_candidates(self):
        result = module.build_preview(self.plan)
        projection = result["metric_template_projection"]
        self.assertEqual(projection["target_class"], "Metric Specification")
        properties = {x["label"]: x for x in projection["properties"]}
        self.assertEqual(properties["Metric identifier"]["predicate_candidate_id"], "P37134")
        self.assertEqual(properties["Summary"]["predicate_candidate_id"], "description")
        self.assertEqual(properties["Specification status"]["predicate_label"], "has specification status")
        self.assertIsNone(properties["Specification status"]["predicate_candidate_id"])
        self.assertTrue(projection["canonical_json_remains_authoritative"])
        self.assertFalse(projection["writes_performed"])

    def test_all_method_uris_use_published_stable_identifiers(self):
        result = module.build_preview(self.plan)
        methods = result["resource_actions"]["methods"]
        uris = [x["canonical_uri"] for x in methods]
        self.assertEqual(len(set(uris)), 12)
        self.assertTrue(all(uri.startswith("https://method.danielberanek.cz/methods/#method-") for uri in uris))
        self.assertTrue(all(uri.endswith(x["source_id"]) for uri, x in zip(uris, methods)))

    def test_causal_cross_metric_edge_is_rejected(self):
        plan = json.loads(json.dumps(self.plan))
        plan["edges"]["cross_metric"][0]["causal"] = True
        with self.assertRaises(module.PlanError):
            module.build_preview(plan)

    def test_missing_metric_is_rejected(self):
        plan = json.loads(json.dumps(self.plan))
        plan["metric_resources"].pop()
        with self.assertRaises(module.PlanError):
            module.build_preview(plan)


if __name__ == "__main__":
    unittest.main()
