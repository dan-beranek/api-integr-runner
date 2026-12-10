"""Tests for native ORKG Paper author metadata synchronization."""
from __future__ import annotations

import json
import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
COMMON = runpy.run_path(str(ROOT / "scripts/orkg_publish_manifest_dataset.py"))
SYNC = runpy.run_path(str(ROOT / "scripts/orkg_publish_paper_authors.py"))


def paper(authors):
    return {
        "id": "R2000463",
        "title": "Crisis Paper",
        "_class": "paper",
        "modifiable": True,
        "authors": authors,
    }


class NativePaperAuthorMetadataTests(unittest.TestCase):
    def test_author_metadata_reuses_canonical_author_and_identifiers(self):
        expected = [{
            "id": "R2000438",
            "name": "Daniel Beránek",
            "identifiers": {
                "google_scholar": ["rCv4X9UAAAAJ"],
                "linked_in": ["danielberanek"],
                "research_gate": ["Daniel-Beranek"],
                "orcid": ["0009-0004-0050-0264"],
            },
            "homepage": "https://danielberanek.cz/",
        }]
        self.assertEqual(COMMON["PAPER_AUTHOR_METADATA"], expected)

    def test_preflight_accepts_empty_author_list(self):
        with patch.object(COMMON_module(), "get_json", return_value=paper([])):
            record, already_correct = COMMON["inspect_paper_author_metadata"](
                "token", "R2000463", "Crisis Paper"
            )
        self.assertFalse(already_correct)
        self.assertEqual(record["id"], "R2000463")

    def test_preflight_accepts_already_canonical_author_list(self):
        with patch.object(
            COMMON_module(), "get_json",
            return_value=paper(COMMON["PAPER_AUTHOR_METADATA"]),
        ):
            _, already_correct = COMMON["inspect_paper_author_metadata"](
                "token", "R2000463", "Crisis Paper"
            )
        self.assertTrue(already_correct)

    def test_preflight_rejects_a_different_nonempty_author_list(self):
        other = [{
            "id": "R999",
            "name": "Another Author",
            "identifiers": {},
            "homepage": None,
        }]
        with patch.object(COMMON_module(), "get_json", return_value=paper(other)):
            with self.assertRaisesRegex(COMMON["SafeFailure"], "different author list"):
                COMMON["inspect_paper_author_metadata"](
                    "token", "R2000463", "Crisis Paper"
                )

    def test_preflight_rejects_paper_identity_mismatch(self):
        wrong = paper([])
        wrong["title"] = "Different Paper"
        with patch.object(COMMON_module(), "get_json", return_value=wrong):
            with self.assertRaisesRegex(COMMON["SafeFailure"], "approved ID, title or type"):
                COMMON["inspect_paper_author_metadata"](
                    "token", "R2000463", "Crisis Paper"
                )

    def test_preflight_rejects_nonmodifiable_paper(self):
        locked = paper([])
        locked["modifiable"] = False
        with patch.object(COMMON_module(), "get_json", return_value=locked):
            with self.assertRaisesRegex(COMMON["SafeFailure"], "not modifiable"):
                COMMON["inspect_paper_author_metadata"](
                    "token", "R2000463", "Crisis Paper"
                )

    def test_update_uses_paper_v2_put_and_preserves_unrelated_metadata(self):
        before = paper([])
        after = paper(COMMON["PAPER_AUTHOR_METADATA"])
        with (
            patch.object(COMMON_module(), "get_json", side_effect=[before, after]) as get_json,
            patch.object(COMMON_module(), "request_bytes", return_value=(204, {}, b"")) as request,
        ):
            result = COMMON["update_paper_authors"](
                "token", "R2000463", "Crisis Paper"
            )

        self.assertEqual(result, {
            "paper_id": "R2000463",
            "updated": True,
            "author_id": "R2000438",
        })
        args, kwargs = request.call_args
        self.assertEqual(args[0], "https://orkg.org/api/papers/R2000463")
        self.assertEqual(kwargs["method"], "PUT")
        self.assertEqual(
            kwargs["headers"]["Accept"],
            "application/vnd.orkg.paper.v2+json",
        )
        self.assertEqual(
            kwargs["headers"]["Content-Type"],
            "application/vnd.orkg.paper.v2+json;charset=UTF-8",
        )
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer token")

        payload = json.loads(kwargs["data"].decode("utf-8"))
        self.assertEqual(payload["authors"], COMMON["PAPER_AUTHOR_METADATA"])
        for field in (
            "title", "research_fields", "identifiers", "publication_info",
            "organizations", "observatories", "sdgs",
        ):
            self.assertIsNone(payload[field])
        self.assertEqual(get_json.call_count, 2)

    def test_update_is_idempotent_when_author_is_already_correct(self):
        with (
            patch.object(
                COMMON_module(), "get_json",
                return_value=paper(COMMON["PAPER_AUTHOR_METADATA"]),
            ),
            patch.object(
                COMMON_module(), "request_bytes",
                side_effect=AssertionError("An already-correct Paper must not be written."),
            ),
        ):
            result = COMMON["update_paper_authors"](
                "token", "R2000463", "Crisis Paper"
            )
        self.assertFalse(result["updated"])

    def test_update_rejects_non_success_http_status(self):
        with (
            patch.object(COMMON_module(), "get_json", return_value=paper([])),
            patch.object(COMMON_module(), "request_bytes", return_value=(403, {}, b"")),
        ):
            with self.assertRaisesRegex(COMMON["SafeFailure"], "HTTP 403"):
                COMMON["update_paper_authors"](
                    "token", "R2000463", "Crisis Paper"
                )

    def test_migration_scope_is_exactly_the_four_dio_papers(self):
        ids = {item["id"] for item in SYNC["TARGET_PAPERS"]}
        self.assertEqual(ids, {"R2000437", "R2000463", "R2000482", "R2000524"})
        self.assertNotIn("R2000442", ids)


def COMMON_module():
    return COMMON["sys"].modules["orkg_publish_manifest_dataset"]


if __name__ == "__main__":
    unittest.main()
