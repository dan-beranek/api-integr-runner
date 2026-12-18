"""Tests for the complete DIO/ODI Reference Model relationship projection."""
from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(
    str(ROOT / "scripts/orkg_publish_reference_model_relations.py")
)

SAMPLE_TTL = '''
@prefix dio-odi: <https://vocab.danielberanek.cz/dio-odi/#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
owl:versionInfo "0.2.3" .

dio-odi:A a skos:Concept ;
  skos:prefLabel "A"@en ;
  skos:related dio-odi:B ;
  dcterms:hasPart dio-odi:C ;
  skos:narrower dio-odi:B .

dio-odi:B a skos:Concept ;
  skos:prefLabel "B"@en ;
  skos:related dio-odi:A ;
  dcterms:isPartOf dio-odi:A ;
  skos:broader dio-odi:A .

dio-odi:C a skos:Concept ;
  skos:prefLabel "C"@en .
'''


class ReferenceModelRelationshipTests(unittest.TestCase):
    def test_exact_concept_identity_pins_cover_all_40_vocabulary_concepts(self):
        expected = MODULE["EXPECTED_CONCEPTS"]
        self.assertEqual(len(expected), 40)
        self.assertEqual(len({value[1] for value in expected.values()}), 40)
        self.assertEqual(
            expected["ODI"],
            ("Ontology of Digital Identity", "R2001034"),
        )
        self.assertEqual(
            expected["EntityResolutionAnomaly"],
            ("Entity Resolution Anomaly", "R2000525"),
        )

    def test_parse_reads_concept_labels_and_supported_relation_triples(self):
        concepts, triples = MODULE["parse_vocabulary_ttl"](SAMPLE_TTL, require_canonical_concepts=False)
        self.assertEqual(concepts, {"A": "A", "B": "B", "C": "C"})
        self.assertEqual(len(triples), 6)
        self.assertIn(("A", "skos:related", "B"), triples)
        self.assertIn(("B", "dcterms:isPartOf", "A"), triples)

    def test_related_symmetric_assertions_collapse_to_one_orkg_edge(self):
        _, triples = MODULE["parse_vocabulary_ttl"](SAMPLE_TTL, require_canonical_concepts=False)
        projection, summary = MODULE["project_relations"](
            triples, require_canonical_shape=False
        )
        related = [x for x in projection if x["relation_kind"] == "symmetric-related"]
        self.assertEqual(len(related), 1)
        self.assertEqual(related[0]["predicate_id"], "P15001")
        self.assertEqual(
            (related[0]["subject_local_id"], related[0]["object_local_id"]),
            ("A", "B"),
        )
        self.assertEqual(summary["unique_related_pairs"], 1)

    def test_has_part_and_is_part_of_are_normalized_to_parent_first_direction(self):
        _, triples = MODULE["parse_vocabulary_ttl"](SAMPLE_TTL, require_canonical_concepts=False)
        projection, _ = MODULE["project_relations"](
            triples, require_canonical_shape=False
        )
        part = [x for x in projection if x["relation_kind"] == "part-whole"]
        self.assertEqual(len(part), 1)
        self.assertEqual(part[0]["predicate_id"], "P17")
        self.assertEqual(
            (part[0]["subject_local_id"], part[0]["object_local_id"]),
            ("A", "C"),
        )

    def test_broader_and_narrower_are_normalized_to_parent_to_child(self):
        _, triples = MODULE["parse_vocabulary_ttl"](SAMPLE_TTL, require_canonical_concepts=False)
        projection, _ = MODULE["project_relations"](
            triples, require_canonical_shape=False
        )
        hierarchy = [x for x in projection if x["relation_kind"] == "hierarchy"]
        self.assertEqual(len(hierarchy), 1)
        self.assertEqual(hierarchy[0]["predicate_id"], "P231048")
        self.assertEqual(
            (hierarchy[0]["subject_local_id"], hierarchy[0]["object_local_id"]),
            ("A", "B"),
        )

    def test_source_shape_guard_rejects_an_unreviewed_vocabulary_change(self):
        _, triples = MODULE["parse_vocabulary_ttl"](SAMPLE_TTL, require_canonical_concepts=False)
        with self.assertRaisesRegex(MODULE["RelationMappingError"], "relation counts changed"):
            MODULE["project_relations"](triples)

    def test_parser_rejects_a_concept_with_no_preferred_label(self):
        malformed = SAMPLE_TTL.replace('skos:prefLabel "C"@en .', '.')
        with self.assertRaisesRegex(MODULE["RelationMappingError"], "no English preferred label"):
            MODULE["parse_vocabulary_ttl"](malformed)

    def test_parser_rejects_wrong_vocabulary_version(self):
        malformed = SAMPLE_TTL.replace('owl:versionInfo "0.2.3"', 'owl:versionInfo "0.2.1"')
        with self.assertRaisesRegex(MODULE["RelationMappingError"], "version 0.2.3"):
            MODULE["parse_vocabulary_ttl"](malformed)

    def test_predicate_mapping_uses_existing_orkg_predicates(self):
        self.assertEqual(MODULE["RELATED_TO_PREDICATE"], ("P15001", "related to"))
        self.assertEqual(MODULE["HAS_PART_PREDICATE"], ("P17", "has part"))
        self.assertEqual(MODULE["HAS_SUBCATEGORY_PREDICATE"], ("P231048", "has subcategory"))


if __name__ == "__main__":
    unittest.main()
