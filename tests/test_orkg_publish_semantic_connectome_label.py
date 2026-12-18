import unittest
from unittest.mock import patch

import orkg_publish_semantic_connectome_label as publisher


RESOURCE = {
    "id": "R2000486",
    "label": "K6 Semantic Connectome",
    "uri": "https://vocab.danielberanek.cz/dio-odi/#K6",
    "classes": ["C1", "C2"],
    "observatory_id": "OBSERVATORY",
    "organization_id": "ORGANIZATION",
    "extraction_method": "UNKNOWN",
    "visibility": "DEFAULT",
    "modifiable": True,
}


class SemanticConnectomeLabelPublisherTests(unittest.TestCase):
    @patch.object(publisher.common, "get_json")
    @patch.object(publisher.common, "obtain_token", return_value="token")
    def test_dry_run_is_read_only(self, obtain_token, get_json):
        get_json.side_effect = [{"id": "user-1"}, RESOURCE]
        result = publisher.run()
        self.assertEqual(result["mode"], "read_only_dry_run")
        self.assertTrue(result["label_change_required"])
        self.assertFalse(result["production_writes_performed"])
        obtain_token.assert_called_once()
        self.assertEqual(get_json.call_count, 2)

    @patch.object(publisher.common, "obtain_token")
    def test_apply_requires_exact_confirmation_and_reference(self, obtain_token):
        with self.assertRaises(publisher.LabelUpdateError):
            publisher.run(apply=True, confirmation="wrong", approval_reference="approved")
        with self.assertRaises(publisher.LabelUpdateError):
            publisher.run(apply=True, confirmation=publisher.CONFIRMATION_PHRASE, approval_reference=" ")
        obtain_token.assert_not_called()

    @patch.object(publisher.common, "request_bytes", return_value=(204, {}, b""))
    @patch.object(publisher.common, "get_json")
    @patch.object(publisher.common, "obtain_token", return_value="token")
    def test_apply_preserves_identity_and_resource_properties(self, obtain_token, get_json, request_bytes):
        after = {**RESOURCE, "label": "Semantic Connectome"}
        get_json.side_effect = [{"id": "user-1"}, RESOURCE, after]
        result = publisher.run(
            apply=True,
            confirmation=publisher.CONFIRMATION_PHRASE,
            approval_reference="explicit user approval",
        )
        obtain_token.assert_called_once()
        self.assertTrue(result["production_writes_performed"])
        self.assertEqual(result["verification"], "VERIFIED")
        payload = __import__("json").loads(request_bytes.call_args.kwargs["data"])
        self.assertEqual(payload["label"], "Semantic Connectome")
        self.assertEqual(payload["classes"], RESOURCE["classes"])
        self.assertIsNone(payload["uri"])
        self.assertEqual(payload["visibility"], RESOURCE["visibility"])
        self.assertEqual(payload["observatory_id"], RESOURCE["observatory_id"])
        self.assertEqual(payload["organization_id"], RESOURCE["organization_id"])
        self.assertEqual(payload["extraction_method"], RESOURCE["extraction_method"])

    @patch.object(publisher.common, "get_json")
    @patch.object(publisher.common, "obtain_token", return_value="token")
    def test_unexpected_live_label_is_rejected(self, obtain_token, get_json):
        get_json.side_effect = [{"id": "user-1"}, {**RESOURCE, "label": "K6 Semantic Connectome (legacy)"}]
        with self.assertRaises(publisher.LabelUpdateError):
            publisher.run()


if __name__ == "__main__":
    unittest.main()
