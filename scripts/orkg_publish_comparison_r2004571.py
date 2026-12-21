#!/usr/bin/env python3
"""Guarded publication of ORKG Comparison R2004571.

Default operation is preflight. Publication requires both --operation publish
and the exact confirmation string. The script never retries a POST.
"""
from __future__ import annotations

import argparse
import json
import sys

import orkg_publish_manifest_dataset as common
import orkg_publish_seo_aio_dio_comparison as draft

COMPARISON_ID = "R2004571"
EXPECTED_SOURCES = ["R2004568", "R2004569", "R2004570"]
CONFIRMATION = "PUBLISH-R2004571-ASSIGN-DOI"
PUBLISH_URL = f"{common.ORKG_BASE}/api/comparisons/{COMPARISON_ID}/publish"

AUTHOR = {
    "id": draft.AUTHOR_ID,
    "name": draft.AUTHOR_NAME,
    "identifiers": {"orcid": [draft.AUTHOR_ORCID]},
    "homepage": draft.AUTHOR_HOMEPAGE,
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise common.SafeFailure(message)


def fetch_comparison(token: str) -> dict:
    return common.get_json(
        f"{common.ORKG_BASE}/api/comparisons/{COMPARISON_ID}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": draft.COMPARISON_MEDIA,
        },
    )


def validate_draft(token: str) -> dict:
    comparison = fetch_comparison(token)
    require(comparison.get("id") == COMPARISON_ID, "Comparison ID mismatch.")
    require(
        comparison.get("title") == draft.COMPARISON_TITLE,
        "Comparison title differs from the approved release metadata.",
    )
    require(
        comparison.get("description") == draft.COMPARISON_DESCRIPTION,
        "Comparison description differs from the approved release metadata.",
    )
    require(
        comparison.get("published") is False,
        "Comparison is not an unpublished draft; refusing publication.",
    )
    versions = comparison.get("versions") or {}
    require(
        not versions.get("published"),
        "Comparison already has published versions; refusing publication.",
    )
    identifiers = comparison.get("identifiers") or {}
    require(
        not identifiers.get("doi"),
        "Comparison already has a DOI; refusing to assign another.",
    )

    sources = [
        item.get("id")
        for item in (comparison.get("sources") or [])
        if isinstance(item, dict)
    ]
    require(
        sources == EXPECTED_SOURCES,
        f"Comparison sources differ from the approved profiles: {sources!r}",
    )

    authors = comparison.get("authors") or []
    require(len(authors) == 1, "Comparison must have exactly one author.")
    current_author = authors[0]
    require(
        current_author.get("id") == AUTHOR["id"]
        and current_author.get("name") == AUTHOR["name"]
        and (current_author.get("identifiers") or {}).get("orcid") == AUTHOR["identifiers"]["orcid"]
        and current_author.get("homepage") == AUTHOR["homepage"],
        "Comparison author metadata differs from the approved author identity.",
    )

    contents = common.get_json(
        f"{common.ORKG_BASE}/api/comparisons/{COMPARISON_ID}/contents",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": draft.COMPARISON_MEDIA,
        },
    )
    selected = contents.get("selected_paths") or []
    require(
        len(selected) == len(draft.DIMENSION_ORDER),
        "Comparison does not contain exactly the ten approved dimensions.",
    )
    predicate_ids = {
        dimension: item.get("id")
        for dimension, item in zip(draft.DIMENSION_ORDER, selected)
    }
    require(
        all(isinstance(value, str) and value for value in predicate_ids.values()),
        "Comparison has an invalid dimension mapping.",
    )
    table = draft.verify_comparison(
        token, COMPARISON_ID, EXPECTED_SOURCES, predicate_ids
    )
    require(table.get("published") is False, "Read-back no longer identifies an unpublished draft.")

    return {
        "comparison_id": COMPARISON_ID,
        "title": draft.COMPARISON_TITLE,
        "published": False,
        "source_ids": sources,
        "dimensions": len(selected),
        "populated_value_keys": len(table.get("table_value_keys") or []),
        "author": AUTHOR,
        "doi_assignment_requested": True,
    }


def publish(token: str) -> dict:
    payload = {
        "subject": draft.COMPARISON_TITLE,
        "description": draft.COMPARISON_DESCRIPTION,
        "authors": [AUTHOR],
        "assign_doi": True,
    }
    status, headers, body = common.request_bytes(
        PUBLISH_URL,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "Content-Type": "application/json;charset=UTF-8",
        },
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )
    if status != 201:
        # A POST may have reached the server even if the response is ambiguous.
        # Never retry automatically; inspect the exact Comparison state first.
        raise common.SafeFailure(
            f"Publish endpoint returned HTTP {status}. No retry was attempted; "
            "inspect Comparison R2004571 directly before taking further action."
        )

    published = fetch_comparison(token)
    require(
        published.get("id") == COMPARISON_ID and published.get("published") is True,
        "Publish returned 201, but the Comparison read-back is not confirmed as published. Do not retry.",
    )
    dois = (published.get("identifiers") or {}).get("doi") or []
    require(
        bool(dois),
        "Comparison is published, but no DOI is visible in the read-back yet. Do not retry the publish request.",
    )
    return {
        "status": "PUBLISHED_AND_VERIFIED",
        "comparison_id": COMPARISON_ID,
        "url": f"https://orkg.org/resource/{COMPARISON_ID}",
        "published": True,
        "doi": dois[0],
        "response_location": headers.get("Location") if hasattr(headers, "get") else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--operation", choices=("preflight", "publish"), default="preflight")
    parser.add_argument("--confirmation", default="")
    args = parser.parse_args()

    token = common.obtain_token()
    preflight = validate_draft(token)
    if args.operation == "preflight":
        print(json.dumps({
            "status": "PREFLIGHT_PASSED_NO_WRITES",
            "writes_performed": False,
            **preflight,
        }, ensure_ascii=False, indent=2))
        return 0

    require(
        args.confirmation == CONFIRMATION,
        "Publication requires the exact confirmation string PUBLISH-R2004571-ASSIGN-DOI.",
    )
    result = publish(token)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (common.SafeFailure, draft.SafeFailure) as error:
        print(f"ORKG Comparison publication stopped safely: {error}")
        raise SystemExit(1)
