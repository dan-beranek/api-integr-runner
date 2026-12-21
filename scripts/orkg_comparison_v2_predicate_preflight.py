#!/usr/bin/env python3
"""Read-only ORKG predicate preflight for Comparison v2.

The script inspects the existing Comparison head and searches for exact or
potentially equivalent predicates for the five proposed additional dimensions.
It never creates or updates predicates or comparison contents.
"""
from __future__ import annotations

import json
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

COMPARISON_ID = "R2004571"
COMPARISON_MEDIA = "application/vnd.orkg.comparison.v3+json"
PAPER_MEDIA = "application/vnd.orkg.paper.v2+json"

NEW_DIMENSIONS = [
    "Visibility pathway / mechanism",
    "Entity resolution and reference integrity",
    "Temporal, relational and contextual continuity",
    "Reconstruction-failure coverage and diagnosis",
    "Measurement approach and evidence maturity",
]


def auth_headers(token: str, accept: str = "application/json") -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "Accept": accept}


def fetch_predicates(token: str, query: str, *, exact: bool) -> list[dict]:
    params = {"q": query, "page": 0, "size": 100}
    if exact:
        params["exact"] = "true"
    url = f"{common.ORKG_BASE}/api/predicates?{urlencode(params)}"
    response = common.get_json(url, headers=auth_headers(token))
    return common.page_content(response, "ORKG predicate lookup")


def main() -> int:
    token = common.obtain_token()
    comparison = common.get_json(
        f"{common.ORKG_BASE}/api/comparisons/{COMPARISON_ID}",
        headers=auth_headers(token, COMPARISON_MEDIA),
    )
    contents = common.get_json(
        f"{common.ORKG_BASE}/api/comparisons/{COMPARISON_ID}/contents",
        headers=auth_headers(token, COMPARISON_MEDIA),
    )
    selected_paths = contents.get("selected_paths") or []
    existing = []
    for path in selected_paths:
        predicate_id = path.get("id") if isinstance(path, dict) else None
        if not predicate_id:
            continue
        predicate = common.get_json(
            f"{common.ORKG_BASE}/api/predicates/{predicate_id}",
            headers=auth_headers(token),
        )
        existing.append({
            "id": predicate.get("id"),
            "label": predicate.get("label"),
            "description": predicate.get("description"),
        })

    candidates = []
    for label in NEW_DIMENSIONS:
        exact_matches = fetch_predicates(token, label, exact=True)
        broad_matches = fetch_predicates(token, label, exact=False)
        candidates.append({
            "proposed_label": label,
            "exact_matches": [
                {"id": item.get("id"), "label": item.get("label"),
                 "description": item.get("description")}
                for item in exact_matches
            ],
            "similar_candidates": [
                {"id": item.get("id"), "label": item.get("label"),
                 "description": item.get("description")}
                for item in broad_matches
                if isinstance(item.get("label"), str)
            ][:20],
            "decision": (
                "EXACT_MATCH_REVIEW_REQUIRED" if exact_matches
                else "SEMANTIC_REVIEW_REQUIRED" if broad_matches
                else "NO_MATCH_RETURNED"
            ),
        })

    print(json.dumps({
        "status": "PREDICATE_PREFLIGHT_COMPLETE",
        "comparison_id": COMPARISON_ID,
        "comparison_title": comparison.get("title"),
        "comparison_published": comparison.get("published"),
        "existing_dimension_predicates": existing,
        "existing_dimension_count": len(existing),
        "proposed_dimension_count": len(NEW_DIMENSIONS),
        "proposed_dimension_predicate_candidates": candidates,
        "writes_performed": False,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.SafeFailure as exc:
        print(f"PREDICATE_PREFLIGHT_STOPPED: {exc}")
        raise SystemExit(1)
