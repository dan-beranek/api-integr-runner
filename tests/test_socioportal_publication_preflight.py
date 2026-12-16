from __future__ import annotations

import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from io import BytesIO

from scripts import socioportal_publication_preflight as check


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


class SocioPortalPublicationPreflightTests(unittest.TestCase):
    def test_orcid_matching_user(self) -> None:
        user, status = check.match_admin_user([{
            "username": "daniel",
            "orcidId": "https://orcid.org/0009-0004-0050-0264",
            "email": "dan@example.invalid",
        }])
        self.assertEqual(status, "MATCHED_BY_ORCID")
        self.assertEqual(user["username"], "daniel")

    def test_public_email_fallback(self) -> None:
        user, status = check.match_admin_user([{
            "username": "daniel",
            "email": check.PUBLIC_CONTACT_EMAIL,
        }])
        self.assertEqual(status, "MATCHED_BY_PUBLIC_CONTACT_EMAIL")
        self.assertEqual(user["username"], "daniel")

    def test_no_user_match(self) -> None:
        user, status = check.match_admin_user([{
            "username": "someone",
            "orcidId": "0000-0000-0000-0000",
            "email": "someone@example.invalid",
        }])
        self.assertIsNone(user)
        self.assertEqual(status, "NO_MATCH")

    def test_decode_collection(self) -> None:
        items, total = check.decode_collection(json.dumps({
            "collection": [{"username": "x"}],
            "totalCount": 1,
        }).encode())
        self.assertEqual(items, [{"username": "x"}])
        self.assertEqual(total, 1)

    def test_http_status_is_read_only(self) -> None:
        error = HTTPError("https://api.socioportal.org/users", 401, "Unauthorized", {}, BytesIO())
        with patch.object(check, "urlopen", side_effect=error):
            status, body = check.get_response("https://api.socioportal.org/users", "fake")
        self.assertEqual(status, 401)
        self.assertIsNone(body)

    def test_head_request_is_used_for_remote_pull_validation(self) -> None:
        class HeadResponse:
            status = 200
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return None
            def read(self):
                return b""
        with patch.object(check, "urlopen", return_value=HeadResponse()) as mocked:
            status, body = check.get_response("https://example.invalid/vocab.ttl", method="HEAD")
        self.assertEqual(status, 200)
        request = mocked.call_args.args[0]
        self.assertEqual(request.get_method(), "HEAD")

    def test_unreachable(self) -> None:
        with patch.object(check, "urlopen", side_effect=URLError("offline")):
            status, body = check.get_response("https://api.socioportal.org/users", "fake")
        self.assertIsNone(status)
        self.assertIsNone(body)


if __name__ == "__main__":
    unittest.main()
