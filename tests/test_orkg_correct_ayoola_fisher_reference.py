from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(str(ROOT / "scripts/orkg_correct_ayoola_fisher_reference.py"))

RESOURCE_ID = MODULE["RESOURCE_ID"]
RESOURCE_URI = MODULE["RESOURCE_URI"]
OLD_LABEL = MODULE["OLD_LABEL"]
NEW_LABEL = MODULE["NEW_LABEL"]


def resource(label=OLD_LABEL, uri=RESOURCE_URI):
    return {"id": RESOURCE_ID, "uri": uri, "label": label, "classes": []}


class AyoolaFisherReferenceCorrectionTests(unittest.TestCase):
    def test_corrects_only_the_label_and_verifies_readback(self):
        reads = [resource(), resource(NEW_LABEL)]
        with (
            patch.object(MODULE["common"], "obtain_token", return_value="token"),
            patch.object(MODULE["common"], "get_json", side_effect=reads),
            patch.object(MODULE["common"], "request_bytes", return_value=(204, {}, b"")) as put,
        ):
            MODULE["main"]()
        args = put.call_args.kwargs
        self.assertEqual(args["method"], "PUT")
        self.assertEqual(args["data"], ('{"label": "' + NEW_LABEL + '"}').encode())
        self.assertEqual(args["url"], f"https://orkg.org/api/resources/{RESOURCE_ID}")

    def test_already_correct_label_is_idempotent(self):
        with (
            patch.object(MODULE["common"], "obtain_token", return_value="token"),
            patch.object(MODULE["common"], "get_json", return_value=resource(NEW_LABEL)),
            patch.object(MODULE["common"], "request_bytes") as put,
        ):
            MODULE["main"]()
        put.assert_not_called()

    def test_refuses_unexpected_label(self):
        with (
            patch.object(MODULE["common"], "obtain_token", return_value="token"),
            patch.object(MODULE["common"], "get_json", return_value=resource("unexpected")),
            patch.object(MODULE["common"], "request_bytes") as put,
            self.assertRaises(MODULE["common"].SafeFailure),
        ):
            MODULE["main"]()
        put.assert_not_called()

    def test_refuses_uri_mismatch(self):
        with (
            patch.object(MODULE["common"], "obtain_token", return_value="token"),
            patch.object(MODULE["common"], "get_json", return_value=resource(uri="https://wrong.example/")),
            patch.object(MODULE["common"], "request_bytes") as put,
            self.assertRaises(MODULE["common"].SafeFailure),
        ):
            MODULE["main"]()
        put.assert_not_called()


if __name__ == "__main__":
    unittest.main()
