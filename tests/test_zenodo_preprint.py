from __future__ import annotations

import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault(
    "PUBLICATION_METADATA_PATH",
    str(Path(__file__).resolve().parent / "fixtures" / "publication-metadata-dio-mf.json"),
)

from scripts.zenodo_preprint import (
    EXPECTED_PDF,
    TEMP_PDF_NAME,
    TITLE,
    PREVIOUS_TITLE,
    KEYWORDS,
    VERSION,
    build_description,
    build_metadata,
    build_metadata_payload,
    build_bearer_headers,
    create_draft,
    _upload_expected_pdf,
    replace_draft_pdf,
    REFERENCES,
    RELATED_IDENTIFIERS,
    prepare_request_kwargs,
    validate_deposition,
)


class ZenodoPreprintTests(unittest.TestCase):
    def test_create_draft_writes_complete_manifest_metadata_before_readback(self):
        with tempfile.TemporaryDirectory() as directory:
            pdf_path = Path(directory) / EXPECTED_PDF
            pdf_path.write_bytes(b"%PDF-1.7\\nminimal test fixture\\n")

            metadata = build_metadata_payload()["metadata"]
            deposition = {
                "submitted": False,
                "metadata": metadata,
                "files": [{"key": EXPECTED_PDF}],
            }
            client = Mock()
            create_response = Mock()
            create_response.json.return_value = {"id": "test-draft-123"}
            client.create.return_value = create_response
            client.depositions_base = "https://zenodo.org/api/deposit/depositions"
            client._get_deposition.return_value.json.return_value = deposition

            session = Mock()
            update_response = Mock()
            session.put.return_value = update_response

            with patch.dict(os.environ, {"ZENODO_API_TOKEN": "test-token"}):
                with patch("scripts.zenodo_preprint.find_pdf", return_value=pdf_path):
                    with patch("scripts.zenodo_preprint._client", return_value=client):
                        with patch("scripts.zenodo_preprint.Session", return_value=session):
                            result = create_draft(Path(directory), "test-source-ref")

            self.assertEqual(result["draft_id"], "test-draft-123")
            self.assertEqual(result["file"], EXPECTED_PDF)
            self.assertEqual(metadata["keywords"], KEYWORDS)
            self.assertEqual(metadata["references"], REFERENCES)
            self.assertEqual(metadata["related_identifiers"], RELATED_IDENTIFIERS)
            session.put.assert_called_once()
            args, kwargs = session.put.call_args
            self.assertEqual(
                args[0],
                "https://zenodo.org/api/deposit/depositions/test-draft-123",
            )
            self.assertEqual(kwargs["json"], {"metadata": metadata})
            self.assertEqual(kwargs["headers"]["Authorization"], "Bearer test-token")
            update_response.raise_for_status.assert_called_once()
            client._get_deposition.assert_called_once_with("test-draft-123")

    def test_metadata_is_preprint_with_explicit_cc_by_license(self):
        metadata = build_metadata()
        self.assertEqual(metadata.title, TITLE)
        self.assertEqual(metadata.upload_type, "publication")
        self.assertEqual(metadata.publication_type, "preprint")
        self.assertEqual(metadata.version, VERSION)
        self.assertEqual(metadata.license, "cc-by-4.0")
        self.assertEqual(metadata.access_right, "open")
        self.assertEqual(metadata.keywords, KEYWORDS)
        self.assertEqual(len(metadata.keywords), 19)
        self.assertEqual(len(metadata.creators), 1)
        self.assertEqual(metadata.creators[0].orcid, "0009-0004-0050-0264")
        self.assertEqual(metadata.creators[0].affiliation, "Independent Researcher, Brno, Czech Republic")
        payload = build_metadata_payload()["metadata"]
        self.assertEqual(payload["creators"][0]["affiliation"], "Independent Researcher, Brno, Czech Republic")
        self.assertEqual(payload["references"], REFERENCES)
        self.assertEqual(len(payload["references"]), 9)
        self.assertEqual(payload["related_identifiers"], RELATED_IDENTIFIERS)
        self.assertEqual(len(payload["related_identifiers"]), 13)
        self.assertEqual(
            [
                (item["identifier"], item["relation"])
                for item in RELATED_IDENTIFIERS[-2:]
            ],
            [
                (
                    "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/full-text/",
                    "isIdenticalTo",
                ),
                (
                    "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/",
                    "isSupplementedBy",
                ),
            ],
        )

    def test_zenodo_creator_projection_supports_multiple_authors(self):
        from scripts.publication_metadata import default_publication_bundle

        bundle = default_publication_bundle()
        bundle["authors"].append({
            "name": "Second Researcher",
            "citation_name": "Researcher, Second",
            "orcid": "0000-0002-1234-5678",
            "affiliation": "Second Research Lab",
        })
        with patch("scripts.zenodo_preprint.PUBLICATION", bundle):
            metadata = build_metadata()
        self.assertEqual(
            [(creator.name, creator.orcid) for creator in metadata.creators],
            [
                ("Beránek, Daniel", "0009-0004-0050-0264"),
                ("Researcher, Second", "0000-0002-1234-5678"),
            ],
        )

    def test_new_title_explicitly_positions_paper_within_dio(self):
        self.assertIn("within Digital Identity Optimization (DIO)", TITLE)
        self.assertNotEqual(TITLE, PREVIOUS_TITLE)
        self.assertEqual(build_metadata().title, TITLE)

    def test_existing_pre_rename_title_is_allowed_only_during_update(self):
        deposit = {
            "submitted": False,
            "metadata": {
                "title": PREVIOUS_TITLE,
                "upload_type": "publication",
                "publication_type": "preprint",
                "version": VERSION,
                "license": "cc-by-4.0",
                "access_right": "open",
            },
            "files": [{"key": EXPECTED_PDF}],
        }
        validate_deposition(deposit, require_complete_metadata=False,
                            allowed_titles=(TITLE, PREVIOUS_TITLE))
        with self.assertRaises(ValueError):
            validate_deposition(deposit, require_complete_metadata=False)

    def test_pdf_replacement_transition_allows_only_the_two_expected_names(self):
        deposit = {
            "submitted": False,
            "metadata": {
                "title": PREVIOUS_TITLE,
                "upload_type": "publication",
                "publication_type": "preprint",
                "version": VERSION,
                "license": "cc-by-4.0",
                "access_right": "open",
            },
            "files": [
                {"key": EXPECTED_PDF},
                {"key": TEMP_PDF_NAME},
            ],
        }
        validate_deposition(
            deposit,
            require_complete_metadata=False,
            allowed_titles=(TITLE, PREVIOUS_TITLE),
            allowed_file_names=(EXPECTED_PDF, TEMP_PDF_NAME),
        )
        deposit["files"].append({"key": "unrelated.txt"})
        with self.assertRaises(ValueError):
            validate_deposition(
                deposit,
                require_complete_metadata=False,
                allowed_titles=(TITLE, PREVIOUS_TITLE),
                allowed_file_names=(EXPECTED_PDF, TEMP_PDF_NAME),
            )

    def test_pdf_replacement_transition_can_resume_after_old_file_deletion(self):
        deposit = {
            "submitted": False,
            "metadata": {
                "title": PREVIOUS_TITLE,
                "upload_type": "publication",
                "publication_type": "preprint",
                "version": VERSION,
                "license": "cc-by-4.0",
                "access_right": "open",
            },
            "files": [{"key": TEMP_PDF_NAME}],
        }
        validate_deposition(
            deposit,
            require_complete_metadata=False,
            allowed_titles=(TITLE, PREVIOUS_TITLE),
            allowed_file_names=(EXPECTED_PDF, TEMP_PDF_NAME),
        )

    def test_expected_pdf_upload_uses_the_final_filename_and_bearer_auth(self):
        with tempfile.TemporaryDirectory() as directory:
            pdf_path = Path(directory) / EXPECTED_PDF
            pdf_path.write_bytes(b"%PDF-1.7\\nminimal test fixture\\n")

            response = Mock()
            response.json.return_value = {"name": EXPECTED_PDF}
            session = Mock()
            session.post.return_value = response

            with patch.dict(os.environ, {"ZENODO_API_TOKEN": "test-token"}):
                with patch("scripts.zenodo_preprint.Session", return_value=session):
                    result = _upload_expected_pdf("25141904", pdf_path)

            self.assertEqual(result["name"], EXPECTED_PDF)
            args, kwargs = session.post.call_args
            self.assertEqual(
                args[0],
                "https://zenodo.org/api/deposit/depositions/25141904/files",
            )
            self.assertEqual(kwargs["data"], {"name": EXPECTED_PDF})
            self.assertEqual(kwargs["files"]["file"][0], EXPECTED_PDF)
            self.assertEqual(kwargs["headers"]["Authorization"], "Bearer test-token")
            response.raise_for_status.assert_called_once()

    def test_pdf_replacement_recovers_temp_only_deposit_without_rename(self):
        with tempfile.TemporaryDirectory() as directory:
            pdf_path = Path(directory) / EXPECTED_PDF
            pdf_bytes = b"%PDF-1.7\\nrebuilt paper fixture\\n"
            pdf_path.write_bytes(pdf_bytes)
            pdf_md5 = hashlib.md5(pdf_bytes).hexdigest()

            current = {
                "submitted": False,
                "metadata": {
                    "title": PREVIOUS_TITLE,
                    "upload_type": "publication",
                    "publication_type": "preprint",
                    "version": VERSION,
                    "license": "cc-by-4.0",
                    "access_right": "open",
                },
                "files": [{"id": "temp-file-id", "key": TEMP_PDF_NAME}],
            }
            final = {
                "submitted": False,
                "metadata": {
                    "title": PREVIOUS_TITLE,
                    "upload_type": "publication",
                    "publication_type": "preprint",
                    "version": VERSION,
                    "license": "cc-by-4.0",
                    "access_right": "open",
                },
                "files": [{
                    "id": "new-file-id",
                    "key": EXPECTED_PDF,
                    "filesize": len(pdf_bytes),
                    "checksum": pdf_md5,
                }],
            }
            client = Mock()
            client._get_deposition.return_value.json.return_value = final
            session = Mock()
            post_response = Mock()
            post_response.json.return_value = {"name": EXPECTED_PDF}
            session.post.return_value = post_response

            with patch.dict(os.environ, {"ZENODO_API_TOKEN": "test-token"}):
                with patch("scripts.zenodo_preprint.Session", return_value=session):
                    replace_draft_pdf(
                        client, "25141904", current, pdf_path, pdf_md5
                    )

            session.delete.assert_called_once()
            self.assertIn("/files/temp-file-id", session.delete.call_args.args[0])
            session.post.assert_called_once()
            _, upload_kwargs = session.post.call_args
            self.assertEqual(upload_kwargs["data"], {"name": EXPECTED_PDF})
            self.assertEqual(upload_kwargs["files"]["file"][0], EXPECTED_PDF)
            self.assertEqual(session.put.call_count, 0)
            client._get_deposition.assert_called_once_with("25141904")

    def test_pdf_replacement_can_resume_when_no_file_remains(self):
        with tempfile.TemporaryDirectory() as directory:
            pdf_path = Path(directory) / EXPECTED_PDF
            pdf_bytes = b"%PDF-1.7\\nrecovery fixture\\n"
            pdf_path.write_bytes(pdf_bytes)
            pdf_md5 = hashlib.md5(pdf_bytes).hexdigest()

            final = {
                "submitted": False,
                "metadata": {
                    "title": PREVIOUS_TITLE,
                    "upload_type": "publication",
                    "publication_type": "preprint",
                    "version": VERSION,
                    "license": "cc-by-4.0",
                    "access_right": "open",
                },
                "files": [{
                    "id": "new-file-id",
                    "key": EXPECTED_PDF,
                    "filesize": len(pdf_bytes),
                    "checksum": pdf_md5,
                }],
            }
            client = Mock()
            client._get_deposition.return_value.json.return_value = final
            session = Mock()
            post_response = Mock()
            post_response.json.return_value = {"name": EXPECTED_PDF}
            session.post.return_value = post_response

            current = {
                "submitted": False,
                "metadata": {
                    "title": PREVIOUS_TITLE,
                    "upload_type": "publication",
                    "publication_type": "preprint",
                    "version": VERSION,
                    "license": "cc-by-4.0",
                    "access_right": "open",
                },
                "files": [],
            }
            with patch.dict(os.environ, {"ZENODO_API_TOKEN": "test-token"}):
                with patch("scripts.zenodo_preprint.Session", return_value=session):
                    replace_draft_pdf(
                        client, "25141904", current, pdf_path, pdf_md5
                    )

            session.delete.assert_not_called()
            session.post.assert_called_once()
            self.assertEqual(
                session.post.call_args.kwargs["data"],
                {"name": EXPECTED_PDF},
            )

    def test_description_excludes_software_from_the_deposit(self):
        description = build_description()
        self.assertIn("exactly one file", description)
        self.assertIn(EXPECTED_PDF, description)
        self.assertIn("does not grant a software reuse license", description)
        self.assertIn("Creative Commons Attribution 4.0 International", description)
        self.assertIn("cc-by-4.0", description)

    def test_direct_metadata_update_uses_bearer_authentication(self):
        headers = build_bearer_headers(
            "test-token", {"Content-Type": "application/json"}
        )
        self.assertEqual(headers["Authorization"], "Bearer test-token")
        self.assertEqual(headers["Content-Type"], "application/json")

    def test_bearer_header_requires_a_token(self):
        with self.assertRaises(ValueError):
            build_bearer_headers("")

    def test_auth_token_is_moved_from_query_to_bearer_header(self):
        original = {
            "params": {"access_token": "do-not-log-this", "page": 2},
            "headers": {"User-Agent": "test-client"},
        }
        prepared = prepare_request_kwargs(original)
        self.assertEqual(prepared["params"], {"page": 2})
        self.assertEqual(
            prepared["headers"]["Authorization"],
            "Bearer do-not-log-this",
        )
        self.assertNotIn("access_token", prepared["params"])
        self.assertIn("access_token", original["params"])

    def test_auth_token_is_not_left_as_an_empty_query_parameter(self):
        prepared = prepare_request_kwargs({"params": {"access_token": "secret"}})
        self.assertNotIn("params", prepared)
        self.assertEqual(prepared["headers"]["Authorization"], "Bearer secret")

    def test_exact_pdf_only_deposit_passes(self):
        validate_deposition(
            {
                "submitted": False,
                "metadata": {
                    "title": TITLE,
                    "upload_type": "publication",
                    "publication_type": "preprint",
                    "version": VERSION,
                    "license": "cc-by-4.0",
                    "access_right": "open",
                    "references": REFERENCES,
                    "keywords": KEYWORDS,
                    "related_identifiers": RELATED_IDENTIFIERS,
                },
                "files": [{"key": EXPECTED_PDF}],
            }
        )

    def test_extra_file_is_rejected(self):
        deposit = {
            "submitted": False,
            "metadata": {
                "title": TITLE,
                "upload_type": "publication",
                "publication_type": "preprint",
                "version": VERSION,
                "license": "cc-by-4.0",
                "access_right": "open",
                "references": REFERENCES,
                "related_identifiers": RELATED_IDENTIFIERS,
            },
            "files": [
                {"key": EXPECTED_PDF},
                {"key": "DIO-MF-v0.1.0-Full-Text.tex"},
            ],
        }
        with self.assertRaises(ValueError):
            validate_deposition(deposit)

    def test_unapproved_license_is_rejected(self):
        deposit = {
            "submitted": False,
            "metadata": {
                "title": TITLE,
                "upload_type": "publication",
                "publication_type": "preprint",
                "version": VERSION,
                "license": "CC0-1.0",
                "access_right": "open",
                "references": REFERENCES,
                "related_identifiers": RELATED_IDENTIFIERS,
            },
            "files": [{"key": EXPECTED_PDF}],
        }
        with self.assertRaises(ValueError):
            validate_deposition(deposit)

    def test_missing_bibliography_or_relationships_are_rejected(self):
        deposit = {
            "submitted": False,
            "metadata": {
                "title": TITLE,
                "upload_type": "publication",
                "publication_type": "preprint",
                "version": VERSION,
                "license": "cc-by-4.0",
                "access_right": "open",
                "references": [],
                "related_identifiers": [],
            },
            "files": [{"key": EXPECTED_PDF}],
        }
        with self.assertRaises(ValueError):
            validate_deposition(deposit)


if __name__ == "__main__":
    unittest.main()
