"""Offline contract tests for the DIO-MF ORKG Paper publisher."""
from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

MODULE = runpy.run_path("scripts/orkg_publish_dio_mf.py")
build_paper_payload = MODULE["build_paper_payload"]
validate_zenodo_record = MODULE["validate_zenodo_record"]
parse_paper_id = MODULE["parse_paper_id"]

PAPER_TITLE = MODULE["PAPER_TITLE"]
PAPER_DOI = MODULE["PAPER_DOI"]
METHOD_LABEL = MODULE["METHOD_LABEL"]
METHOD_URI = MODULE["METHOD_URI"]
CONTRIBUTION_LABEL = MODULE["CONTRIBUTION_LABEL"]
AUTHOR_METADATA = MODULE["AUTHOR_METADATA"]


def valid_zenodo_record() -> dict:
    return {
        "id": 25141904,
        "doi": PAPER_DOI,
        "metadata": {
            "title": PAPER_TITLE,
            "doi": PAPER_DOI,
            "publication_date": "2026-12-13",
            "resource_type": {"type": "publication", "subtype": "preprint"},
            "creators": [
                {
                    "name": "Daniel Beránek",
                    "orcid": "0009-0004-0050-0264",
                }
            ],
        },
    }


class DIOMFZenodoValidationTests(unittest.TestCase):
    def test_exact_published_zenodo_preprint_is_accepted(self) -> None:
        result = validate_zenodo_record(valid_zenodo_record())
        self.assertEqual(result["record_id"], 25141904)
        self.assertEqual(result["doi"], PAPER_DOI)
        self.assertEqual(result["resource_type"], "publication-preprint")

    def test_wrong_zenodo_doi_is_rejected(self) -> None:
        record = valid_zenodo_record()
        record["doi"] = "10.5281/zenodo.00000000"
        with self.assertRaises(RuntimeError):
            validate_zenodo_record(record)

    def test_wrong_title_is_rejected(self) -> None:
        record = valid_zenodo_record()
        record["metadata"]["title"] = "A different publication"
        with self.assertRaises(RuntimeError):
            validate_zenodo_record(record)

    def test_wrong_date_is_rejected(self) -> None:
        record = valid_zenodo_record()
        record["metadata"]["publication_date"] = "2026-12-12"
        with self.assertRaises(RuntimeError):
            validate_zenodo_record(record)

    def test_non_preprint_resource_type_is_rejected(self) -> None:
        record = valid_zenodo_record()
        record["metadata"]["resource_type"] = {"type": "publication", "subtype": "article"}
        with self.assertRaises(RuntimeError):
            validate_zenodo_record(record)

    def test_missing_author_orcid_and_name_is_rejected(self) -> None:
        record = valid_zenodo_record()
        record["metadata"]["creators"] = [{"name": "Unrelated Author"}]
        with self.assertRaises(RuntimeError):
            validate_zenodo_record(record)


class DIOMFPaperPayloadTests(unittest.TestCase):
    def test_paper_metadata_is_version_specific(self) -> None:
        payload = build_paper_payload()
        self.assertEqual(payload["title"], PAPER_TITLE)
        self.assertEqual(payload["research_fields"], ["R278"])
        self.assertEqual(payload["identifiers"]["doi"], [PAPER_DOI])
        self.assertEqual(
            payload["publication_info"],
            {
                "published_month": 12,
                "published_year": 2026,
                "url": "https://doi.org/10.5281/zenodo.25141904",
            },
        )
        self.assertEqual(payload["authors"], [AUTHOR_METADATA])
        self.assertEqual(AUTHOR_METADATA["id"], "R2000438")
        self.assertEqual(
            AUTHOR_METADATA["identifiers"]["orcid"],
            ["0009-0004-0050-0264"],
        )

    def test_one_contribution_introduces_the_versioned_methodology(self) -> None:
        payload = build_paper_payload()
        contents = payload["contents"]
        self.assertEqual(len(contents["contributions"]), 1)
        contribution = contents["contributions"][0]
        self.assertEqual(contribution["label"], CONTRIBUTION_LABEL)
        self.assertEqual(contribution["classes"], ["Contribution"])
        self.assertEqual(
            contribution["statements"]["P20115"],
            [{"id": "#dio_mf_methodology", "statements": None}],
        )
        self.assertEqual(
            contents["resources"]["#dio_mf_methodology"],
            {"label": METHOD_LABEL, "uri": METHOD_URI},
        )

    def test_existing_methodology_resource_is_reused_by_id(self) -> None:
        existing = {
            "id": "R2009876",
            "label": METHOD_LABEL,
            "uri": METHOD_URI,
        }
        payload = build_paper_payload(existing)
        self.assertNotIn("resources", payload["contents"])
        self.assertEqual(
            payload["contents"]["contributions"][0]["statements"]["P20115"],
            [{"id": "R2009876", "statements": None}],
        )

    def test_authoring_provenance_is_not_claimed_as_manual_review(self) -> None:
        payload = build_paper_payload()
        self.assertEqual(payload["extraction_method"], "AI_GENERATED")
        self.assertNotEqual(
            payload["extraction_method"],
            "AI_GENERATED_WITH_MANUAL_REVIEW",
        )

    def test_location_yields_exact_orkg_paper_id(self) -> None:
        self.assertEqual(
            parse_paper_id("https://orkg.org/api/papers/R2009876"),
            "R2009876",
        )
        self.assertEqual(
            parse_paper_id("/api/papers/R2009876"),
            "R2009876",
        )

    def test_invalid_location_is_rejected(self) -> None:
        with self.assertRaises(RuntimeError):
            parse_paper_id("https://orkg.org/api/papers")


if __name__ == "__main__":
    unittest.main()
