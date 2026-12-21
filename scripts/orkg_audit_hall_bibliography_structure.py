#!/usr/bin/env python3
"""Read-only ORKG audit of Hall chapter, edited-volume, author and editor structure."""
from __future__ import annotations
import json
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    exact_object_ids,
    get_all_statements,
)

THESIS = "R2005069"
VOLUMES = {
    "R2005083": "Hall (ed.) (1997) — Representation: Cultural Representations and Signifying Practices",
    "R2005085": "Hall & Jefferson (eds.) (2006) — Resistance Through Rituals: Youth Subcultures in Post-war Britain",
}
CHAPTERS = {
    "R2005091": "Hall (1997a) — Introduction",
    "R2005092": "Hall (1997b) — The Work of Representation",
    "R2005093": "Hall (1997c) — The Spectacle of the Other",
}
HALL = "R2000447"
JEFFERSON_ORCID = "https://orcid.org/0009-0003-5482-5593"
PREDICATES = {
    "Cites": "P121000",
    "author": "wikidata:P50",
    "editor_entity": "P37146",
    "editor": "P186080",
    "is_part_of": "P49028",
    "has_part": "P17",
    "description": "P14",
}

def resource(token: str, rid: str) -> dict:
    item = common.get_json(
        f"{common.ORKG_BASE}/api/resources/{rid}",
        headers=common.api_headers(token),
    )
    return {
        "id": item.get("id"),
        "label": item.get("label"),
        "uri": item.get("uri"),
        "classes": item.get("classes"),
    }

def compact(token: str, rows: list[dict]) -> list[dict]:
    result = []
    for row in rows:
        s = row.get("subject") or {}
        p = row.get("predicate") or {}
        o = row.get("object") or {}
        oid = o.get("id")
        obj = o
        if isinstance(oid, str) and oid.startswith("R"):
            try:
                obj = resource(token, oid)
            except common.SafeFailure:
                pass
        result.append({
            "statement_id": row.get("id"),
            "subject_id": s.get("id"),
            "predicate_id": p.get("id"),
            "predicate_label": p.get("label"),
            "object_id": oid,
            "object_label": obj.get("label") if isinstance(obj, dict) else None,
            "object_uri": obj.get("uri") if isinstance(obj, dict) else None,
        })
    return result

def main() -> int:
    try:
        token = common.obtain_token()
        user = common.get_json(
            f"{common.ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        output = {"read_only": True, "thesis": {}, "volumes": {}, "chapters": {}, "people": {}}
        thesis_cites = get_all_statements(token, subject_id=THESIS, predicate_id=PREDICATES["Cites"])
        output["thesis"] = {
            "resource": resource(token, THESIS),
            "cites_statement_count": len(thesis_cites),
            "cites_unique_objects": sorted(exact_object_ids(thesis_cites)),
            "hall_chapters_cited": {
                cid: cid in exact_object_ids(thesis_cites) for cid in CHAPTERS
            },
            "hall_volume_cited": "R2005083" in exact_object_ids(thesis_cites),
        }

        for rid, label in VOLUMES.items():
            output["volumes"][rid] = {
                "resource": resource(token, rid),
                "outgoing": compact(token, get_all_statements(token, subject_id=rid)),
                "incoming": compact(token, common.get_statements(token, object_id=rid)),
            }

        for rid, label in CHAPTERS.items():
            output["chapters"][rid] = {
                "resource": resource(token, rid),
                "outgoing": compact(token, get_all_statements(token, subject_id=rid)),
                "incoming": compact(token, common.get_statements(token, object_id=rid)),
            }

        output["people"]["hall"] = resource(token, HALL)
        matches = common.find_resources_by_uri(token, JEFFERSON_ORCID)
        output["people"]["tony_jefferson_orcid_matches"] = [
            {"id": item.get("id"), "label": item.get("label"), "uri": item.get("uri"), "classes": item.get("classes")}
            for item in matches
        ]

        print("ORKG_HALL_BIBLIOGRAPHY_AUDIT: SUCCESS")
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_HALL_BIBLIOGRAPHY_AUDIT: FAILED — {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ORKG_HALL_BIBLIOGRAPHY_AUDIT: FAILED — unexpected {type(exc).__name__}; details omitted.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_READ_ONLY] Inspect Hall chapters, edited volumes, author/editor predicates and thesis citation replacement; no writes.
