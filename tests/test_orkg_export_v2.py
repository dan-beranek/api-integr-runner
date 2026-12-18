import csv
import tempfile
import unittest
from pathlib import Path

from rdflib import Dataset, URIRef

import build_orkg_interop_export_v2 as export


class ExportV2Tests(unittest.TestCase):
    def test_validate_audit_requires_unique_raw_statement_snapshots(self):
        graph = {
            "nodes": [
                {"id": "R1", "entity_type": "resource"},
                {"id": "P1", "entity_type": "predicate"},
                {"id": "L1", "entity_type": "literal", "label": "v", "datatype": "xsd:string"},
            ],
            "statements": [{"id": "S1", "subject": "R1", "predicate": "P1", "object": "L1"}],
            "raw_statements": [{"id": "S1", "subject": {"id": "R1"}, "predicate": {"id": "P1"}, "object": {"id": "L1"}}],
            "traversal": {"truncated": False},
        }
        summary = {"truncated": False, "node_count": 3, "statement_count": 1}
        nodes, statements = export.validate_audit(graph, summary)
        self.assertIn("R1", nodes)
        self.assertIn("S1", statements)
        graph["raw_statements"].append(graph["raw_statements"][0])
        with self.assertRaisesRegex(export.ExportError, "one-to-one"):
            export.validate_audit(graph, summary)

    def test_validate_notes_verifies_exact_predicate_uri_and_ten_edges(self):
        nodes = {
            "P232022": {"id": "P232022", "entity_type": "predicate"},
            "P232023": {"id": "P232023", "entity_type": "predicate"},
            "SAME_AS": {"id": "SAME_AS", "entity_type": "predicate", "label": "same as"},
        }
        statements = {}
        for pid, uri, suffix in (
            ("P232022", "http://www.w3.org/2004/02/skos/core#scopeNote", "scope"),
            ("P232023", "http://www.w3.org/2004/02/skos/core#historyNote", "history"),
        ):
            lid = "L_URI_" + suffix
            nodes[lid] = {"id": lid, "entity_type": "literal", "label": uri, "datatype": "xsd:anyURI"}
            sid = "S_URI_" + suffix
            statements[sid] = {"id": sid, "subject": pid, "predicate": "SAME_AS", "object": lid}
        candidates, results, literal_ids, statement_ids = [], [], [], []
        for i in range(10):
            property_key = "scope_note" if i < 7 else "history_note"
            pid = "P232022" if i < 7 else "P232023"
            subject, literal, statement = f"R{i+1}", f"L{i+1}", f"S{i+1}"
            nodes[subject] = {"id": subject, "entity_type": "resource"}
            nodes[literal] = {"id": literal, "entity_type": "literal", "label": f"note {i+1}", "datatype": "xsd:string"}
            statements[statement] = {"id": statement, "subject": subject, "predicate": pid, "object": literal}
            candidates.append({"property_key": property_key, "subject_id": subject, "value": f"note {i+1}"})
            results.append({"subject_id": subject, "literal_id": literal, "statement_id": statement, "created_in_this_run": True})
            literal_ids.append(literal)
            statement_ids.append(statement)
        result = {
            "mode": "production_apply", "production_writes_performed": True, "verification": "VERIFIED",
            "note_count": 10, "scope_note_count": 7, "history_note_count": 3,
            "created_literal_count": 10, "created_statement_count": 10,
            "reused_literal_count": 0, "reused_statement_count": 0,
            "reference_model_commit": "abc123", "mapping_registry_version": "0.4.6", "vocabulary_version": "0.2.3",
            "predicate_results": {
                "scope_note": {"predicate_id": "P232022", "uri": "http://www.w3.org/2004/02/skos/core#scopeNote", "status": "verified_exact_uri"},
                "history_note": {"predicate_id": "P232023", "uri": "http://www.w3.org/2004/02/skos/core#historyNote", "status": "verified_exact_uri"},
            },
            "candidates": candidates, "statement_results": results,
            "created_literal_ids": literal_ids, "created_statement_ids": statement_ids,
        }
        cfg = {"inputs": {"reference_model": {"commit": "def456"}, "skos_note_publication": {"reference_model_commit": "abc123"}}, "expected": {"mapping_registry_version": "0.4.6", "vocabulary_version": "0.2.3"}}
        report = export.validate_notes(result, nodes, statements, cfg)
        self.assertEqual(report["scope_notes"], 7)
        self.assertEqual(report["history_notes"], 3)
        self.assertEqual(report["source_reference_model_commit"], "abc123")
        result["predicate_results"]["history_note"]["uri"] = "https://example.invalid/wrong"
        with self.assertRaisesRegex(export.ExportError, "external URI"):
            export.validate_notes(result, nodes, statements, cfg)

    def test_orkg_provenance_preserves_source_statement_ids_when_assertions_deduplicate(self):
        nodes = [
            {"id": "R1", "entity_type": "resource", "label": "Resource one"},
            {"id": "P1", "entity_type": "predicate", "label": "description"},
            {"id": "L1", "entity_type": "literal", "label": "same text", "datatype": "xsd:string"},
        ]
        statements = [
            {"id": "S1", "subject": "R1", "predicate": "P1", "object": "L1"},
            {"id": "S2", "subject": "R1", "predicate": "P1", "object": "L1"},
        ]
        graph = {"nodes": nodes, "statements": statements, "raw_statements": [{"id": "S1"}, {"id": "S2"}]}
        ds = Dataset()
        stats = export.add_orkg(ds, graph)
        assertion = ds.graph(URIRef(export.GRAPH_BASE + "orkg-assertions"))
        provenance = ds.graph(URIRef(export.GRAPH_BASE + "orkg-provenance"))
        self.assertEqual(len(assertion), 1)
        self.assertEqual(stats["provenance_statements"], 2)
        self.assertEqual(stats["duplicate_assertions_collapsed_by_rdf_set_semantics"], 1)
        self.assertIn((URIRef(str(export.ORKG_STATEMENT["S1"])), export.DIO.sourceStatementId, None), provenance)
        self.assertIn((URIRef(str(export.ORKG_STATEMENT["S2"])), export.DIO.sourceStatementId, None), provenance)

    def test_dio_mf_term_namespace_keeps_canonical_trailing_slash(self):
        graph = __import__("rdflib").Graph()
        mf = {
            "vocabulary": {
                "metric_specification_class": "C164000",
                "predicates": {
                    "hasMetricSpecification": "P232000",
                    "hasSpecificationStatus": "P232001",
                    "usesMethod": "P232002",
                    "relatedMetric": "P232003",
                },
            },
            "anchors": {"parent_resource": {"id": "R1"}},
            "methods": [{"method_id": "cosine", "canonical_uri": "https://method.example/methods/cosine", "orkg_resource_id": "R2", "literal_statement_ids": {}}],
            "metrics": [{"metric_id": "SCI", "source_uri": "https://example.invalid/SCI.json", "page_url": "https://example.invalid/SCI", "orkg_resource_id": "R3", "literal_statement_ids": {}, "method_links": [], "related_metric_links": []}],
        }
        vocab = {
            "namespace": "https://method.danielberanek.cz/dio-mf/",
            "ontology_uri": "https://method.danielberanek.cz/dio-mf/",
            "title": "DIO Measurement Methodology Vocabulary",
            "vocabulary_version": "0.1.0",
            "terms": [
                {"id": "MetricSpecification", "kind": "class", "label": "Metric Specification"},
                {"id": "hasMetricSpecification", "kind": "object_property", "label": "has metric specification"},
                {"id": "hasSpecificationStatus", "kind": "datatype_property", "label": "has specification status"},
                {"id": "usesMethod", "kind": "object_property", "label": "uses method"},
                {"id": "relatedMetric", "kind": "object_property", "label": "related metric"},
            ],
        }
        export.add_mf(graph, mf, {"metrics": [{"id": "SCI", "name": "Semantic Coherence Index"}]}, {"methods": [{"id": "cosine", "name": "Cosine Similarity"}]}, vocab)
        metric = URIRef("https://example.invalid/SCI.json")
        self.assertIn((metric, export.RDF.type, URIRef("https://method.danielberanek.cz/dio-mf/#MetricSpecification")), graph)
        self.assertIn((URIRef("https://method.danielberanek.cz/dio-mf/#usesMethod"), export.RDF.type, export.OWL.ObjectProperty), graph)
        self.assertIn((URIRef("https://method.danielberanek.cz/dio-mf/"), export.RDF.type, export.OWL.Ontology), graph)

    def test_dio_mf_crosswalk_csv_uses_union_of_metric_and_method_fields(self):
        rows = [
            {"kind": "method", "identifier": "cosine", "canonical_uri": "https://example.test/method/cosine"},
            {"kind": "metric", "identifier": "SCI", "canonical_uri": "https://example.test/metric/SCI", "page_url": "https://example.test/SCI", "status": "active"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "crosswalk.csv"
            export.write_crosswalk_csv(path, rows)
            with path.open(encoding="utf-8", newline="") as stream:
                reader = csv.DictReader(stream)
                records = list(reader)
                fields = reader.fieldnames
            self.assertIn("page_url", fields)
            self.assertIn("status", fields)
            self.assertEqual(records[0]["page_url"], "")
            self.assertEqual(records[1]["status"], "active")

    def test_six_named_graph_rdf_serializations_round_trip(self):
        ds = Dataset()
        for name in ("orkg-assertions", "orkg-provenance", "identity-crosswalk", "registry-records", "dio-mf-identities", "export-metadata"):
            ds.graph(URIRef(export.GRAPH_BASE + name)).add((URIRef("urn:s:" + name), URIRef("urn:p"), URIRef("urn:o")))
        with tempfile.TemporaryDirectory() as tmp:
            result = export.serialize_dataset(ds, Path(tmp))
            self.assertEqual(result["named_graphs"], 6)
            self.assertEqual(result["roundtrip"], "passed")
            self.assertEqual(result["roundtrip"], "passed")


if __name__ == "__main__":
    unittest.main()
