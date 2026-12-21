#!/usr/bin/env python3
"""Read-only concept-node preflight for Comparison v2 profile Contributions."""
from __future__ import annotations

import json
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

CONCEPT_CLASS_ID = "C139003"
PROFILES = [
    {"key": "SEO", "label": "Search Engine Optimization (SEO)"},
    {"key": "GEO", "label": "Generative Engine Optimization (GEO)"},
    {"key": "AEO", "label": "Answer Engine Optimization (AEO)"},
    {"key": "AIO", "label": "AI Optimization (AIO)"},
    {"key": "DIO", "label": "Digital Identity Optimization", "expected_id": "R2000483"},
]


def find_exact_resources(token: str, label: str) -> list[dict]:
    params = urlencode({"q": label, "exact": "true", "page": 0, "size": 100})
    data = common.get_json(
        f"{common.ORKG_BASE}/api/resources?{params}",
        headers=common.api_headers(token),
    )
    return [
        item for item in common.page_content(data, f"Resource lookup for {label!r}")
        if item.get("label", "").casefold() == label.casefold()
    ]


def main() -> int:
    token = common.obtain_token()
    results = []
    for profile in PROFILES:
        matches = find_exact_resources(token, profile["label"])
        if len(matches) > 1:
            raise common.SafeFailure(
                f"Multiple exact resources found for concept {profile['key']}; manual identity resolution required."
            )
        if not matches:
            results.append({
                "profile": profile["key"],
                "label": profile["label"],
                "status": "CREATE_REQUIRED_IF_APPROVED",
                "matches": [],
            })
            continue

        item = matches[0]
        classes = item.get("classes") or []
        is_concept = CONCEPT_CLASS_ID in classes
        expected_id = profile.get("expected_id")
        if expected_id and item.get("id") != expected_id:
            raise common.SafeFailure(
                f"{profile['key']} exact concept label resolves to {item.get('id')}, expected {expected_id}."
            )
        if not is_concept:
            raise common.SafeFailure(
                f"{profile['key']} exact label resolves to a non-concept resource {item.get('id')}."
            )
        results.append({
            "profile": profile["key"],
            "label": profile["label"],
            "status": "REUSE_EXISTING_CONCEPT",
            "id": item.get("id"),
            "uri": item.get("uri"),
            "classes": classes,
            "modifiable": item.get("modifiable"),
            "url": f"{common.ORKG_BASE}/resource/{item.get('id')}",
        })

    print(json.dumps({
        "status": "PROFILE_CONCEPT_PREFLIGHT_COMPLETE",
        "concept_class_id": CONCEPT_CLASS_ID,
        "results": results,
        "writes_performed": False,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.SafeFailure as exc:
        print(f"PROFILE_CONCEPT_PREFLIGHT_STOPPED: {exc}")
        raise SystemExit(1)
