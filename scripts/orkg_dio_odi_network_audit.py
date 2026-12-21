#!/usr/bin/env python3
"""Read-only inventory of the DIO/ODI conceptual network in ORKG."""
from __future__ import annotations
import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import get_all_statements

ORKG = common.ORKG_BASE
SUBJECTS = {
    "dio_paper": "R2000437",
    "dio_concept": "R2000483",
    "odi_concept": "R2001034",
    "dio_original_contribution": "R2000440",
    "thesis_contribution": "R2005070",
    "mvdio_concept": "R2000484",
    "semantic_field": "R2000485",
    "entity_resolution_anomaly": "R2000525",
    "entity_resolution_crisis_contribution": "R2001068",
    "reconstruction_problem": "R2001067",
    "mvdio_paper": "R2000482",
    "taxonomy_note": "R2000524",
    "measurement_methodology_paper": "R2003153",
    "agentic_er_mapping": "R2001010",
    "agentic_er_paper": "R2001018",
}
SEARCH_TERMS = [
    "knowledge graph",
    "named entity recognition",
    "entity resolution",
    "semantic web",
    "information retrieval",
    "generative engine optimization",
    "retrieval augmented generation",
    "large language model",
    "digital identity",
    "ontology of digital identity",
    "digital identity reconstruction",
    "semantic field",
    "agentic entity resolution",
    "digital identity reference model",
    "identity representation configuration",
    "ideology",
    "hegemony",
    "discourse",
    "representation",
    "power",
    "nodal point",
    "articulation",
    "signifying practices",
]
MAX_RELATED_STATEMENTS = 30

def resource(token, rid):
    try:
        payload = common.get_json(f"{ORKG}/api/resources/{rid}", headers=common.api_headers(token))
        return {
            "id": payload.get("id"),
            "label": payload.get("label"),
            "uri": payload.get("uri"),
            "classes": payload.get("classes"),
        }
    except common.SafeFailure:
        return {"id": rid, "unresolved": True}

def predicate(token, pid, cache):
    if pid not in cache:
        try:
            p = common.get_json(f"{ORKG}/api/predicates/{pid}", headers=common.api_headers(token))
            cache[pid] = {"id": pid, "label": p.get("label"), "description": p.get("description")}
        except common.SafeFailure:
            cache[pid] = {"id": pid, "label": None}
    return cache[pid]

def brief_statement(token, row, pred_cache, resource_cache):
    s = row.get("subject") or {}
    p = row.get("predicate") or {}
    o = row.get("object") or {}
    sid, pid, oid = s.get("id"), p.get("id"), o.get("id")
    if isinstance(oid, str) and oid.startswith("R") and oid not in resource_cache:
        resource_cache[oid] = resource(token, oid)
    object_record = resource_cache.get(oid, o) if isinstance(oid, str) else o
    return {
        "statement_id": row.get("id"),
        "subject_id": sid,
        "predicate": predicate(token, pid, pred_cache) if pid else {"id": None},
        "object_id": oid,
        "object_label": object_record.get("label") if isinstance(object_record, dict) else None,
        "object_uri": object_record.get("uri") if isinstance(object_record, dict) else None,
        "subject_label": (
            resource_cache.get(sid, {}).get("label")
            if isinstance(sid, str) and sid.startswith("R")
            else s.get("label")
        ),
        "object_value": o.get("label") if not oid else None,
    }

def main():
    token = common.obtain_token()
    user = common.get_json(f"{ORKG}/api/user", headers=common.api_headers(token))
    if not user.get("id"):
        raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

    pred_cache, resource_cache = {}, {}
    output = {"schema": "dio-odi-orkg-network-audit/0.3.0", "read_only": True, "subjects": {}, "concept_searches": {}}

    for key, rid in SUBJECTS.items():
        resource_cache[rid] = resource(token, rid)
        rows = get_all_statements(token, subject_id=rid)
        incoming = common.get_statements(token, object_id=rid)
        output["subjects"][key] = {
            "resource": resource_cache[rid],
            "statements": [brief_statement(token, row, pred_cache, resource_cache) for row in rows],
            "statement_count": len(rows),
            "incoming_statements": [
                brief_statement(token, row, pred_cache, resource_cache)
                for row in incoming
            ],
            "incoming_statement_count": len(incoming),
        }

    # Inspect the cited literature as graph nodes, not as a second flat bibliography.
    paper_rows = get_all_statements(token, subject_id=SUBJECTS["dio_paper"], predicate_id="P121000")
    citation_ids = sorted({
        (row.get("object") or {}).get("id")
        for row in paper_rows
        if isinstance((row.get("object") or {}).get("id"), str)
        and (row.get("object") or {}).get("id").startswith("R")
    })
    output["dio_paper_citations"] = []
    for rid in citation_ids:
        resource_cache.setdefault(rid, resource(token, rid))
        outgoing = get_all_statements(token, subject_id=rid)
        output["dio_paper_citations"].append({
            "resource": resource_cache[rid],
            "outgoing_statements": [
                brief_statement(token, row, pred_cache, resource_cache)
                for row in outgoing[:MAX_RELATED_STATEMENTS]
            ],
            "outgoing_statement_count": len(outgoing),
        })

    for term in SEARCH_TERMS:
        params = urlencode({"q": term, "exact": "false", "page": 0, "size": 50})
        try:
            payload = common.get_json(f"{ORKG}/api/resources?{params}", headers=common.api_headers(token))
            rows = common.page_content(payload, "ORKG conceptual resource search")
            output["concept_searches"][term] = [
                {"id": x.get("id"), "label": x.get("label"), "uri": x.get("uri"), "classes": x.get("classes")}
                for x in rows[:20]
            ]
        except common.SafeFailure as exc:
            output["concept_searches"][term] = {"error": str(exc)}

    print("ORKG_DIO_ODI_NETWORK_AUDIT: SUCCESS")
    print(json.dumps(output, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    try:
        main()
    except common.SafeFailure as exc:
        print(f"ORKG_DIO_ODI_NETWORK_AUDIT: FAILED — {exc}", file=sys.stderr)
        raise SystemExit(1)
