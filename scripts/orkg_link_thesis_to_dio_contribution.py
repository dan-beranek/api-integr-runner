#!/usr/bin/env python3
"""Connect the 2011 thesis contribution to the original DIO contribution."""
from __future__ import annotations
import json
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    get_all_statements, exact_object_ids, ensure_edge,
)

THESIS = "R2005069"
THESIS_CONTRIBUTION = "R2005070"
DIO_PAPER = "R2000437"
DIO_CONCEPT = "R2000483"
DIO_ORIGINAL_CONTRIBUTION = "R2000440"
P31 = "P31"
PRECURSOR = "P234001"
EXPECTED_DIO_CITES = 16
EXPECTED_DIO_CONTRIBUTIONS = 5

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
            token, "resources", THESIS,
            "Beránek (2011) — Reartikulace konceptů ideologie a hegemonie v rámci mediálních studií",
            expected_class="C42000",
        )
        common.verify_entity(
            token, "resources", THESIS_CONTRIBUTION,
            "Rearticulation of ideology and hegemony in media studies (Beránek, 2011)",
            expected_class="Contribution",
        )
        common.verify_entity(
            token, "resources", DIO_PAPER,
            "Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search",
            expected_class="Paper",
        )
        common.verify_entity(
            token, "resources", DIO_CONCEPT,
            "Digital Identity Optimization",
            expected_class="C139003",
        )
        dio_original = common.get_json(
            f"{common.ORKG_BASE}/api/resources/{DIO_ORIGINAL_CONTRIBUTION}",
            headers=common.api_headers(token),
        )
        if (
            dio_original.get("id") != DIO_ORIGINAL_CONTRIBUTION
            or "Contribution" not in (dio_original.get("classes") or [])
        ):
            raise common.SafeFailure("DIO original contribution resource identity/class did not verify.")
        print(json.dumps({
            "dio_original_contribution_id": DIO_ORIGINAL_CONTRIBUTION,
            "dio_original_contribution_label": dio_original.get("label"),
        }, ensure_ascii=False))
        common.verify_entity(token, "predicates", PRECURSOR, "conceptual precursor of")

        dio_cites = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id="P121000"
        ))
        dio_contributions = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id=P31
        ))
        if len(dio_cites) != EXPECTED_DIO_CITES:
            raise common.SafeFailure("Protected DIO Paper Cites count changed.")
        if len(dio_contributions) != EXPECTED_DIO_CONTRIBUTIONS:
            raise common.SafeFailure("Protected DIO Paper Contribution count changed.")
        if DIO_ORIGINAL_CONTRIBUTION not in dio_contributions:
            raise common.SafeFailure("Original DIO contribution is not attached to the DIO Paper.")

        thesis_contributions = exact_object_ids(get_all_statements(
            token, subject_id=THESIS, predicate_id=P31
        ))
        if THESIS_CONTRIBUTION not in thesis_contributions:
            raise common.SafeFailure("Thesis-to-contribution edge is missing.")

        existing_precursors = exact_object_ids(get_all_statements(
            token, subject_id=THESIS_CONTRIBUTION, predicate_id=PRECURSOR
        ))
        if DIO_CONCEPT not in existing_precursors:
            raise common.SafeFailure("Existing thesis-contribution-to-DIO-concept relation is missing.")

        write_started = True
        edge = ensure_edge(
            token,
            THESIS_CONTRIBUTION,
            PRECURSOR,
            DIO_ORIGINAL_CONTRIBUTION,
            "Record the author's retrospective attribution of the 2011 thesis contribution as a conceptual precursor to the original DIO conceptual contribution. This is a contribution-level provenance relation, not a claim of equivalence or external endorsement.",
        )

        final_precursors = exact_object_ids(get_all_statements(
            token, subject_id=THESIS_CONTRIBUTION, predicate_id=PRECURSOR
        ))
        if DIO_CONCEPT not in final_precursors or DIO_ORIGINAL_CONTRIBUTION not in final_precursors:
            raise common.SafeFailure("Contribution-level precursor relation failed read-back.")

        # Recheck protected graph after the write.
        if exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id="P121000"
        )) != dio_cites:
            raise common.SafeFailure("DIO Paper Cites set changed during this operation.")
        if exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id=P31
        )) != dio_contributions:
            raise common.SafeFailure("DIO Paper Contribution set changed during this operation.")

        print("ORKG_DIO_LINEAGE_LINK_RESULT: SUCCESS")
        print(json.dumps({
            "subject_id": THESIS_CONTRIBUTION,
            "predicate_id": PRECURSOR,
            "object_id": DIO_ORIGINAL_CONTRIBUTION,
            "edge": edge,
            "existing_concept_level_precursor_preserved": True,
            "dio_paper_cites_unchanged": len(dio_cites),
            "dio_paper_contributions_unchanged": len(dio_contributions),
            "verification": "READ_BACK_VERIFIED",
            "interpretation": "author-attributed retrospective conceptual provenance; not equivalence, direct derivation, or external endorsement",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_DIO_LINEAGE_LINK_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(
            f"ORKG_DIO_LINEAGE_LINK_RESULT: FAILED — unexpected {type(exc).__name__}; details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Add contribution-level, author-attributed provenance link from the 2011 thesis to the original DIO contribution.
