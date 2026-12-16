from __future__ import annotations

import json
import unittest
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from scripts import socioportal_api_check as checker


class FakeResponse:
    def __init__(self, body: bytes, status: int = 200) -> None:
        self.body = body
        self.status = status

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


class SocioPortalApiCheckTests(unittest.TestCase):
    def test_authenticated_and_acronym_available(self) -> None:
        body = json.dumps({
            "collection": [{"acronym": "EXAMPLE", "name": "Example"}],
            "totalCount": 12,
        }).encode()
        not_found = HTTPError(
            "https://api.socioportal.org/ontologies/DIO-ODI",
            404, "Not Found", {}, BytesIO(),
        )
        with patch.object(
            checker, "urlopen",
            side_effect=[FakeResponse(body), not_found],
        ) as mocked:
            result = checker.perform_check("test-key-not-real")

        self.assertEqual(result["status"], "AUTHENTICATED")
        self.assertEqual(result["target_acronym_status"], "AVAILABLE")
        self.assertEqual(result["returned_items"], 1)
        self.assertEqual(result["reported_total"], 12)
        first_request = mocked.call_args_list[0].args[0]
        self.assertEqual(first_request.get_method(), "GET")
        self.assertEqual(
            first_request.get_header("Authorization"),
            "apikey token=test-key-not-real",
        )
        self.assertNotIn("test-key-not-real", first_request.full_url)

    def test_existing_acronym_is_detected(self) -> None:
        body = json.dumps({"collection": [], "totalCount": 0}).encode()
        existing = json.dumps({"acronym": "DIO-ODI", "name": "Existing"}).encode()
        with patch.object(
            checker, "urlopen",
            side_effect=[FakeResponse(body), FakeResponse(existing)],
        ):
            result = checker.perform_check("test-key-not-real")
        self.assertEqual(result["status"], "AUTHENTICATED")
        self.assertEqual(result["target_acronym_status"], "IN_USE")

    def test_rejected_key(self) -> None:
        error = HTTPError(
            "https://api.socioportal.org/ontologies",
            401, "Unauthorized", {}, BytesIO(),
        )
        with patch.object(checker, "urlopen", side_effect=error):
            result = checker.perform_check("test-key-not-real")
        self.assertEqual(result["status"], "REJECTED")
        self.assertEqual(result["http_status"], 401)

    def test_invalid_json_response(self) -> None:
        with patch.object(
            checker, "urlopen",
            return_value=FakeResponse(b"<html>not json</html>"),
        ):
            result = checker.perform_check("test-key-not-real")
        self.assertEqual(result["status"], "INVALID_RESPONSE")

    def test_invalid_collection_shape(self) -> None:
        with patch.object(
            checker, "urlopen",
            return_value=FakeResponse(b'{"message":"unexpected"}'),
        ):
            result = checker.perform_check("test-key-not-real")
        self.assertEqual(result["status"], "INVALID_RESPONSE")

    def test_unreachable_api(self) -> None:
        with patch.object(checker, "urlopen", side_effect=URLError("network down")):
            result = checker.perform_check("test-key-not-real")
        self.assertEqual(result["status"], "UNREACHABLE")


if __name__ == "__main__":
    unittest.main()
