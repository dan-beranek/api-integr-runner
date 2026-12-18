from __future__ import annotations

import unittest
from unittest.mock import patch

from scripts import socioportal_metadata_audit as audit


class SocioPortalMetadataAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ontology = {
            "acronym": "DIO-ODI",
            "name": "DIO/ODI Reference Vocabulary",
            "viewingRestriction": "public",
            "summaryOnly": False,
            "administeredBy": [
                {"username": "danielberanek", "@id": "https://api.socioportal.org/users/danielberanek"}
            ],
            "hasDomain": [{"acronym": "INFO", "name": "Information Science"}],
            "group": [],
            "ontologyType": {"code": "ONTOLOGY"},
        }
        self.submission = {
            "submissionId": 1,
            "version": "0.2.2",
            "URI": "https://vocab.danielberanek.cz/dio-odi/#ReferenceVocabulary",
            "hasOntologyLanguage": {"acronym": "SKOS"},
            "pullLocation": "https://vocab.danielberanek.cz/vocabulary/dio-odi-skos.ttl",
            "submissionStatus": [{"code": "RDF"}],
            "contact": [{"name": "Daniel Beránek", "email": "private@example.org"}],
            "abstract": "An existing abstract.",
            "preferredNamespacePrefix": "dio-odi",
        }
        self.categories = [
            {"acronym": "INFO", "name": "Information Science"},
            {"acronym": "CS", "name": "Computer Science"},
        ]
        self.groups = [{"acronym": "DIO", "name": "Digital Identity Optimization"}]

    def test_inventory_is_read_only_and_returns_catalogues(self) -> None:
        responses = [
            (200, self.ontology),
            (200, self.submission),
            (200, {"collection": self.categories}),
            (200, {"collection": self.groups}),
        ]
        with patch.object(audit.publisher, "api_request", side_effect=responses) as mocked:
            result = audit.perform_audit("fake-key")

        self.assertTrue(result["read_only"])
        self.assertFalse(result["write_performed"])
        self.assertEqual(result["submission"]["version"], "0.2.2")
        self.assertEqual(result["submission"]["submission_status"], ["RDF"])
        self.assertEqual(result["ontology"]["categories"][0]["acronym"], "INFO")
        self.assertEqual(result["catalogue"]["category_count"], 2)
        self.assertEqual(result["catalogue"]["group_count"], 1)
        self.assertEqual(len(mocked.call_args_list), 4)
        self.assertTrue(all(call.args[0] == "GET" for call in mocked.call_args_list))

    def test_contact_email_is_not_exposed(self) -> None:
        summary = audit.summarize_record(self.submission)
        serialized = str(summary)
        self.assertNotIn("private@example.org", serialized)
        self.assertTrue(summary["contact_present"])

    def test_rejects_wrong_administrator(self) -> None:
        wrong = dict(self.ontology)
        wrong["administeredBy"] = ["https://api.socioportal.org/users/other"]
        responses = [(200, wrong)]
        with patch.object(audit.publisher, "api_request", side_effect=responses):
            with self.assertRaises(audit.AuditError):
                audit.perform_audit("fake-key")

    def test_rejects_failed_catalogue_read(self) -> None:
        responses = [
            (200, self.ontology),
            (200, self.submission),
            (503, None),
        ]
        with patch.object(audit.publisher, "api_request", side_effect=responses):
            with self.assertRaises(audit.AuditError):
                audit.perform_audit("fake-key")


if __name__ == "__main__":
    unittest.main()
