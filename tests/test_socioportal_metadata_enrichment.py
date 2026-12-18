from __future__ import annotations

import unittest
from unittest.mock import patch

from scripts import socioportal_metadata_enrichment as enrichment


def blank_submission() -> dict:
    return {
        "submissionId": 1,
        "version": "0.2.2",
        "URI": enrichment.ONTOLOGY_URI,
        "hasOntologyLanguage": {"acronym": "SKOS"},
        "pullLocation": enrichment.SOURCE_URL,
        "released": "2026-11-09T00:00:00.000+00:00",
        "status": "production",
        "abstract": None,
        "hasFormalityLevel": None,
        "hasOntologySyntax": None,
        "naturalLanguage": [],
        "isOfType": None,
        "documentation": None,
        "repository": None,
        "bugDatabase": None,
        "audience": None,
        "coverage": None,
        "accrualPeriodicity": None,
        "accrualPolicy": None,
        "exampleIdentifier": None,
        "uriRegexPattern": None,
        "keywords": [],
        "metadataVoc": [],
        "publication": [],
        "accrualMethod": [],
        "competencyQuestion": [],
        "contact": [],
        "hasCreator": [],
        "curatedBy": [],
        "copyrightHolder": None,
    }


class SocioPortalMetadataEnrichmentTests(unittest.TestCase):
    def test_patch_fills_supported_blank_fields(self) -> None:
        patch = enrichment.build_submission_patch(blank_submission(), "https://api.socioportal.org/agents/123")
        self.assertIn("abstract", patch)
        self.assertIn("hasFormalityLevel", patch)
        self.assertEqual(patch["hasOntologySyntax"], "http://www.w3.org/ns/formats/Turtle")
        self.assertEqual(patch["naturalLanguage"], ["http://lexvo.org/id/iso639-1/en"])
        self.assertEqual(patch["isOfType"], "http://omv.ontoware.org/2005/05/ontology#Vocabulary")
        self.assertIn("contact", patch)
        self.assertEqual(patch["hasCreator"], ["https://api.socioportal.org/agents/123"])
        self.assertEqual(patch["curatedBy"], ["https://api.socioportal.org/agents/123"])
        self.assertEqual(patch["copyrightHolder"], "https://api.socioportal.org/agents/123")

    def test_release_identity_is_never_patched(self) -> None:
        patch = enrichment.build_submission_patch(blank_submission(), None)
        protected = {"version", "versionIRI", "URI", "pullLocation", "released", "status"}
        self.assertFalse(protected.intersection(patch))

    def test_existing_scalar_metadata_is_preserved(self) -> None:
        current = blank_submission()
        current["abstract"] = "Existing authoritative abstract."
        current["documentation"] = "https://example.org/docs"
        patch = enrichment.build_submission_patch(current, None)
        self.assertNotIn("abstract", patch)
        self.assertNotIn("documentation", patch)

    def test_lists_are_additive_and_idempotent(self) -> None:
        current = blank_submission()
        existing_keyword = "https://vocab.danielberanek.cz/dio-odi/#DIO"
        current["keywords"] = [existing_keyword]
        first = enrichment.build_submission_patch(current, None)
        self.assertIn("keywords", first)
        self.assertEqual(first["keywords"][0], existing_keyword)

        already_enriched = dict(current)
        for key, value in first.items():
            already_enriched[key] = value
        second = enrichment.build_submission_patch(already_enriched, None)
        self.assertNotIn("keywords", second)

    def test_only_exact_author_agent_matches(self) -> None:
        record = {
            "name": enrichment.AUTHOR_NAME,
            "email": enrichment.AUTHOR_EMAIL,
            "agentType": "person",
            "identifiers": [{"notation": enrichment.AUTHOR_ORCID, "schemaAgency": "ORCID"}],
        }
        self.assertTrue(enrichment.agent_matches(record))
        wrong = dict(record)
        wrong["identifiers"] = [{"notation": "0000-0000-0000-0000", "schemaAgency": "ORCID"}]
        self.assertFalse(enrichment.agent_matches(wrong))

    def test_author_agent_matches_socportal_orcid_identifier_resource_uri(self) -> None:
        record = {
            "id": "https://api.socioportal.org/Agents/114e96e0-dcbd-013f-37ac-5ea34561109b",
            "name": enrichment.AUTHOR_NAME,
            "email": enrichment.AUTHOR_EMAIL,
            "agentType": "person",
            "homepage": enrichment.AUTHOR_HOMEPAGE,
            "identifiers": [{
                "id": f"https://api.socioportal.org/Identifiers/ORCID:{enrichment.AUTHOR_ORCID}"
            }],
        }
        self.assertTrue(enrichment.agent_matches(record))
        summary = enrichment.summarize_agent_candidate(record)
        self.assertEqual(len(summary["orcid_identifiers"]), 1)

    def test_author_agent_uri_orcid_is_reused_without_duplicate(self) -> None:
        uri = "https://api.socioportal.org/Agents/114e96e0-dcbd-013f-37ac-5ea34561109b"
        record = {
            "id": uri,
            "name": enrichment.AUTHOR_NAME,
            "email": enrichment.AUTHOR_EMAIL,
            "agentType": "person",
            "homepage": enrichment.AUTHOR_HOMEPAGE,
            "identifiers": [{
                "id": f"https://api.socioportal.org/Identifiers/ORCID:{enrichment.AUTHOR_ORCID}"
            }],
        }
        with patch.object(enrichment, "fetch_author_agents", return_value=[record]):
            with patch.object(enrichment.publisher, "api_request") as mocked:
                result_uri, status, candidates = enrichment.ensure_author_agent("fake-key")
        self.assertEqual(result_uri, uri)
        self.assertEqual(status, "EXISTING_VERIFIED")
        self.assertEqual(candidates, [])
        mocked.assert_not_called()

    def test_agent_email_conflict_is_reported_without_duplicate_creation(self) -> None:
        candidate = {
            "id": "https://api.socioportal.org/agents/123",
            "name": enrichment.AUTHOR_NAME,
            "email": enrichment.AUTHOR_EMAIL,
            "agentType": "person",
            "identifiers": [],
        }
        with patch.object(enrichment, "fetch_author_agents", return_value=[candidate]):
            with patch.object(enrichment.publisher, "api_request") as mocked:
                uri, status, candidates = enrichment.ensure_author_agent("fake-key")
        self.assertIsNone(uri)
        self.assertEqual(status, "EMAIL_MATCH_IDENTITY_CONFLICT")
        self.assertEqual(candidates[0]["name"], enrichment.AUTHOR_NAME)
        self.assertNotIn("email", candidates[0])
        mocked.assert_not_called()

    def test_contact_readback_requires_presence(self) -> None:
        expected = {"contact": [{"name": enrichment.AUTHOR_NAME, "email": enrichment.AUTHOR_EMAIL}]}
        self.assertEqual(enrichment.verify_submission_metadata({}, expected), ["contact"])
        self.assertEqual(
            enrichment.verify_submission_metadata({"contact": [{"name": enrichment.AUTHOR_NAME}]}, expected),
            ["contact"],
        )
        self.assertEqual(
            enrichment.verify_submission_metadata(
                {"contact": [{"name": enrichment.AUTHOR_NAME, "email": enrichment.AUTHOR_EMAIL}]},
                expected,
            ),
            [],
        )

    def test_ontology_sample_queries_are_added_only_when_blank(self) -> None:
        self.assertEqual(enrichment.build_ontology_patch({}), {"sampleQueries": enrichment.SAMPLE_QUERIES})
        self.assertEqual(
            enrichment.build_ontology_patch({"sampleQueries": ["Existing query"]}),
            {},
        )

    def test_readback_list_values_support_uri_objects(self) -> None:
        expected = {"naturalLanguage": ["http://lexvo.org/id/iso639-1/en"]}
        actual = {"naturalLanguage": [{"@id": "http://lexvo.org/id/iso639-1/en"}]}
        self.assertEqual(enrichment.verify_submission_metadata(actual, expected), [])

    def test_patch_http_500_is_accepted_when_readback_proves_persistence(self) -> None:
        with patch.object(enrichment.publisher, "api_request", return_value=(500, None)):
            status = enrichment.patch_and_verify(
                "/ontologies/DIO-ODI",
                {"sampleQueries": ["Semantic Connectome"]},
                "fake-key",
                lambda _key: {"sampleQueries": ["Semantic Connectome"]},
                lambda record, expected: (
                    [] if enrichment.verify_list_contains(record.get("sampleQueries"), expected["sampleQueries"])
                    else ["sampleQueries"]
                ),
                "Ontology metadata",
            )
        self.assertEqual(status, 500)

    def test_patch_http_500_without_readback_does_not_retry_or_claim_success(self) -> None:
        with patch.object(enrichment.publisher, "api_request", return_value=(500, None)) as mocked:
            with self.assertRaises(enrichment.EnrichmentError):
                enrichment.patch_and_verify(
                    "/ontologies/DIO-ODI",
                    {"sampleQueries": ["Semantic Connectome"]},
                    "fake-key",
                    lambda _key: {"sampleQueries": []},
                    lambda record, expected: (
                        [] if enrichment.verify_list_contains(record.get("sampleQueries"), expected["sampleQueries"])
                        else ["sampleQueries"]
                    ),
                    "Ontology metadata",
                )
        self.assertEqual(mocked.call_count, 1)


if __name__ == "__main__":
    unittest.main()
