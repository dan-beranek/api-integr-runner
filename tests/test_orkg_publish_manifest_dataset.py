"""Static tests for the Manifest Dataset ORKG graph publisher."""
from __future__ import annotations

import runpy
import unittest

MODULE = runpy.run_path("scripts/orkg_publish_manifest_dataset.py")
resource_payload = MODULE["resource_payload"]
literal_payload = MODULE["literal_payload"]
statement_payload = MODULE["statement_payload"]
extract_id_from_location = MODULE["extract_id_from_location"]

MANIFEST_TITLE = MODULE["MANIFEST_TITLE"]
MANIFEST_DOI = MODULE["MANIFEST_DOI"]
PAPER_ID = MODULE["PAPER_ID"]
BASED_ON_PREDICATE_ID = MODULE["BASED_ON_PREDICATE_ID"]
DATASET_CLASS_ID = MODULE["DATASET_CLASS_ID"]


class ManifestDatasetPayloadTests(unittest.TestCase):
    def test_manifest_is_a_dataset_resource_not_a_paper(self) -> None:
        payload = resource_payload()
        self.assertEqual(payload, {
            "label": MANIFEST_TITLE,
            "classes": [DATASET_CLASS_ID],
        })
        self.assertNotIn("Paper", payload["classes"])

    def test_doi_is_a_string_literal(self) -> None:
        self.assertEqual(
            literal_payload(MANIFEST_DOI, "xsd:string"),
            {"label": MANIFEST_DOI, "datatype": "xsd:string"},
        )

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

    def test_graph_edge_direction_is_concept_fw_to_manifest(self) -> None:
        manifest_id = "R12345"
        payload = statement_payload(
            PAPER_ID,
            BASED_ON_PREDICATE_ID,
            manifest_id,
        )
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

    def test_create_response_location_extracts_resource_id(self) -> None:
        self.assertEqual(
            extract_id_from_location(
                "https://orkg.org/api/resources/R12345",
                "R",
            ),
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
            extract_id_from_location(
                "https://orkg.org/api/resources/L12345",
                "R",
            )


if __name__ == "__main__":
    unittest.main()
