#!/usr/bin/env python3
"""Read-only inventory of any partial RAG mapping writes; never mutate ORKG."""
from __future__ import annotations
import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import exact_object_ids, get_all_statements

BASE = "https://vocab.danielberanek.cz/mappings/rag-pipeline/#"
MAPPING_URI = "https://vocab.danielberanek.cz/mappings/rag-pipeline/"
MAPPING_LABEL = "Application Mapping: DIO Reconstruction Failure Modes × RAG Pipeline"
STAGES = {
    "SourceCorpusFormation": "Source / corpus formation",
    "SegmentationIndexing": "Segmentation and indexing",
    "QueryInterpretationEntityLinking": "Query interpretation and entity linking",
    "Retrieval": "Retrieval",
    "RerankingContextAssembly": "Reranking and context assembly",
    "GenerationSynthesis": "Generation and synthesis",
    "OutputValidationCitation": "Output validation and citation",
}
PREDICATE_LABEL = "may contribute to"

def search_resource(token: str, label: str) -> list[dict]:
    params = urlencode({"q": label, "exact": "true", "page": 0, "size": 100})
    payload = common.get_json(
        f"{common.ORKG_BASE}/api/resources?{params}",
        headers=common.api_headers(token),
    )
    return [
        item for item in common.page_content(payload, "ORKG exact resource search")
        if item.get("label") == label
    ]

def search_predicate(token: str) -> list[dict]:
    params = urlencode({"q": PREDICATE_LABEL, "exact": "true", "page": 0, "size": 100})
    payload = common.get_json(
        f"{common.ORKG_BASE}/api/predicates?{params}",
        headers=common.api_headers(token),
    )
    return [
        item for item in common.page_content(payload, "ORKG exact predicate search")
        if item.get("label") == PREDICATE_LABEL
    ]

def main() -> int:
    try:
        token = common.obtain_token()
        user = common.get_json(f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token))
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        labels = {MAPPING_LABEL: MAPPING_URI}
        for local_id, label in STAGES.items():
            labels[label] = BASE + local_id

        resources = {}
        for label, uri in labels.items():
            matches = search_resource(token, label)
            resources[label] = [
                {
                    "id": item.get("id"),
                    "label": item.get("label"),
                    "uri": item.get("uri"),
                    "classes": item.get("classes"),
                    "uri_matches_expected": item.get("uri") == uri,
                }
                for item in matches
            ]

        predicates = search_predicate(token)
        predicate_info = [
            {"id": p.get("id"), "label": p.get("label"), "description": p.get("description")}
            for p in predicates
        ]

        mapping = next(
            (items[0] for label, items in resources.items() if label == MAPPING_LABEL and items),
            None,
        )
        statement_summary = None
        if mapping:
            mid = mapping["id"]
            statements = get_all_statements(token, subject_id=mid)
            statement_summary = {
                "statement_count": len(statements),
                "has_part": sorted(exact_object_ids(get_all_statements(token, subject_id=mid, predicate_id="P17"))),
                "cites": sorted(exact_object_ids(get_all_statements(token, subject_id=mid, predicate_id="P121000"))),
                "subjects": sorted(exact_object_ids(get_all_statements(token, subject_id=mid, predicate_id="hasSubject"))),
            }

        print("ORKG_RAG_PARTIAL_STATE_AUDIT: SUCCESS")
        print(json.dumps({
            "read_only": True,
            "resources": resources,
            "may_contribute_to_predicates": predicate_info,
            "mapping_statements": statement_summary,
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_RAG_PARTIAL_STATE_AUDIT: FAILED — {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ORKG_RAG_PARTIAL_STATE_AUDIT: FAILED — unexpected {type(exc).__name__}; details omitted.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_READ_ONLY] Inspect exact RAG mapping/stage resource identities and any mapping statements; do not write.
