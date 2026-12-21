#!/usr/bin/env python3
"""Read-only direct inspection of newly surfaced ORKG predicate candidates."""
from __future__ import annotations
import json
import sys
import orkg_publish_manifest_dataset as common

CANDIDATE_IDS = [
    "P142007", "P142012", "P166006", "P180063",
    "P188051", "P200758", "P203094", "P203104",
]

def main() -> int:
    token = common.obtain_token()
    items = []
    for predicate_id in CANDIDATE_IDS:
        item = common.get_json(
            f"{common.ORKG_BASE}/api/predicates/{predicate_id}",
            headers=common.api_headers(token),
        )
        items.append({
            "id": item.get("id"),
            "label": item.get("label"),
            "description": item.get("description"),
            "uri": item.get("uri"),
            "classes": item.get("classes"),
            "modifiable": item.get("modifiable"),
        })
    print(json.dumps({
        "status": "TARGETED_PREDICATE_REVIEW_COMPLETE",
        "candidates": items,
        "writes_performed": False,
    }, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.SafeFailure as exc:
        print(f"TARGETED_PREDICATE_REVIEW_STOPPED: {exc}", file=sys.stderr)
        raise SystemExit(1)
