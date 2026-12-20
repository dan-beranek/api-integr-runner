#!/usr/bin/env python3
"""Read-only ORKG preflight for the SEO/AIO/DIO comparison."""
from __future__ import annotations

import json
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

PAPER_ID = "R2000437"
PAPER_TITLE = (
    "Digital Identity Optimization (DIO): A Conceptual Framework for "
    "Entity-Based Visibility in the Age of AI-Mediated Search"
)
DIO_ID = "R2000483"
DIO_URI = "https://vocab.danielberanek.cz/dio-odi/#DIO"
PAPER_MEDIA = "application/vnd.orkg.paper.v2+json"

TERMS = {
    "SEO": ["SEO", "Search Engine Optimization", "Search Engine Optimisation"],
    "AIO": ["AIO", "AI Optimization", "AI Optimisation", "Artificial Intelligence Optimization"],
    "GEO": ["GEO", "Generative Engine Optimization", "Generative Engine Optimisation"],
    "AEO": ["AEO", "Answer Engine Optimization", "Answer Engine Optimisation"],
}

def exact_resources(token: str, label: str) -> list[dict]:
    q = urlencode({"q": label, "exact": "true", "page": 0, "size": 100})
    data = common.get_json(f"{common.ORKG_BASE}/api/resources?{q}", headers=common.api_headers(token))
    return [
        {"id": item.get("id"), "label": item.get("label"), "uri": item.get("uri"), "classes": item.get("classes")}
        for item in common.page_content(data, "Exact resource search")
        if item.get("label", "").casefold() == label.casefold()
    ]

def main() -> int:
    token = common.obtain_token()
    paper = common.get_json(
        f"{common.ORKG_BASE}/api/papers/{PAPER_ID}",
        headers={"Authorization": f"Bearer {token}", "Accept": PAPER_MEDIA},
    )
    if paper.get("id") != PAPER_ID or paper.get("title") != PAPER_TITLE:
        raise common.SafeFailure("Existing source Paper ID/title verification failed.")

    dio = common.verify_entity(
        token, "resources", DIO_ID, "Digital Identity Optimization (DIO)",
        expected_class="C139003",
    )
    if dio.get("uri") != DIO_URI:
        raise common.SafeFailure("Canonical DIO concept URI does not match the approved URI.")

    resource_matches = {}
    for family, labels in TERMS.items():
        resource_matches[family] = {}
        for label in labels:
            resource_matches[family][label] = exact_resources(token, label)

    predicate_ids = ["P33", "P107003", "P142019", "P37596"]
    predicates = {}
    for predicate_id in predicate_ids:
        predicates[predicate_id] = common.get_json(
            f"{common.ORKG_BASE}/api/predicates/{predicate_id}",
            headers=common.api_headers(token),
        )

    result = {
        "status": "READ_ONLY_PREFLIGHT_PASSED",
        "paper": {
            "id": paper.get("id"),
            "title": paper.get("title"),
            "identifiers": paper.get("identifiers"),
            "publication_info": paper.get("publication_info"),
            "modifiable": paper.get("modifiable"),
            "contributions": paper.get("contributions"),
        },
        "canonical_dio": {
            "id": dio.get("id"),
            "label": dio.get("label"),
            "uri": dio.get("uri"),
            "classes": dio.get("classes"),
        },
        "exact_resource_matches": resource_matches,
        "predicate_metadata": {
            pid: {
                "id": p.get("id"),
                "label": p.get("label"),
                "description": p.get("description"),
                "uri": p.get("uri"),
            }
            for pid, p in predicates.items()
        },
        "writes_performed": 0,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.SafeFailure as error:
        print(f"ORKG preflight failed: {error}")
        raise SystemExit(1)
