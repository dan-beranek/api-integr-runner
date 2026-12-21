#!/usr/bin/env python3
"""Read-only ORKG discovery for projecting the RAG pipeline mapping."""
from __future__ import annotations
import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

RESOURCE_TERMS = [
    "Source / corpus formation",
    "Segmentation and indexing",
    "Query interpretation and entity linking",
    "Retrieval",
    "Reranking and context assembly",
    "Generation and synthesis",
    "Output validation and citation",
    "Application Mapping: DIO Reconstruction Failure Modes × RAG Pipeline",
]
CLASS_TERMS = ["process", "method", "defined term", "mapping assertion", "creative work"]
PREDICATE_TERMS = ["may contribute to", "contributes to", "may increase risk of"]

def search(endpoint: str, term: str, token: str) -> list[dict]:
    params = urlencode({"q": term, "exact": "false", "page": 0, "size": 50})
    payload = common.get_json(
        f"{common.ORKG_BASE}/api/{endpoint}?{params}",
        headers=common.api_headers(token),
    )
    return common.page_content(payload, f"ORKG {endpoint} lookup")

def main() -> int:
    try:
        token = common.obtain_token()
        user = common.get_json(f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token))
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        resource_results = {}
        for term in RESOURCE_TERMS:
            rows = search("resources", term, token)
            resource_results[term] = [
                {"id":x.get("id"),"label":x.get("label"),"uri":x.get("uri"),"classes":x.get("classes")}
                for x in rows[:20]
            ]

        class_results = {}
        for term in CLASS_TERMS:
            rows = search("classes", term, token)
            class_results[term] = [
                {"id":x.get("id"),"label":x.get("label"),"uri":x.get("uri"),"description":x.get("description")}
                for x in rows[:20]
            ]

        predicate_results = {}
        for term in PREDICATE_TERMS:
            rows = search("predicates", term, token)
            predicate_results[term] = [
                {"id":x.get("id"),"label":x.get("label"),"description":x.get("description")}
                for x in rows[:20]
            ]

        print("ORKG_RAG_PIPELINE_DISCOVERY: SUCCESS")
        print(json.dumps({
            "read_only":True,
            "resources":resource_results,
            "classes":class_results,
            "predicates":predicate_results,
        },ensure_ascii=False,indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_RAG_PIPELINE_DISCOVERY: FAILED — {exc}",file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ORKG_RAG_PIPELINE_DISCOVERY: FAILED — unexpected {type(exc).__name__}; details omitted.",file=sys.stderr)
        return 1

if __name__=="__main__":
    raise SystemExit(main())

# [ORKG_READ_ONLY] Search ORKG resources, classes and predicates for the RAG pipeline application mapping; no writes.
