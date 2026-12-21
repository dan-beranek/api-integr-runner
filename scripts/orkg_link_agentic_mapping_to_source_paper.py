#!/usr/bin/env python3
"""Link the Agentic ER architecture mapping to the paper whose architecture it formalizes."""
from __future__ import annotations
import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import ensure_edge, get_all_statements

MAPPING = "R2001010"
MAPPING_LABEL = "DIO/ODI-Informed Agentic Entity Resolution: Commit-Boundary Architecture Mapping"
SOURCE_PAPER = "R2001008"
SOURCE_PAPER_LABEL = "Constraining the Commit Boundary: A DIO/ODI-Informed Authorization Guardrail for Agentic Entity Resolution"

PREDICATE_LABEL = "formalizes architecture specified in"
PREDICATE_DEFINITION = (
    "Relates a derived mapping or formal model (the subject) to the source work "
    "(the object) whose specified conceptual structure or architecture it "
    "formalizes. The relation is directional and does not assert that the source "
    "work itself is a formal ontology or that the derived mapping is an implementation."
)

def find_predicates(token: str) -> list[dict]:
    params = urlencode({"q": PREDICATE_LABEL, "exact": "true", "page": 0, "size": 100})
    payload = common.get_json(
        f"{common.ORKG_BASE}/api/predicates?{params}",
        headers=common.api_headers(token),
    )
    return [
        item for item in common.page_content(payload, "ORKG predicate lookup")
        if item.get("label") == PREDICATE_LABEL
    ]

def main() -> int:
    write_started = False
    try:
        token = common.obtain_token()
        user = common.get_json(
            f"{common.ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        common.verify_entity(
            token, "resources", MAPPING, MAPPING_LABEL,
            expected_class="CreativeWork",
        )
        common.verify_entity(
            token, "resources", SOURCE_PAPER, SOURCE_PAPER_LABEL,
            expected_class="Paper",
        )

        mapping_before = get_all_statements(token, subject_id=MAPPING)
        before_ids = {
            row.get("id") for row in mapping_before if row.get("id")
        }

        matches = find_predicates(token)
        if len(matches) > 1:
            raise common.SafeFailure(
                "Multiple exact predicates have the label 'formalizes architecture specified in'."
            )

        if matches:
            predicate_id = matches[0].get("id")
            predicate_created = False
        else:
            write_started = True
            predicate_id = common.post_entity(
                token,
                "predicates",
                {"label": PREDICATE_LABEL},
                "P",
                "Create the formalizes architecture specified in predicate",
            )
            predicate_created = True

        if not isinstance(predicate_id, str) or not predicate_id.startswith("P"):
            raise common.SafeFailure("The custom predicate ID could not be verified.")
        predicate_record = common.get_json(
            f"{common.ORKG_BASE}/api/predicates/{predicate_id}",
            headers=common.api_headers(token),
        )
        if predicate_record.get("id") != predicate_id or predicate_record.get("label") != PREDICATE_LABEL:
            raise common.SafeFailure("The custom predicate failed read-back verification.")

        write_started = True
        edge = ensure_edge(
            token,
            MAPPING,
            predicate_id,
            SOURCE_PAPER,
            "The derived Agentic ER architecture mapping formalizes the architecture specified in the source paper",
        )

        matches_after = [
            row for row in get_all_statements(
                token, subject_id=MAPPING, predicate_id=predicate_id
            )
            if (row.get("object") or {}).get("id") == SOURCE_PAPER
        ]
        if len(matches_after) != 1:
            raise common.SafeFailure("The mapping-to-source-paper relation did not verify uniquely.")

        mapping_after = get_all_statements(token, subject_id=MAPPING)
        after_ids = {row.get("id") for row in mapping_after if row.get("id")}
        if not before_ids.issubset(after_ids):
            raise common.SafeFailure("An existing Agentic ER mapping statement was lost.")

        print("ORKG_AGENTIC_MAPPING_SOURCE_RELATION_RESULT: SUCCESS")
        print(json.dumps({
            "predicate": {
                "id": predicate_id,
                "label": PREDICATE_LABEL,
                "definition_documented_in_source": PREDICATE_DEFINITION,
                "created": predicate_created,
            },
            "edge": edge,
            "existing_mapping_statements_preserved": len(before_ids),
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_AGENTIC_MAPPING_SOURCE_RELATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact predicate and statement state before any retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(
            f"ORKG_AGENTIC_MAPPING_SOURCE_RELATION_RESULT: FAILED — unexpected {type(exc).__name__}; details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact predicate and statement state before any retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Express the exact source relation documented in the Agentic ER mapping metadata without replacing the existing related-to edge.
