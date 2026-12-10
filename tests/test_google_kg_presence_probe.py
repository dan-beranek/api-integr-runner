"""Tests for independent, attribute-based Google Knowledge Graph queries."""
from __future__ import annotations
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("google_kg_presence_probe", ROOT / "scripts/google_kg_presence_probe.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def entity(name=None, url="https://zenodo.org/records/21610934", types=None, entity_id="kg:/m/google-returned-id"):
    return {
        "@id": entity_id,
        "@type": types or ["Thing", "CreativeWork"],
        "name": name or MODULE.EXPECTED_NAME,
        "url": url,
        "description": "Canonical multilingual dataset for Digital Identity Optimization and Ontology of Digital Identity.",
    }


def payload(*entities):
    return {
        "@context": {"@vocab": "http://schema.org/"},
        "@type": "ItemList",
        "itemListElement": [
            {"@type": "EntitySearchResult", "result": item, "resultScore": 90.0 - i}
            for i, item in enumerate(entities)
        ],
    }


class FakeResponse:
    status = 200
    def __init__(self, body):
        self.body = body
    def __enter__(self):
        return self
    def __exit__(self, *_args):
        return False
    def read(self):
        return self.body


class GoogleKGPresenceProbeTests(unittest.TestCase):
    def test_query_request_uses_one_attribute_and_never_sends_mid(self):
        captured = {}
        def fake_urlopen(request, timeout):
            captured["url"] = request.full_url
            captured["timeout"] = timeout
            return FakeResponse(json.dumps(payload(entity())).encode())
        with patch.object(MODULE, "urlopen", side_effect=fake_urlopen):
            result = MODULE.fetch_entities("test-secret", "10.5281/zenodo.21610934")
        query = parse_qs(urlparse(captured["url"]).query)
        self.assertEqual(query["query"], ["10.5281/zenodo.21610934"])
        self.assertNotIn("ids", query)
        self.assertNotIn("/g/11nvyf2y1y", captured["url"])
        self.assertEqual(query["key"], ["test-secret"])
        self.assertEqual(query["limit"], ["10"])
        self.assertEqual(captured["timeout"], MODULE.TIMEOUT_SECONDS)
        self.assertIn("itemListElement", result)

    def test_missing_api_key_fails_before_network_request(self):
        with patch.object(MODULE, "urlopen") as network:
            with self.assertRaises(MODULE.ProbeError):
                MODULE.fetch_entities("", "Digital Identity Optimization")
        network.assert_not_called()

    def test_url_normalization_handles_zenodo_and_doi(self):
        self.assertEqual(
            MODULE.normalize_url("https://doi.org/10.5281/zenodo.21610934"),
            MODULE.normalize_url("doi:10.5281/zenodo.21610934"),
        )
        self.assertEqual(
            MODULE.normalize_url("https://www.zenodo.org/records/21610934/"),
            "zenodo.org/records/21610934",
        )

    def test_exact_title_and_canonical_reference_verify_without_known_mid(self):
        item = entity(entity_id="kg:/m/not-the-search-url-mid")
        assessment = MODULE.assess_entity(item)
        self.assertEqual(assessment["assessment"], "VERIFIED_ATTRIBUTE_MATCH")
        self.assertTrue(assessment["signals"]["exact_title_match"])
        self.assertTrue(assessment["signals"]["canonical_link_match"])
        self.assertEqual(assessment["entity_id"], "kg:/m/not-the-search-url-mid")

    def test_title_and_type_without_reference_need_review(self):
        item = entity(url="https://example.org/unrelated", types=["CreativeWork"])
        assessment = MODULE.assess_entity(item)
        self.assertEqual(assessment["assessment"], "TITLE_AND_TYPE_MATCH_NEEDS_REFERENCE_REVIEW")

    def test_reference_match_without_exact_title_needs_review(self):
        item = entity(name="A different title")
        assessment = MODULE.assess_entity(item)
        self.assertEqual(assessment["assessment"], "REFERENCE_MATCH_NEEDS_TITLE_REVIEW")

    def test_same_candidate_from_multiple_independent_queries_is_coalesced(self):
        item = entity()
        searches = [
            {"query_name": "doi", "query": MODULE.EXPECTED_DOI, "payload": payload(item)},
            {"query_name": "full_title", "query": MODULE.EXPECTED_NAME, "payload": payload(item)},
        ]
        snapshot = MODULE.build_snapshot(searches, observed_at="2026-12-10T12:00:00+00:00")
        self.assertEqual(snapshot["status"], "VERIFIED_ATTRIBUTE_MATCH")
        self.assertEqual(snapshot["candidate_count"], 1)
        self.assertEqual(len(snapshot["candidates"][0]["matched_queries"]), 2)

    def test_empty_independent_queries_are_not_reported_as_entity_absence(self):
        searches = [
            {"query_name": name, "query": value, "payload": payload()}
            for name, value in MODULE.SEARCH_QUERIES
        ]
        snapshot = MODULE.build_snapshot(searches, observed_at="2026-12-10T12:00:00+00:00")
        self.assertEqual(snapshot["status"], "NO_CANDIDATE_RETURNED_BY_INDEPENDENT_QUERIES")
        self.assertFalse(snapshot["presence_confirmed"])
        self.assertIn("does not prove", snapshot["interpretation_note"])

    def test_build_snapshot_records_all_query_dimensions_and_no_mid_lookup(self):
        searches = [
            {"query_name": name, "query": value, "payload": payload()}
            for name, value in MODULE.SEARCH_QUERIES
        ]
        snapshot = MODULE.build_snapshot(searches, observed_at="2026-12-10T12:00:00+00:00")
        self.assertEqual(snapshot["lookup"]["method"], "independent_attribute_queries")
        self.assertFalse(snapshot["lookup"]["mid_used_for_lookup"])
        self.assertEqual(len(snapshot["lookup"]["queries"]), 6)

    def test_run_probe_makes_six_independent_requests_and_saves_raw_responses(self):
        replies = [payload(entity()) for _ in MODULE.SEARCH_QUERIES]
        with patch.object(MODULE, "fetch_entities", side_effect=replies) as fetch:
            with tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp) / "nested" / "snapshot.json"
                with patch.dict(MODULE.os.environ, {}, clear=True):
                    snapshot = MODULE.run_probe("test-secret", output)
                stored = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(fetch.call_count, 6)
        self.assertEqual([call.args[1] for call in fetch.call_args_list],
                         [query for _, query in MODULE.SEARCH_QUERIES])
        self.assertEqual(snapshot["status"], "VERIFIED_ATTRIBUTE_MATCH")
        self.assertEqual(len(stored["searches"]), 6)
        self.assertNotIn("test-secret", json.dumps(stored))

    def test_http_errors_do_not_echo_the_api_key(self):
        with patch.object(
            MODULE, "urlopen",
            side_effect=HTTPError(
                "https://kgsearch.googleapis.com/v1/entities:search?key=test-secret",
                403, "Forbidden", {}, None,
            ),
        ):
            with self.assertRaisesRegex(MODULE.ProbeError, "HTTP 403") as error:
                MODULE.fetch_entities("test-secret", "Manifest")
        self.assertNotIn("test-secret", str(error.exception))


if __name__ == "__main__":
    unittest.main()
