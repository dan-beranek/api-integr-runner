"""Tests for independent Google Knowledge Graph queries and author positive control."""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "google_kg_presence_probe", ROOT / "scripts/google_kg_presence_probe.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def api_entity(
    name: str,
    *,
    entity_id: str = "kg:/m/google-returned-id",
    types: list[str] | None = None,
    url: str | None = None,
    identifier: list[dict] | None = None,
    extra: dict | None = None,
) -> dict:
    item = {
        "@id": entity_id,
        "@type": types or ["Thing"],
        "name": name,
    }
    if url:
        item["url"] = url
    if identifier is not None:
        item["identifier"] = identifier
    if extra:
        item.update(extra)
    return item


def api_payload(*entities: dict) -> dict:
    return {
        "@context": {"@vocab": "http://schema.org/"},
        "@type": "ItemList",
        "itemListElement": [
            {
                "@type": "EntitySearchResult",
                "result": item,
                "resultScore": 90.0 - index,
            }
            for index, item in enumerate(entities)
        ],
    }


class FakeResponse:
    status = 200

    def __init__(self, body: bytes):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.body


class GoogleKGPresenceProbeTests(unittest.TestCase):
    def test_profile_queries_are_independent_and_have_no_mid_lookup(self):
        self.assertEqual(len(MODULE.AUTHOR_CONTROL["queries"]), 6)
        self.assertEqual(len(MODULE.MANIFEST["queries"]), 6)
        for profile in MODULE.PROFILES.values():
            self.assertNotIn("mid", json.dumps(profile["queries"]).casefold())
        self.assertEqual(
            MODULE.MANIFEST["expected_search_mid"],
            "/g/11nvyf2y1y",
        )

    def test_query_request_uses_one_attribute_and_never_sends_mid(self):
        captured = {}

        def fake_urlopen(request, timeout):
            captured["url"] = request.full_url
            captured["timeout"] = timeout
            return FakeResponse(json.dumps(api_payload(api_entity("Daniel Beránek"))).encode())

        with patch.object(MODULE, "urlopen", side_effect=fake_urlopen):
            result = MODULE.fetch_entities(
                "test-secret", "Daniel Beránek", types=("Person",)
            )
        query = parse_qs(urlparse(captured["url"]).query)
        self.assertEqual(query["query"], ["Daniel Beránek"])
        self.assertEqual(query["types"], ["Person"])
        self.assertNotIn("ids", query)
        self.assertNotIn("/g/11nvyf2y1y", captured["url"])
        self.assertEqual(query["key"], ["test-secret"])
        self.assertEqual(query["limit"], ["10"])
        self.assertEqual(captured["timeout"], MODULE.TIMEOUT_SECONDS)
        self.assertIn("itemListElement", result)

    def test_missing_api_key_fails_before_network_request(self):
        with patch.object(MODULE, "urlopen") as network:
            with self.assertRaises(MODULE.ProbeError):
                MODULE.fetch_entities("", "Daniel Beránek")
        network.assert_not_called()

    def test_url_normalization_handles_zenodo_orcid_and_homepage(self):
        self.assertEqual(
            MODULE.normalize_url("https://www.danielberanek.cz/"),
            "danielberanek.cz",
        )
        self.assertEqual(
            MODULE.normalize_url("https://orcid.org/0009-0004-0050-0264"),
            "orcid.org/0009-0004-0050-0264",
        )
        self.assertEqual(
            MODULE.normalize_url("https://doi.org/10.5281/zenodo.21610934"),
            MODULE.normalize_url("doi:10.5281/zenodo.21610934"),
        )

    def test_author_positive_control_requires_name_person_and_identifier_or_homepage(self):
        item = api_entity(
            "Daniel Beránek",
            types=["Person", "Thing"],
            url="https://danielberanek.cz/",
            identifier=[{
                "@type": "PropertyValue",
                "propertyID": "ORCID",
                "value": "0009-0004-0050-0264",
            }],
        )
        assessment = MODULE.assess_entity(item, target="author-control")
        self.assertEqual(assessment["assessment"], "VERIFIED_PERSON_NAME_AND_REFERENCE")
        self.assertTrue(assessment["verified"])
        self.assertTrue(assessment["signals"]["expected_name_match"])
        self.assertTrue(assessment["signals"]["expected_type_match"])
        self.assertTrue(assessment["signals"]["canonical_reference_match"])
        self.assertTrue(assessment["signals"]["expected_identifier_match"])

    def test_author_name_and_person_without_reference_is_not_a_verified_control(self):
        item = api_entity("Daniel Beránek", types=["Person", "Thing"])
        assessment = MODULE.assess_entity(item, target="author-control")
        self.assertEqual(
            assessment["assessment"],
            "PERSON_NAME_MATCH_NEEDS_REFERENCE_REVIEW",
        )
        self.assertFalse(assessment["verified"])

    def test_author_control_snapshot_coalesces_separate_hits(self):
        item = api_entity(
            "Daniel Beránek",
            types=["Person"],
            url="https://danielberanek.cz/",
        )
        searches = [
            {
                "query_name": name,
                "query": query,
                "types_filter": ["Person"],
                "payload": api_payload(item),
            }
            for name, query in MODULE.AUTHOR_CONTROL["queries"][:3]
        ]
        snapshot = MODULE.build_snapshot(
            searches,
            target="author-control",
            observed_at="2026-12-10T12:00:00+00:00",
        )
        self.assertEqual(snapshot["status"], "VERIFIED_CONTROL_ENTITY")
        self.assertEqual(snapshot["candidate_count"], 1)
        self.assertEqual(snapshot["verified_candidate_count"], 1)
        self.assertEqual(len(snapshot["candidates"][0]["matched_queries"]), 3)

    def test_manifest_verification_uses_name_and_canonical_reference(self):
        item = api_entity(
            MODULE.MANIFEST["expected_names"][0],
            types=["CreativeWork", "Dataset"],
            url="https://zenodo.org/records/21610934",
            identifier=[{
                "@type": "PropertyValue",
                "propertyID": "googleKgMID",
                "value": "/g/11nvyf2y1y",
            }],
        )
        assessment = MODULE.assess_entity(item, target="manifest")
        self.assertEqual(
            assessment["assessment"],
            "VERIFIED_MANIFEST_NAME_AND_REFERENCE",
        )
        self.assertTrue(assessment["verified"])
        self.assertTrue(assessment["signals"]["canonical_reference_match"])
        self.assertTrue(assessment["signals"]["observed_search_mid_match"])
        self.assertEqual(assessment["google_kg_mids_returned"], ["/g/11nvyf2y1y"])

    def test_manifest_mid_is_observed_but_never_required_for_search(self):
        item = api_entity(
            MODULE.MANIFEST["expected_names"][0],
            types=["CreativeWork"],
            url="https://zenodo.org/records/21610934",
            identifier=[{
                "@type": "PropertyValue",
                "propertyID": "googleKgMID",
                "value": "/g/not-the-observed-mid",
            }],
        )
        assessment = MODULE.assess_entity(item, target="manifest")
        self.assertTrue(assessment["verified"])
        self.assertFalse(assessment["signals"]["observed_search_mid_match"])

    def test_manifest_mid_returned_in_entity_id_can_corroborate_without_url(self):
        item = api_entity(
            MODULE.MANIFEST["expected_names"][0],
            entity_id="kg:/g/11nvyf2y1y",
            types=["CreativeWork"],
        )
        assessment = MODULE.assess_entity(item, target="manifest")
        self.assertTrue(assessment["verified"])
        self.assertTrue(assessment["signals"]["observed_search_mid_match"])
        self.assertTrue(assessment["signals"]["entity_id_matches_observed_search_mid"])

    def test_relationship_extraction_records_manifest_link_if_google_returns_one(self):
        manifest_ref = {
            "@type": "CreativeWork",
            "name": MODULE.MANIFEST["expected_names"][0],
            "url": "https://zenodo.org/records/21610934",
        }
        person = api_entity(
            "Daniel Beránek",
            types=["Person"],
            url="https://danielberanek.cz/",
            extra={"author": [manifest_ref], "sameAs": ["https://orcid.org/0009-0004-0050-0264"]},
        )
        assessment = MODULE.assess_entity(person, target="author-control")
        author_relation = next(
            item for item in assessment["relation_properties"]
            if item["property"] == "author"
        )
        self.assertTrue(author_relation["mentions_manifest"])
        self.assertEqual(author_relation["value"], [manifest_ref])

    def test_google_kg_mid_identifier_is_captured_as_metadata_not_an_edge(self):
        item = api_entity(
            "Daniel Beránek",
            types=["Person"],
            url="https://danielberanek.cz/",
            identifier=[{
                "@type": "PropertyValue",
                "propertyID": "googleKgMID",
                "value": "/g/11nvyf2y1y",
            }],
        )
        assessment = MODULE.assess_entity(item, target="author-control")
        self.assertIn("/g/11nvyf2y1y", assessment["google_kg_mids_returned"])
        identifier_relation = next(
            item for item in assessment["relation_properties"]
            if item["property"] == "identifier"
        )
        self.assertIn("not necessarily a semantic relation", identifier_relation["interpretation"])

    def test_empty_queries_are_not_reported_as_entity_absence(self):
        searches = [
            {
                "query_name": name,
                "query": query,
                "types_filter": list(MODULE.AUTHOR_CONTROL["type_filter"]),
                "payload": api_payload(),
            }
            for name, query in MODULE.AUTHOR_CONTROL["queries"]
        ]
        snapshot = MODULE.build_snapshot(
            searches,
            target="author-control",
            observed_at="2026-12-10T12:00:00+00:00",
        )
        self.assertEqual(
            snapshot["status"],
            "NO_CANDIDATE_RETURNED_BY_INDEPENDENT_QUERIES",
        )
        self.assertFalse(snapshot["presence_confirmed"])

    def test_run_probe_makes_six_independent_requests_and_saves_raw_responses(self):
        item = api_entity(
            "Daniel Beránek",
            types=["Person"],
            url="https://danielberanek.cz/",
        )
        replies = [api_payload(item) for _ in MODULE.AUTHOR_CONTROL["queries"]]
        with patch.object(MODULE, "fetch_entities", side_effect=replies) as fetch:
            with tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp) / "nested" / "snapshot.json"
                with patch.dict(MODULE.os.environ, {}, clear=True):
                    snapshot = MODULE.run_probe(
                        "test-secret", output, target="author-control"
                    )
                stored = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(fetch.call_count, 6)
        self.assertEqual(
            [call.args[1] for call in fetch.call_args_list],
            [query for _, query in MODULE.AUTHOR_CONTROL["queries"]],
        )
        self.assertEqual(snapshot["status"], "VERIFIED_CONTROL_ENTITY")
        self.assertEqual(len(stored["searches"]), 6)
        self.assertNotIn("test-secret", json.dumps(stored))

    def test_http_errors_do_not_echo_the_api_key(self):
        with patch.object(
            MODULE,
            "urlopen",
            side_effect=HTTPError(
                "https://kgsearch.googleapis.com/v1/entities:search?key=test-secret",
                403,
                "Forbidden",
                {},
                None,
            ),
        ):
            with self.assertRaisesRegex(MODULE.ProbeError, "HTTP 403") as error:
                MODULE.fetch_entities("test-secret", "Daniel Beránek")
        self.assertNotIn("test-secret", str(error.exception))


if __name__ == "__main__":
    unittest.main()
