from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from scripts.figshare_dio_mf_preprint import (
    AUTHOR_ID,
    CC_BY_URL,
    EXPECTED_PDF if False else PDF_NAME,
    REFERENCE_MODEL_DOI,
    TITLE,
    ZENODO_DOI,
    bibliography,
    build_description,
    build_fields,
    doi_url,
    normalize_materials,
    parse_ids,
    related_materials,
    verify_item,
)


class FigshareDioMfTests(unittest.TestCase):
    def test_bibliography_contains_all_nine_paper_references(self):
        refs = bibliography()
        self.assertEqual(len(refs), 9)
        self.assertIn(doi_url(REFERENCE_MODEL_DOI), refs)
        self.assertTrue(any("stanford.edu" in value for value in refs))

    def test_related_materials_preserve_citations_and_publication_relations(self):
        relations = related_materials()
        self.assertEqual(len(relations), 15)
        relation_pairs = {(item["identifier"], item["relation"]) for item in relations}
        self.assertIn(("10.1016/S0169-7552(98)00110-X", "Cites"), relation_pairs)
        self.assertIn((REFERENCE_MODEL_DOI, "IsDerivedFrom"), relation_pairs)
        self.assertIn((ZENODO_DOI, "IsIdenticalTo"), relation_pairs)
        self.assertIn(("https://method.danielberanek.cz/", "IsDocumentedBy"), relation_pairs)
        self.assertIn((PDF_NAME if False else "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/full-text/", "IsIdenticalTo"), relation_pairs)
        self.assertIn(("https://github.com/dan-beranek/dio-measurement-framework", "IsSupplementedBy"), relation_pairs)

    def test_description_declares_canonical_zenodo_archive_and_pdf_scope(self):
        description = build_description()
        self.assertIn("Canonical archival version", description)
        self.assertIn(ZENODO_DOI, description)
        self.assertIn("exactly one file", description)
        self.assertIn("does not grant a software reuse license", description)

    def test_build_fields_uses_object_ids_and_complete_relation_payload(self):
        fields = build_fields([101, 202], 4)
        self.assertEqual(fields["categories"], [{"id": 101}, {"id": 202}])
        self.assertEqual(fields["licence"], {"id": 4})
        self.assertEqual(fields["authors"], [{"id": AUTHOR_ID}])
        self.assertEqual(fields["references"], bibliography())
        self.assertEqual(
            len(normalize_materials(fields["related_materials"])),
            len(related_materials()),
        )

    def test_verify_item_accepts_exact_private_payload(self):
        fields = build_fields([101, 202], 4)
        item = {
            "id": 987,
            "is_public": False,
            "fields": fields,
        }
        verify_item(item, [101, 202], 4, require_private=True)

    def test_verify_item_rejects_wrong_category_and_public_item(self):
        item = {
            "is_public": False,
            "fields": build_fields([101], 4),
        }
        with self.assertRaisesRegex(RuntimeError, "category assignments"):
            verify_item(item, [202], 4, require_private=True)
        item["is_public"] = True
        with self.assertRaisesRegex(RuntimeError, "already public"):
            verify_item(item, [101], 4, require_private=True)

    def test_publish_requires_explicit_confirmation(self):
        from scripts.figshare_dio_mf_preprint import publish_draft

        with self.assertRaisesRegex(ValueError, "confirm_publish=true"):
            publish_draft(42, False)

    def test_category_ids_parser_rejects_duplicates_and_empty_values(self):
        self.assertEqual(parse_ids("101, 202"), [101, 202])
        with self.assertRaises(Exception):
            parse_ids("101,101")
        with self.assertRaises(Exception):
            parse_ids("")


if __name__ == "__main__":
    unittest.main()
