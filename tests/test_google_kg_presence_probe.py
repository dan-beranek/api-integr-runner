"""Tests for the read-only Google Knowledge Graph Manifest presence probe."""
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
SPEC = importlib.util.spec_from_file_location(
    "google_kg_presence_probe",
    ROOT / "scripts/google_kg_presence_probe.py",
)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def api_payload(mid: str = "/g/11nvyf2y1y", name: str | None = None) -> dict:
    entity = {
        "@id": f"kg:{mid}",
        "@type": ["Thing", "CreativeWork"],
        "name": name or MODULE.EXPECTED_NAME,
        "url": "https://zenodo.org/records/21610934",
    }
    return {
        "@context": {"@vocab": "http://schema.org/"},
        "@type": "ItemList",
        "itemListElement": [{"@type": "EntitySearchResult", "result": entity, "resultScore": 100.0}],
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
    def test_constants_pin_the_user_supplied_manifest_mid_and_title(self):
        self.assertEqual(MODULE.TARGET_MID, "/g/11nvyf2y1y")
        self.assertEqual(
            MODULE.EXPECTED_NAME,
            "Manifest of Digital Identity Optimization (DIO) and Ontology of Digital "
            "Identity (ODI): Canonical Multilingual Edition",
        )
        self.assertEqual(
            MODULE.API_ENDPOINT,
            "https://kgsearch.googleapis.com/v1/entities:search",
        )

    def test_exact_mid_lookup_uses_ids_parameter_and_api_key_without_logging_url(self):
        captured = {}

        def fake_urlopen(request, timeout):
            captured["url"] = request.full_url
            captured["timeout"] = timeout
            return FakeResponse(json.dumps(api_payload()).encode())

        with patch.object(MODULE, "urlopen", side_effect=fake_urlopen):
            payload = MODULE.fetch_entity("test-secret")
        query = parse_qs(urlparse(captured["url"]).query)
        self.assertEqual(query["ids"], ["/g/11nvyf2y1y"])
        self.assertEqual(query["key"], ["test-secret"])
        self.assertEqual(query["limit"], ["10"])
        self.assertEqual(captured["timeout"], MODULE.TIMEOUT_SECONDS)
        self.assertIn("itemListElement", payload)

    def test_missing_api_key_fails_before_network_request(self):
        with patch.object(MODULE, "urlopen") as network:
            with self.assertRaises(MODULE.ProbeError):
                MODULE.fetch_entity("")
        network.assert_not_called()

    def test_response_id_normalization_matches_kg_jsonld_identifier(self):
        self.assertTrue(MODULE.result_matches_mid(
            {"@id": "kg:/g/11nvyf2y1y"}, MODULE.TARGET_MID
        ))
        self.assertTrue(MODULE.result_matches_mid(
            {"@id": "https://g.co/kg/g/11nvyf2y1y"}, MODULE.TARGET_MID
        ))
        self.assertFalse(MODULE.result_matches_mid(
            {"@id": "kg:/m/another-entity"}, MODULE.TARGET_MID
        ))

    def test_snapshot_requires_both_exact_mid_and_exact_name(self):
        snapshot = MODULE.build_snapshot(
            api_payload(),
            observed_at="2026-12-10T12:00:00+00:00",
        )
        self.assertEqual(snapshot["status"], "EXACT_ID_AND_NAME_MATCH")
        self.assertTrue(snapshot["presence"])
        self.assertEqual(snapshot["matched_entity"]["@id"], "kg:/g/11nvyf2y1y")

    def test_mid_found_with_name_variance_is_reported_not_silently_accepted(self):
        snapshot = MODULE.build_snapshot(
            api_payload(name="A different entity label"),
            observed_at="2026-12-10T12:00:00+00:00",
        )
        self.assertEqual(snapshot["status"], "ID_FOUND_NAME_VARIANCE")
        self.assertTrue(snapshot["presence"])

    def test_missing_mid_is_reported_as_not_found(self):
        snapshot = MODULE.build_snapshot(
            api_payload(mid="/g/another-id"),
            observed_at="2026-12-10T12:00:00+00:00",
        )
        self.assertEqual(snapshot["status"], "NOT_FOUND")
        self.assertFalse(snapshot["presence"])

    def test_multiple_matches_for_the_same_mid_require_review(self):
        payload = api_payload()
        payload["itemListElement"].append(payload["itemListElement"][0])
        snapshot = MODULE.build_snapshot(
            payload,
            observed_at="2026-12-10T12:00:00+00:00",
        )
        self.assertEqual(snapshot["status"], "MULTIPLE_ID_MATCHES")
        self.assertEqual(snapshot["matched_entity_count"], 2)

    def test_snapshot_is_written_without_credentials(self):
        payload = api_payload()
        with patch.object(MODULE, "fetch_entity", return_value=payload):
            with tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp) / "nested" / "snapshot.json"
                with patch.dict(MODULE.os.environ, {}, clear=True):
                    snapshot = MODULE.run_probe("test-secret", output)
                stored = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(stored["status"], "EXACT_ID_AND_NAME_MATCH")
        serialized = json.dumps(stored)
        self.assertNotIn("test-secret", serialized)
        self.assertEqual(snapshot["lookup"]["mid"], MODULE.TARGET_MID)

    def test_http_errors_do_not_echo_the_api_key(self):
        with patch.object(
            MODULE, "urlopen", side_effect=HTTPError(
                "https://kgsearch.googleapis.com/v1/entities:search?key=test-secret",
                403,
                "Forbidden",
                {},
                None,
            )
        ):
            with self.assertRaisesRegex(MODULE.ProbeError, "HTTP 403") as error:
                MODULE.fetch_entity("test-secret")
        self.assertNotIn("test-secret", str(error.exception))


if __name__ == "__main__":
    unittest.main()
