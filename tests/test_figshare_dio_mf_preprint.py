from __future__ import annotations

import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault(
    "PUBLICATION_METADATA_PATH",
    str(Path(__file__).resolve().parent / "fixtures" / "publication-metadata-dio-mf-figshare.json"),
)

from scripts.figshare_dio_mf_preprint import (
    AUTHOR_ID,
    ORCID,
    PDF_NAME,
    REFERENCE_MODEL_DOI,
    TITLE,
    api_request,
    ZENODO_DOI,
    bibliography,
    build_description,
    build_fields,
    create_draft,
    HTML_URL,
    KEYWORDS,
    doi_url,
    inspect_account,
    normalize_materials,
    parse_ids,
    probe_create_metadata,
    probe_v3_item_create,
    probe_v3_metadata,
    probe_v3_authors,
    probe_v3_metadata_bundle,
    related_materials,
    resolve_category_ids,
    resolve_item_type,
    resolve_license_id,
    validate_author,
    verify_item,
)


class FigshareDioMfTests(unittest.TestCase):
    @patch("scripts.figshare_dio_mf_preprint.write_report")
    @patch("scripts.figshare_dio_mf_preprint.requests.put")
    @patch("scripts.figshare_dio_mf_preprint.api_request")
    @patch("scripts.figshare_dio_mf_preprint.exact_title_duplicates_v3", return_value=[])
    @patch("scripts.figshare_dio_mf_preprint.resolve_license_id", return_value=1)
    @patch("scripts.figshare_dio_mf_preprint.resolve_category_ids", return_value=[101, 202])
    @patch("scripts.figshare_dio_mf_preprint.resolve_item_type_id", return_value=12)
    @patch("scripts.figshare_dio_mf_preprint.requests.get")
    @patch("scripts.figshare_dio_mf_preprint.validate_author")
    def test_create_draft_uses_v3_and_verifies_private_pdf_only_item(
        self, _author, uploader_get_mock, _type, _categories, _license, _duplicates,
        api_mock, put_mock, _write_report
    ):
        from unittest.mock import Mock

        with tempfile.TemporaryDirectory() as directory:
            pdf = Path(directory) / PDF_NAME
            pdf.write_bytes(b"%PDF-1.7\\nDIO-MF test PDF\\n")
            md5 = hashlib.md5(pdf.read_bytes()).hexdigest()
            size = pdf.stat().st_size
            metadata = {
                "title": TITLE,
                "description": build_description(),
                "keywords": __import__(
                    "scripts.figshare_dio_mf_preprint", fromlist=["KEYWORDS"]
                ).KEYWORDS,
                "categories": [{"id": 101}, {"id": 202}],
                "licence": {"id": 1},
                "related_materials": related_materials(),
            }
            from scripts.publication_metadata import figshare_authors
            metadata["authors"] = figshare_authors(
                __import__("scripts.publication_metadata", fromlist=["default_publication_bundle"])
                .default_publication_bundle()
            )
            item = {
                "id": 987, "is_public": False, "fields": metadata,
                "authors": [{
                    "full_name": "Daniel Beránek",
                    "orcid_id": ORCID,
                    "type": 1,
                }],
            }
            file_record = {
                "id": 55, "name": PDF_NAME, "size": size,
                "supplied_md5": md5, "md5": md5,
            }
            api_mock.side_effect = [
                {"entity_id": 987},  # V3 item create
                {"location": "https://api.figshare.com/v3/account/items/987/files/55"},  # initiate file
                {"id": 55, "upload_url": "https://upload.example.test/file"},  # file detail
                {},  # complete upload
                [file_record],  # upload_pdf_v3 read-back
                item,  # private item metadata read-back
                [file_record],  # final one-file verification
            ]
            uploader_response = Mock(status_code=200)
            uploader_response.json.return_value = {"status": "PENDING", "parts": [
                {"partNo": 1, "startOffset": 0, "endOffset": size - 1}
            ]}
            uploader_get_mock.return_value = uploader_response
            response = Mock(status_code=200)
            put_mock.return_value = response

            result = create_draft(Path(directory), "dio-mf")

        self.assertEqual(result["item_id"], 987)
        self.assertEqual(result["api_version"], "v3")
        self.assertEqual(result["status"], "private draft; not published")
        self.assertEqual(result["related_materials_count"], 5)
        self.assertEqual(result["file"]["md5"], md5)
        create_call = api_mock.call_args_list[0]
        self.assertEqual(create_call.args, ("POST", "account/items"))
        self.assertEqual(create_call.kwargs["api_version"], "v3")
        self.assertEqual(create_call.kwargs["payload"]["item_type_id"], 12)
        from scripts.publication_metadata import figshare_authors, default_publication_bundle
        self.assertEqual(
            create_call.kwargs["payload"]["fields"]["authors"],
            figshare_authors(default_publication_bundle()),
        )
        self.assertEqual(api_mock.call_args_list[-2].args, ("GET", "account/items/987"))
        self.assertTrue(all(call.kwargs.get("api_version") == "v3" for call in api_mock.call_args_list))
        self.assertEqual(put_mock.call_count, 1)


    def test_bibliography_contains_all_nine_paper_references(self):
        refs = bibliography()
        self.assertEqual(len(refs), 9)
        self.assertIn(REFERENCE_MODEL_DOI, refs[-1])
        self.assertTrue(any("stanford.edu" in value for value in refs))

    def test_related_materials_are_limited_to_five_non_bibliographic_linkouts(self):
        relations = related_materials()
        self.assertEqual(len(relations), 5)
        self.assertTrue(all(item["is_linkout"] for item in relations))
        relation_pairs = {(item["identifier"], item["relation"].casefold()) for item in relations}
        self.assertNotIn(("10.1016/S0169-7552(98)00110-X", "cites"), relation_pairs)
        self.assertIn((REFERENCE_MODEL_DOI, "isderivedfrom"), relation_pairs)
        self.assertIn((ZENODO_DOI, "isidenticalto"), relation_pairs)
        self.assertIn(("https://method.danielberanek.cz/", "isdocumentedby"), relation_pairs)
        self.assertIn((HTML_URL, "isidenticalto"), relation_pairs)
        self.assertIn(("https://github.com/dan-beranek/dio-measurement-framework", "issupplementedby"), relation_pairs)

    def test_description_declares_canonical_zenodo_archive_and_pdf_scope(self):
        description = build_description()
        self.assertIn("Canonical archival version", description)
        self.assertIn(ZENODO_DOI, description)
        self.assertIn("exactly one file", description)
        self.assertIn("does not grant a software reuse license", description)

    def test_build_fields_uses_flat_v2_article_create_payload(self):
        payload = build_fields("preprint", [101, 202], 4)
        self.assertEqual(payload["categories"], [101, 202])
        self.assertEqual(payload["license"], 4)
        self.assertEqual(payload["authors"], [{"id": AUTHOR_ID}])
        self.assertEqual(payload["defined_type"], "preprint")
        self.assertNotIn("references", payload)
        self.assertIs(payload["is_metadata_record"], False)
        self.assertEqual(len(payload["related_materials"]), 5)
        self.assertNotIn("Cites", {item["relation"] for item in payload["related_materials"]})
        self.assertIn(REFERENCE_MODEL_DOI, payload["description"])
        self.assertIn("References.", payload["description"])
        self.assertEqual(
            len(normalize_materials(payload["related_materials"])),
            len(related_materials()),
        )
        self.assertNotIn("fields", payload)
        self.assertNotIn("item_type_id", payload)

    def test_verify_item_accepts_exact_private_payload(self):
        item = {
            "id": 987,
            "is_public": False,
            **build_fields("preprint", [101, 202], 4),
        }
        verify_item(item, [101, 202], 4, require_private=True)

    def test_verify_item_rejects_wrong_category_and_public_item(self):
        item = {
            "is_public": False,
            **build_fields("preprint", [101], 4),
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

    def test_publish_is_disabled_for_v3_preprint_drafts(self):
        from scripts.figshare_dio_mf_preprint import publish_draft

        with self.assertRaisesRegex(RuntimeError, "Publishing is disabled for V3 preprint drafts"):
            publish_draft(42, True)

    @patch("scripts.figshare_dio_mf_preprint.write_report")
    @patch("scripts.figshare_dio_mf_preprint.api_request")
    def test_inspection_detects_personal_account_and_skips_institution_only_fields(self, api_mock, _write_report):
        api_mock.side_effect = [
            [{"id": 12, "name": "preprint", "url_name": "preprint", "is_selectable": True}],
            [{"id": 101, "title": "Computer and information sciences"}],
            [],  # Private v3 item list authenticates the token.
            [{"id": 4, "name": "CC BY 4.0", "url": "https://creativecommons.org/licenses/by/4.0/"}],
            {"id": AUTHOR_ID, "first_name": "Daniel", "last_name": "Beránek",
             "orcid_id": "0009-0004-0050-0264"},
            {"id": 24574920, "institution_id": None},
        ]

        report = inspect_account()

        self.assertEqual(report["authentication"], "verified")
        calls = api_mock.call_args_list
        self.assertEqual(calls[2].args, ("GET", "account/items"))
        self.assertEqual(calls[3].args, ("GET", "account/licenses"))
        self.assertEqual(calls[3].kwargs.get("api_version"), "v2")
        self.assertEqual(calls[4].args, ("GET", f"account/authors/{AUTHOR_ID}"))
        self.assertEqual(calls[4].kwargs.get("api_version"), "v2")
        self.assertEqual(calls[5].args, ("GET", "account"))
        self.assertEqual(calls[5].kwargs.get("api_version"), "v2")
        self.assertEqual(report["account"]["mode"], "personal_or_non_institutional")
        self.assertIn("personal-account v2 Article API", report["metadata_field_catalog_status"])
        self.assertEqual(report["item_type_configuration"], None)
        self.assertEqual(report["selected_item_type_id"], 12)

    @patch("scripts.figshare_dio_mf_preprint.requests.request")
    @patch.dict("os.environ", {"FIGSHARE_API_KEY": "test-token"})
    def test_v2_post_sends_explicit_utf8_json_body(self, request_mock):
        from unittest.mock import Mock

        response = Mock()
        response.status_code = 201
        response.content = b'{"location":"https://api.figshare.com/v2/account/articles/123"}'
        response.json.return_value = {"location":"https://api.figshare.com/v2/account/articles/123"}
        request_mock.return_value = response

        result = api_request(
            "POST", "account/articles", payload={"title": "DIO-MF test"},
            api_version="v2", expected=(201,),
        )

        self.assertIn("/v2/account/articles/123", result["location"])
        kwargs = request_mock.call_args.kwargs
        self.assertEqual(kwargs["headers"]["Content-Type"], "application/json")
        self.assertEqual(kwargs["data"], b'{"title":"DIO-MF test"}')
        self.assertNotIn("json", kwargs)

    @patch("scripts.figshare_dio_mf_preprint.requests.request")
    @patch.dict("os.environ", {"FIGSHARE_API_KEY": "test-token"})
    def test_api_errors_include_structured_validation_details_without_request_values(self, request_mock):
        from unittest.mock import Mock

        response = Mock()
        response.status_code = 422
        response.content = b'{"message":"Invalid fields","code":"ValidationError"}'
        response.json.return_value = {
            "message": "Invalid fields",
            "code": "ValidationError",
            "data": {
                "categories": {"message": "Expected a list of integer IDs"},
                "related_materials": {"message": "Unknown relation type"},
                "input": "must not appear",
            },
            "errors": {
                "defined_type": {"message": "Unsupported article type"}
            },
            "details": {
                "missing_fields": ["license"],
                "submitted": "must not appear",
            },
        }
        from unittest.mock import Mock
        response.request = Mock()
        response.request.headers = {
            "Content-Type": "application/json",
            "Content-Length": "30",
        }
        response.request.body = b'{"title":"Private test title"}'
        request_mock.return_value = response

        with self.assertRaisesRegex(RuntimeError, "HTTP 422") as error:
            api_request(
                "POST", "account/articles",
                payload={"title": "Private test title"},
                api_version="v2",
                expected=(201,),
            )

        message = str(error.exception)
        self.assertIn("ValidationError", message)
        self.assertIn("categories", message)
        self.assertIn("Expected a list of integer IDs", message)
        self.assertIn("defined_type", message)
        self.assertIn("Unsupported article type", message)
        self.assertIn("missing_fields", message)
        self.assertIn("license", message)
        self.assertNotIn("must not appear", message)
        self.assertIn('"content_type": "application/json"', message)
        self.assertIn('"json_keys": ["title"]', message)
        self.assertIn('"body_bytes": 30', message)
        self.assertNotIn("Private test title", message)
        self.assertNotIn("must not appear", message)
        self.assertNotIn("test-token", message)

    @patch("scripts.figshare_dio_mf_preprint.api_request")
    def test_license_resolution_uses_v2_account_endpoint(self, api_mock):
        api_mock.return_value = [{"id": 4, "name": "CC BY 4.0", "url": "https://creativecommons.org/licenses/by/4.0/"}]
        self.assertEqual(resolve_license_id(), 4)
        api_mock.assert_called_once_with("GET", "account/licenses", api_version="v2")

    @patch("scripts.figshare_dio_mf_preprint.api_request")
    def test_author_validation_uses_v2_account_endpoint(self, api_mock):
        api_mock.return_value = {"id": AUTHOR_ID, "first_name": "Daniel", "last_name": "Beránek",
                                 "orcid_id": "0009-0004-0050-0264"}
        validate_author()
        api_mock.assert_called_once_with("GET", f"account/authors/{AUTHOR_ID}", api_version="v2")

    @patch("scripts.figshare_dio_mf_preprint.api_request")
    def test_category_profile_resolves_stable_anzsrc_source_ids(self, api_mock):
        from scripts.figshare_dio_mf_preprint import project_profile

        profile = project_profile("dio-mf")
        api_mock.return_value = [
            {"id": 28864, "title": "Artificial intelligence not elsewhere classified", "source_id": "460299", "taxonomy_id": 100, "is_selectable": True},
            {"id": 28963, "title": "Data management and data science not elsewhere classified", "source_id": "460599", "taxonomy_id": 100, "is_selectable": True},
            {"id": 29113, "title": "Information systems not elsewhere classified", "source_id": "460999", "taxonomy_id": 100, "is_selectable": True},
            {"id": 29101, "title": "Information systems philosophy, research methods and theory", "source_id": "460909", "taxonomy_id": 100, "is_selectable": True},
            {"id": 29083, "title": "Information modelling, management and ontologies", "source_id": "460903", "taxonomy_id": 100, "is_selectable": True},
            {"id": 28843, "title": "Knowledge representation and reasoning", "source_id": "460206", "taxonomy_id": 100, "is_selectable": True},
        ]

        self.assertEqual(resolve_category_ids("dio-mf"), [28864, 28963, 29113, 29101, 29083, 28843])
        self.assertEqual(len(profile["categories"]), 6)
        self.assertEqual(
            profile["selection_basis"]["continuity_categories"],
            [{"source_id": "460299", "uses": 5}, {"source_id": "460599", "uses": 3}, {"source_id": "460999", "uses": 3}],
        )

    @patch("scripts.figshare_dio_mf_preprint.api_request")
    def test_item_type_is_resolved_by_stable_slug_not_figshare_id(self, api_mock):
        api_mock.return_value = [
            {"id": 12, "name": "preprint", "url_name": "preprint", "is_selectable": True},
            {"id": 6, "name": "journal contribution", "url_name": "journal_contribution", "is_selectable": True},
        ]
        self.assertEqual(resolve_item_type(), "preprint")

    @patch("scripts.figshare_dio_mf_preprint.time.sleep")
    @patch("scripts.figshare_dio_mf_preprint.write_report")
    @patch("scripts.figshare_dio_mf_preprint.resolve_license_id", return_value=4)
    @patch("scripts.figshare_dio_mf_preprint.resolve_category_ids", return_value=[101, 202])
    @patch("scripts.figshare_dio_mf_preprint.resolve_item_type", return_value="preprint")
    @patch("scripts.figshare_dio_mf_preprint.validate_author")
    @patch("scripts.figshare_dio_mf_preprint.api_request")
    def test_metadata_probe_deletes_every_accepted_temporary_article(
        self, api_mock, _validate, _type, _categories, _license, write_report_mock, sleep_mock
    ):
        api_mock.side_effect = [
            response
            for index in range(3)
            for response in (
                {"location": f"https://api.figshare.com/v2/account/articles/{9000 + index}"},
                {},
            )
        ]

        report = probe_create_metadata("dio-mf")

        self.assertEqual(report["status"], "all_stages_accepted")
        self.assertEqual(report["temporary_items_created_and_deleted"], 3)
        self.assertEqual(
            [item["stage"] for item in report["probe_results"]],
            ["required_metadata", "related_materials", "is_metadata_record"],
        )
        self.assertTrue(all(
            item["outcome"] == "accepted_and_deleted"
            for item in report["probe_results"]
        ))

        create_calls = [
            call for call in api_mock.call_args_list
            if call.args[0] == "POST"
        ]
        self.assertEqual(len(create_calls), 3)
        baseline = create_calls[0].kwargs["payload"]
        self.assertEqual(baseline["description"], build_description())
        self.assertEqual(baseline["keywords"], KEYWORDS)
        self.assertEqual(len(baseline["keywords"]), 19)
        self.assertEqual(baseline["categories"], [101, 202])
        self.assertEqual(baseline["license"], 4)
        self.assertEqual(baseline["authors"], [{"id": AUTHOR_ID}])
        self.assertEqual(baseline["defined_type"], "preprint")
        self.assertNotIn("related_materials", baseline)
        self.assertNotIn("is_metadata_record", baseline)
        self.assertIn("related_materials", create_calls[1].kwargs["payload"])
        self.assertIn("is_metadata_record", create_calls[2].kwargs["payload"])

        delete_calls = [
            call for call in api_mock.call_args_list
            if call.args[0] == "DELETE"
        ]
        self.assertEqual(len(delete_calls), 3)
        self.assertEqual(
            [call.args[1] for call in delete_calls],
            [f"account/articles/{9000 + index}" for index in range(3)],
        )
        self.assertEqual(write_report_mock.call_count, 1)
        self.assertEqual(sleep_mock.call_count, 3)

    @patch("scripts.figshare_dio_mf_preprint.write_report")
    @patch("scripts.figshare_dio_mf_preprint.api_request")
    def test_v3_preprint_probe_creates_reads_and_deletes_minimal_private_item(
        self, api_mock, write_report_mock
    ):
        api_mock.side_effect = [
            [{"id": 12, "name": "Preprint", "url_name": "preprint", "is_selectable": True}],
            {"location": "https://api.figshare.com/v3/account/items/9123"},
            {"id": 9123, "is_public": False, "fields": {"title": "V3 probe"}},
            {},
        ]

        report = probe_v3_item_create()

        self.assertEqual(report["status"], "accepted_private_and_deleted")
        self.assertEqual(report["item_type_id"], 12)
        self.assertEqual(report["temporary_item_id"], 9123)
        self.assertEqual(report["payload_keys"], ["item_type_id", "fields"])
        self.assertEqual(report["field_keys"], ["title"])
        self.assertEqual(api_mock.call_args_list[0].args, ("GET", "item_types"))
        self.assertEqual(api_mock.call_args_list[0].kwargs["api_version"], "v3")
        create_call = api_mock.call_args_list[1]
        self.assertEqual(create_call.args, ("POST", "account/items"))
        self.assertEqual(create_call.kwargs["api_version"], "v3")
        self.assertEqual(create_call.kwargs["payload"]["item_type_id"], 12)
        self.assertEqual(
            list(create_call.kwargs["payload"]["fields"].keys()),
            ["title"],
        )
        self.assertEqual(api_mock.call_args_list[2].args, ("GET", "account/items/9123"))
        self.assertEqual(api_mock.call_args_list[2].kwargs["api_version"], "v3")
        self.assertEqual(api_mock.call_args_list[3].args, ("DELETE", "account/items/9123"))
        self.assertEqual(api_mock.call_args_list[3].kwargs["api_version"], "v3")
        self.assertEqual(write_report_mock.call_count, 1)

    @patch("scripts.figshare_dio_mf_preprint.write_report")
    @patch("scripts.figshare_dio_mf_preprint.api_request")
    def test_v3_preprint_probe_reports_rejection_without_attempting_cleanup(
        self, api_mock, write_report_mock
    ):
        api_mock.side_effect = [
            [{"id": 12, "name": "Preprint", "url_name": "preprint", "is_selectable": True}],
            RuntimeError("Figshare API POST /v3/account/items returned HTTP 422."),
        ]

        report = probe_v3_item_create()

        self.assertEqual(report["status"], "rejected")
        self.assertEqual(report["temporary_items_created_and_deleted"], 0)
        self.assertIn("HTTP 422", report["error"])
        self.assertEqual(
            [call.args[0] for call in api_mock.call_args_list],
            ["GET", "POST"],
        )
        self.assertEqual(write_report_mock.call_count, 1)

    def test_category_ids_parser_rejects_duplicates_and_empty_values(self):
        self.assertEqual(parse_ids("101, 202"), [101, 202])
        with self.assertRaises(Exception):
            parse_ids("101,101")
        with self.assertRaises(Exception):
            parse_ids("")



    @patch("scripts.figshare_dio_mf_preprint.time.sleep")
    @patch("scripts.figshare_dio_mf_preprint.v3_field_probe_cases")
    @patch("scripts.figshare_dio_mf_preprint.resolve_item_type_id", return_value=12)
    @patch("scripts.figshare_dio_mf_preprint.validate_author")
    @patch("scripts.figshare_dio_mf_preprint.write_report")
    @patch("scripts.figshare_dio_mf_preprint.api_request")
    def test_v3_metadata_probe_verifies_each_field_and_deletes_private_items(
        self, api_mock, write_report_mock, _validate, _type_id, cases_mock, sleep_mock
    ):
        cases = [
            {
                "label": "authors",
                "field_key": "authors",
                "field_value": [{"id": AUTHOR_ID}],
                "verification": "authors",
                "expected": AUTHOR_ID,
            },
            {
                "label": "keywords",
                "field_key": "keywords",
                "field_value": ["digital identity"],
                "verification": "keywords",
                "expected": ["digital identity"],
            },
        ]
        cases_mock.return_value = cases
        api_mock.side_effect = [
            {"location": "https://api.figshare.com/v3/account/items/9201"},
            {"id": 9201, "is_public": False, "fields": {"authors": [{"id": AUTHOR_ID}]}},
            {},
            {"location": "https://api.figshare.com/v3/account/items/9202"},
            {"id": 9202, "is_public": False, "fields": {"keywords": ["digital identity"]}},
            {},
        ]

        report = probe_v3_metadata("dio-mf")

        self.assertEqual(report["status"], "all_candidates_verified")
        self.assertEqual(report["candidates_verified_by_readback"], 2)
        self.assertEqual(report["temporary_items_created_and_deleted"], 2)
        self.assertEqual([item["outcome"] for item in report["probe_results"]],
                         ["accepted_and_deleted", "accepted_and_deleted"])
        self.assertEqual(
            [call.args[:2] for call in api_mock.call_args_list],
            [
                ("POST", "account/items"), ("GET", "account/items/9201"),
                ("DELETE", "account/items/9201"), ("POST", "account/items"),
                ("GET", "account/items/9202"), ("DELETE", "account/items/9202"),
            ],
        )
        self.assertEqual(api_mock.call_args_list[0].kwargs["api_version"], "v3")
        self.assertEqual(api_mock.call_args_list[0].kwargs["payload"]["fields"]["authors"], [{"id": AUTHOR_ID}])
        self.assertEqual(sleep_mock.call_count, 5)
        self.assertEqual(write_report_mock.call_count, 1)

    @patch("scripts.figshare_dio_mf_preprint.v3_field_probe_cases")
    @patch("scripts.figshare_dio_mf_preprint.resolve_item_type_id", return_value=12)
    @patch("scripts.figshare_dio_mf_preprint.validate_author")
    @patch("scripts.figshare_dio_mf_preprint.write_report")
    @patch("scripts.figshare_dio_mf_preprint.api_request")
    def test_v3_metadata_probe_continues_after_field_rejection(
        self, api_mock, write_report_mock, _validate, _type_id, cases_mock
    ):
        cases_mock.return_value = [
            {
                "label": "license",
                "field_key": "license",
                "field_value": 1,
                "verification": "license",
                "expected": 1,
            },
            {
                "label": "licence",
                "field_key": "licence",
                "field_value": 1,
                "verification": "license",
                "expected": 1,
            },
        ]
        api_mock.side_effect = [
            RuntimeError("Figshare API POST /v3/account/items returned HTTP 422."),
            {"location": "https://api.figshare.com/v3/account/items/9302"},
            {"id": 9302, "is_public": False, "fields": {"licence": {"id": 1}}},
            {},
        ]

        report = probe_v3_metadata("dio-mf")

        self.assertEqual(report["status"], "partial_support")
        self.assertEqual(report["candidates_rejected"], 1)
        self.assertEqual(report["candidates_verified_by_readback"], 1)
        self.assertEqual(report["temporary_items_created_and_deleted"], 1)
        self.assertEqual(report["probe_results"][0]["outcome"], "rejected")
        self.assertEqual(report["probe_results"][1]["outcome"], "accepted_and_deleted")
        self.assertEqual([call.args[0] for call in api_mock.call_args_list],
                         ["POST", "POST", "GET", "DELETE"])
        self.assertEqual(write_report_mock.call_count, 1)

    def test_v3_field_readback_normalizes_category_and_related_material_values(self):
        from scripts.figshare_dio_mf_preprint import v3_field_readback_matches

        category_case = {
            "field_key": "categories",
            "verification": "categories",
            "expected": [101, 202],
        }
        self.assertTrue(v3_field_readback_matches(
            category_case,
            {"fields": {"categories": [{"id": 101}, {"id": 202}]}},
        ))
        relation_case = {
            "field_key": "related_materials",
            "verification": "related_materials",
            "expected": ("10.1016/S0169-7552(98)00110-X", "Cites"),
        }
        self.assertTrue(v3_field_readback_matches(
            relation_case,
            {"fields": {"related_materials": [{
                "identifier": "10.1016/S0169-7552(98)00110-X",
                "relation": "Cites",
            }]}},
        ))




    @patch("scripts.figshare_dio_mf_preprint.time.sleep")
    @patch("scripts.figshare_dio_mf_preprint.resolve_license_id", return_value=1)
    @patch("scripts.figshare_dio_mf_preprint.resolve_category_ids", return_value=[101, 202])
    @patch("scripts.figshare_dio_mf_preprint.resolve_item_type_id", return_value=12)
    @patch("scripts.figshare_dio_mf_preprint.validate_author")
    @patch("scripts.figshare_dio_mf_preprint.write_report")
    @patch("scripts.figshare_dio_mf_preprint.api_request")
    def test_v3_metadata_bundle_creates_verifies_and_deletes_complete_private_item(
        self, api_mock, write_report_mock, _validate, _type_id, _categories, _license, sleep_mock
    ):
        from scripts.figshare_dio_mf_preprint import (
            TITLE as _unused_title,
            ZENODO_DOI as canonical_doi,
        )

        expected_title = "DIO-MF Figshare V3 metadata bundle probe 123456"
        relations = related_materials()
        item = {
            "id": 9401,
            "is_public": False,
            "fields": {
                "title": expected_title,
                "authors": [{
                    "full_name": "Daniel Beránek", "orcid_id": ORCID, "type": 1
                }],
                "description": build_description(),
                "keywords": KEYWORDS,
                "categories": [{"id": 101}, {"id": 202}],
                "licence": {"id": 1},
                "related_materials": relations,
            },
        }
        api_mock.side_effect = [
            {"location": "https://api.figshare.com/v3/account/items/9401"},
            item,
            {},
        ]

        with patch("scripts.figshare_dio_mf_preprint.time.time", return_value=123456):
            report = probe_v3_metadata_bundle("dio-mf")

        self.assertEqual(report["status"], "accepted_verified_and_deleted")
        self.assertEqual(report["temporary_items_created_and_deleted"], 1)
        self.assertEqual(report["related_materials_count"], 5)
        self.assertTrue(all(report["verification"].values()))
        create_call = api_mock.call_args_list[0]
        self.assertEqual(create_call.args, ("POST", "account/items"))
        self.assertEqual(create_call.kwargs["api_version"], "v3")
        payload_fields = create_call.kwargs["payload"]["fields"]
        self.assertNotIn("authors", payload_fields)
        self.assertEqual(payload_fields["categories"], [{"id": 101}, {"id": 202}])
        self.assertEqual(payload_fields["licence"], {"id": 1})
        self.assertEqual(len(payload_fields["related_materials"]), 5)
        self.assertIn(canonical_doi, payload_fields["description"])
        self.assertEqual(
            [call.args for call in api_mock.call_args_list],
            [("POST", "account/items",), ("GET", "account/items/9401"), ("DELETE", "account/items/9401")],
        )
        self.assertEqual(sleep_mock.call_count, 2)
        self.assertEqual(write_report_mock.call_count, 1)

    @patch("scripts.figshare_dio_mf_preprint.resolve_license_id", return_value=1)
    @patch("scripts.figshare_dio_mf_preprint.resolve_category_ids", return_value=[101, 202])
    @patch("scripts.figshare_dio_mf_preprint.resolve_item_type_id", return_value=12)
    @patch("scripts.figshare_dio_mf_preprint.validate_author")
    @patch("scripts.figshare_dio_mf_preprint.write_report")
    @patch("scripts.figshare_dio_mf_preprint.api_request")
    def test_v3_metadata_bundle_reports_rejection_without_creating_or_deleting(
        self, api_mock, write_report_mock, _validate, _type_id, _categories, _license
    ):
        api_mock.side_effect = RuntimeError(
            "Figshare API POST /v3/account/items returned HTTP 422."
        )
        report = probe_v3_metadata_bundle("dio-mf")
        self.assertEqual(report["status"], "rejected")
        self.assertEqual(report["temporary_items_created_and_deleted"], 0)
        self.assertEqual([call.args[0] for call in api_mock.call_args_list], ["POST"])
        self.assertEqual(write_report_mock.call_count, 1)




    def test_v3_author_readback_matches_name_type_and_orcid_without_v2_id(self):
        from scripts.figshare_dio_mf_preprint import v3_field_readback_matches

        case = {
            "field_key": "authors",
            "verification": "authors",
            "expected": {
                "name": "Daniel Beránek",
                "orcid_id": ORCID,
                "type": 1,
            },
        }
        self.assertTrue(v3_field_readback_matches(
            case,
            {"fields": {"authors": [{
                "full_name": "Daniel Beránek",
                "orcid_id": ORCID,
                "type": 1,
            }]}},
        ))
        self.assertFalse(v3_field_readback_matches(
            case,
            {"fields": {"authors": [{
                "full_name": "Daniel Beránek",
                "orcid_id": "0000-0000-0000-0000",
                "type": 1,
            }]}},
        ))

    @patch("scripts.figshare_dio_mf_preprint.time.sleep")
    @patch("scripts.figshare_dio_mf_preprint.v3_field_probe_cases")
    @patch("scripts.figshare_dio_mf_preprint.resolve_item_type_id", return_value=12)
    @patch("scripts.figshare_dio_mf_preprint.validate_author")
    @patch("scripts.figshare_dio_mf_preprint.write_report")
    @patch("scripts.figshare_dio_mf_preprint.api_request")
    def test_v3_author_probe_continues_across_candidate_shapes(
        self, api_mock, write_report_mock, _validate, _type_id, cases_mock, sleep_mock
    ):
        cases = [
            {
                "label": "authors_name_type",
                "field_key": "authors",
                "field_value": [{"name": "Daniel Beránek", "type": 1}],
                "verification": "authors",
                "expected": {"name": "Daniel Beránek", "type": 1},
            },
            {
                "label": "authors_name_orcid_type",
                "field_key": "authors",
                "field_value": [{"name": "Daniel Beránek", "orcid_id": ORCID, "type": 1}],
                "verification": "authors",
                "expected": {"name": "Daniel Beránek", "orcid_id": ORCID, "type": 1},
            },
        ]
        cases_mock.return_value = cases
        api_mock.side_effect = [
            RuntimeError("Figshare API POST /v3/account/items returned HTTP 422."),
            {"location": "https://api.figshare.com/v3/account/items/9502"},
            {"id": 9502, "is_public": False, "fields": {"authors": [{
                "full_name": "Daniel Beránek", "orcid_id": ORCID, "type": 1
            }]}},
            {},
        ]

        report = probe_v3_metadata("dio-mf")

        self.assertEqual(report["candidates_tested"], 2)
        self.assertEqual(report["candidates_rejected"], 1)
        self.assertEqual(report["candidates_verified_by_readback"], 1)
        self.assertEqual(report["temporary_items_created_and_deleted"], 1)
        self.assertEqual(report["probe_results"][0]["outcome"], "rejected")
        self.assertEqual(report["probe_results"][1]["outcome"], "accepted_and_deleted")
        self.assertEqual(
            api_mock.call_args_list[1].kwargs["payload"]["fields"]["authors"],
            [{"name": "Daniel Beránek", "orcid_id": ORCID, "type": 1}],
        )
        self.assertEqual(sleep_mock.call_count, 3)
        self.assertEqual(write_report_mock.call_count, 1)




    @patch("scripts.figshare_dio_mf_preprint.time.sleep")
    @patch("scripts.figshare_dio_mf_preprint.resolve_item_type_id", return_value=12)
    @patch("scripts.figshare_dio_mf_preprint.validate_author")
    @patch("scripts.figshare_dio_mf_preprint.write_report")
    @patch("scripts.figshare_dio_mf_preprint.api_request")
    def test_v3_author_probe_without_authors_field_verifies_account_injected_author(
        self, api_mock, write_report_mock, _validate, _type_id, sleep_mock
    ):
        from scripts.figshare_dio_mf_preprint import probe_v3_metadata

        case = {
            "label": "authors_omitted_account_injected",
            "field_key": "authors",
            "omit_field": True,
            "verification": "authors",
            "expected": {"name": "Daniel Beránek", "orcid_id": ORCID, "type": 1},
        }
        api_mock.side_effect = [
            {"location": "https://api.figshare.com/v3/account/items/9601"},
            {"id": 9601, "is_public": False, "fields": {"authors": [{
                "full_name": "Daniel Beránek", "orcid_id": ORCID, "type": 1
            }]}},
            {},
        ]

        report = probe_v3_metadata("dio-mf", cases_override=[case])

        self.assertEqual(report["candidates_verified_by_readback"], 1)
        self.assertEqual(report["temporary_items_created_and_deleted"], 1)
        self.assertNotIn("authors", api_mock.call_args_list[0].kwargs["payload"]["fields"])
        self.assertEqual([call.args[0] for call in api_mock.call_args_list], ["POST", "GET", "DELETE"])
        self.assertEqual(write_report_mock.call_count, 1)

    @patch("scripts.figshare_dio_mf_preprint.probe_v3_metadata")
    @patch("scripts.figshare_dio_mf_preprint.v3_field_probe_cases")
    def test_v3_author_operation_filters_only_author_candidates(
        self, cases_mock, metadata_probe_mock
    ):
        author_one = {
            "label": "authors_name_type",
            "field_key": "authors",
            "field_value": [{"name": "Daniel Beránek", "type": 1}],
            "verification": "authors",
            "expected": {"name": "Daniel Beránek", "type": 1},
        }
        author_two = {
            "label": "authors_name_orcid_type",
            "field_key": "authors",
            "field_value": [{"name": "Daniel Beránek", "orcid_id": ORCID, "type": 1}],
            "verification": "authors",
            "expected": {"name": "Daniel Beránek", "orcid_id": ORCID, "type": 1},
        }
        cases_mock.return_value = [
            author_one,
            {"label": "description", "field_key": "description"},
            author_two,
        ]
        metadata_probe_mock.return_value = {"status": "partial_support"}

        report = probe_v3_authors()

        self.assertEqual(report, {"status": "partial_support"})
        metadata_probe_mock.assert_called_once_with(
            "dio-mf", cases_override=[author_one, author_two]
        )



if __name__ == "__main__":
    unittest.main()
