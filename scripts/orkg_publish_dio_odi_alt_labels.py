#!/usr/bin/env python3
"""Safely publish the three canonical DIO/ODI alternative labels to ORKG.

Default operation is an authenticated read-only dry run. Production writes
require --apply, the exact confirmation phrase, and a non-empty approval
reference. The predicate mapping is loaded from the canonical Reference Model
mapping registry and must be a verified semantic correspondence.
"""
from __future__ import annotations

import argparse
import json
import sys

import orkg_plan_dio_odi_semantic_enrichment as planner
import orkg_publish_manifest_dataset as common

CONFIRMATION_PHRASE = "APPLY-3-DIO-ODI-ALT-LABELS"
EXPECTED_CONCEPT_COUNT = 40
EXPECTED_CANDIDATES = {
    ("DIO", "DIO"),
    ("ODI", "ODI"),
    ("MVDIO", "MVDIO"),
}
SOURCE_PROPERTY_URI = "http://www.w3.org/2004/02/skos/core#altLabel"
PREDICATE_ID = "P36018"
PREDICATE_LABEL = "alternative label"
DATATYPE = "xsd:string"


class AltLabelPublicationError(common.SafeFailure):
    """Expected safe failure during alt-label publication."""


def _resource_id(item: dict) -> str:
    value = item.get("orkg_resource_id")
    if not isinstance(value, str) or not value.startswith("R"):
        raise AltLabelPublicationError("An alt-label candidate has an invalid Resource ID.")
    return value


def verify_live_mapping(plan: dict) -> dict:
    mapping = (plan.get("predicate_mappings") or {}).get("alternative_label")
    if (
        not isinstance(mapping, dict)
        or mapping.get("id") != PREDICATE_ID
        or mapping.get("label") != PREDICATE_LABEL
        or mapping.get("source_property_uri") != SOURCE_PROPERTY_URI
        or mapping.get("status") != "verified"
        or mapping.get("mapping_relation") != "semantic_correspondence"
        or mapping.get("formal_property_equivalence") is not False
        or mapping.get("direction") != "resource-to-literal"
        or mapping.get("object_kind") != "literal"
        or mapping.get("datatype") != DATATYPE
    ):
        raise AltLabelPublicationError(
            "The plan does not contain the verified canonical skos:altLabel mapping."
        )
    return mapping


def verify_live_predicate(token: str) -> dict:
    predicate = common.get_json(
        f"{common.ORKG_BASE}/api/predicates/{PREDICATE_ID}",
        headers=common.api_headers(token),
    )
    if predicate.get("id") != PREDICATE_ID or predicate.get("label") != PREDICATE_LABEL:
        raise AltLabelPublicationError(
            f"ORKG predicate {PREDICATE_ID} did not match the canonical ID and label."
        )
    return predicate


def verify_concept_resources(token: str, plan: dict) -> dict[str, dict]:
    concepts = plan.get("concepts")
    if not isinstance(concepts, list) or len(concepts) != EXPECTED_CONCEPT_COUNT:
        raise AltLabelPublicationError("The plan does not contain exactly 40 mapped concepts.")
    verified: dict[str, dict] = {}
    seen_ids: set[str] = set()
    for concept in concepts:
        resource_id = _resource_id(concept)
        if resource_id in seen_ids:
            raise AltLabelPublicationError("The plan maps multiple concepts to one ORKG Resource.")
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
            raise AltLabelPublicationError(
                f"ORKG Resource {resource_id} failed canonical URI/label identity verification."
            )
        verified[resource_id] = resource
    return verified


def preflight_candidates(token: str, plan: dict) -> list[dict]:
    candidates = plan.get("alt_label_candidates")
    if not isinstance(candidates, list) or len(candidates) != len(EXPECTED_CANDIDATES):
        raise AltLabelPublicationError("The plan does not contain exactly three alt-label candidates.")

    actual = {
        (item.get("local_id"), label.get("value"))
        for item in plan.get("concepts", [])
        for label in item.get("alt_labels", [])
    }
    if actual != EXPECTED_CANDIDATES:
        raise AltLabelPublicationError(
            "The canonical alt-label inventory differs from DIO, ODI, and MVDIO."
        )

    rows: list[dict] = []
    seen_subjects: set[str] = set()
    seen_values: set[str] = set()
    for candidate in candidates:
        subject_id = _resource_id(candidate)
        if subject_id in seen_subjects:
            raise AltLabelPublicationError("More than one alt-label candidate targets one Resource.")
        seen_subjects.add(subject_id)

        mapped_predicate = candidate.get("mapped_predicate") or {}
        if (
            mapped_predicate.get("id") != PREDICATE_ID
            or mapped_predicate.get("label") != PREDICATE_LABEL
            or candidate.get("source_property_uri") != SOURCE_PROPERTY_URI
            or candidate.get("mapping_relation") != "verified_semantic_correspondence"
            or candidate.get("formal_property_equivalence") is not False
            or candidate.get("mapping_status") != "verified_semantic_correspondence"
            or candidate.get("source_language") != "en"
            or candidate.get("projection_language") != "en"
            or candidate.get("datatype") != DATATYPE
            or candidate.get("projection_status") != "eligible_english_single_language_projection"
        ):
            raise AltLabelPublicationError(
                "An alt-label candidate violates the verified semantic mapping or English projection profile."
            )

        value = candidate.get("value")
        if not isinstance(value, str) or not value.strip():
            raise AltLabelPublicationError("An alt-label candidate has an empty or invalid lexical value.")
        if value in seen_values:
            raise AltLabelPublicationError("The canonical alt-label inventory contains duplicate lexical values.")
        seen_values.add(value)

        literal_matches = common.find_literals_by_exact_label(token, value, DATATYPE)
        unique_literals = {item.get("id"): item for item in literal_matches}
        if len(unique_literals) > 1:
            raise AltLabelPublicationError(
                f"An exact Literal for {value!r} exists more than once in ORKG; manual reconciliation is required."
            )
        literal = next(iter(unique_literals.values()), None)
        literal_id = literal.get("id") if literal else None
        if literal_id is not None:
            if not isinstance(literal_id, str) or not literal_id.startswith("L"):
                raise AltLabelPublicationError("An existing exact Literal has an invalid ID.")
            readback = common.get_json(
                f"{common.ORKG_BASE}/api/literals/{literal_id}",
                headers=common.api_headers(token),
            )
            if (
                readback.get("id") != literal_id
                or readback.get("label") != value
                or readback.get("datatype") != DATATYPE
            ):
                raise AltLabelPublicationError(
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
            raise AltLabelPublicationError(
                f"ORKG Resource {subject_id} already has a conflicting {PREDICATE_LABEL} statement."
            )
        if len(exact) > 1:
            raise AltLabelPublicationError(
                f"ORKG Resource {subject_id} has duplicate exact {PREDICATE_LABEL} statements."
            )
        statement_id = exact[0].get("id") if exact else None
        if statement_id:
            if not isinstance(statement_id, str) or not statement_id.startswith("S"):
                raise AltLabelPublicationError("An existing alt-label Statement has an invalid ID.")
            common.verify_statement(token, statement_id, subject_id, PREDICATE_ID, literal_id)

        rows.append({
            "concept_uri": candidate["concept_uri"],
            "preferred_label": candidate["preferred_label"],
            "subject_id": subject_id,
            "value": value,
            "source_language": "en",
            "literal_id": literal_id,
            "statement_id": statement_id,
            "literal_create_required": literal_id is None,
            "statement_create_required": statement_id is None,
        })

    if len(rows) != len(EXPECTED_CANDIDATES):
        raise AltLabelPublicationError("The preflight did not produce exactly three publication rows.")
    return rows


def publish(token: str, rows: list[dict]) -> dict:
    created_literals: list[str] = []
    reused_literals: list[str] = []
    created_statements: list[str] = []
    reused_statements: list[str] = []
    literal_ids_by_value: dict[str, str] = {}

    for row in rows:
        value = row["value"]
        literal_id = row["literal_id"] or literal_ids_by_value.get(value)
        if literal_id is None:
            literal_id = common.post_entity(
                token,
                "literals",
                common.literal_payload(value, DATATYPE),
                "L",
                "DIO/ODI alternative-label literal creation",
            )
            literal = common.get_json(
                f"{common.ORKG_BASE}/api/literals/{literal_id}",
                headers=common.api_headers(token),
            )
            if (
                literal.get("id") != literal_id
                or literal.get("label") != value
                or literal.get("datatype") != DATATYPE
            ):
                raise AltLabelPublicationError(
                    f"New ORKG Literal {literal_id} failed read-back verification."
                )
            created_literals.append(literal_id)
        else:
            reused_literals.append(literal_id)
        literal_ids_by_value[value] = literal_id

        if row["statement_id"]:
            common.verify_statement(
                token, row["statement_id"], row["subject_id"], PREDICATE_ID, literal_id
            )
            reused_statements.append(row["statement_id"])
            continue

        statement_id = common.post_entity(
            token,
            "statements",
            common.statement_payload(row["subject_id"], PREDICATE_ID, literal_id),
            "S",
            "DIO/ODI alternative-label statement creation",
        )
        common.verify_statement(
            token, statement_id, row["subject_id"], PREDICATE_ID, literal_id
        )
        created_statements.append(statement_id)

    if len(created_statements) + len(reused_statements) != len(rows):
        raise AltLabelPublicationError("The final alt-label Statement count did not verify.")
    return {
        "alt_label_count": len(rows),
        "created_literal_count": len(created_literals),
        "reused_literal_count": len(reused_literals),
        "created_statement_count": len(created_statements),
        "reused_statement_count": len(reused_statements),
        "created_literal_ids": created_literals,
        "created_statement_ids": created_statements,
        "verification": "VERIFIED",
    }


def run(*, apply: bool = False, confirmation: str = "", approval_reference: str = "") -> dict:
    if apply and (confirmation != CONFIRMATION_PHRASE or not approval_reference.strip()):
        raise AltLabelPublicationError(
            "Production apply requires the exact confirmation phrase and a non-empty approval reference."
        )
    if not apply and (confirmation or approval_reference):
        raise AltLabelPublicationError(
            "Confirmation and approval reference are accepted only with --apply."
        )

    ttl, registry = planner.fetch_reference_sources()
    plan = planner.build_plan(ttl, registry)
    summary = plan.get("summary", {})
    if (
        summary.get("concept_count") != EXPECTED_CONCEPT_COUNT
        or summary.get("alt_label_candidates") != len(EXPECTED_CANDIDATES)
        or summary.get("alt_label_mapping_status") != "verified_semantic_correspondence"
    ):
        raise AltLabelPublicationError(
            "The canonical source plan no longer matches the reviewed 40-concept / 3-label scope."
        )
    mapping = verify_live_mapping(plan)

    token = common.obtain_token()
    user = common.get_json(f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token))
    if not user.get("id"):
        raise AltLabelPublicationError("Authenticated ORKG profile could not be verified.")

    verify_live_predicate(token)
    verify_concept_resources(token, plan)
    rows = preflight_candidates(token, plan)

    preview = {
        "mode": "production_apply" if apply else "read_only_dry_run",
        "vocabulary_version": planner.EXPECTED_VOCABULARY_VERSION,
        "mapping_registry_version": planner.EXPECTED_MAPPING_VERSION,
        "concept_count": EXPECTED_CONCEPT_COUNT,
        "alt_label_count": len(rows),
        "predicate_mapping": {
            "id": mapping["id"],
            "label": mapping["label"],
            "mapping_relation": mapping["mapping_relation"],
            "formal_property_equivalence": False,
        },
        "datatype": DATATYPE,
        "literal_creations_planned": len({row["value"] for row in rows if row["literal_create_required"]}),
        "literal_reuses_planned": len({row["value"] for row in rows if not row["literal_create_required"]}),
        "statement_creations_planned": sum(row["statement_create_required"] for row in rows),
        "statement_reuses_planned": sum(not row["statement_create_required"] for row in rows),
        "candidates": rows,
        "production_writes_performed": False,
        "approval_reference": approval_reference if apply else None,
    }
    if not apply:
        return preview

    result = publish(token, rows)
    return {
        **preview,
        **result,
        "production_writes_performed": True,
        "approval_reference": approval_reference,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Preflight or publish canonical DIO/ODI alternative labels to ORKG."
    )
    parser.add_argument("--apply", action="store_true", help="Perform production writes after full preflight.")
    parser.add_argument("--confirm", default="", help="Exact production-apply confirmation phrase.")
    parser.add_argument("--approval-reference", default="", help="Reference to explicit human production approval.")
    args = parser.parse_args()
    try:
        result = run(
            apply=args.apply,
            confirmation=args.confirm,
            approval_reference=args.approval_reference,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ALT_LABEL_PUBLICATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if args.apply:
            print(
                "IMPORTANT: One or more ORKG writes may already have succeeded. Inspect the affected Resources, Literals, and Statements before retrying; do not blindly repeat the apply.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
