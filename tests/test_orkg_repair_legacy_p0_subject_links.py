"""Tests for the gated in-place legacy P0 subject-link repair runner."""
from __future__ import annotations

import json
import runpy
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(
    str(ROOT / "scripts/orkg_repair_legacy_p0_subject_links.py")
)
MANIFEST_PATH = (
    ROOT / "reports" / "orkg-legacy-p0-subject-migration-manifest.json"
)


class LegacyP0RepairRunnerTests(unittest.TestCase):
    def test_manifest_has_32_exact_rows_and_auditable_completed_apply(self):
        manifest = MODULE["load_manifest"](MANIFEST_PATH)
        rows = MODULE["validate_manifest"](manifest)
        self.assertEqual(len(rows), 32)
        self.assertEqual(
            [len(paper["statements"]) for paper in manifest["papers"]],
            [30, 2],
        )
        self.assertTrue(manifest["migration_policy"]["production_writes_performed"])
        self.assertFalse(manifest["migration_policy"]["automatic_execution_allowed"])
        self.assertTrue(manifest["validation"]["production_approval"])
        self.assertEqual(manifest["execution_result"]["updated_count"], 32)
        self.assertTrue(manifest["execution_result"]["read_back_verified"])

    def test_manifest_uses_current_canonical_orkg_labels(self):
        manifest = MODULE["load_manifest"](MANIFEST_PATH)
        self.assertEqual(
            manifest["papers"][0]["subject_label"],
            "Minimum Viable Digital Identity Optimization (DIO): "
            "From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity",
        )
        semantic_connectome = next(
            row
            for row in manifest["papers"][0]["statements"]
            if row["object_id"] == "R2000486"
        )
        self.assertEqual(semantic_connectome["object_label"], "Semantic Connectome")
        self.assertEqual(
            manifest["revalidation"]["mapping_registry_version"],
            "0.4.5",
        )
        self.assertTrue(manifest["revalidation"]["production_writes_performed"])
        self.assertEqual(
            manifest["revalidation"]["live_orkg_revalidation"],
            "verified",
        )
        self.assertEqual(
            manifest["revalidation"]["production_apply_run"],
            "https://github.com/dan-beranek/api-integr-runner/actions/runs/50208863862",
        )
        self.assertTrue(manifest["revalidation"]["production_approval_reference"])

    def test_manifest_rejects_duplicate_statement_ids(self):
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        manifest["papers"][1]["statements"][0]["statement_id"] = (
            manifest["papers"][0]["statements"][0]["statement_id"]
        )
        with self.assertRaisesRegex(MODULE["MigrationError"], "Duplicate statement ID"):
            MODULE["validate_manifest"](manifest)

    def test_manifest_rejects_a_changed_target_or_predicate(self):
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        manifest["papers"][0]["statements"][0]["proposed_predicate_id"] = "P0"
        with self.assertRaisesRegex(MODULE["MigrationError"], "does not propose hasSubject"):
            MODULE["validate_manifest"](manifest)

    def test_live_preflight_accepts_old_and_already_migrated_statements(self):
        rows = [
            {
                "statement_id": "S1",
                "subject_id": "R2000482",
                "subject_label": "MVDIO",
                "object_id": "R2000483",
                "object_label": "Digital Identity Optimization",
            },
            {
                "statement_id": "S2",
                "subject_id": "R2000463",
                "subject_label": "Crisis",
                "object_id": "R2000510",
                "object_label": "Identity Collapse",
            },
        ]

        def snapshot(token, paper_id):
            return [
                {
                    "id": row["statement_id"],
                    "subject": {"id": row["subject_id"]},
                    "predicate": {"id": "P0" if row["statement_id"] == "S1" else "hasSubject"},
                    "object": {"id": row["object_id"]},
                }
                for row in rows if row["subject_id"] == paper_id
            ]

        def get_statement(url, headers):
            statement_id = url.rsplit("/", 1)[-1]
            row = next(item for item in rows if item["statement_id"] == statement_id)
            predicate_id = "P0" if statement_id == "S1" else "hasSubject"
            return {
                "id": statement_id,
                "subject": {"id": row["subject_id"]},
                "predicate": {"id": predicate_id},
                "object": {"id": row["object_id"]},
            }

        with (
            mock.patch.object(MODULE["common"], "verify_entity") as verify,
            mock.patch.object(MODULE["common"], "get_json", side_effect=get_statement),
            mock.patch.dict(
                MODULE["live_preflight"].__globals__,
                {"outgoing_statement_snapshot": snapshot},
            ),
        ):
            result = MODULE["live_preflight"]("token", rows)

        self.assertEqual(result["ready_count"], 1)
        self.assertEqual(result["already_migrated_count"], 1)
        self.assertEqual(result["ready_to_update"][0]["statement_id"], "S1")
        self.assertEqual(result["already_migrated"][0]["statement_id"], "S2")
        self.assertEqual(result["paper_statement_snapshots_checked"], 2)
        self.assertEqual(result["duplicate_hasSubject_conflicts"], [])
        self.assertFalse(result["production_writes_performed"])
        self.assertEqual(verify.call_count, 6)

    def test_live_preflight_fails_closed_on_statement_drift(self):
        rows = [{
            "statement_id": "S1",
            "subject_id": "R2000482",
            "subject_label": "MVDIO",
            "object_id": "R2000483",
            "object_label": "Digital Identity Optimization",
        }]
        changed = {
            "id": "S1",
            "subject": {"id": "R2000482"},
            "predicate": {"id": "P0"},
            "object": {"id": "R2000500"},
        }
        def snapshot(token, paper_id):
            return [{
                "id": "S1",
                "subject": {"id": "R2000482"},
                "predicate": {"id": "P0"},
                "object": {"id": "R2000483"},
            }]
        with (
            mock.patch.object(MODULE["common"], "verify_entity"),
            mock.patch.object(MODULE["common"], "get_json", return_value=changed),
            mock.patch.dict(
                MODULE["live_preflight"].__globals__,
                {"outgoing_statement_snapshot": snapshot},
            ),
        ):
            with self.assertRaisesRegex(MODULE["MigrationError"], "Statement drift"):
                MODULE["live_preflight"]("token", rows)

    def test_live_preflight_blocks_parallel_has_subject_statement(self):
        rows = [{
            "statement_id": "S1",
            "subject_id": "R2000482",
            "subject_label": "MVDIO",
            "object_id": "R2000483",
            "object_label": "Digital Identity Optimization",
        }]
        def snapshot(token, paper_id):
            return [
                {
                    "id": "S1",
                    "subject": {"id": "R2000482"},
                    "predicate": {"id": "P0"},
                    "object": {"id": "R2000483"},
                },
                {
                    "id": "S_DUP",
                    "subject": {"id": "R2000482"},
                    "predicate": {"id": "hasSubject"},
                    "object": {"id": "R2000483"},
                },
            ]
        with (
            mock.patch.object(MODULE["common"], "verify_entity"),
            mock.patch.dict(
                MODULE["live_preflight"].__globals__,
                {"outgoing_statement_snapshot": snapshot},
            ),
        ):
            with self.assertRaisesRegex(MODULE["MigrationError"], "Existing hasSubject statements"):
                MODULE["live_preflight"]("token", rows)

    def test_live_preflight_rejects_unexpected_p0_statement_outside_manifest(self):
        rows = [{
            "statement_id": "S1",
            "subject_id": "R2000482",
            "subject_label": "MVDIO",
            "object_id": "R2000483",
            "object_label": "Digital Identity Optimization",
        }]
        def snapshot(token, paper_id):
            return [
                {
                    "id": "S1",
                    "subject": {"id": "R2000482"},
                    "predicate": {"id": "P0"},
                    "object": {"id": "R2000483"},
                },
                {
                    "id": "S_EXTRA",
                    "subject": {"id": "R2000482"},
                    "predicate": {"id": "P0"},
                    "object": {"id": "R2000484"},
                },
            ]
        with (
            mock.patch.object(MODULE["common"], "verify_entity"),
            mock.patch.dict(
                MODULE["live_preflight"].__globals__,
                {"outgoing_statement_snapshot": snapshot},
            ),
        ):
            with self.assertRaisesRegex(MODULE["MigrationError"], "outside the reviewed manifest"):
                MODULE["live_preflight"]("token", rows)

    def test_outgoing_snapshot_fails_closed_if_more_than_one_page_is_required(self):
        payload = {
            "content": [],
            "page": {"number": 0, "size": 100, "total_pages": 2},
        }
        with mock.patch.object(
            MODULE["common"],
            "get_json",
            return_value=payload,
        ):
            with self.assertRaisesRegex(MODULE["MigrationError"], "more than 100 outgoing statements"):
                MODULE["outgoing_statement_snapshot"]("token", "R2000482")

    def test_update_uses_put_and_read_back_verification(self):
        row = {
            "statement_id": "S1",
            "subject_id": "R2000482",
            "object_id": "R2000483",
        }
        with (
            mock.patch.object(
                MODULE["common"], "request_bytes", return_value=(204, {}, b"")
            ) as request,
            mock.patch.object(MODULE["common"], "verify_statement") as verify,
        ):
            MODULE["update_statement_in_place"]("token", row)
        request.assert_called_once()
        args, kwargs = request.call_args
        self.assertTrue(args[0].endswith("/api/statements/S1"))
        self.assertEqual(kwargs["method"], "PUT")
        self.assertEqual(
            json.loads(kwargs["data"].decode("utf-8")),
            {
                "subject_id": "R2000482",
                "predicate_id": "hasSubject",
                "object_id": "R2000483",
            },
        )
        verify.assert_called_once_with(
            "token", "S1", "R2000482", "hasSubject", "R2000483"
        )

    def test_apply_requires_exact_confirmation_and_approval_reference(self):
        update = mock.Mock()
        with mock.patch.dict(
            MODULE["apply_migration"].__globals__,
            {"update_statement_in_place": update},
        ):
            with self.assertRaisesRegex(MODULE["MigrationError"], "confirmation phrase"):
                MODULE["apply_migration"](
                    "token",
                    {"ready_to_update": [], "already_migrated_count": 0},
                    confirmation="wrong",
                    approval_reference="approved elsewhere",
                )
            with self.assertRaisesRegex(MODULE["MigrationError"], "approval reference"):
                MODULE["apply_migration"](
                    "token",
                    {"ready_to_update": [], "already_migrated_count": 0},
                    confirmation=MODULE["CONFIRMATION_PHRASE"],
                    approval_reference=" ",
                )
        update.assert_not_called()

    def test_apply_tracks_each_read_back_verified_statement_id(self):
        row = {
            "statement_id": "S1",
            "subject_id": "R2000482",
            "object_id": "R2000483",
        }
        preflight = {
            "ready_to_update": [row],
            "already_migrated_count": 0,
        }
        current = {
            "id": "S1",
            "subject": {"id": "R2000482"},
            "predicate": {"id": "P0"},
            "object": {"id": "R2000483"},
        }
        updated_ids = []
        with (
            mock.patch.object(MODULE["common"], "get_json", return_value=current),
            mock.patch.dict(
                MODULE["apply_migration"].__globals__,
                {"update_statement_in_place": lambda token, item: None},
            ),
        ):
            result = MODULE["apply_migration"](
                "token",
                preflight,
                confirmation=MODULE["CONFIRMATION_PHRASE"],
                approval_reference="approved-change-record-42",
                updated_statement_ids=updated_ids,
            )
        self.assertEqual(updated_ids, ["S1"])
        self.assertEqual(result["updated_count"], 1)
        self.assertTrue(result["production_writes_performed"])
        self.assertEqual(result["automatic_retries"], 0)

    def test_apply_aborts_if_statement_changes_after_global_preflight(self):
        row = {
            "statement_id": "S1",
            "subject_id": "R2000482",
            "object_id": "R2000483",
        }
        preflight = {"ready_to_update": [row], "already_migrated_count": 0}
        changed = {
            "id": "S1",
            "subject": {"id": "R2000482"},
            "predicate": {"id": "hasSubject"},
            "object": {"id": "R2000483"},
        }
        update = mock.Mock()
        with (
            mock.patch.object(MODULE["common"], "get_json", return_value=changed),
            mock.patch.dict(
                MODULE["apply_migration"].__globals__,
                {"update_statement_in_place": update},
            ),
        ):
            with self.assertRaisesRegex(MODULE["MigrationError"], "changed after preflight"):
                MODULE["apply_migration"](
                    "token",
                    preflight,
                    confirmation=MODULE["CONFIRMATION_PHRASE"],
                    approval_reference="approved-change-record-42",
                )
        update.assert_not_called()

    def test_default_cli_mode_does_not_update_any_statement(self):
        import contextlib
        import io

        original_argv = sys.argv
        namespace = MODULE["main"].__globals__
        preflight = {
            "manifest_statement_count": 32,
            "ready_count": 32,
            "already_migrated_count": 0,
            "preflight_complete": True,
            "ready_to_update": [],
            "already_migrated": [],
        }
        update = mock.Mock()
        try:
            sys.argv = ["orkg_repair_legacy_p0_subject_links.py"]
            with (
                mock.patch.object(MODULE["common"], "obtain_token", return_value="token") as obtain,
                mock.patch.dict(
                    namespace,
                    {
                        "live_preflight": lambda token, rows: preflight,
                        "update_statement_in_place": update,
                    },
                ),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                result = MODULE["main"]()
            self.assertEqual(result, 0)
            obtain.assert_called_once()
            update.assert_not_called()
        finally:
            sys.argv = original_argv




if __name__ == "__main__":
    unittest.main()
