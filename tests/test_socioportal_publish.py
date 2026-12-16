from __future__ import annotations

import unittest
from unittest.mock import patch

from scripts import socioportal_publish as publisher


class SocioPortalPublisherTests(unittest.TestCase):
    def test_extract_username_from_user_uri(self) -> None:
        self.assertEqual(
            publisher.id_tail("https://api.socioportal.org/users/danielberanek"),
            "danielberanek",
        )

    def test_verify_ontology_record(self) -> None:
        record = {
            "acronym": "DIO-ODI",
            "name": "DIO/ODI Reference Vocabulary",
            "administeredBy": [
                {"username": "danielberanek", "@id": "https://api.socioportal.org/users/danielberanek"}
            ],
        }
        self.assertTrue(publisher.verify_ontology_record(record, "danielberanek"))

    def test_reject_ontology_with_wrong_administrator(self) -> None:
        record = {
            "acronym": "DIO-ODI",
            "name": "DIO/ODI Reference Vocabulary",
            "administeredBy": ["https://api.socioportal.org/users/other"],
        }
        self.assertFalse(publisher.verify_ontology_record(record, "danielberanek"))

    def test_verify_exact_version_submission(self) -> None:
        record = {
            "version": "0.2.2",
            "URI": "https://vocab.danielberanek.cz/dio-odi/#ReferenceVocabulary",
            "hasOntologyLanguage": {"acronym": "SKOS"},
            "pullLocation": "https://vocab.danielberanek.cz/vocabulary/dio-odi-skos.ttl",
        }
        self.assertTrue(publisher.verify_existing_submission(record))

    def test_reject_submission_with_noncanonical_source(self) -> None:
        record = {
            "version": "0.2.2",
            "URI": "https://vocab.danielberanek.cz/dio-odi/#ReferenceVocabulary",
            "hasOntologyLanguage": {"acronym": "SKOS"},
            "pullLocation": "https://example.invalid/duplicate.ttl",
        }
        self.assertFalse(publisher.verify_existing_submission(record))

    def test_parse_statuses(self) -> None:
        record = {
            "submissionStatus": [
                {"code": "UPLOADED"},
                {"@id": "http://data.socioportal.org/submission_statuses/RDF"},
            ]
        }
        self.assertEqual(publisher.status_codes(record), {"UPLOADED", "RDF"})

    def test_submission_id(self) -> None:
        self.assertEqual(publisher.submission_id({"submissionId": 3}), "3")
        self.assertEqual(publisher.submission_id({"submissionId": 0}), "0")

    def test_uri_values_in_link_serialization(self) -> None:
        self.assertEqual(
            publisher.uri_value({"@id": "https://example.org/vocabulary"}),
            "https://example.org/vocabulary",
        )
        self.assertEqual(
            publisher.uri_value("https://example.org/vocabulary"),
            "https://example.org/vocabulary",
        )

    def test_sanitize_log_message_redacts_contact_and_credentials(self) -> None:
        value = "contact dan@example.org; Authorization: Bearer abc123; parse failed"
        sanitized = publisher.sanitize_log_message(value)
        self.assertNotIn("dan@example.org", sanitized)
        self.assertNotIn("abc123", sanitized)
        self.assertIn("[email redacted]", sanitized)
        self.assertIn("[redacted]", sanitized)

    def test_read_only_admin_log_inspector(self) -> None:
        payload = [
            {"severity": "ERROR", "message": "Could not parse source at https://example.invalid/file.ttl"},
            {"severity": "INFO", "message": "Started parser"},
        ]
        with patch.object(publisher, "api_request", return_value=(200, payload)) as mocked:
            result = publisher.inspect_admin_log("fake-key")
        self.assertTrue(result["available"])
        self.assertEqual(result["error_count"], 1)
        self.assertEqual(len(result["entries"]), 2)
        self.assertEqual(mocked.call_args.args[0], "GET")
        self.assertIn("/admin/log", mocked.call_args.args[1])

    def test_read_only_submission_status_inspector(self) -> None:
        ontology = {
            "acronym": "DIO-ODI",
            "name": "DIO/ODI Reference Vocabulary",
            "administeredBy": ["https://api.socioportal.org/users/danielberanek"],
        }
        submission = {
            "submissionId": 1,
            "version": "0.2.2",
            "URI": publisher.ONTOLOGY_URI,
            "hasOntologyLanguage": {"acronym": "SKOS"},
            "pullLocation": publisher.SOURCE_URL,
            "submissionStatus": [{"code": "UPLOADED"}],
        }
        with (
            patch.object(
                publisher, "require_ready_preflight",
                return_value={"admin_username": "danielberanek"},
            ),
            patch.object(
                publisher, "fetch_ontology", return_value=(200, ontology)
            ),
            patch.object(
                publisher, "version_submissions", return_value=[submission]
            ),
            patch.object(
                publisher, "fetch_submission", return_value=(200, submission)
            ),
            patch.object(
                publisher, "inspect_admin_log",
                return_value={"available": True, "http_status": 200, "error_count": 0, "entries": []},
            ),
        ):
            result = publisher.inspect_submission("fake-key")

        self.assertEqual(result["result"], "UPLOADED_PARSING_PENDING")
        self.assertEqual(result["submission_id"], "1")
        self.assertTrue(result["read_only"])
        self.assertFalse(result["write_performed"])


if __name__ == "__main__":
    unittest.main()
