#!/usr/bin/env python3
"""Read-only live preflight for the three canonical DIO/ODI alt labels.

This tool verifies concept identities and the registry-approved semantic
correspondence to ORKG P36018. It never creates literals or statements.
"""
from __future__ import annotations

import json
import sys

import orkg_plan_dio_odi_semantic_enrichment as planner
import orkg_publish_manifest_dataset as common

PREDICATE_ID = "P36018"
PREDICATE_LABEL = "alternative label"
DATATYPE = "xsd:string"
EXPECTED_CANDIDATES = {
    ("DIO", "DIO"),
    ("ODI", "ODI"),
    ("MVDIO", "MVDIO"),
}


class AltLabelPreflightError(common.SafeFailure):
    """Expected safe failure during alt-label preflight."""


def verify_live_predicate(token: str) -> dict:
    predicate = common.get_json(
        f"{common.ORKG_BASE}/api/predicates/{PREDICATE_ID}",
        headers=common.api_headers(token),
    )
    if predicate.get("id") != PREDICATE_ID or predicate.get("label") != PREDICATE_LABEL:
        raise AltLabelPreflightError(
            f"ORKG predicate {PREDICATE_ID} did not match the reviewed ID and label."
        )
    return predicate


def verify_concept_resources(token: str, plan: dict) -> None:
    concepts = plan.get("concepts")
    if not isinstance(concepts, list) or len(concepts) != 40:
        raise AltLabelPreflightError("The plan must contain exactly 40 mapped concepts.")
    seen_ids: set[str] = set()
    for concept in concepts:
        resource_id = concept.get("orkg_resource_id")
        if not isinstance(resource_id, str) or not resource_id.startswith("R"):
            raise AltLabelPreflightError("A concept has an invalid ORKG Resource ID.")
        if resource_id in seen_ids:
            raise AltLabelPreflightError("Multiple concepts map to the same ORKG Resource.")
        seen_ids.add(resource_id)
        resource = common.get_json(
            f"{common.ORKG_BASE}/api/resources/{resource_id}",
            headers=common.api_headers(token),
        )
        if (
            resource.get("id") != resource_id
            or resource.get("label") != concept.get("preferred_label")
            or resource.get("uri") != concept.get("concept_uri")
        ):
            raise AltLabelPreflightError(
                f"ORKG Resource {resource_id} failed canonical URI/label identity verification."
            )


def inspect_candidates(token: str, plan: dict) -> list[dict]:
    candidates = plan.get("alt_label_candidates")
    if not isinstance(candidates, list) or len(candidates) != 3:
        raise AltLabelPreflightError("Expected exactly three canonical alt-label candidates.")

    actual = {(item.get("local_id"), label.get("value"))
              for item in plan.get("concepts", [])
              for label in item.get("alt_labels", [])}
    if actual != EXPECTED_CANDIDATES:
        raise AltLabelPreflightError(
            "The canonical DIO/ODI alt-label inventory differs from DIO, ODI, and MVDIO."
        )

    rows: list[dict] = []
    seen_subjects: set[str] = set()
    for candidate in candidates:
        subject_id = candidate.get("orkg_resource_id")
        if not isinstance(subject_id, str) or not subject_id.startswith("R"):
            raise AltLabelPreflightError("An alt-label candidate has an invalid Resource ID.")
        if subject_id in seen_subjects:
            raise AltLabelPreflightError("More than one alt-label candidate targets one Resource.")
        seen_subjects.add(subject_id)

        if (
            candidate.get("mapped_predicate", {}).get("id") != PREDICATE_ID
            or candidate.get("mapped_predicate", {}).get("label") != PREDICATE_LABEL
            or candidate.get("mapping_relation") != "verified_semantic_correspondence"
            or candidate.get("formal_property_equivalence") is not False
            or candidate.get("source_language") != "en"
            or candidate.get("projection_language") != "en"
            or candidate.get("datatype") != DATATYPE
            or candidate.get("mapping_status") != "verified_semantic_correspondence"
        ):
            raise AltLabelPreflightError("An alt-label candidate violates the reviewed projection profile.")

        value = candidate.get("value")
        if not isinstance(value, str) or not value.strip():
            raise AltLabelPreflightError("An alt-label candidate has an empty lexical value.")

        matches = common.find_literals_by_exact_label(token, value, DATATYPE)
        unique_literals = {item.get("id"): item for item in matches}
        if len(unique_literals) > 1:
            raise AltLabelPreflightError(
                f"Multiple exact ORKG Literal records exist for {value!r}; manual reconciliation required."
            )
        literal = next(iter(unique_literals.values()), None)
        literal_id = literal.get("id") if literal else None
        if literal_id is not None:
            if not isinstance(literal_id, str) or not literal_id.startswith("L"):
                raise AltLabelPreflightError("An exact alt-label Literal has an invalid ID.")
            readback = common.get_json(
                f"{common.ORKG_BASE}/api/literals/{literal_id}",
                headers=common.api_headers(token),
            )
            if (
                readback.get("id") != literal_id
                or readback.get("label") != value
                or readback.get("datatype") != DATATYPE
            ):
                raise AltLabelPreflightError(
                    f"Existing ORKG Literal {literal_id} failed read-back verification."
                )

        statements = common.get_statements(token, subject_id, PREDICATE_ID)
        exact = [
            item for item in statements
            if literal_id and (item.get("object") or {}).get("id") == literal_id
        ]
        if statements and (
            literal_id is None
            or any((item.get("object") or {}).get("id") != literal_id for item in statements)
        ):
            raise AltLabelPreflightError(
                f"ORKG Resource {subject_id} already has a conflicting {PREDICATE_LABEL} statement."
            )
        if len(exact) > 1:
            raise AltLabelPreflightError(
                f"ORKG Resource {subject_id} has duplicate exact {PREDICATE_LABEL} statements."
            )
        statement_id = exact[0].get("id") if exact else None
        if statement_id:
            if not isinstance(statement_id, str) or not statement_id.startswith("S"):
                raise AltLabelPreflightError("An existing alt-label statement has an invalid ID.")
            common.verify_statement(token, statement_id, subject_id, PREDICATE_ID, literal_id)

        if statement_id:
            state = "existing_statement_verified"
        elif literal_id:
            state = "literal_exists_statement_missing"
        else:
            state = "no_existing_literal_or_statement"

        rows.append({
            "concept_uri": candidate["concept_uri"],
            "preferred_label": candidate["preferred_label"],
            "value": value,
            "source_language": "en",
            "projection_language": "en",
            "datatype": DATATYPE,
            "subject_id": subject_id,
            "literal_id": literal_id,
            "statement_id": statement_id,
            "live_state": state,
        })
    return rows


def run() -> dict:
    ttl, registry = planner.fetch_reference_sources()
    plan = planner.build_plan(ttl, registry)
    summary = plan.get("summary", {})
    if summary.get("concept_count") != 40 or summary.get("alt_label_candidates") != 3:
        raise AltLabelPreflightError("The canonical planner summary does not match the reviewed 40/3 scope.")

    token = common.obtain_token()
    user = common.get_json(f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token))
    if not user.get("id"):
        raise AltLabelPreflightError("Authenticated ORKG profile could not be verified.")

    mapping = (plan.get("predicate_mappings") or {}).get("alternative_label")
    if (
        not isinstance(mapping, dict)
        or mapping.get("id") != PREDICATE_ID
        or mapping.get("label") != PREDICATE_LABEL
        or mapping.get("status") != "verified"
        or mapping.get("mapping_relation") != "semantic_correspondence"
        or mapping.get("formal_property_equivalence") is not False
    ):
        raise AltLabelPreflightError("The canonical registry does not contain the verified P36018 semantic correspondence.")
    verify_live_predicate(token)
    verify_concept_resources(token, plan)
    rows = inspect_candidates(token, plan)

    return {
        "mode": "read_only_live_preflight",
        "vocabulary_version": planner.EXPECTED_VOCABULARY_VERSION,
        "mapping_registry_version": planner.EXPECTED_MAPPING_VERSION,
        "concept_count": 40,
        "alt_label_candidate_count": len(rows),
        "predicate_mapping": {
            "id": PREDICATE_ID,
            "label": PREDICATE_LABEL,
            "mapping_status": "verified_semantic_correspondence",
            "formal_property_equivalence": False,
            "registry_version": planner.EXPECTED_MAPPING_VERSION,
        },
        "candidates": rows,
        "literal_creations_planned": 0,
        "statement_creations_planned": 0,
        "production_writes_performed": False,
        "semantic_mapping_approval_required_before_publication": False,
        "separate_production_apply_approval_required": True,
    }


def main() -> int:
    try:
        print(json.dumps(run(), ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ALT_LABEL_PREFLIGHT_RESULT: FAILED — {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
