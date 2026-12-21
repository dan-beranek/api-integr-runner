#!/usr/bin/env python3
"""Read-only direct inspection of ORKG predicate candidates and fixed properties."""
from __future__ import annotations

import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

CANDIDATE_IDS = [
    "P142007", "P142012", "P166006", "P180063",
    "P188051", "P200758", "P203094", "P203104",
]
FIXED = [
    {"id": "P14", "label": "description"},
    {"id": "P15001", "label": "related to"},
]

def describe(item: dict) -> dict:
    return {
        "id": item.get("id"),
        "label": item.get("label"),
        "description": item.get("description"),
        "uri": item.get("uri"),
        "classes": item.get("classes"),
        "modifiable": item.get("modifiable"),
    }

def main() -> int:
    token = common.obtain_token()
    items = []
    for predicate_id in CANDIDATE_IDS:
        item = common.get_json(
            f"{common.ORKG_BASE}/api/predicates/{predicate_id}",
            headers=common.api_headers(token),
        )
        items.append(describe(item))

    fixed_review = []
    for fixed_item in FIXED:
        direct = common.get_json(
            f"{common.ORKG_BASE}/api/predicates/{fixed_item['id']}",
            headers=common.api_headers(token),
        )
        params = urlencode({
            "q": fixed_item["label"],
            "exact": "true",
            "page": 0,
            "size": 100,
        })
        status, response_headers, body = common.request_bytes(
            f"{common.ORKG_BASE}/api/predicates?{params}",
            headers=common.api_headers(token),
        )
        matches = []
        diagnostic = None
        if status == 200:
            try:
                payload = json.loads(body.decode("utf-8"))
                matches = [
                    describe(item)
                    for item in common.page_content(payload, f"Exact predicate lookup for {fixed_item['label']!r}")
                    if item.get("label") == fixed_item["label"]
                ]
            except (UnicodeDecodeError, json.JSONDecodeError):
                diagnostic = "invalid_json"
        else:
            diagnostic = f"HTTP_{status}"
            if body:
                try:
                    parsed = json.loads(body.decode("utf-8"))
                    if isinstance(parsed, dict):
                        diagnostic += ":" + str(parsed.get("message") or parsed.get("detail") or parsed.get("title") or "")[:200]
                except (UnicodeDecodeError, json.JSONDecodeError):
                    diagnostic += f":body_bytes={len(body)}"

        fixed_review.append({
            "expected_id": fixed_item["id"],
            "expected_label": fixed_item["label"],
            "direct_readback": describe(direct),
            "exact_label_lookup_http_status": status,
            "exact_label_matches": matches,
            "lookup_diagnostic": diagnostic,
        })

    print(json.dumps({
        "status": "TARGETED_PREDICATE_REVIEW_COMPLETE",
        "candidates": items,
        "fixed_predicate_review": fixed_review,
        "writes_performed": False,
    }, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.SafeFailure as exc:
        print(f"TARGETED_PREDICATE_REVIEW_STOPPED: {exc}", file=sys.stderr)
        raise SystemExit(1)
