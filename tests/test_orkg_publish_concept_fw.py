"""Static tests for the first ORKG Concept FW publication payload."""
from __future__ import annotations

import runpy
import unittest

MODULE = runpy.run_path("scripts/orkg_publish_concept_fw.py")
build_payload = MODULE["build_paper_payload"]
parse_created_paper_response = MODULE["parse_created_paper_response"]


class ConceptFWPayloadTests(unittest.TestCase):
    def test_paper_contains_one_field_and_one_contribution(self) -> None:
        payload = build_payload(None)
        self.assertEqual(payload["research_fields"], ["R278"])
        self.assertEqual(payload["observatories"], [])
        self.assertEqual(payload["organizations"], [])
        self.assertEqual(payload["sdgs"], [])
        self.assertEqual(payload["mentionings"], [])
        self.assertEqual(payload["identifiers"]["doi"][0], "10.5281/zenodo.21839422")
        self.assertEqual(len(payload["identifiers"]["doi"]), 6)
        self.assertEqual(payload["authors"], [MODULE["AUTHOR_METADATA"]])
        self.assertEqual(payload["authors"][0]["id"], "R2000438")
        self.assertEqual(payload["authors"][0]["identifiers"]["orcid"], ["0009-0004-0050-0264"])
        self.assertEqual(len(payload["contents"]["contributions"]), 1)

    def test_contribution_reuses_existing_vocabulary(self) -> None:
        payload = build_payload(None)
        contribution = payload["contents"]["contributions"][0]
        self.assertEqual(contribution["classes"], ["Contribution"])
        self.assertEqual(list(contribution["statements"]), ["P20115"])
        self.assertEqual(
            contribution["statements"]["P20115"][0]["id"],
            "#dio_framework",
        )
        self.assertEqual(
            payload["contents"]["resources"]["#dio_framework"]["classes"],
            ["C123080"],
        )

    def test_existing_framework_resource_is_reused(self) -> None:
        existing = {
            "id": "R12345",
            "label": "Digital Identity Optimization (DIO)",
            "classes": ["C123080"],
            "uri": "https://doi.org/10.5281/zenodo.21839422",
        }
        payload = build_payload(existing)
        self.assertNotIn("resources", payload["contents"])
        self.assertEqual(
            payload["contents"]["contributions"][0]["statements"]["P20115"][0]["id"],
            "R12345",
        )

    def test_empty_201_response_uses_location_as_paper_id(self) -> None:
        paper_id, response = parse_created_paper_response(
            "https://orkg.org/api/papers/R2000437",
            b"",
        )
        self.assertEqual(paper_id, "R2000437")
        self.assertEqual(response, {})

    def test_non_json_201_response_uses_location_as_paper_id(self) -> None:
        paper_id, response = parse_created_paper_response(
            "https://orkg.org/api/papers/R2000437",
            b"Created",
        )
        self.assertEqual(paper_id, "R2000437")
        self.assertEqual(response, {})

    def test_json_201_response_can_supply_paper_id(self) -> None:
        paper_id, response = parse_created_paper_response(
            "https://orkg.org/api/papers/R2000437",
            b'{"id":"R2000437","title":"Paper"}',
        )
        self.assertEqual(paper_id, "R2000437")
        self.assertEqual(response["title"], "Paper")

    def test_extraction_provenance_is_not_marked_as_human_reviewed(self) -> None:
        payload = build_payload(None)
        self.assertEqual(payload["extraction_method"], "AI_GENERATED")
        self.assertNotEqual(
            payload["extraction_method"],
            "AI_GENERATED_WITH_MANUAL_REVIEW",
        )


if __name__ == "__main__":
    unittest.main()
