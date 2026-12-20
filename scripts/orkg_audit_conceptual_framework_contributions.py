#!/usr/bin/env python3
"""Read-only live audit of a Paper's ORKG Contribution resources and reading edges."""
from __future__ import annotations

import json
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

ORKG_BASE = common.ORKG_BASE
PAPER_ID = "R2000437"
PAPER_TITLE = (
    "Digital Identity Optimization (DIO): A Conceptual Framework for "
    "Entity-Based Visibility in the Age of AI-Mediated Search"
)
PAPER_CONTRIBUTION_PREDICATE = "P31"
READING_PREDICATE = "P234000"
READING_RESOURCES = ["R2005015", "R2005016", "R2005017", "R2005018"]


def all_statements(token: str, **filters: str) -> list[dict]:
    found: list[dict] = []
    page = 0
    while True:
        params = {"page": page, "size": 100, **filters}
        payload = common.get_json(
            f"{ORKG_BASE}/api/statements?{urlencode(params)}",
            headers=common.api_headers(token),
        )
        items = common.page_content(payload, "ORKG statement lookup")
        found.extend(items)
        total_pages = payload.get("totalPages")
        if total_pages is None:
            page_obj = payload.get("page") or payload.get("pageable") or {}
            total_pages = page_obj.get("totalPages") if isinstance(page_obj, dict) else None
        if total_pages is None:
            if len(items) < 100:
                break
        elif page + 1 >= int(total_pages):
            break
        page += 1
        if page > 1000:
            raise common.SafeFailure("Statement pagination safety limit exceeded.")
    return found


def entity_detail(token: str, entity_id: str) -> dict:
    if entity_id.startswith("L"):
        return common.get_json(
            f"{ORKG_BASE}/api/literals/{entity_id}",
            headers=common.api_headers(token),
        )
    return common.get_json(
        f"{ORKG_BASE}/api/resources/{entity_id}",
        headers=common.api_headers(token),
    )


def thing_brief(token: str, thing: dict) -> dict:
    thing_id = thing.get("id")
    if not thing_id:
        return {"id": None, "label": None, "kind": thing.get("_class")}
    label = thing.get("label")
    detail = {}
    if thing_id.startswith("L"):
        detail = entity_detail(token, thing_id)
        label = detail.get("label")
    return {
        "id": thing_id,
        "label": label,
        "kind": detail.get("_class") or thing.get("_class"),
        "datatype": detail.get("datatype"),
    }


def statement_brief(token: str, row: dict) -> dict:
    subject = row.get("subject") or {}
    predicate = row.get("predicate") or {}
    obj = row.get("object") or {}
    if not isinstance(subject, dict) or not isinstance(predicate, dict) or not isinstance(obj, dict):
        raise common.SafeFailure("Statement response did not contain structured triple fields.")
    object_brief = thing_brief(token, obj)
    return {
        "statement_id": row.get("id"),
        "subject": {"id": subject.get("id"), "label": subject.get("label")},
        "predicate": {"id": predicate.get("id"), "label": predicate.get("label")},
        "object": object_brief,
    }


def main() -> int:
    token = common.obtain_token()
    common.get_json(f"{ORKG_BASE}/api/user", headers=common.api_headers(token))

    paper = common.verify_entity(
        token, "resources", PAPER_ID, PAPER_TITLE, expected_class="Paper"
    )
    paper_contribution_edges = all_statements(
        token, subject_id=PAPER_ID, predicate_id=PAPER_CONTRIBUTION_PREDICATE
    )
    if not paper_contribution_edges:
        raise common.SafeFailure("No Paper -> Contribution (P31) statements were returned.")

    contributions = []
    for edge in paper_contribution_edges:
        contribution = edge.get("object") or {}
        contribution_id = contribution.get("id")
        if not isinstance(contribution_id, str) or not contribution_id.startswith("R"):
            raise common.SafeFailure("Paper's P31 edge has no resource object.")
        resource = common.verify_entity(
            token, "resources", contribution_id,
            contribution.get("label") or "",
            expected_class="Contribution",
        )
        statements = all_statements(token, subject_id=contribution_id)
        contributions.append({
            "id": contribution_id,
            "label": resource.get("label"),
            "classes": resource.get("classes"),
            "statement_count": len(statements),
            "statements": [statement_brief(token, row) for row in statements],
        })

    reading_edges = all_statements(
        token, subject_id=PAPER_ID, predicate_id=READING_PREDICATE
    )
    reading_summary = []
    for edge in reading_edges:
        reading_summary.append(statement_brief(token, edge))

    reading_details = []
    for resource_id in READING_RESOURCES:
        resource = common.verify_entity(
            token, "resources", resource_id,
            # Use canonical labels resolved from Paper edges when available,
            # and from exact resource lookup otherwise.
            (next((r["object"]["label"] for r in reading_summary
                   if r["object"]["id"] == resource_id), None)) or
            common.get_json(
                f"{ORKG_BASE}/api/resources/{resource_id}",
                headers=common.api_headers(token),
            ).get("label", ""),
        )
        edges = all_statements(token, subject_id=resource_id)
        reading_details.append({
            "id": resource_id,
            "label": resource.get("label"),
            "statements": [statement_brief(token, row) for row in edges],
        })

    print("ORKG_CONTRIBUTION_AUDIT_RESULT: SUCCESS")
    print(json.dumps({
        "paper_id": paper.get("id"),
        "paper_title": paper.get("label"),
        "paper_contribution_count": len(contributions),
        "paper_contribution_edges": [
            {
                "statement_id": edge.get("id"),
                "predicate_id": (edge.get("predicate") or {}).get("id"),
                "contribution_id": (edge.get("object") or {}).get("id"),
                "contribution_label": (edge.get("object") or {}).get("label"),
            }
            for edge in paper_contribution_edges
        ],
        "contributions": contributions,
        "recommended_reading_edges_from_paper": reading_summary,
        "recommended_reading_resources": reading_details,
        "comparison_guard": "No writes; R2004571 not queried or modified.",
        "verification": "READ_ONLY_LIVE_API_READ",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.SafeFailure as exc:
        print(f"ORKG_CONTRIBUTION_AUDIT_RESULT: FAILED — {exc}")
        raise SystemExit(1)
    except Exception as exc:
        print(
            "ORKG_CONTRIBUTION_AUDIT_RESULT: FAILED — unexpected "
            f"{type(exc).__name__}; sensitive details omitted."
        )
        raise SystemExit(1)
