from __future__ import annotations

import copy
import html
import os
import unittest
from pathlib import Path

os.environ.setdefault(
    "PUBLICATION_METADATA_PATH",
    str(Path(__file__).resolve().parent / "fixtures" / "publication-metadata-dio-mf.json"),
)

from scripts.publication_metadata import (
    build_figshare_description,
    default_publication_bundle,
    figshare_authors,
    figshare_related_materials,
    validate_publication_bundle,
    zenodo_related_identifiers,
)


class PublicationMetadataTests(unittest.TestCase):
    def setUp(self):
        self.bundle = default_publication_bundle()

    def test_bundle_uses_complete_canonical_work_profile(self):
        self.assertEqual(self.bundle["keyword_profile"]["id"], "dio-mf-preprint")
        self.assertEqual(self.bundle["keyword_profile"]["registry_version"], "2.13.3")
        self.assertEqual(len(self.bundle["keywords"]), 19)
        self.assertEqual(self.bundle["keywords"][0], "Digital Identity Optimization")
        self.assertEqual(self.bundle["keywords"][-1], "provenance")
        self.assertEqual(self.bundle["authors"][0]["affiliation"], "Independent Researcher, Brno, Czech Republic")
        validate_publication_bundle(self.bundle)

    def test_unapproved_or_wrong_provider_rights_target_is_rejected(self):
        pending = copy.deepcopy(self.bundle)
        pending["rights_review"]["status"] = "pending"
        with self.assertRaisesRegex(ValueError, "approved Rights Review target"):
            validate_publication_bundle(pending)

        mismatched = copy.deepcopy(self.bundle)
        mismatched["rights_review"]["deposit_provider"] = "figshare"
        with self.assertRaisesRegex(ValueError, "not approved for the zenodo adapter"):
            validate_publication_bundle(mismatched, expected_provider="zenodo")


    def test_missing_author_affiliation_is_rejected(self):
        incomplete = copy.deepcopy(self.bundle)
        incomplete["authors"][0].pop("affiliation")
        with self.assertRaisesRegex(ValueError, "display name, citation name, ORCID, and affiliation"):
            validate_publication_bundle(incomplete)

    def test_keyword_validation_has_no_arbitrary_ten_term_ceiling(self):
        expanded = copy.deepcopy(self.bundle)
        expanded["keywords"].extend(f"Additional controlled term {index}" for index in range(20))
        validate_publication_bundle(expanded)
        self.assertEqual(len(expanded["keywords"]), 39)

    def test_figshare_author_projection_supports_multiple_named_orcid_authors(self):
        expanded = copy.deepcopy(self.bundle)
        expanded["authors"].append({
            "name": "Second Researcher",
            "citation_name": "Researcher, Second",
            "orcid": "0000-0002-1234-5678",
            "affiliation": "Second Research Lab",
        })
        validate_publication_bundle(expanded)
        self.assertEqual(
            figshare_authors(expanded),
            [
                {"name": "Daniel Beránek", "orcid_id": "0009-0004-0050-0264", "type": 1},
                {"name": "Second Researcher", "orcid_id": "0000-0002-1234-5678", "type": 1},
            ],
        )

    def test_zenodo_receives_all_manifest_relationships(self):
        related = zenodo_related_identifiers(self.bundle)
        self.assertEqual(len(related), 13)
        self.assertTrue(any(item["relation"] == "cites" for item in related))
        self.assertTrue(any(item["relation"] == "isDerivedFrom" for item in related))

    def test_figshare_receives_maximum_five_non_bibliographic_linkouts(self):
        related = figshare_related_materials(self.bundle)
        self.assertEqual(len(related), 5)
        self.assertEqual(len({item["identifier"] for item in related}), 5)
        self.assertTrue(all(item["is_linkout"] for item in related))
        self.assertFalse(any(item["relation"].casefold() == "cites" for item in related))
        self.assertIn(self.bundle["zenodo_doi"], {item["identifier"] for item in related})
        self.assertIn(self.bundle["urls"]["full_text"], {item["identifier"] for item in related})

    def test_figshare_description_preserves_full_bibliography(self):
        description = build_figshare_description(self.bundle)
        self.assertIn("References.", description)
        for reference in self.bundle["references"]:
            self.assertIn(html.escape(reference), description)
        self.assertIn(self.bundle["zenodo_doi"], description)
        self.assertIn("Author affiliations.", description)
        self.assertIn("Independent Researcher, Brno, Czech Republic", description)


if __name__ == "__main__":
    unittest.main()
