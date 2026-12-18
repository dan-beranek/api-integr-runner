#!/usr/bin/env python3
"""Safely repair reviewed legacy P0 Paper-to-concept links in ORKG.

Default mode is a read-only dry run. Production writes require both --apply
and an exact confirmation string, plus a non-empty approval reference.
Every statement is preflighted before the first write and updated in place.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

EXPECTED_SCHEMA = "dio-odi-orkg-legacy-p0-subject-migration/0.1.0"
EXPECTED_STATEMENT_COUNT = 32
OLD_PREDICATE_ID = "P0"
OLD_PREDICATE_LABEL = "addresses"
NEW_PREDICATE_ID = "hasSubject"
NEW_PREDICATE_LABEL = "has subject"
CONFIRMATION_PHRASE = "APPLY-32-LEGACY-P0-TO-HASSUBJECT"
DEFAULT_MANIFEST = (
    Path(__file__).resolve().parents[1]
    / "reports"
    / "orkg-legacy-p0-subject-migration-manifest.json"
)


class MigrationError(common.SafeFailure):
    """Expected migration failure with safe diagnostics."""


def load_manifest(path: str | Path) -> dict:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise MigrationError(
            f"Could not load migration manifest ({type(exc).__name__})."
        ) from None
    if not isinstance(payload, dict):
        raise MigrationError("Migration manifest must be a JSON object.")
    validate_manifest(payload)
    return payload


def validate_manifest(manifest: dict) -> list[dict]:
    if manifest.get("schema") != EXPECTED_SCHEMA:
        raise MigrationError("Unsupported migration manifest schema.")
    policy = manifest.get("migration_policy") or {}
    validation = manifest.get("validation") or {}
    migration_mode = policy.get("mode")
    if migration_mode not in {"manifest_only", "completed_in_place_update"}:
        raise MigrationError("Unsupported legacy P0 migration manifest mode.")
    if policy.get("automatic_execution_allowed") is not False:
        raise MigrationError("Automatic execution must remain disabled.")

    if migration_mode == "manifest_only":
        if policy.get("production_writes_performed") is not False:
            raise MigrationError("A review-only manifest must not claim production writes.")
        if validation.get("production_approval") is not False:
            raise MigrationError("A review-only manifest must not claim production approval.")
        expected_review_status = "reviewed_candidate_not_production_approved"
    else:
        if policy.get("production_writes_performed") is not True:
            raise MigrationError("A completed manifest must record its production writes.")
        if validation.get("production_approval") is not True:
            raise MigrationError("A completed manifest must retain its production approval evidence.")
        revalidation = manifest.get("revalidation") or {}
        execution = manifest.get("execution_result") or {}
        live_check = manifest.get("live_duplicate_check") or {}
        required_urls = (
            revalidation.get("production_apply_run"),
            execution.get("run"),
            revalidation.get("triggering_dry_run"),
            live_check.get("run"),
        )
        if (
            revalidation.get("live_orkg_revalidation") != "verified"
            or revalidation.get("production_writes_performed") is not True
            or not revalidation.get("production_approval_reference")
            or not revalidation.get("production_applied_at")
            or execution.get("mode") != "production_apply"
            or execution.get("production_writes_performed") is not True
            or execution.get("read_back_verified") is not True
            or execution.get("updated_count") != EXPECTED_STATEMENT_COUNT
            or execution.get("automatic_retries") != 0
            or execution.get("approval_reference") != revalidation.get("production_approval_reference")
            or execution.get("run") != revalidation.get("production_apply_run")
            or live_check.get("status") != "verified_live"
            or live_check.get("hasSubject_duplicates") != 0
            or live_check.get("clear_migration_candidates") != EXPECTED_STATEMENT_COUNT
            or not all(isinstance(url, str) and url.startswith("https://github.com/") for url in required_urls)
            or not isinstance(execution.get("updated_statement_ids"), list)
            or len(execution["updated_statement_ids"]) != EXPECTED_STATEMENT_COUNT
            or len(set(execution["updated_statement_ids"])) != EXPECTED_STATEMENT_COUNT
        ):
            raise MigrationError("Completed migration evidence is incomplete or inconsistent.")
        expected_review_status = "reviewed_and_production_approved"
    if manifest.get("current_predicate") != {
        "id": OLD_PREDICATE_ID,
        "label": OLD_PREDICATE_LABEL,
        "live_description": "Physical address of the item.",
    }:
        raise MigrationError("Current predicate definition does not match the reviewed manifest.")
    proposed = manifest.get("proposed_predicate") or {}
    if proposed.get("id") != NEW_PREDICATE_ID or proposed.get("label") != NEW_PREDICATE_LABEL:
        raise MigrationError("Replacement predicate does not match the reviewed manifest.")
    if proposed.get("live_status") != "verified":
        raise MigrationError("Replacement predicate is not marked live-verified in the manifest.")

    papers = manifest.get("papers")
    if not isinstance(papers, list) or not papers:
        raise MigrationError("Migration manifest has no Paper entries.")

    rows: list[dict] = []
    seen_statement_ids: set[str] = set()
    seen_pairs: set[tuple[str, str, str]] = set()
    for paper in papers:
        paper_id = paper.get("subject_id")
        paper_label = paper.get("subject_label")
        if not isinstance(paper_id, str) or not paper_id.startswith("R"):
            raise MigrationError("Manifest contains an invalid source Paper Resource ID.")
        if not isinstance(paper_label, str) or not paper_label.strip():
            raise MigrationError(f"Paper {paper_id} has no expected label.")
        if (paper.get("semantic_review") or {}).get("status") != expected_review_status:
            raise MigrationError(f"Paper {paper_id} semantic-review status does not match the manifest mode.")

        statements = paper.get("statements")
        if not isinstance(statements, list):
            raise MigrationError(f"Paper {paper_id} has no statement list.")
        for item in statements:
            statement_id = item.get("statement_id")
            object_id = item.get("object_id")
            object_label = item.get("object_label")
            if not isinstance(statement_id, str) or not statement_id.startswith("S"):
                raise MigrationError(f"Paper {paper_id} contains an invalid statement ID.")
            if statement_id in seen_statement_ids:
                raise MigrationError(f"Duplicate statement ID in manifest: {statement_id}.")
            if not isinstance(object_id, str) or not object_id.startswith("R"):
                raise MigrationError(f"Statement {statement_id} has an invalid target Resource ID.")
            if not isinstance(object_label, str) or not object_label.strip():
                raise MigrationError(f"Statement {statement_id} has no target label.")
            if item.get("subject_id") != paper_id:
                raise MigrationError(f"Statement {statement_id} subject does not match its Paper.")
            if item.get("current_predicate_id") != OLD_PREDICATE_ID:
                raise MigrationError(f"Statement {statement_id} does not expect the P0 predicate.")
            if item.get("proposed_predicate_id") != NEW_PREDICATE_ID:
                raise MigrationError(f"Statement {statement_id} does not propose hasSubject.")
            if item.get("proposed_operation") != "update_existing_statement_predicate_in_place":
                raise MigrationError(f"Statement {statement_id} proposes an unsupported operation.")
            if item.get("statement_id_must_be_preserved") is not True:
                raise MigrationError(f"Statement {statement_id} does not require ID preservation.")

            pair = (paper_id, OLD_PREDICATE_ID, object_id)
            if pair in seen_pairs:
                raise MigrationError(
                    f"Duplicate subject/predicate/object mapping in manifest for {statement_id}."
                )
            seen_pairs.add(pair)
            seen_statement_ids.add(statement_id)
            rows.append({
                **item,
                "subject_label": paper_label,
                "source_identifier_doi": paper.get("source_identifier_doi"),
            })

    summary = manifest.get("summary") or {}
    if summary.get("statement_count") != EXPECTED_STATEMENT_COUNT:
        raise MigrationError(
            f"Expected {EXPECTED_STATEMENT_COUNT} reviewed statements; "
            f"manifest declares {summary.get('statement_count')!r}."
        )
    if len(rows) != EXPECTED_STATEMENT_COUNT:
        raise MigrationError(
            f"Expected {EXPECTED_STATEMENT_COUNT} statements; found {len(rows)}."
        )
    if migration_mode == "completed_in_place_update":
        execution_ids = set((manifest.get("execution_result") or {}).get("updated_statement_ids", []))
        manifest_ids = {row["statement_id"] for row in rows}
        if execution_ids != manifest_ids:
            raise MigrationError("Completed migration IDs do not match the exact manifest Statement set.")
    if summary.get("paper_count") != len(papers):
        raise MigrationError("Paper count does not match the manifest.")
    if {paper.get("subject_id") for paper in papers} != {"R2000482", "R2000463"}:
        raise MigrationError("Manifest Paper scope differs from the reviewed 2-Paper migration.")
    actual_counts = {paper["subject_id"]: len(paper["statements"]) for paper in papers}
    if actual_counts != {"R2000482": 30, "R2000463": 2}:
        raise MigrationError("Manifest per-Paper statement counts differ from the live review.")
    return rows


def statement_tuple(statement: dict) -> tuple[str | None, str | None, str | None]:
    return (
        (statement.get("subject") or {}).get("id"),
        (statement.get("predicate") or {}).get("id"),
        (statement.get("object") or {}).get("id"),
    )


def outgoing_statement_snapshot(token: str, subject_id: str) -> list[dict]:
    """Fetch the complete first page of outgoing statements or fail closed."""
    query = urlencode({"page": 0, "size": 100, "subject_id": subject_id})
    payload = common.get_json(
        f"{common.ORKG_BASE}/api/statements?{query}",
        headers=common.api_headers(token),
    )
    statements = common.page_content(payload, "ORKG outgoing statement preflight")
    page = payload.get("page") or {}
    total_pages = page.get("total_pages")
    if isinstance(total_pages, int) and total_pages > 1:
        raise MigrationError(
            f"Paper {subject_id} has more than 100 outgoing statements; "
            "complete duplicate detection is not possible with this page limit."
        )
    if len(statements) >= 100 and not isinstance(total_pages, int):
        raise MigrationError(
            f"Paper {subject_id} reached the statement page limit without pagination metadata."
        )
    return statements


def live_preflight(token: str, rows: list[dict]) -> dict:
    """Verify all resources, predicates and statements before any mutation."""
    common.verify_entity(token, "predicates", OLD_PREDICATE_ID, OLD_PREDICATE_LABEL)
    common.verify_entity(token, "predicates", NEW_PREDICATE_ID, NEW_PREDICATE_LABEL)

    expected_papers = {
        row["subject_id"]: row["subject_label"]
        for row in rows
    }
    expected_concepts = {
        row["object_id"]: row["object_label"]
        for row in rows
    }
    for resource_id, label in expected_papers.items():
        common.verify_entity(token, "resources", resource_id, label, expected_class="Paper")
    for resource_id, label in expected_concepts.items():
        common.verify_entity(
            token, "resources", resource_id, label,
            expected_class=common.CONCEPT_CLASS_ID,
        )

    # Read every outgoing statement for each source Paper. This proves that the
    # manifest is complete for P0 and detects an existing hasSubject duplicate
    # before any individual statement is considered writable.
    expected_by_paper: dict[str, dict[str, dict]] = {}
    for row in rows:
        expected_by_paper.setdefault(row["subject_id"], {})[row["statement_id"]] = row

    duplicate_conflicts = []
    for paper_id, expected_rows in expected_by_paper.items():
        snapshot = outgoing_statement_snapshot(token, paper_id)
        snapshot_by_id = {statement.get("id"): statement for statement in snapshot}
        missing_ids = sorted(set(expected_rows) - set(snapshot_by_id))
        if missing_ids:
            raise MigrationError(
                f"Paper {paper_id} is missing expected manifest statements: {missing_ids}."
            )

        unexpected_p0_ids = sorted(
            statement.get("id")
            for statement in snapshot
            if (statement.get("predicate") or {}).get("id") == OLD_PREDICATE_ID
            and statement.get("id") not in expected_rows
        )
        if unexpected_p0_ids:
            raise MigrationError(
                f"Paper {paper_id} has P0 statements outside the reviewed manifest: "
                f"{unexpected_p0_ids}."
            )

        expected_object_to_id = {
            row["object_id"]: row["statement_id"]
            for row in expected_rows.values()
        }
        for statement in snapshot:
            predicate_id = (statement.get("predicate") or {}).get("id")
            object_id = (statement.get("object") or {}).get("id")
            statement_id = statement.get("id")
            if predicate_id != NEW_PREDICATE_ID:
                continue
            expected_statement_id = expected_object_to_id.get(object_id)
            if expected_statement_id and statement_id != expected_statement_id:
                duplicate_conflicts.append({
                    "paper_id": paper_id,
                    "object_id": object_id,
                    "existing_hasSubject_statement_id": statement_id,
                    "manifest_statement_id": expected_statement_id,
                })

    if duplicate_conflicts:
        raise MigrationError(
            "Existing hasSubject statements already cover one or more migration targets; "
            f"no writes were made. Conflicts: {duplicate_conflicts}."
        )

    ready: list[dict] = []
    already_migrated: list[dict] = []
    for row in rows:
        statement = common.get_json(
            f"{common.ORKG_BASE}/api/statements/{row['statement_id']}",
            headers=common.api_headers(token),
        )
        actual = statement_tuple(statement)
        old_expected = (
            row["subject_id"],
            OLD_PREDICATE_ID,
            row["object_id"],
        )
        new_expected = (
            row["subject_id"],
            NEW_PREDICATE_ID,
            row["object_id"],
        )
        if statement.get("id") != row["statement_id"]:
            raise MigrationError(
                f"Statement lookup returned a different ID for {row['statement_id']}."
            )
        if actual == old_expected:
            ready.append(row)
        elif actual == new_expected:
            already_migrated.append(row)
        else:
            raise MigrationError(
                f"Statement drift detected for {row['statement_id']}; "
                "no production writes were made."
            )
    return {
        "manifest_statement_count": len(rows),
        "ready_to_update": ready,
        "already_migrated": already_migrated,
        "ready_count": len(ready),
        "already_migrated_count": len(already_migrated),
        "paper_statement_snapshots_checked": len(expected_by_paper),
        "duplicate_hasSubject_conflicts": duplicate_conflicts,
        "preflight_complete": True,
        "production_writes_performed": False,
    }


def update_statement_in_place(token: str, row: dict) -> None:
    payload = common.statement_payload(
        row["subject_id"],
        NEW_PREDICATE_ID,
        row["object_id"],
    )
    status, _, _ = common.request_bytes(
        f"{common.ORKG_BASE}/api/statements/{row['statement_id']}",
        method="PUT",
        headers=common.api_headers(token),
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )
    if status not in (200, 201, 204):
        raise MigrationError(
            f"ORKG statement update failed with HTTP {status} for {row['statement_id']}; "
            "no automatic retry was attempted."
        )
    common.verify_statement(
        token,
        row["statement_id"],
        row["subject_id"],
        NEW_PREDICATE_ID,
        row["object_id"],
    )


def apply_migration(
    token: str,
    preflight: dict,
    *,
    confirmation: str,
    approval_reference: str,
    updated_statement_ids: list[str] | None = None,
) -> dict:
    """Update only preflighted statements, sequentially and without retries."""
    if confirmation != CONFIRMATION_PHRASE:
        raise MigrationError("Production confirmation phrase did not match.")
    if not approval_reference.strip():
        raise MigrationError("A non-empty approval reference is required.")

    updated = updated_statement_ids if updated_statement_ids is not None else []
    for row in preflight["ready_to_update"]:
        # This GET is repeated immediately before the PUT to reduce the
        # time-of-check/time-of-use window. Any drift aborts the remaining run.
        current = common.get_json(
            f"{common.ORKG_BASE}/api/statements/{row['statement_id']}",
            headers=common.api_headers(token),
        )
        expected_old = (row["subject_id"], OLD_PREDICATE_ID, row["object_id"])
        if current.get("id") != row["statement_id"] or statement_tuple(current) != expected_old:
            raise MigrationError(
                f"Statement {row['statement_id']} changed after preflight; "
                "remaining writes were stopped."
            )
        update_statement_in_place(token, row)
        updated.append(row["statement_id"])

    return {
        "approval_reference": approval_reference,
        "updated_count": len(updated),
        "updated_statement_ids": updated,
        "already_migrated_count": preflight["already_migrated_count"],
        "production_writes_performed": bool(updated),
        "read_back_verified": True,
        "automatic_retries": 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Review or explicitly repair the 32 legacy DIO/ODI P0 subject links."
    )
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--apply", action="store_true", help="Enable production writes.")
    parser.add_argument("--confirmation", default="", help="Exact production confirmation phrase.")
    parser.add_argument("--approval-reference", default="", help="Human approval record or ticket.")
    args = parser.parse_args()

    write_started = False
    updated: list[str] = []
    try:
        if args.apply and args.confirmation != CONFIRMATION_PHRASE:
            raise MigrationError(
                "Production write mode requires the exact --confirmation phrase."
            )
        if args.apply and not args.approval_reference.strip():
            raise MigrationError("Production write mode requires --approval-reference.")

        manifest = load_manifest(args.manifest)
        rows = validate_manifest(manifest)
        token = common.obtain_token()
        preflight = live_preflight(token, rows)

        result = {
            "mode": "production_apply" if args.apply else "read_only_dry_run",
            "preflight": {
                "manifest_statement_count": preflight["manifest_statement_count"],
                "ready_to_update": preflight["ready_count"],
                "already_migrated": preflight["already_migrated_count"],
                "preflight_complete": preflight["preflight_complete"],
            },
            "production_writes_performed": False,
        }
        if args.apply:
            write_started = True
            applied = apply_migration(
                token,
                preflight,
                confirmation=args.confirmation,
                approval_reference=args.approval_reference,
                updated_statement_ids=updated,
            )
            result["application"] = applied
            result["production_writes_performed"] = applied["production_writes_performed"]

        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    except common.SafeFailure as exc:
        print(f"MIGRATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(
                "IMPORTANT: A write may have been attempted. "
                f"Successfully read-back-verified statement IDs: {updated}. "
                "Check the remaining manifest statements before any retry.",
                file=sys.stderr,
            )
        return 1
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(
            f"MIGRATION_RESULT: FAILED — unexpected {type(exc).__name__}; "
            "sensitive details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print(
                f"IMPORTANT: A write may have been attempted. Verified IDs: {updated}. "
                "Check ORKG before retrying.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
