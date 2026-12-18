"""Integrity tests for the completed, auditable legacy P0 migration manifest."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "reports" / "orkg-legacy-p0-subject-migration-manifest.json"
MANIFEST = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


class LegacyP0MigrationManifestTests(unittest.TestCase):
    def test_manifest_records_completed_production_migration_and_approval_evidence(self):
        self.assertEqual(MANIFEST["schema"], "dio-odi-orkg-legacy-p0-subject-migration/0.1.0")
        self.assertEqual(MANIFEST["migration_policy"]["mode"], "completed_in_place_update")
        self.assertTrue(MANIFEST["migration_policy"]["production_writes_performed"])
        self.assertFalse(MANIFEST["migration_policy"]["automatic_execution_allowed"])
        self.assertTrue(MANIFEST["validation"]["production_approval"])
        revalidation = MANIFEST["revalidation"]
        execution = MANIFEST["execution_result"]
        self.assertEqual(revalidation["live_orkg_revalidation"], "verified")
        self.assertEqual(revalidation["production_apply_run"], execution["run"])
        self.assertEqual(revalidation["production_approval_reference"], execution["approval_reference"])
        self.assertTrue(execution["read_back_verified"])
        self.assertEqual(execution["updated_count"], 32)
        self.assertEqual(execution["automatic_retries"], 0)

    def test_manifest_contains_all_32_live_preflight_candidates(self):
        papers = MANIFEST["papers"]
        statements = [item for paper in papers for item in paper["statements"]]
        self.assertEqual(MANIFEST["summary"]["paper_count"], 2)
        self.assertEqual(MANIFEST["summary"]["statement_count"], 32)
        self.assertEqual(len(statements), 32)
        self.assertEqual(
            [len(paper["statements"]) for paper in papers],
            [30, 2],
        )

    def test_statement_ids_are_unique_and_targets_are_preserved(self):
        statements = [item for paper in MANIFEST["papers"] for item in paper["statements"]]
        statement_ids = [item["statement_id"] for item in statements]
        self.assertEqual(len(statement_ids), len(set(statement_ids)))
        self.assertTrue(all(item["current_predicate_id"] == "P0" for item in statements))
        self.assertTrue(all(item["current_predicate_label"] == "addresses" for item in statements))
        self.assertTrue(all(item["proposed_predicate_id"] == "hasSubject" for item in statements))
        self.assertTrue(all(item["proposed_operation"] == "update_existing_statement_predicate_in_place" for item in statements))
        self.assertTrue(all(item["statement_id_must_be_preserved"] for item in statements))

    def test_paper_and_crisis_targets_match_the_live_report(self):
        mvdio, crisis = MANIFEST["papers"]
        self.assertEqual(mvdio["subject_id"], "R2000482")
        self.assertEqual(mvdio["statements"][0]["statement_id"], "S6838536")
        self.assertEqual(mvdio["statements"][-1]["statement_id"], "S6838565")
        self.assertEqual(crisis["subject_id"], "R2000463")
        self.assertEqual(
            [(x["statement_id"], x["object_id"]) for x in crisis["statements"]],
            [("S6838566", "R2000510"), ("S6838575", "R2000525")],
        )

    def test_all_entries_have_semantic_review_evidence(self):
        for paper in MANIFEST["papers"]:
            review = paper["semantic_review"]
            self.assertEqual(review["status"], "reviewed_and_production_approved")
            self.assertTrue(review["rationale"])
            self.assertTrue(review["source"])


if __name__ == "__main__":
    unittest.main()
