"""Tests for the read-only DIO/ODI ORKG semantic-enrichment planner."""
from __future__ import annotations

import re
import runpy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(
    str(ROOT / "scripts/orkg_plan_dio_odi_semantic_enrichment.py")
)

SAMPLE_TTL = '''\
@prefix dio-odi: <https://vocab.danielberanek.cz/dio-odi/#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
owl:versionInfo "0.2.3" .

dio-odi:Alpha a skos:Concept ;
  skos:prefLabel "Alpha"@en ;
  skos:altLabel "First"@en ;
  skos:definition "A\\nmeaningful concept."@en ;
  skos:scopeNote "A scope boundary."@en ;
  skos:historyNote "Historical note."@en ;
  skos:related dio-odi:Beta ;
  dcterms:source <https://doi.org/10.5281/zenodo.11111111> .

dio-odi:Beta a skos:Concept ; skos:inScheme dio-odi:ReferenceVocabulary ; skos:prefLabel "Beta"@en ;
  dcterms:source <https://doi.org/10.5281/zenodo.22222222> .
'''

SAMPLE_REGISTRY = {
    "registry_version": "0.4.6",
    "vocabulary": {"version": "0.2.3"},
    "annotation_mappings": [{
        "source_property_uri": "http://www.w3.org/2004/02/skos/core#altLabel",
        "source_property_label": "Alternative Label",
        "orkg_predicate_id": "P36018",
        "orkg_predicate_label": "alternative label",
        "mapping_relation": "semantic_correspondence",
        "formal_property_equivalence": False,
        "direction": "resource-to-literal",
        "object_kind": "literal",
        "object_datatype": "xsd:string",
        "status": "verified",
        "verified_at": "2026-12-18",
        "evidence": [{"evidence_type": "test", "source_url": "https://example.org/evidence", "finding": "Test fixture evidence."}],
        "language_policy": {
            "source": "Keep @en in SKOS.",
            "projection": "Use xsd:string in ORKG.",
            "constraint": "English-only projection."
        },
        "notes": "Operational semantic correspondence; not formal property equivalence."
    }, {
        "source_property_uri": "http://www.w3.org/2004/02/skos/core#scopeNote",
        "source_property_label": "scope note",
        "orkg_predicate_uri": "http://www.w3.org/2004/02/skos/core#scopeNote",
        "orkg_predicate_label": "scope note",
        "mapping_relation": "exact_uri_identity",
        "formal_property_equivalence": False,
        "direction": "resource-to-literal",
        "object_kind": "literal",
        "object_datatype": "xsd:string",
        "status": "candidate",
        "evidence": [{"evidence_type": "test", "source_url": "https://example.org/evidence", "finding": "Exact URI candidate."}],
        "language_policy": {
            "source": "Keep @en in SKOS.",
            "projection": "Use xsd:string in ORKG.",
            "constraint": "English-only projection."
        },
        "notes": "Candidate exact-URI identity; no ORKG predicate ID or verification date yet."
    }, {
        "source_property_uri": "http://www.w3.org/2004/02/skos/core#historyNote",
        "source_property_label": "history note",
        "orkg_predicate_uri": "http://www.w3.org/2004/02/skos/core#historyNote",
        "orkg_predicate_label": "history note",
        "mapping_relation": "exact_uri_identity",
        "formal_property_equivalence": False,
        "direction": "resource-to-literal",
        "object_kind": "literal",
        "object_datatype": "xsd:string",
        "status": "candidate",
        "evidence": [{"evidence_type": "test", "source_url": "https://example.org/evidence", "finding": "Exact URI candidate."}],
        "language_policy": {
            "source": "Keep @en in SKOS.",
            "projection": "Use xsd:string in ORKG.",
            "constraint": "English-only projection."
        },
        "notes": "Candidate exact-URI identity; no ORKG predicate ID or verification date yet."
    }],
    "concept_mappings": [
        {
            "concept_uri": "https://vocab.danielberanek.cz/dio-odi/#Alpha",
            "preferred_label": "Alpha",
            "orkg_resource_id": "R100",
            "orkg_resource_uri": "https://orkg.org/resource/R100",
            "status": "verified",
            "source_artifacts": ["https://doi.org/10.5281/zenodo.11111111"],
        },
        {
            "concept_uri": "https://vocab.danielberanek.cz/dio-odi/#Beta",
            "preferred_label": "Beta",
            "orkg_resource_id": "R101",
            "orkg_resource_uri": "https://orkg.org/resource/R101",
            "status": "verified",
            "source_artifacts": [],
        },
    ],
    "publication_mappings": [
        {
            "publication_key": "alpha-paper",
            "doi": "10.5281/zenodo.11111111",
            "concept_doi": "10.5281/zenodo.11111000",
            "version_doi": "10.5281/zenodo.11111111",
            "version_history": [
                {"version": "0.9.0", "version_doi": "10.5281/zenodo.11111099"},
                {"version": "1.0.0", "version_doi": "10.5281/zenodo.11111111"},
            ],
            "status": "verified",
            "verified_at": "2026-12-17",
            "orkg_resource_id": "R200",
            "orkg_resource_uri": "https://orkg.org/resource/R200",
            "resource_type": "Paper",
        }
    ],
    "taxonomy_mappings": [
        {"source_artifacts": ["https://doi.org/10.5281/zenodo.22222222", "https://doi.org/10.5281/zenodo.23269323"]}
    ],
}


class SemanticEnrichmentPlannerTests(unittest.TestCase):
    def test_parser_reads_all_semantic_fields_and_inline_concept_headers(self):
        version, concepts = MODULE["parse_vocabulary"](SAMPLE_TTL)
        self.assertEqual(version, "0.2.3")
        self.assertEqual([x["local_id"] for x in concepts], ["Alpha", "Beta"])

        alpha, beta = concepts
        self.assertEqual(alpha["preferred_label"], "Alpha")
        self.assertEqual(alpha["alt_labels"][0]["value"], "First")
        self.assertEqual(alpha["definition"]["value"], "A\nmeaningful concept.")
        self.assertEqual(alpha["definition"]["language"], "en")
        self.assertEqual(alpha["scope_notes"][0]["value"], "A scope boundary.")
        self.assertEqual(alpha["history_notes"][0]["value"], "Historical note.")
        self.assertEqual(
            alpha["source_uris"], ["https://doi.org/10.5281/zenodo.11111111"]
        )
        self.assertIsNone(beta["definition"])
        self.assertEqual(beta["source_uris"], ["https://doi.org/10.5281/zenodo.22222222"])

    def test_plan_requires_exact_verified_identity_mapping_coverage(self):
        plan = MODULE["build_plan"](SAMPLE_TTL, SAMPLE_REGISTRY, validate_release_shape=False)
        summary = plan["summary"]
        self.assertEqual(summary["concept_count"], 2)
        self.assertEqual(summary["verified_identity_mappings"], 2)
        self.assertEqual(summary["definitions_available"], 1)
        self.assertEqual(summary["definitions_missing"], 1)
        self.assertEqual(summary["scope_note_count"], 1)
        self.assertEqual(summary["history_note_count"], 1)
        self.assertEqual(summary["term_source_assertions"], 2)
        self.assertEqual(summary["unique_term_source_uris"], 2)
        self.assertFalse(summary["production_writes_performed"])
        self.assertEqual(summary["definition_write_operations_planned"], 0)
        self.assertEqual(summary["normalized_relation_edge_count"], 1)
        self.assertEqual(plan["existing_relation_projection"]["expected_normalized_edges"], 1)
        self.assertEqual(
            plan["existing_relation_projection"]["edges"][0]["subject_orkg_resource_id"],
            "R100",
        )
        self.assertEqual(
            plan["existing_relation_projection"]["edges"][0]["object_orkg_resource_id"],
            "R101",
        )
        self.assertEqual(
            plan["concepts"][0]["source_relations"][0]["target_local_id"], "Beta"
        )

    def test_all_lexical_annotation_languages_are_preserved_in_the_plan(self):
        plan = MODULE["build_plan"](SAMPLE_TTL, SAMPLE_REGISTRY, validate_release_shape=False)
        alpha = plan["concepts"][0]
        self.assertEqual(alpha["preferred_label_language"], "en")
        self.assertEqual(alpha["alt_labels"][0]["language"], "en")
        self.assertEqual(alpha["definition"]["source_language"], "en")
        self.assertEqual(alpha["scope_notes"][0]["language"], "en")
        self.assertEqual(alpha["history_notes"][0]["language"], "en")
        self.assertEqual(plan["summary"]["alt_label_count"], 1)
        self.assertEqual(
            plan["summary"]["language_tagged_lexical_annotation_count"], 6
        )
        self.assertEqual(
            plan["summary"]["lexical_annotation_write_operations_planned"], 0
        )
        self.assertEqual(plan["summary"]["alt_label_candidates"], 1)
        self.assertEqual(plan["summary"]["alt_label_write_operations_planned"], 0)
        candidate = plan["alt_label_candidates"][0]
        self.assertEqual(candidate["mapped_predicate"]["id"], "P36018")
        self.assertEqual(candidate["mapped_predicate"]["label"], "alternative label")
        self.assertEqual(candidate["mapping_relation"], "verified_semantic_correspondence")
        self.assertFalse(candidate["formal_property_equivalence"])
        self.assertEqual(candidate["mapping_status"], "verified_semantic_correspondence")
        self.assertEqual(candidate["value"], "First")
        self.assertEqual(candidate["source_language"], "en")
        self.assertEqual(candidate["datatype"], "xsd:string")
        self.assertEqual(
            candidate["projection_status"],
            "eligible_english_single_language_projection",
        )
        self.assertEqual(
            plan["predicate_mappings"]["alternative_label"]["status"],
            "verified",
        )
        self.assertEqual(
            plan["summary"]["alt_label_mapping_status"],
            "verified_semantic_correspondence",
        )
        self.assertTrue(
            any(
                x["source"] == "skos:altLabel"
                and "verified semantic correspondence" in x["status"]
                and "guarded publication apply" in x["status"]
                for x in plan["deferred_layers"]
            )
        )

    def test_alt_label_mapping_requires_verified_operational_correspondence(self):
        variants = [
            ("status", "candidate"),
            ("formal_property_equivalence", True),
            ("mapping_relation", "owl_equivalent_property"),
            ("orkg_predicate_id", "P99999"),
            ("object_datatype", "rdf:langString"),
        ]
        for key, value in variants:
            with self.subTest(field=key):
                annotations = [dict(item) for item in SAMPLE_REGISTRY["annotation_mappings"]]
                annotations[0][key] = value
                registry = {
                    **SAMPLE_REGISTRY,
                    "annotation_mappings": annotations,
                }
                with self.assertRaises(MODULE["PlanError"]):
                    MODULE["build_plan"](SAMPLE_TTL, registry, validate_release_shape=False)

    def test_alt_label_mapping_must_be_present_exactly_once(self):
        alt_label_mapping = SAMPLE_REGISTRY["annotation_mappings"][0]
        note_mappings = SAMPLE_REGISTRY["annotation_mappings"][1:]
        for annotations in (
            note_mappings,
            [*SAMPLE_REGISTRY["annotation_mappings"], dict(alt_label_mapping)],
        ):
            registry = {**SAMPLE_REGISTRY, "annotation_mappings": annotations}
            with self.assertRaisesRegex(MODULE["PlanError"], "exactly one mapping"):
                MODULE["build_plan"](SAMPLE_TTL, registry, validate_release_shape=False)

    def test_scope_and_history_notes_are_flattened_as_exact_uri_candidates(self):
        plan = MODULE["build_plan"](SAMPLE_TTL, SAMPLE_REGISTRY, validate_release_shape=False)
        self.assertEqual(len(plan["scope_note_candidates"]), 1)
        self.assertEqual(len(plan["history_note_candidates"]), 1)
        scope = plan["scope_note_candidates"][0]
        history = plan["history_note_candidates"][0]

        self.assertEqual(scope["source_property"], "skos:scopeNote")
        self.assertEqual(
            scope["source_property_uri"],
            "http://www.w3.org/2004/02/skos/core#scopeNote",
        )
        self.assertEqual(scope["candidate_predicate"]["uri"], scope["source_property_uri"])
        self.assertIsNone(scope["candidate_predicate"]["id"])
        self.assertEqual(scope["mapping_relation"], "exact_uri_identity")
        self.assertEqual(scope["mapping_status"], "exact_uri_identity_candidate")
        self.assertFalse(scope["formal_property_equivalence"])
        self.assertEqual(scope["value"], "A scope boundary.")
        self.assertEqual(scope["source_language"], "en")
        self.assertEqual(scope["datatype"], "xsd:string")
        self.assertEqual(scope["projection_status"], "blocked_pending_ols_import_and_read_back")

        self.assertEqual(history["source_property"], "skos:historyNote")
        self.assertEqual(
            history["source_property_uri"],
            "http://www.w3.org/2004/02/skos/core#historyNote",
        )
        self.assertEqual(history["candidate_predicate"]["uri"], history["source_property_uri"])
        self.assertIsNone(history["candidate_predicate"]["id"])
        self.assertEqual(history["mapping_relation"], "exact_uri_identity")
        self.assertEqual(history["mapping_status"], "exact_uri_identity_candidate")
        self.assertEqual(history["value"], "Historical note.")
        self.assertEqual(plan["summary"]["note_predicate_imports_planned"], 0)
        self.assertEqual(plan["summary"]["note_literal_creations_planned"], 0)
        self.assertEqual(plan["summary"]["note_statement_creations_planned"], 0)

    def test_note_mappings_must_remain_exact_uri_candidates_until_import(self):
        for property_name, index in (("scopeNote", 1), ("historyNote", 2)):
            base = SAMPLE_REGISTRY["annotation_mappings"][index]
            variants = (
                ("orkg_predicate_uri", "http://example.org/not-the-same-property"),
                ("mapping_relation", "semantic_correspondence"),
                ("status", "verified"),
                ("orkg_predicate_id", "P99999"),
                ("verified_at", "2026-12-18"),
                ("formal_property_equivalence", True),
                ("object_datatype", "rdf:langString"),
            )
            for field, value in variants:
                with self.subTest(property=property_name, field=field):
                    changed = dict(base)
                    changed[field] = value
                    annotations = list(SAMPLE_REGISTRY["annotation_mappings"])
                    annotations[index] = changed
                    registry = {**SAMPLE_REGISTRY, "annotation_mappings": annotations}
                    with self.assertRaises(MODULE["PlanError"]):
                        MODULE["build_plan"](SAMPLE_TTL, registry, validate_release_shape=False)

    def test_canonical_alt_label_inventory_excludes_historical_k6_designation(self):
        self.assertEqual(
            MODULE["EXPECTED_ALT_LABELS"],
            {("DIO", "DIO"), ("ODI", "ODI"), ("MVDIO", "MVDIO")},
        )
        self.assertNotIn(("K6", "K6 Semantic Connectome"), MODULE["EXPECTED_ALT_LABELS"])

    def test_missing_language_tags_in_alt_labels_and_notes_are_rejected(self):
        cases = (
            ('skos:altLabel "First"@en', 'skos:altLabel "First"'),
            ('skos:scopeNote "A scope boundary."@en', 'skos:scopeNote "A scope boundary."'),
            ('skos:historyNote "Historical note."@en', 'skos:historyNote "Historical note."'),
        )
        for tagged, untagged in cases:
            with self.subTest(property=tagged.split()[0]):
                malformed = SAMPLE_TTL.replace(tagged, untagged, 1)
                self.assertNotEqual(malformed, SAMPLE_TTL)
                with self.assertRaisesRegex(MODULE["PlanError"], "explicit language tag"):
                    MODULE["parse_vocabulary"](malformed)

    def test_non_english_lexical_annotation_is_rejected_without_narrowing_semantic_fields(self):
        multilingual = SAMPLE_TTL.replace(
            'skos:scopeNote "A scope boundary."@en',
            'skos:scopeNote "A scope boundary."@cs',
            1,
        )
        with self.assertRaisesRegex(MODULE["PlanError"], "English-only"):
            MODULE["parse_vocabulary"](multilingual)

    def test_definition_is_eligible_for_english_single_language_projection(self):
        plan = MODULE["build_plan"](SAMPLE_TTL, SAMPLE_REGISTRY, validate_release_shape=False)
        definition = plan["definition_candidates"][0]
        self.assertEqual(definition["candidate_predicate"]["id"], "P24009")
        self.assertEqual(definition["value"], "A\nmeaningful concept.")
        self.assertEqual(definition["source_language"], "en")
        self.assertEqual(
            definition["projection_status"],
            "eligible_english_single_language_projection",
        )
        self.assertEqual(definition["source_language"], "en")
        self.assertEqual(definition["projection_language"], "en")
        self.assertEqual(definition["datatype"], "xsd:string")
        self.assertIn("canonical vocabulary remain authoritative", definition["language_policy"])
        self.assertEqual(
            plan["summary"]["definition_candidates_blocked_for_language_fidelity"], 0
        )
        self.assertEqual(
            plan["summary"]["definition_candidates_eligible_for_english_projection"], 1
        )
        self.assertEqual(plan["summary"]["definition_write_operations_planned"], 0)

    def test_source_resolution_distinguishes_paper_from_taxonomy_provenance(self):
        plan = MODULE["build_plan"](SAMPLE_TTL, SAMPLE_REGISTRY, validate_release_shape=False)
        paper_source = plan["source_reference_index"][
            "https://doi.org/10.5281/zenodo.11111111"
        ]
        self.assertEqual(paper_source["mapping_status"], "exact_publication_mapping")
        self.assertEqual(paper_source["orkg_resource_id"], "R200")
        self.assertEqual(paper_source["resource_type"], "Paper")

        taxonomy_source = plan["source_reference_index"][
            "https://doi.org/10.5281/zenodo.22222222"
        ]
        self.assertEqual(taxonomy_source["mapping_status"], "taxonomy_provenance_registry_only")
        self.assertIsNone(taxonomy_source["orkg_resource_id"])

    def test_unmapped_doi_is_flagged_instead_of_guessed_from_title_or_near_match(self):
        plan = MODULE["build_plan"](SAMPLE_TTL, SAMPLE_REGISTRY, validate_release_shape=False)
        self.assertEqual(
            plan["source_reference_index"]["https://doi.org/10.5281/zenodo.22222222"][
                "mapping_status"
            ],
            "taxonomy_provenance_registry_only",
        )
        altered = SAMPLE_TTL.replace("22222222", "33333333")
        changed_plan = MODULE["build_plan"](altered, SAMPLE_REGISTRY, validate_release_shape=False)
        self.assertEqual(
            changed_plan["source_reference_index"]["https://doi.org/10.5281/zenodo.33333333"][
                "mapping_status"
            ],
            "unmapped_doi",
        )

    def test_graph_audit_crosswalk_candidates_are_explicit_and_unverified(self):
        publications = MODULE["_publication_index"](
            SAMPLE_REGISTRY, accepted_status="verified"
        )
        candidate_publications = MODULE["_publication_index"](
            SAMPLE_REGISTRY, accepted_status="candidate"
        )
        taxonomy_sources = MODULE["_taxonomy_source_keys"](SAMPLE_REGISTRY)

        secondary = MODULE["_source_mapping"](
            "https://doi.org/10.5281/zenodo.22257504",
            publications,
            taxonomy_sources,
            candidate_publications,
        )
        self.assertEqual(
            secondary["mapping_status"],
            "observed_version_identifier_pending_live_preflight",
        )
        self.assertEqual(secondary["candidate_orkg_resource_id"], "R2000463")
        self.assertEqual(secondary["candidate_identifier_role"], "Zenodo version-specific DOI (Version 1.0.0)")
        self.assertEqual(secondary["registry_primary_doi"], "10.5281/zenodo.22257503")
        self.assertTrue(secondary["live_preflight_required"])
        self.assertFalse(secondary["verified_mapping"])

        taxonomy_paper = MODULE["_source_mapping"](
            "https://doi.org/10.5281/zenodo.23269323",
            publications,
            taxonomy_sources,
            candidate_publications,
        )
        self.assertEqual(
            taxonomy_paper["mapping_status"],
            "observed_exact_identifier_pending_live_preflight",
        )
        self.assertEqual(taxonomy_paper["candidate_orkg_resource_id"], "R2000524")
        self.assertTrue(taxonomy_paper["taxonomy_provenance_registry_entry"])
        self.assertFalse(taxonomy_paper["verified_mapping"])

        bibliographic = MODULE["_source_mapping"](
            "https://doi.org/10.5281/zenodo.23580733",
            publications,
            taxonomy_sources,
            candidate_publications,
        )
        self.assertEqual(
            bibliographic["mapping_status"],
            "bibliographic_candidate_no_identifier_link",
        )
        self.assertEqual(bibliographic["candidate_orkg_resource_id"], "R2001008")
        self.assertFalse(bibliographic["verified_mapping"])

    def test_publication_index_resolves_concept_and_version_doi_aliases(self):
        verified = MODULE["_publication_index"](
            SAMPLE_REGISTRY, accepted_status="verified"
        )
        for doi, role in (
            ("10.5281/zenodo.11111111", "current_version_doi"),
            ("10.5281/zenodo.11111000", "concept_doi"),
            ("10.5281/zenodo.11111099", "version_history:0.9.0"),
        ):
            result = MODULE["_source_mapping"](
                f"https://doi.org/{doi}", verified, set()
            )
            self.assertEqual(result["mapping_status"], "exact_publication_mapping")
            self.assertEqual(result["orkg_resource_id"], "R200")
            self.assertEqual(result["identifier_role"], role)
            self.assertTrue(result["verified_mapping"])

    def test_candidate_publication_is_never_promoted_to_verified_source(self):
        registry = {
            **SAMPLE_REGISTRY,
            "publication_mappings": [
                {
                    "publication_key": "candidate-paper",
                    "title": "Possible paper match",
                    "doi": "10.5281/zenodo.33333333",
                    "orkg_resource_id": "R300",
                    "orkg_resource_uri": "https://orkg.org/resource/R300",
                    "status": "candidate",
                    "resource_type": "Paper",
                    "notes": "Same title only; no shared identifier yet.",
                }
            ],
        }
        candidates = MODULE["_publication_index"](
            registry, accepted_status="candidate"
        )
        result = MODULE["_source_mapping"](
            "https://doi.org/10.5281/zenodo.33333333",
            {},
            set(),
            candidates,
        )
        self.assertEqual(result["mapping_status"], "candidate_publication_mapping")
        self.assertEqual(result["candidate_orkg_resource_id"], "R300")
        self.assertFalse(result["verified_mapping"])
        self.assertTrue(result["live_preflight_required"])

    def test_mapping_status_must_be_verified(self):
        registry = {
            **SAMPLE_REGISTRY,
            "concept_mappings": [dict(x) for x in SAMPLE_REGISTRY["concept_mappings"]],
        }
        registry["concept_mappings"][0]["status"] = "candidate"
        with self.assertRaisesRegex(MODULE["PlanError"], "not verified"):
            MODULE["build_plan"](SAMPLE_TTL, registry, validate_release_shape=False)

    def test_label_mismatch_rejects_an_identity_mapping(self):
        registry = {
            **SAMPLE_REGISTRY,
            "concept_mappings": [dict(x) for x in SAMPLE_REGISTRY["concept_mappings"]],
        }
        registry["concept_mappings"][0]["preferred_label"] = "Another Alpha"
        with self.assertRaisesRegex(MODULE["PlanError"], "Label mismatch"):
            MODULE["build_plan"](SAMPLE_TTL, registry, validate_release_shape=False)

    def test_missing_definition_language_tag_is_rejected(self):
        malformed = re.sub(
            r'(skos:definition\s+"(?:\\.|[^"\\])*")@en',
            r'\1',
            SAMPLE_TTL,
            count=1,
        )
        self.assertNotEqual(malformed, SAMPLE_TTL)
        with self.assertRaisesRegex(MODULE["PlanError"], "explicit language tag"):
            MODULE["build_plan"](malformed, SAMPLE_REGISTRY, validate_release_shape=False)

    def test_default_plan_rejects_a_truncated_canonical_inventory(self):
        with self.assertRaisesRegex(MODULE["PlanError"], "Expected 40 canonical concepts"):
            MODULE["build_plan"](SAMPLE_TTL, SAMPLE_REGISTRY)

    def test_registry_and_vocabulary_versions_must_match(self):
        registry = {**SAMPLE_REGISTRY, "registry_version": "0.4.1"}
        with self.assertRaisesRegex(MODULE["PlanError"], "Expected ORKG mapping registry"):
            MODULE["build_plan"](SAMPLE_TTL, registry, validate_release_shape=False)

    def test_duplicate_concept_uris_are_rejected(self):
        registry = {
            **SAMPLE_REGISTRY,
            "concept_mappings": [
                *SAMPLE_REGISTRY["concept_mappings"],
                dict(SAMPLE_REGISTRY["concept_mappings"][0]),
            ],
        }
        with self.assertRaisesRegex(MODULE["PlanError"], "duplicate concept URI"):
            MODULE["build_plan"](SAMPLE_TTL, registry, validate_release_shape=False)


if __name__ == "__main__":
    unittest.main()
