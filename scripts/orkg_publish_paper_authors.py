#!/usr/bin/env python3
"""Backfill and verify native author metadata for the DIO/ODI ORKG Papers."""
from __future__ import annotations

import json
import sys

import orkg_publish_manifest_dataset as common

AUTHOR_ID = common.AUTHOR_RESOURCE_ID
AUTHOR_LABEL = common.AUTHOR_LABEL

# The canonical Conceptual Framework Paper is included as a read-back control.
# The other three records currently have an empty native authors collection.
TARGET_PAPERS = [
    {
        "id": "R2000437",
        "title": (
            "Digital Identity Optimization (DIO): A Conceptual Framework for "
            "Entity-Based Visibility in the Age of AI-Mediated Search"
        ),
    },
    {
        "id": "R2000463",
        "title": (
            "The Crisis of Entity Resolution in Heterogeneous AI Environments: "
            "Data, Financial, and Semantic Dimensions"
        ),
    },
    {
        "id": "R2000482",
        "title": (
            "Minimum Viable Digital Identity Optimization (DIO): From Adversarial "
            "Reduction to the Semantic Field Dynamics of Digital Identity"
        ),
    },
    {
        "id": "R2000524",
        "title": (
            "From Entity Resolution Anomalies to Reconstruction Failure Modes: "
            "A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)"
        ),
    },
]


def main() -> int:
    write_started = False
    try:
        print("ORKG Sync Native Paper Authors — PRODUCTION")
        token = common.obtain_token()
        user = common.get_json(
            f"{common.ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        common.verify_entity(token, "classes", "Paper", "Paper")
        common.verify_entity(
            token, "resources", AUTHOR_ID, AUTHOR_LABEL, expected_class="Author"
        )

        # Fail closed before the first write if any record has an unexpected
        # title, type, permission state or a non-canonical existing author list.
        preflight = []
        for target in TARGET_PAPERS:
            _, already_correct = common.inspect_paper_author_metadata(
                token, target["id"], target["title"]
            )
            preflight.append({
                "paper_id": target["id"],
                "title": target["title"],
                "already_correct": already_correct,
            })

        pending = [item for item in preflight if not item["already_correct"]]
        print(f"PREFLIGHT_VERIFIED: {len(preflight)} Papers")
        print(f"AUTHOR_METADATA_UPDATES_REQUIRED: {len(pending)}")

        results = []
        if pending:
            write_started = True
        for target in TARGET_PAPERS:
            result = common.update_paper_authors(
                token, target["id"], target["title"]
            )
            results.append({
                **result,
                "title": target["title"],
            })

        updated_count = sum(item["updated"] for item in results)
        already_correct_count = len(results) - updated_count
        print("PUBLICATION_RESULT: SUCCESS")
        print(json.dumps({
            "author_id": AUTHOR_ID,
            "author_label": AUTHOR_LABEL,
            "papers_checked": len(results),
            "papers_updated": updated_count,
            "papers_already_correct": already_correct_count,
            "papers": results,
            "metadata_contract": "ORKG Paper v2 authors field",
            "verification": "VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0

    except common.SafeFailure as exc:
        print(f"PUBLICATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(
                "IMPORTANT: One or more Paper author updates may have been attempted. "
                "Check the Paper v2 authors fields before retrying. The operation "
                "is idempotent and skips records already carrying the canonical author.",
                file=sys.stderr,
            )
        return 1
    except Exception as exc:
        print(
            f"PUBLICATION_RESULT: FAILED — unexpected {type(exc).__name__}; "
            "sensitive details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print(
                "IMPORTANT: One or more Paper author updates may have been attempted. "
                "Check the Paper v2 authors fields before retrying.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
