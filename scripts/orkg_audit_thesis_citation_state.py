#!/usr/bin/env python3
"""Read-only exact state audit for thesis citations and lineage protection."""
from __future__ import annotations
import json
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import exact_object_ids, get_all_statements

THESIS = "R2005069"
CONTRIBUTION = "R2005070"
DIO_PAPER = "R2000437"

def brief(rows):
    out=[]
    for row in rows:
        obj=row.get("object") or {}
        rid=obj.get("id")
        label=obj.get("label")
        if isinstance(rid,str) and rid.startswith("R"):
            try:
                res=common.get_json(
                    f"{common.ORKG_BASE}/api/resources/{rid}",
                    headers=common.api_headers(token_cache[0]),
                )
                label=res.get("label") or label
                uri=res.get("uri")
            except Exception:
                uri=None
        else:
            uri=None
        out.append({
            "statement_id":row.get("id"),
            "object_id":rid,
            "object_label":label,
            "object_uri":uri,
        })
    return out

token_cache=[""]
def main() -> int:
    try:
        token=common.obtain_token()
        token_cache[0]=token
        user=common.get_json(f"{common.ORKG_BASE}/api/user",headers=common.api_headers(token))
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        thesis_cites=get_all_statements(token,subject_id=THESIS,predicate_id="P121000")
        thesis_parts=get_all_statements(token,subject_id=THESIS,predicate_id="P31")
        contribution_precursors=get_all_statements(token,subject_id=CONTRIBUTION,predicate_id="P234001")
        dio_cites=get_all_statements(token,subject_id=DIO_PAPER,predicate_id="P121000")
        dio_parts=get_all_statements(token,subject_id=DIO_PAPER,predicate_id="P31")

        print("ORKG_THESIS_CITATION_STATE_AUDIT: SUCCESS")
        print(json.dumps({
            "read_only":True,
            "thesis_cites_count_statements":len(thesis_cites),
            "thesis_cites_unique_objects":len(exact_object_ids(thesis_cites)),
            "thesis_cites":brief(thesis_cites),
            "thesis_contributions":brief(thesis_parts),
            "contribution_precursors":brief(contribution_precursors),
            "dio_paper_cites_statement_count":len(dio_cites),
            "dio_paper_cites_unique_objects":len(exact_object_ids(dio_cites)),
            "dio_paper_contributions_statement_count":len(dio_parts),
            "dio_paper_contributions_unique_objects":len(exact_object_ids(dio_parts)),
        },ensure_ascii=False,indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_THESIS_CITATION_STATE_AUDIT: FAILED — {exc}",file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ORKG_THESIS_CITATION_STATE_AUDIT: FAILED — unexpected {type(exc).__name__}; details omitted.",file=sys.stderr)
        return 1

if __name__=="__main__":
    raise SystemExit(main())

# [ORKG_READ_ONLY] Audit exact thesis citation objects and protected lineage totals; no writes.
