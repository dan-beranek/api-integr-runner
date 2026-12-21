#!/usr/bin/env python3
"""Add the two directly evidenced technical subjects to the DIO comparison profile and Comparison."""
from __future__ import annotations

import json
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    exact_object_ids,
    ensure_edge,
    get_all_statements,
)

COMPARISON = "R2004571"
COMPARISON_LABEL = "SEO, AIO, and DIO as Characterized in Beránek (2026), Chapter 2"
DIO_PROFILE = "R2004570"
DIO_PROFILE_LABEL = "DIO as characterized in Beránek (2026), Chapter 2"
SOURCE_PAPER = "R2000437"
HAS_SUBJECT = "hasSubject"
CITES = "P121000"
CONTRIBUTION = "P31"
COMPARES = "compareContribution"
EXPECTED_PROFILES = {"R2004568", "R2004569", "R2004570"}
EXPECTED_COMPARISON_SUBJECTS = {
    "R2004566", "R2004567", "R2000483", "R2004579", "R2004580", "R278"
}
EXPECTED_PAPER_CONTRIBUTIONS = {
    "R2000440", "R2004568", "R2004569", "R2004570", "R2005055"
}

SUBJECTS = {
    "R124266": {
        "label": "Entity Resolution",
        "class": "Problem",
        "evidence": "The DIO profile's Approach value explicitly names entity resolution.",
    },
    "wikidata:Q33002955": {
        "label": "knowledge graph",
        "class": "External",
        "evidence": "The DIO profile's Approach value explicitly names knowledge-graph schemas.",
    },
}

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
            token, "resources", COMPARISON, COMPARISON_LABEL,
            expected_class="Comparison",
        )
        common.verify_entity(
            token, "resources", DIO_PROFILE, DIO_PROFILE_LABEL,
            expected_class="Contribution",
        )
        common.verify_entity(
            token, "resources", SOURCE_PAPER,
            "Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search",
            expected_class="Paper",
        )
        common.verify_entity(token, "predicates", HAS_SUBJECT, "has subject")

        for rid, spec in SUBJECTS.items():
            common.verify_entity(
                token, "resources", rid, spec["label"],
                expected_class=spec["class"],
            )

        comparison_subjects_before = exact_object_ids(get_all_statements(
            token, subject_id=COMPARISON, predicate_id=HAS_SUBJECT
        ))
        profile_subjects_before = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PROFILE, predicate_id=HAS_SUBJECT
        ))
        comparison_sources_before = exact_object_ids(get_all_statements(
            token, subject_id=COMPARISON, predicate_id=COMPARES
        ))
        paper_cites_before = exact_object_ids(get_all_statements(
            token, subject_id=SOURCE_PAPER, predicate_id=CITES
        ))
        paper_contributions_before = exact_object_ids(get_all_statements(
            token, subject_id=SOURCE_PAPER, predicate_id=CONTRIBUTION
        ))

        if comparison_subjects_before != EXPECTED_COMPARISON_SUBJECTS:
            raise common.SafeFailure(
                "Comparison subject set differs from the audited baseline; manual review required."
            )
        if profile_subjects_before:
            raise common.SafeFailure(
                "DIO profile already has subject links; inspect before additive enrichment."
            )
        if comparison_sources_before != EXPECTED_PROFILES:
            raise common.SafeFailure("Comparison source profile set does not match the three approved profiles.")
        if len(paper_cites_before) != 16:
            raise common.SafeFailure("Protected DIO Paper citation count is not 16.")
        if paper_contributions_before != EXPECTED_PAPER_CONTRIBUTIONS:
            raise common.SafeFailure("Protected DIO Paper contribution set has changed.")

        # Read-back the DIO Approach cell before writing, so the two subject
        # labels are tied to the actual profile value, not just to the paper.
        profile_statements = get_all_statements(token, subject_id=DIO_PROFILE, predicate_id="P33")
        if len(profile_statements) != 1:
            raise common.SafeFailure("Expected exactly one DIO profile Approach literal.")
        approach_literal_id = (profile_statements[0].get("object") or {}).get("id")
        if not approach_literal_id:
            raise common.SafeFailure("DIO profile Approach statement has no literal target.")
        approach_literal = common.get_json(
            f"{common.ORKG_BASE}/api/literals/{approach_literal_id}",
            headers=common.api_headers(token),
        )
        approach_text = approach_literal.get("label") or ""
        if "Entity resolution" not in approach_text or "knowledge-graph schemas" not in approach_text:
            raise common.SafeFailure("DIO Approach cell no longer explicitly supports both subject mappings.")

        write_started = True
        edges = []
        for target in (DIO_PROFILE, COMPARISON):
            for subject_id, spec in SUBJECTS.items():
                edges.append(ensure_edge(
                    token,
                    target,
                    HAS_SUBJECT,
                    subject_id,
                    f"Direct subject mapping from the DIO Approach cell: {spec['evidence']}",
                ))

        comparison_subjects_after = exact_object_ids(get_all_statements(
            token, subject_id=COMPARISON, predicate_id=HAS_SUBJECT
        ))
        profile_subjects_after = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PROFILE, predicate_id=HAS_SUBJECT
        ))
        if comparison_subjects_after != EXPECTED_COMPARISON_SUBJECTS | set(SUBJECTS):
            raise common.SafeFailure("Comparison subjects failed exact read-back.")
        if profile_subjects_after != set(SUBJECTS):
            raise common.SafeFailure("DIO profile subjects failed exact read-back.")

        # Guard the actual table and bibliographic record; no selected paths,
        # profile cells, sources, citations or contributions are altered.
        media = "application/vnd.orkg.comparison.v3+json"
        contents = common.get_json(
            f"{common.ORKG_BASE}/api/comparisons/{COMPARISON}/contents",
            headers={"Authorization": f"Bearer {token}", "Accept": media},
        )
        selected_paths = [
            item.get("id") for item in (contents.get("selected_paths") or [])
            if isinstance(item, dict)
        ]
        if len(selected_paths) != 10:
            raise common.SafeFailure("Comparison selected-path count changed during subject enrichment.")

        if exact_object_ids(get_all_statements(
            token, subject_id=SOURCE_PAPER, predicate_id=CITES
        )) != paper_cites_before:
            raise common.SafeFailure("DIO Paper citations changed.")
        if exact_object_ids(get_all_statements(
            token, subject_id=SOURCE_PAPER, predicate_id=CONTRIBUTION
        )) != paper_contributions_before:
            raise common.SafeFailure("DIO Paper contributions changed.")
        if exact_object_ids(get_all_statements(
            token, subject_id=COMPARISON, predicate_id=COMPARES
        )) != comparison_sources_before:
            raise common.SafeFailure("Comparison source profile links changed.")

        print("ORKG_COMPARISON_DIO_TECHNICAL_SUBJECTS: SUCCESS")
        print(json.dumps({
            "evidence_source": {
                "profile_id": DIO_PROFILE,
                "predicate_id": "P33",
                "approach_value": approach_text,
            },
            "subjects": SUBJECTS,
            "edges_added_or_reused": edges,
            "comparison_subjects_after": sorted(comparison_subjects_after),
            "dio_profile_subjects_after": sorted(profile_subjects_after),
            "comparison_dimension_count_unchanged": len(selected_paths),
            "comparison_source_profiles_unchanged": sorted(comparison_sources_before),
            "dio_paper_cites_unchanged": len(paper_cites_before),
            "dio_paper_contributions_unchanged": len(paper_contributions_before),
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_COMPARISON_DIO_TECHNICAL_SUBJECTS: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(
            f"ORKG_COMPARISON_DIO_TECHNICAL_SUBJECTS: FAILED — unexpected {type(exc).__name__}; details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Add only the explicitly named Entity Resolution and knowledge graph subjects to the DIO profile and Comparison; preserve the 10-row table and protected source Paper graph.
