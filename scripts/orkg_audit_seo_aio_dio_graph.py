#!/usr/bin/env python3
"""Read-only inventory of ORKG nodes and relations around SEO/AIO/DIO."""
from __future__ import annotations
import json
from urllib.parse import urlencode
import orkg_publish_manifest_dataset as common

RESOURCE_IDS = {
    "source_paper": "R2000437",
    "seo_concept": "R2004566",
    "aio_concept": "R2004567",
    "dio_concept": "R2000483",
    "seo_profile": "R2004568",
    "aio_profile": "R2004569",
    "dio_profile": "R2004570",
    "comparison": "R2004571",
    "dio_framework": "R2000441",
    "manifest": "R2000442",
    "odi_concept": "R2001034",
    "minimum_viable_dio": "R2000484",
    "entity_resolution_anomaly": "R2000525",
    "semantic_coherence_failure": "R2000528",
    "entity_dimension": "R2000487",
}
RESOURCE_SEARCHES = [
    "Generative Engine Optimization", "Answer Engine Optimization",
    "GEO", "AEO", "AI Optimization", "Search Engine Optimization",
    "Digital visibility optimization", "Digital Identity Optimization",
]
CLASS_SEARCHES = ["Concept", "Framework", "Approach", "Optimization"]
PREDICATE_SEARCHES = [
    "related to", "broader", "narrower", "is a", "has type", "type",
    "described in", "is described by", "source", "introduces",
    "approach", "Optimization objective", "part of", "includes",
]

def lookup(endpoint: str, label: str, exact: bool) -> list[dict]:
    q = urlencode({"q": label, "exact": str(exact).lower(), "page": 0, "size": 100})
    data = common.get_json(f"{common.ORKG_BASE}/api/{endpoint}?{q}", headers=common.api_headers(TOKEN))
    return common.page_content(data, f"{endpoint} search")

def summarize_statement(s: dict) -> dict:
    def node(key):
        n = s.get(key) or {}
        return {"id": n.get("id"), "label": n.get("label"), "_class": n.get("_class")}
    return {"id": s.get("id"), "subject": node("subject"), "predicate": node("predicate"), "object": node("object")}

def main():
    global TOKEN
    TOKEN = common.obtain_token()
    result = {"status": "READ_ONLY_AUDIT", "resources": {}, "term_searches": {},
              "classes": {}, "predicates": {}, "relevant_statements": []}
    tracked = set(RESOURCE_IDS.values())
    for name, rid in RESOURCE_IDS.items():
        data = common.get_json(f"{common.ORKG_BASE}/api/resources/{rid}", headers=common.api_headers(TOKEN))
        result["resources"][name] = {
            "id": data.get("id"), "label": data.get("label"), "uri": data.get("uri"),
            "classes": data.get("classes"), "extraction_method": data.get("extraction_method"),
        }
    for term in RESOURCE_SEARCHES:
        items = lookup("resources", term, False)
        result["term_searches"][term] = [
            {"id": x.get("id"), "label": x.get("label"), "uri": x.get("uri"), "classes": x.get("classes")}
            for x in items[:20]
        ]
        for x in items:
            if x.get("id"):
                tracked.add(x["id"])
    for label in CLASS_SEARCHES:
        items = lookup("classes", label, False)
        result["classes"][label] = [
            {"id": x.get("id"), "label": x.get("label"), "uri": x.get("uri")}
            for x in items[:30]
        ]
    for label in PREDICATE_SEARCHES:
        items = lookup("predicates", label, False)
        result["predicates"][label] = [
            {"id": x.get("id"), "label": x.get("label")}
            for x in items[:30]
        ]
    # Read outgoing and incoming statements for all named nodes. Deduplicate by statement ID.
    statements = {}
    for rid in sorted(tracked):
        for params in ({"subject_id": rid}, {"object_id": rid}):
            q = urlencode({"page": 0, "size": 100, **params})
            data = common.get_json(f"{common.ORKG_BASE}/api/statements?{q}", headers=common.api_headers(TOKEN))
            for s in common.page_content(data, "statement search"):
                sid = s.get("id")
                if sid:
                    statements[sid] = s
    result["relevant_statements"] = [summarize_statement(s) for s in sorted(statements.values(), key=lambda x: x.get("id",""))]
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.SafeFailure as exc:
        print(f"ORKG graph audit failed safely: {exc}")
        raise SystemExit(1)
