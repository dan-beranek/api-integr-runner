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

DIMENSIONS = [
    {
        "label": "Visibility pathway / mechanism",
        "search_terms": ["visibility pathway", "visibility mechanism", "pathway", "mechanism"],
    },
    {
        "label": "Entity resolution and reference integrity",
        "search_terms": ["entity resolution", "reference integrity", "entity matching", "referential continuity"],
    },
    {
        "label": "Temporal, relational and contextual continuity",
        "search_terms": ["temporal continuity", "relational continuity", "contextual continuity", "contextual adequacy"],
    },
    {
        "label": "Reconstruction-failure coverage and diagnosis",
        "search_terms": ["reconstruction failure", "failure mode", "failure diagnosis", "diagnostic coverage"],
    },
    {
        "label": "Measurement approach and evidence maturity",
        "search_terms": ["measurement approach", "measurement methodology", "evidence maturity", "measurement validity"],
    },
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

    reviewed_existing = []
    for predicate_id in ["P197089"]:
        reviewed_existing.append(common.get_json(
            f"{common.ORKG_BASE}/api/predicates/{predicate_id}",
            headers=auth_headers(token),
        ))

    candidates = []
    for dimension in DIMENSIONS:
        label = dimension["label"]
        exact_matches = fetch_predicates(token, label, exact=True)
        candidate_by_id: dict[str, dict] = {}
        matched_terms: dict[str, list[str]] = {}
        for term in dimension["search_terms"]:
            for item in fetch_predicates(token, term, exact=False):
                predicate_id = item.get("id")
                if not predicate_id:
                    continue
                candidate_by_id[predicate_id] = item
                matched_terms.setdefault(predicate_id, []).append(term)

        candidates.append({
            "proposed_label": label,
            "search_terms": dimension["search_terms"],
            "exact_matches": [
                {"id": item.get("id"), "label": item.get("label"),
                 "description": item.get("description")}
                for item in exact_matches
            ],
            "similar_candidates": [
                {"id": item.get("id"), "label": item.get("label"),
                 "description": item.get("description"),
                 "matched_search_terms": matched_terms.get(item.get("id"), [])}
                for item in sorted(
                    candidate_by_id.values(),
                    key=lambda value: (str(value.get("label") or "").casefold(), value.get("id") or "")
                )
            ][:50],
            "decision": (
                "EXACT_MATCH_REVIEW_REQUIRED" if exact_matches
                else "SEMANTIC_REVIEW_REQUIRED" if candidate_by_id
                else "NO_MATCH_RETURNED"
            ),
        })

    targeted_review_ids = [
        "P142007", "P142012", "P166006", "P180063",
        "P188051", "P200758", "P203094", "P203104",
    ]
    targeted_review = []
    for predicate_id in targeted_review_ids:
        predicate = common.get_json(
            f"{common.ORKG_BASE}/api/predicates/{predicate_id}",
            headers=auth_headers(token),
        )
        targeted_review.append({
            "id": predicate.get("id"),
            "label": predicate.get("label"),
            "description": predicate.get("description"),
            "uri": predicate.get("uri"),
            "classes": predicate.get("classes"),
            "modifiable": predicate.get("modifiable"),
        })

    print(json.dumps({
        "status": "PREDICATE_PREFLIGHT_COMPLETE",
        "comparison_id": COMPARISON_ID,
        "comparison_title": comparison.get("title"),
        "comparison_published": comparison.get("published"),
        "existing_dimension_predicates": existing,
        "existing_dimension_count": len(existing),
        "reviewed_generic_predicates": reviewed_existing,
        "proposed_dimension_count": len(DIMENSIONS),
        "proposed_dimension_predicate_candidates": candidates,
        "targeted_review_candidates": targeted_review,
        "writes_performed": False,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.SafeFailure as exc:
        print(f"PREDICATE_PREFLIGHT_STOPPED: {exc}")
        raise SystemExit(1)
# Read-only final preflight refresh authorized 2026-12-21; no runtime behavior change.
