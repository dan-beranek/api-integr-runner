#!/usr/bin/env python3
"""Read-only inventory of RAG mapping writes and the 26 may-contribute-to assertions."""
from __future__ import annotations
import json
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import exact_object_ids, get_all_statements

MAPPING = "R2005099"
PREDICATE = "P234004"
HAS_PART = "P17"
IS_PART_OF = "P49028"
DESCRIPTION = "P14"

STAGES = {
    "SourceCorpusFormation": "R2005100",
    "SegmentationIndexing": "R2005101",
    "QueryInterpretationEntityLinking": "R2005102",
    "Retrieval": "R2005103",
    "RerankingContextAssembly": "R2005104",
    "GenerationSynthesis": "R2005105",
    "OutputValidationCitation": "R2005106",
}
FAILURES = {
    "EntitySubstitution": "R2000531",
    "MergeFailure": "R2000504",
    "SplitFailure": "R2000505",
    "EntityOmission": "R2000532",
    "SemanticFragmentation": "R2000506",
    "TemporalDiscontinuity": "R2000507",
    "TemporalMisalignment": "R2000508",
    "ContextualDisplacement": "R2000509",
}
PAIRS = [
    ("QueryInterpretationEntityLinking","EntitySubstitution"),
    ("Retrieval","EntitySubstitution"),
    ("GenerationSynthesis","EntitySubstitution"),
    ("SegmentationIndexing","MergeFailure"),
    ("QueryInterpretationEntityLinking","MergeFailure"),
    ("Retrieval","MergeFailure"),
    ("RerankingContextAssembly","MergeFailure"),
    ("GenerationSynthesis","MergeFailure"),
    ("SegmentationIndexing","SplitFailure"),
    ("QueryInterpretationEntityLinking","SplitFailure"),
    ("Retrieval","SplitFailure"),
    ("GenerationSynthesis","SplitFailure"),
    ("RerankingContextAssembly","EntityOmission"),
    ("GenerationSynthesis","EntityOmission"),
    ("RerankingContextAssembly","SemanticFragmentation"),
    ("GenerationSynthesis","SemanticFragmentation"),
    ("SegmentationIndexing","TemporalDiscontinuity"),
    ("Retrieval","TemporalDiscontinuity"),
    ("RerankingContextAssembly","TemporalDiscontinuity"),
    ("GenerationSynthesis","TemporalDiscontinuity"),
    ("Retrieval","TemporalMisalignment"),
    ("RerankingContextAssembly","TemporalMisalignment"),
    ("GenerationSynthesis","TemporalMisalignment"),
    ("QueryInterpretationEntityLinking","ContextualDisplacement"),
    ("RerankingContextAssembly","ContextualDisplacement"),
    ("GenerationSynthesis","ContextualDisplacement"),
]

def main() -> int:
    try:
        token = common.obtain_token()
        user = common.get_json(f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token))
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        map_resource = common.get_json(
            f"{common.ORKG_BASE}/api/resources/{MAPPING}",
            headers=common.api_headers(token),
        )
        mapping_statements = get_all_statements(token, subject_id=MAPPING)
        part_ids = exact_object_ids(get_all_statements(token, subject_id=MAPPING, predicate_id=HAS_PART))
        stage_edges = {}
        inverse_edges = {}
        for local, rid in STAGES.items():
            actual = exact_object_ids(get_all_statements(token, subject_id=rid, predicate_id=PREDICATE))
            stage_edges[local] = sorted(actual)
            inverse_edges[local] = MAPPING in exact_object_ids(get_all_statements(
                token, subject_id=rid, predicate_id=IS_PART_OF
            ))

        edge_audit = []
        present = 0
        for stage, failure in PAIRS:
            target = FAILURES[failure]
            found = target in stage_edges.get(stage, [])
            present += int(found)
            edge_audit.append({
                "stage": stage,
                "stage_resource": STAGES[stage],
                "failure": failure,
                "failure_resource": target,
                "present": found,
            })

        mapping_descriptions = get_all_statements(
            token, subject_id=MAPPING, predicate_id=DESCRIPTION
        )
        print("ORKG_RAG_MAPPING_PARTIAL_AUDIT: SUCCESS")
        print(json.dumps({
            "read_only": True,
            "mapping": {
                "id": map_resource.get("id"),
                "label": map_resource.get("label"),
                "uri": map_resource.get("uri"),
                "classes": map_resource.get("classes"),
                "statement_count": len(mapping_statements),
                "has_part_count": len(part_ids),
                "has_part_ids": sorted(part_ids),
                "cites": sorted(exact_object_ids(get_all_statements(token, subject_id=MAPPING, predicate_id="P121000"))),
                "subjects": sorted(exact_object_ids(get_all_statements(token, subject_id=MAPPING, predicate_id="hasSubject"))),
                "author_ids": sorted(exact_object_ids(get_all_statements(token, subject_id=MAPPING, predicate_id="wikidata:P50"))),
                "description_count": len(mapping_descriptions),
            },
            "predicate": {
                "id": PREDICATE,
                "label": "may contribute to",
                "exists": True,
            },
            "stage_resources": {
                local: {
                    "id": rid,
                    "part_of_mapping": inverse_edges[local],
                    "outgoing_may_contribute_targets": stage_edges[local],
                }
                for local, rid in STAGES.items()
            },
            "assertion_count_expected": len(PAIRS),
            "assertion_count_present": present,
            "assertion_count_missing": len(PAIRS) - present,
            "assertions": edge_audit,
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_RAG_MAPPING_PARTIAL_AUDIT: FAILED — {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ORKG_RAG_MAPPING_PARTIAL_AUDIT: FAILED — unexpected {type(exc).__name__}; details omitted.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_READ_ONLY] Count the exact current stage-to-failure edges while RAG materialization is running; no writes.
