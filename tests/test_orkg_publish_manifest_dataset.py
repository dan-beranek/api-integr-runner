"""Static tests for the Manifest Dataset and DCAT Distribution graph."""
from __future__ import annotations

import runpy
import unittest

MODULE = runpy.run_path("scripts/orkg_publish_manifest_dataset.py")
resource_payload = MODULE["resource_payload"]
literal_payload = MODULE["literal_payload"]
statement_payload = MODULE["statement_payload"]
extract_id_from_location = MODULE["extract_id_from_location"]
normalize_person_name = MODULE["normalize_person_name"]
creator_matches_author = MODULE["creator_matches_author"]
canonical_literal_match = MODULE["canonical_literal_match"]

MANIFEST_TITLE = MODULE["MANIFEST_TITLE"]
MANIFEST_DOI = MODULE["MANIFEST_DOI"]
PAPER_ID = MODULE["PAPER_ID"]
BASED_ON_PREDICATE_ID = MODULE["BASED_ON_PREDICATE_ID"]
DATASET_CLASS_ID = MODULE["DATASET_CLASS_ID"]
DISTRIBUTION_CLASS_ID = MODULE["DISTRIBUTION_CLASS_ID"]
DISTRIBUTION_PREDICATE_ID = MODULE["DISTRIBUTION_PREDICATE_ID"]
DESCRIPTION_PREDICATE_ID = MODULE["DESCRIPTION_PREDICATE_ID"]
DISTRIBUTIONS = MODULE["DISTRIBUTIONS"]
RESEARCH_FIELDS = MODULE["RESEARCH_FIELDS"]
SEMANTIC_WEB_FIELD_ID = MODULE["SEMANTIC_WEB_FIELD_ID"]
PERSON_CLASS_ID = MODULE["PERSON_CLASS_ID"]
INFLUENCED_BY_PREDICATE_ID = MODULE["INFLUENCED_BY_PREDICATE_ID"]
INFLUENCES = MODULE["INFLUENCES"]


class OAuthErrorDiagnosticsTests(unittest.TestCase):
    def test_oauth_error_code_and_description_are_reported_without_secrets(self) -> None:
        username = "private.user@example.test"
        password = "never-log-this-password"
        body = (
            '{"error":"invalid_grant","error_description":'
            '"Invalid credentials for private.user@example.test; '
            'secondary contact other@example.org; never-log-this-password"}'
        ).encode("utf-8")
        details = MODULE["oauth_error_context"](
            body,
            {"Content-Type": "application/json"},
            username=username,
            password=password,
        )
        self.assertIn("error_hex=696e76616c69645f6772616e74", details)
        encoded_description = details.split("error_description_hex=", 1)[1].split(".", 1)[0]
        decoded_description = bytes.fromhex(encoded_description).decode("utf-8")
        self.assertIn("[redacted]", decoded_description)
        self.assertIn("[redacted-email]", decoded_description)
        self.assertNotIn(username, decoded_description)
        self.assertNotIn(password, decoded_description)
        self.assertNotIn("other@example.org", decoded_description)

    def test_non_json_oauth_error_does_not_expose_response_body(self) -> None:
        body = b"proxy failure with private.user@example.test"
        details = MODULE["oauth_error_context"](
            body,
            {"Content-Type": "text/html"},
            username="private.user@example.test",
        )
        self.assertIn("was not JSON", details)
        self.assertNotIn("private.user@example.test", details)
        self.assertNotIn("proxy failure", details)



class CanonicalLiteralReuseTests(unittest.TestCase):
    def test_duplicate_exact_literals_choose_the_lowest_numeric_id(self) -> None:
        matches = [
            {"id": "L4130260", "label": "IC", "datatype": "xsd:string"},
            {"id": "L998", "label": "IC", "datatype": "xsd:string"},
            {"id": "L4130260", "label": "IC", "datatype": "xsd:string"},
        ]
        selected = canonical_literal_match(matches)
        self.assertEqual(selected["id"], "L998")

    def test_empty_literal_lookup_returns_none(self) -> None:
        self.assertIsNone(canonical_literal_match([]))

    def test_invalid_literal_identifier_is_rejected(self) -> None:
        with self.assertRaises(MODULE["SafeFailure"]):
            canonical_literal_match([
                {"id": "not-a-literal", "label": "IC", "datatype": "xsd:string"}
            ])

    def test_conflicting_duplicate_ids_are_rejected(self) -> None:
        with self.assertRaises(MODULE["SafeFailure"]):
            canonical_literal_match([
                {"id": "L100", "label": "IC", "datatype": "xsd:string"},
                {"id": "L100", "label": "not IC", "datatype": "xsd:string"},
            ])



class ZenodoCreatorMatchingTests(unittest.TestCase):
    def test_author_name_matches_normal_order(self) -> None:
        self.assertTrue(creator_matches_author({"name": "Daniel Beránek"}))

    def test_author_name_matches_surname_first_order(self) -> None:
        self.assertTrue(creator_matches_author({"name": "Beránek, Daniel"}))

    def test_author_name_matching_ignores_diacritics_and_case(self) -> None:
        self.assertTrue(creator_matches_author({"name": "BERANEK, DANIEL"}))

    def test_author_name_matching_requires_exact_tokens(self) -> None:
        self.assertFalse(creator_matches_author({"name": "Daniel Beránek Jr."}))
        self.assertFalse(creator_matches_author({"name": "Daniel Beran"}))

    def test_author_matches_exact_orcid(self) -> None:
        self.assertTrue(creator_matches_author({
            "name": "Different display form",
            "orcid": "https://orcid.org/0009-0004-0050-0264",
        }))

    def test_unrelated_orcid_does_not_match(self) -> None:
        self.assertFalse(creator_matches_author({
            "name": "Different Person",
            "orcid": "0000-0000-0000-0000",
        }))


class ManifestDatasetPayloadTests(unittest.TestCase):
    def test_manifest_is_a_dataset_resource_not_a_paper(self) -> None:
        payload = resource_payload(MANIFEST_TITLE, DATASET_CLASS_ID)
        self.assertEqual(payload, {
            "label": MANIFEST_TITLE,
            "classes": [DATASET_CLASS_ID],
        })
        self.assertNotIn("Paper", payload["classes"])

    def test_exactly_three_distribution_nodes_are_defined(self) -> None:
        self.assertEqual(len(DISTRIBUTIONS), 3)
        self.assertEqual(len({item["url"] for item in DISTRIBUTIONS}), 3)
        self.assertEqual(len({item["label"] for item in DISTRIBUTIONS}), 3)

    def test_distribution_resources_use_the_dcat_distribution_class(self) -> None:
        for distribution in DISTRIBUTIONS:
            payload = resource_payload(
                distribution["label"],
                DISTRIBUTION_CLASS_ID,
            )
            self.assertEqual(payload["classes"], ["C124009"])
            self.assertNotIn("Paper", payload["classes"])

    def test_archival_doi_remains_a_string_literal(self) -> None:
        self.assertEqual(
            literal_payload(MANIFEST_DOI, "xsd:string"),
            {"label": MANIFEST_DOI, "datatype": "xsd:string"},
        )

    def test_distribution_landing_pages_are_any_uri_literals(self) -> None:
        for distribution in DISTRIBUTIONS:
            self.assertEqual(
                literal_payload(distribution["url"], "xsd:anyURI"),
                {"label": distribution["url"], "datatype": "xsd:anyURI"},
            )

    def test_distribution_descriptions_are_string_literals(self) -> None:
        for distribution in DISTRIBUTIONS:
            self.assertTrue(distribution["description"].strip())
            self.assertEqual(
                literal_payload(distribution["description"], "xsd:string")["datatype"],
                "xsd:string",
            )

    def test_dataset_distribution_edges_point_to_distribution_resources(self) -> None:
        distribution_id = "R12345"
        payload = statement_payload(
            "R_MANIFEST",
            DISTRIBUTION_PREDICATE_ID,
            distribution_id,
        )
        self.assertEqual(payload, {
            "subject_id": "R_MANIFEST",
            "predicate_id": "P188081",
            "object_id": distribution_id,
        })

    def test_distribution_page_is_attached_to_its_distribution_node(self) -> None:
        payload = statement_payload("R_HUGGINGFACE", "url", "L_URL")
        self.assertEqual(payload, {
            "subject_id": "R_HUGGINGFACE",
            "predicate_id": "url",
            "object_id": "L_URL",
        })

    def test_distribution_description_is_attached_to_its_node(self) -> None:
        payload = statement_payload(
            "R_KAGGLE",
            DESCRIPTION_PREDICATE_ID,
            "L_DESCRIPTION",
        )
        self.assertEqual(payload["predicate_id"], "description")
        self.assertEqual(payload["subject_id"], "R_KAGGLE")

    def test_graph_edge_direction_is_concept_fw_to_manifest(self) -> None:
        manifest_id = "R_MANIFEST"
        payload = statement_payload(PAPER_ID, BASED_ON_PREDICATE_ID, manifest_id)
        self.assertEqual(payload, {
            "subject_id": PAPER_ID,
            "predicate_id": "wikidata:P144",
            "object_id": manifest_id,
        })

    def test_statement_payload_supports_resource_or_literal_objects(self) -> None:
        resource_edge = statement_payload("R1", "wikidata:P50", "R2000438")
        literal_edge = statement_payload("R1", "P26", "L123")
        self.assertEqual(resource_edge["object_id"], "R2000438")
        self.assertEqual(literal_edge["object_id"], "L123")

    def test_resolver_url_uses_any_uri_datatype(self) -> None:
        uri = f"https://doi.org/{MANIFEST_DOI}"
        self.assertEqual(
            literal_payload(uri, "xsd:anyURI"),
            {"label": uri, "datatype": "xsd:anyURI"},
        )

    def test_publication_date_uses_xsd_date(self) -> None:
        self.assertEqual(
            literal_payload("2026-07-27", "xsd:date"),
            {"label": "2026-07-27", "datatype": "xsd:date"},
        )

    def test_manifest_has_information_science_and_semantic_web_fields(self) -> None:
        self.assertEqual(
            RESEARCH_FIELDS,
            [
                {"id": "R278", "label": "Information Science"},
                {"id": SEMANTIC_WEB_FIELD_ID, "label": "Semantic Web"},
            ],
        )
        self.assertEqual(SEMANTIC_WEB_FIELD_ID, "R141823")

    def test_intellectual_legacy_contains_seventeen_unique_person_entities(self) -> None:
        self.assertEqual(len(INFLUENCES), 17)
        self.assertEqual(
            len({item["label"] for item in INFLUENCES}),
            17,
        )
        self.assertEqual(
            len({item["uri"] for item in INFLUENCES}),
            17,
        )
        for item in INFLUENCES:
            self.assertTrue(item["uri"].startswith("http://www.wikidata.org/entity/Q"))
            self.assertTrue(item["section"])

    def test_intellectual_legacy_preserves_manifest_section_groups(self) -> None:
        expected = {
            "Discursive and Post-Structuralist Frameworks": 8,
            "Semiotics and Sign Theory": 2,
            "Cybernetic Communication Theory and Media": 4,
            "Web Technologies, the Semantic Web, and LLMs": 3,
        }
        actual = {
            section: sum(item["section"] == section for item in INFLUENCES)
            for section in expected
        }
        self.assertEqual(actual, expected)

    def test_influence_entities_are_foaf_person_resources(self) -> None:
        self.assertEqual(PERSON_CLASS_ID, "C11003")
        for item in INFLUENCES:
            payload = resource_payload(item["label"], PERSON_CLASS_ID, item["uri"])
            self.assertEqual(payload["classes"], [PERSON_CLASS_ID])
            self.assertEqual(payload["uri"], item["uri"])
            self.assertNotIn("Paper", payload["classes"])

    def test_manifest_influence_edge_points_to_person(self) -> None:
        person_id = "R_PERSON"
        payload = statement_payload(
            "R_MANIFEST",
            INFLUENCED_BY_PREDICATE_ID,
            person_id,
        )
        self.assertEqual(INFLUENCED_BY_PREDICATE_ID, "P174296")
        self.assertEqual(payload, {
            "subject_id": "R_MANIFEST",
            "predicate_id": "P174296",
            "object_id": person_id,
        })

    def test_create_response_location_extracts_resource_id(self) -> None:
        self.assertEqual(
            extract_id_from_location("https://orkg.org/api/resources/R12345", "R"),
            "R12345",
        )
        self.assertEqual(
            extract_id_from_location(
                "https://orkg.org/api/statements/S12345?created=true",
                "S",
            ),
            "S12345",
        )

    def test_invalid_location_prefix_is_rejected(self) -> None:
        with self.assertRaises(RuntimeError):
            extract_id_from_location("https://orkg.org/api/resources/L12345", "R")


if __name__ == "__main__":
    unittest.main()
