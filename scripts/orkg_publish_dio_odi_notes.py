#!/usr/bin/env python3
"""Safely import and publish canonical DIO/ODI SKOS scope/history notes to ORKG.

Default operation is an authenticated read-only dry run. Production writes
require --apply, an exact confirmation phrase and a non-empty approval
reference. Original W3C SKOS predicate URIs are imported through OLS; no local
substitute predicate is created.
"""
from __future__ import annotations

import argparse
import json
import sys
from urllib.parse import urlencode

import orkg_plan_dio_odi_semantic_enrichment as planner
import orkg_publish_manifest_dataset as common

CONFIRMATION_PHRASE = "APPLY-10-SKOS-SCOPE-HISTORY-NOTES"
EXPECTED_CONCEPT_COUNT = 40
EXPECTED_SCOPE_NOTE_COUNT = 7
EXPECTED_HISTORY_NOTE_COUNT = 3
OLS_ONTOLOGY_ID = "skos"
DATATYPE = "xsd:string"
EXTERNAL_URI_PREDICATE_ID = "SAME_AS"
EXTERNAL_URI_DATATYPE = "xsd:anyURI"
PAGE_SIZE = 100
PREDICATE_CONFIG = {
    "scope_note": {
        "source_property": "skos:scopeNote",
        "uri": "http://www.w3.org/2004/02/skos/core#scopeNote",
        "label": "scope note",
        "candidate_key": "scope_note_candidates",
    },
    "history_note": {
        "source_property": "skos:historyNote",
        "uri": "http://www.w3.org/2004/02/skos/core#historyNote",
        "label": "history note",
        "candidate_key": "history_note_candidates",
    },
}


class NotePublicationError(common.SafeFailure):
    """Expected safe failure during SKOS note publication."""

    def __init__(self, message: str, *, writes_may_have_started: bool = False):
        super().__init__(message)
        self.writes_may_have_started = writes_may_have_started


def _paged_items(token: str, url: str, context: str) -> list[dict]:
    result = common.get_json(url, headers=common.api_headers(token))
    items = common.page_content(result, context)
    total = result.get("total_elements")
    if total is None:
        total = result.get("totalElements")
    if isinstance(total, int) and total > len(items):
        raise NotePublicationError(
            f"{context} requires more than one page; refusing an incomplete preflight."
        )
    if total is None and len(items) >= PAGE_SIZE:
        raise NotePublicationError(
            f"{context} did not expose pagination metadata for a full page."
        )
    return items


def _same_as_uri_statements(
    token: str,
    *,
    uri: str | None = None,
    subject_id: str | None = None,
) -> list[dict]:
    """Find ORKG's external-URI identity links for Predicate entities.

    ORKG's OLS import endpoint does not populate Predicate.uri. The backend
    creates a Predicate with its external label and represents the imported
    URI using a SAME_AS Statement whose object is an xsd:anyURI Literal.
    This follows ORKG ImportService.createExternalPredicate().
    """
    params = {
        "subject_classes": "Predicate",
        "predicate_id": EXTERNAL_URI_PREDICATE_ID,
        "object_classes": "Literal",
        "page": 0,
        "size": PAGE_SIZE,
    }
    if uri is not None:
        params["object_label"] = uri
    if subject_id is not None:
        params["subject_id"] = subject_id

    items = _paged_items(
        token,
        f"{common.ORKG_BASE}/api/statements?{urlencode(params)}",
        "ORKG external Predicate URI identity lookup",
    )
    matches = []
    for statement in items:
        subject = statement.get("subject") or {}
        predicate = statement.get("predicate") or {}
        obj = statement.get("object") or {}
        if (
            predicate.get("id") != EXTERNAL_URI_PREDICATE_ID
            or not isinstance(subject.get("id"), str)
            or not subject.get("id", "").startswith("P")
            or obj.get("_class") not in {"literal", "Literal"}
            or not isinstance(obj.get("id"), str)
            or not obj.get("id", "").startswith("L")
        ):
            continue
        if subject_id is not None and subject.get("id") != subject_id:
            continue
        if uri is not None and obj.get("label") != uri:
            continue
        matches.append(statement)
    return matches


def _verify_same_as_uri(token: str, predicate_id: str, uri: str) -> dict:
    """Verify one exact ORKG SAME_AS -> xsd:anyURI Literal identity link."""
    statements = _same_as_uri_statements(
        token,
        uri=uri,
        subject_id=predicate_id,
    )
    if len(statements) != 1:
        raise NotePublicationError(
            f"ORKG Predicate {predicate_id} must have exactly one SAME_AS Statement "
            f"to the expected external URI; found {len(statements)}."
        )

    statement = statements[0]
    literal_id = (statement.get("object") or {}).get("id")
    literal = common.get_json(
        f"{common.ORKG_BASE}/api/literals/{literal_id}",
        headers=common.api_headers(token),
    )
    datatype = literal.get("datatype")
    accepted_datatypes = {
        EXTERNAL_URI_DATATYPE,
        "http://www.w3.org/2001/XMLSchema#anyURI",
    }
    if (
        literal.get("id") != literal_id
        or literal.get("label") != uri
        or datatype not in accepted_datatypes
    ):
        raise NotePublicationError(
            f"ORKG Predicate {predicate_id} SAME_AS Literal {literal_id} "
            "failed exact URI/datatype read-back."
        )
    return {
        "statement_id": statement.get("id"),
        "literal_id": literal_id,
        "uri": uri,
        "datatype": datatype,
    }


def _exact_predicate_matches(token: str, uri: str) -> list[dict]:
    """Resolve external Predicate identity by native URI or ORKG SAME_AS link.

    ORKG's OLS-import path normally uses SAME_AS plus an xsd:anyURI Literal,
    not the Predicate.uri field. Both representations are accepted here.
    """
    params = urlencode({"uri": uri, "page": 0, "size": PAGE_SIZE})
    items = _paged_items(
        token,
        f"{common.ORKG_BASE}/api/predicates?{params}",
        "Exact ORKG predicate URI lookup",
    )
    matches_by_id = {
        item.get("id"): item
        for item in items
        if item.get("uri") == uri and isinstance(item.get("id"), str)
    }

    for statement in _same_as_uri_statements(token, uri=uri):
        predicate_id = (statement.get("subject") or {}).get("id")
        predicate = common.get_json(
            f"{common.ORKG_BASE}/api/predicates/{predicate_id}",
            headers=common.api_headers(token),
        )
        if predicate.get("id") != predicate_id:
            raise NotePublicationError(
                "ORKG SAME_AS URI lookup returned a Predicate whose direct ID read-back did not match."
            )
        matches_by_id[predicate_id] = predicate

    return [matches_by_id[key] for key in sorted(matches_by_id)]


def _readback_value(value: object) -> str:
    """Render bounded, non-secret Predicate metadata for reconciliation diagnostics."""
    if isinstance(value, str):
        bounded = value[:240] + ("…" if len(value) > 240 else "")
        return repr(bounded)
    if value is None or isinstance(value, (bool, int, float)):
        return repr(value)
    return f"<{type(value).__name__}>"


def _verify_predicate(token: str, predicate_id: str, expected: dict) -> dict:
    if not isinstance(predicate_id, str) or not predicate_id.startswith("P"):
        raise NotePublicationError("ORKG predicate import did not return a valid Predicate ID.")
    predicate = common.get_json(
        f"{common.ORKG_BASE}/api/predicates/{predicate_id}",
        headers=common.api_headers(token),
    )
    actual_id = predicate.get("id")
    actual_uri = predicate.get("uri")
    actual_label = predicate.get("label")
    if actual_id != predicate_id or actual_label != expected["label"]:
        raise NotePublicationError(
            f"ORKG Predicate {predicate_id} failed ID/label read-back. "
            f"Expected id={_readback_value(predicate_id)}, "
            f"label={_readback_value(expected['label'])}; "
            f"received id={_readback_value(actual_id)}, "
            f"label={_readback_value(actual_label)}."
        )

    if actual_uri == expected["uri"]:
        predicate["_verified_external_uri_binding"] = "predicate.uri"
        return predicate
    if actual_uri is not None:
        raise NotePublicationError(
            f"ORKG Predicate {predicate_id} has a non-matching native URI. "
            f"Expected {_readback_value(expected['uri'])}, "
            f"received {_readback_value(actual_uri)}."
        )

    # OLS imports are represented by an ORKG SAME_AS Statement whose object is
    # an xsd:anyURI Literal. A null Predicate.uri is not an import error.
    link = _verify_same_as_uri(token, predicate_id, expected["uri"])
    predicate["_verified_external_uri_binding"] = "ORKG SAME_AS -> xsd:anyURI Literal"
    predicate["_verified_external_uri_statement_id"] = link["statement_id"]
    predicate["_verified_external_uri_literal_id"] = link["literal_id"]
    return predicate


def validate_plan(plan: dict) -> list[dict]:
    """Accept only the canonical ten English notes and the two exact-URI candidates."""
    summary = plan.get("summary") or {}
    if (
        summary.get("concept_count") != EXPECTED_CONCEPT_COUNT
        or summary.get("verified_identity_mappings") != EXPECTED_CONCEPT_COUNT
        or summary.get("scope_note_count") != EXPECTED_SCOPE_NOTE_COUNT
        or summary.get("history_note_count") != EXPECTED_HISTORY_NOTE_COUNT
    ):
        raise NotePublicationError(
            "The semantic plan does not match the reviewed 40-concept / 7-scope-note / 3-history-note scope."
        )

    concepts = plan.get("concepts")
    if not isinstance(concepts, list) or len(concepts) != EXPECTED_CONCEPT_COUNT:
        raise NotePublicationError("The plan must contain exactly 40 canonical concept mappings.")

    concepts_by_uri = {}
    resource_ids = set()
    for concept in concepts:
        concept_uri = concept.get("concept_uri")
        resource_id = concept.get("orkg_resource_id")
        if (
            not isinstance(concept_uri, str)
            or not isinstance(resource_id, str)
            or not resource_id.startswith("R")
            or resource_id in resource_ids
            or concept.get("identity_mapping_status") != "verified"
        ):
            raise NotePublicationError("The plan contains a missing, duplicate or unverified concept identity.")
        resource_ids.add(resource_id)
        concepts_by_uri[concept_uri] = concept

    mappings = plan.get("predicate_mappings") or {}
    for key, config in PREDICATE_CONFIG.items():
        mapping = mappings.get(key)
        if (
            not isinstance(mapping, dict)
            or mapping.get("uri") != config["uri"]
            or mapping.get("source_property_uri") != config["uri"]
            or mapping.get("label") != config["label"]
            or mapping.get("mapping_relation") != "exact_uri_identity"
            or mapping.get("formal_property_equivalence") is not False
            or mapping.get("direction") != "resource-to-literal"
            or mapping.get("object_kind") != "literal"
            or mapping.get("datatype") != DATATYPE
            or mapping.get("status") != "candidate"
            or mapping.get("id") is not None
            or mapping.get("verified") is not False
        ):
            raise NotePublicationError(
                f"The plan does not contain the exact-URI candidate for {config['source_property']}."
            )

    rows: list[dict] = []
    counts = {"scope_note": 0, "history_note": 0}
    seen_keys: set[tuple[str, str, str]] = set()
    for property_key, config in PREDICATE_CONFIG.items():
        candidates = plan.get(config["candidate_key"])
        expected_count = (
            EXPECTED_SCOPE_NOTE_COUNT if property_key == "scope_note"
            else EXPECTED_HISTORY_NOTE_COUNT
        )
        if not isinstance(candidates, list) or len(candidates) != expected_count:
            raise NotePublicationError(
                f"The plan must contain exactly {expected_count} {config['source_property']} values."
            )

        for candidate in candidates:
            concept_uri = candidate.get("concept_uri")
            concept = concepts_by_uri.get(concept_uri)
            value = candidate.get("value")
            if (
                not isinstance(concept, dict)
                or candidate.get("orkg_resource_id") != concept.get("orkg_resource_id")
                or candidate.get("preferred_label") != concept.get("preferred_label")
                or candidate.get("source_property") != config["source_property"]
                or candidate.get("source_property_uri") != config["uri"]
                or candidate.get("mapping_relation") != "exact_uri_identity"
                or candidate.get("mapping_status") != "exact_uri_identity_candidate"
                or candidate.get("formal_property_equivalence") is not False
                or candidate.get("source_language") != "en"
                or candidate.get("projection_language") != "en"
                or candidate.get("datatype") != DATATYPE
                or candidate.get("projection_status") != "blocked_pending_ols_import_and_read_back"
                or not isinstance(value, str)
                or not value.strip()
            ):
                raise NotePublicationError(
                    f"A {config['source_property']} candidate violates the canonical identity or projection policy."
                )

            embedded_mapping = candidate.get("candidate_predicate") or {}
            if (
                embedded_mapping.get("uri") != config["uri"]
                or embedded_mapping.get("id") is not None
                or embedded_mapping.get("mapping_relation") != "exact_uri_identity"
                or embedded_mapping.get("status") != "candidate"
            ):
                raise NotePublicationError(
                    f"A {config['source_property']} candidate does not retain its unverified exact-URI predicate."
                )

            subject_id = concept["orkg_resource_id"]
            key = (subject_id, config["uri"], value)
            if key in seen_keys:
                raise NotePublicationError("The canonical note inventory contains a duplicate target/value pair.")
            seen_keys.add(key)
            rows.append({
                "property_key": property_key,
                "source_property": config["source_property"],
                "source_property_uri": config["uri"],
                "predicate_label": config["label"],
                "concept_uri": concept_uri,
                "preferred_label": concept["preferred_label"],
                "subject_id": subject_id,
                "value": value,
                "source_language": "en",
                "datatype": DATATYPE,
            })
            counts[property_key] += 1

    if counts != {
        "scope_note": EXPECTED_SCOPE_NOTE_COUNT,
        "history_note": EXPECTED_HISTORY_NOTE_COUNT,
    }:
        raise NotePublicationError("The canonical SKOS note inventory changed unexpectedly.")
    return rows


def verify_target_resources(token: str, rows: list[dict]) -> dict[str, dict]:
    verified = {}
    for row in rows:
        resource_id = row["subject_id"]
        if resource_id in verified:
            continue
        resource = common.get_json(
            f"{common.ORKG_BASE}/api/resources/{resource_id}",
            headers=common.api_headers(token),
        )
        if (
            resource.get("id") != resource_id
            or resource.get("label") != row["preferred_label"]
            or resource.get("uri") != row["concept_uri"]
        ):
            raise NotePublicationError(
                f"ORKG Resource {resource_id} failed canonical URI/label identity verification."
            )
        verified[resource_id] = resource
    if len(verified) != 10:
        raise NotePublicationError("The reviewed note inventory must target exactly ten canonical Resources.")
    return verified


def resolve_predicates(token: str) -> dict[str, dict | None]:
    resolved: dict[str, dict | None] = {}
    for key, config in PREDICATE_CONFIG.items():
        matches = _exact_predicate_matches(token, config["uri"])
        if len(matches) > 1:
            raise NotePublicationError(
                f"Multiple ORKG Predicates use the exact SKOS URI for {config['source_property']}."
            )
        if not matches:
            resolved[key] = None
            continue
        predicate_id = matches[0].get("id")
        resolved[key] = _verify_predicate(token, predicate_id, config)
    return resolved


def read_predicates_by_id(token: str, predicate_ids: list[str]) -> list[dict]:
    """Read selected ORKG Predicates and their external-URI links; never write."""
    results = []
    for predicate_id in predicate_ids:
        try:
            predicate = common.get_json(
                f"{common.ORKG_BASE}/api/predicates/{predicate_id}",
                headers=common.api_headers(token),
            )
        except common.SafeFailure as exc:
            results.append({
                "requested_id": predicate_id,
                "status": "request_failed",
                "error": str(exc)[:320],
            })
            continue

        def safe_field(value: object):
            if isinstance(value, str):
                return value[:240] + ("…" if len(value) > 240 else "")
            if value is None or isinstance(value, (bool, int, float)):
                return value
            return f"<{type(value).__name__}>"

        external_uri_links = []
        links_error = None
        try:
            statements = _same_as_uri_statements(token, subject_id=predicate_id)
            for statement in statements:
                literal_id = (statement.get("object") or {}).get("id")
                object_label = (statement.get("object") or {}).get("label")
                try:
                    literal = common.get_json(
                        f"{common.ORKG_BASE}/api/literals/{literal_id}",
                        headers=common.api_headers(token),
                    )
                    datatype = literal.get("datatype")
                    external_uri_links.append({
                        "statement_id": safe_field(statement.get("id")),
                        "literal_id": safe_field(literal_id),
                        "uri": safe_field(literal.get("label")),
                        "datatype": safe_field(datatype),
                        "verified": (
                            literal.get("id") == literal_id
                            and literal.get("label") == object_label
                            and datatype in {
                                EXTERNAL_URI_DATATYPE,
                                "http://www.w3.org/2001/XMLSchema#anyURI",
                            }
                        ),
                    })
                except common.SafeFailure as exc:
                    external_uri_links.append({
                        "statement_id": safe_field(statement.get("id")),
                        "literal_id": safe_field(literal_id),
                        "status": "literal_read_failed",
                        "error": str(exc)[:240],
                    })
        except common.SafeFailure as exc:
            links_error = str(exc)[:240]

        results.append({
            "requested_id": predicate_id,
            "status": "readable",
            "returned_id": safe_field(predicate.get("id")),
            "uri": safe_field(predicate.get("uri")),
            "label": safe_field(predicate.get("label")),
            "modifiable": safe_field(predicate.get("modifiable")),
            "extraction_method": safe_field(predicate.get("extraction_method")),
            "created_at": safe_field(predicate.get("created_at")),
            "external_uri_links": external_uri_links,
            "external_uri_links_error": links_error,
        })
    return results


def _find_literal(token: str, value: str) -> str | None:
    matches = common.find_literals_by_exact_label(token, value, DATATYPE)
    by_id = {
        item.get("id"): item
        for item in matches
        if isinstance(item.get("id"), str) and item.get("id", "").startswith("L")
    }
    if len(by_id) > 1:
        raise NotePublicationError(
            "More than one exact ORKG Literal exists for a canonical SKOS note; manual reconciliation is required."
        )
    if not by_id:
        if matches:
            raise NotePublicationError("An exact ORKG Literal returned an invalid ID.")
        return None
    literal_id = next(iter(by_id))
    literal = common.get_json(
        f"{common.ORKG_BASE}/api/literals/{literal_id}",
        headers=common.api_headers(token),
    )
    if (
        literal.get("id") != literal_id
        or literal.get("label") != value
        or literal.get("datatype") != DATATYPE
    ):
        raise NotePublicationError(
            f"ORKG Literal {literal_id} failed exact label/datatype verification."
        )
    return literal_id


def _statement_page(token: str, subject_id: str, predicate_id: str) -> list[dict]:
    params = urlencode({
        "subject_id": subject_id,
        "predicate_id": predicate_id,
        "page": 0,
        "size": PAGE_SIZE,
    })
    return _paged_items(
        token,
        f"{common.ORKG_BASE}/api/statements?{params}",
        "ORKG concept note Statement lookup",
    )


def preflight_rows(
    token: str,
    rows: list[dict],
    predicates: dict[str, dict | None],
) -> list[dict]:
    """Resolve existing Literals/Statements and reject all conflicting graph state."""
    literal_ids_by_value: dict[str, str | None] = {}
    for row in rows:
        value = row["value"]
        if value not in literal_ids_by_value:
            literal_ids_by_value[value] = _find_literal(token, value)

    by_subject_predicate: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        predicate = predicates[row["property_key"]]
        predicate_id = predicate.get("id") if predicate else None
        row["predicate_id"] = predicate_id
        row["literal_id"] = literal_ids_by_value[row["value"]]
        row["statement_id"] = None
        row["literal_create_required"] = row["literal_id"] is None
        row["statement_create_required"] = True
        if predicate_id:
            by_subject_predicate.setdefault(
                (row["subject_id"], predicate_id), []
            ).append(row)

    for (subject_id, predicate_id), grouped_rows in by_subject_predicate.items():
        statements = _statement_page(token, subject_id, predicate_id)
        expected_objects = {
            row["literal_id"]
            for row in grouped_rows
            if row["literal_id"] is not None
        }
        for statement in statements:
            object_id = (statement.get("object") or {}).get("id")
            if object_id not in expected_objects:
                raise NotePublicationError(
                    f"ORKG Resource {subject_id} already has an unexpected Statement under predicate {predicate_id}."
                )

        for row in grouped_rows:
            literal_id = row["literal_id"]
            if literal_id is None:
                continue
            matches = [
                statement for statement in statements
                if (statement.get("object") or {}).get("id") == literal_id
            ]
            if len(matches) > 1:
                raise NotePublicationError(
                    f"Duplicate ORKG Statements exist for {row['source_property']} on {subject_id}."
                )
            if matches:
                statement_id = matches[0].get("id")
                if not isinstance(statement_id, str) or not statement_id.startswith("S"):
                    raise NotePublicationError("An existing ORKG Statement has an invalid ID.")
                common.verify_statement(
                    token, statement_id, subject_id, predicate_id, literal_id
                )
                row["statement_id"] = statement_id
                row["statement_create_required"] = False

    return rows


def preflight(token: str, plan: dict) -> dict:
    rows = validate_plan(plan)
    resources = verify_target_resources(token, rows)
    predicates = resolve_predicates(token)
    rows = preflight_rows(token, rows, predicates)

    predicate_results = {}
    for key, config in PREDICATE_CONFIG.items():
        predicate = predicates[key]
        predicate_results[key] = {
            "source_property": config["source_property"],
            "uri": config["uri"],
            "label": config["label"],
            "status": "verified_external_uri_identity" if predicate else "not_imported",
            "predicate_id": predicate.get("id") if predicate else None,
            "identity_binding": predicate.get("_verified_external_uri_binding") if predicate else None,
            "external_uri_statement_id": predicate.get("_verified_external_uri_statement_id") if predicate else None,
            "import_required": predicate is None,
        }

    return {
        "rows": rows,
        "predicate_results": predicate_results,
        "verified_target_resource_count": len(resources),
        "verified_unique_literal_values": len({
            row["value"] for row in rows
            if row["literal_id"] is not None
        }),
    }


def import_predicates(token: str, preflight_result: dict) -> dict[str, dict]:
    imported: dict[str, dict] = {}
    for key, config in PREDICATE_CONFIG.items():
        result = preflight_result["predicate_results"][key]
        if result["predicate_id"]:
            predicate_id = result["predicate_id"]
            imported[key] = _verify_predicate(token, predicate_id, config)
            continue

        predicate_id = common.post_entity(
            token,
            "import/predicates",
            {"ontology": OLS_ONTOLOGY_ID, "uri": config["uri"]},
            "P",
            f"OLS import of original SKOS {config['source_property']} predicate",
        )
        predicate = _verify_predicate(token, predicate_id, config)
        exact_matches = _exact_predicate_matches(token, config["uri"])
        if len(exact_matches) != 1 or exact_matches[0].get("id") != predicate_id:
            raise NotePublicationError(
                f"ORKG exact-URI lookup did not resolve the imported {config['source_property']} Predicate."
            )
        imported[key] = predicate
    return imported


def publish(token: str, rows: list[dict]) -> dict:
    created_literals: list[str] = []
    reused_literals: list[str] = []
    created_statements: list[str] = []
    reused_statements: list[str] = []
    literal_ids_by_value: dict[str, str] = {}
    statement_results: list[dict] = []

    for row in rows:
        value = row["value"]
        literal_id = row["literal_id"] or literal_ids_by_value.get(value)
        if literal_id is None:
            literal_id = common.post_entity(
                token,
                "literals",
                common.literal_payload(value, DATATYPE),
                "L",
                f"ORKG {row['source_property']} Literal creation",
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
                raise NotePublicationError(
                    f"New ORKG Literal {literal_id} failed read-back verification."
                )
            created_literals.append(literal_id)
        else:
            literal = common.get_json(
                f"{common.ORKG_BASE}/api/literals/{literal_id}",
                headers=common.api_headers(token),
            )
            if (
                literal.get("id") != literal_id
                or literal.get("label") != value
                or literal.get("datatype") != DATATYPE
            ):
                raise NotePublicationError(
                    f"Reused ORKG Literal {literal_id} changed after preflight."
                )
            reused_literals.append(literal_id)
        literal_ids_by_value[value] = literal_id

        predicate_id = row.get("predicate_id")
        if not isinstance(predicate_id, str) or not predicate_id.startswith("P"):
            raise NotePublicationError("A verified ORKG Predicate ID is missing for a note row.")

        if row.get("statement_id"):
            statement_id = row["statement_id"]
            common.verify_statement(
                token, statement_id, row["subject_id"], predicate_id, literal_id
            )
            reused_statements.append(statement_id)
            statement_results.append({
                "source_property": row["source_property"],
                "subject_id": row["subject_id"],
                "literal_id": literal_id,
                "statement_id": statement_id,
                "created_in_this_run": False,
            })
            continue

        # A final exact-triple check closes the race between the global preflight
        # and this individual create. Writes are never retried automatically.
        exact_triples = [
            statement for statement in _statement_page(token, row["subject_id"], predicate_id)
            if (statement.get("object") or {}).get("id") == literal_id
        ]
        if len(exact_triples) > 1:
            raise NotePublicationError(
                "Duplicate exact ORKG Statements appeared after preflight."
            )
        if exact_triples:
            statement_id = exact_triples[0].get("id")
            if not isinstance(statement_id, str) or not statement_id.startswith("S"):
                raise NotePublicationError("An exact ORKG Statement appeared with an invalid ID.")
            common.verify_statement(
                token, statement_id, row["subject_id"], predicate_id, literal_id
            )
            reused_statements.append(statement_id)
            statement_results.append({
                "source_property": row["source_property"],
                "subject_id": row["subject_id"],
                "literal_id": literal_id,
                "statement_id": statement_id,
                "created_in_this_run": False,
            })
            continue

        statement_id = common.post_entity(
            token,
            "statements",
            common.statement_payload(row["subject_id"], predicate_id, literal_id),
            "S",
            f"ORKG {row['source_property']} Statement creation",
        )
        common.verify_statement(
            token, statement_id, row["subject_id"], predicate_id, literal_id
        )
        created_statements.append(statement_id)
        statement_results.append({
            "source_property": row["source_property"],
            "subject_id": row["subject_id"],
            "literal_id": literal_id,
            "statement_id": statement_id,
            "created_in_this_run": True,
        })

    if len(created_statements) + len(reused_statements) != len(rows):
        raise NotePublicationError("The final SKOS note Statement count did not verify.")

    return {
        "note_count": len(rows),
        "created_literal_count": len(created_literals),
        "reused_literal_count": len(set(reused_literals)),
        "created_statement_count": len(created_statements),
        "reused_statement_count": len(reused_statements),
        "created_literal_ids": created_literals,
        "created_statement_ids": created_statements,
        "statement_results": statement_results,
        "verification": "VERIFIED",
    }


def run(
    *,
    apply: bool = False,
    confirmation: str = "",
    approval_reference: str = "",
    inspect_predicate_ids: list[str] | None = None,
) -> dict:
    inspect_ids = inspect_predicate_ids or []
    if inspect_ids and apply:
        raise NotePublicationError("Predicate ID inspection is read-only and cannot be combined with --apply.")
    if inspect_ids and (confirmation or approval_reference):
        raise NotePublicationError("Predicate ID inspection cannot be combined with production confirmation.")
    if len(inspect_ids) > 10 or len(set(inspect_ids)) != len(inspect_ids):
        raise NotePublicationError("Predicate ID inspection accepts at most ten unique IDs.")
    if any(
        not isinstance(predicate_id, str)
        or not predicate_id.startswith("P")
        or not predicate_id[1:].isdigit()
        for predicate_id in inspect_ids
    ):
        raise NotePublicationError("Predicate ID inspection requires IDs in the form P followed by digits.")

    if apply and (
        confirmation != CONFIRMATION_PHRASE or not approval_reference.strip()
    ):
        raise NotePublicationError(
            "Production apply requires the exact confirmation phrase and a non-empty approval reference."
        )
    if not apply and (confirmation or approval_reference):
        raise NotePublicationError(
            "Confirmation and approval reference are accepted only with --apply."
        )

    if inspect_ids:
        token = common.obtain_token()
        user = common.get_json(
            f"{common.ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            raise NotePublicationError("Authenticated ORKG profile could not be verified.")
        return {
            "mode": "read_only_predicate_inspection",
            "predicate_inspections": read_predicates_by_id(token, inspect_ids),
            "production_writes_performed": False,
            "approval_reference": None,
        }

    ttl, registry = planner.fetch_reference_sources()
    plan = planner.build_plan(ttl, registry)
    token = common.obtain_token()
    user = common.get_json(
        f"{common.ORKG_BASE}/api/user",
        headers=common.api_headers(token),
    )
    if not user.get("id"):
        raise NotePublicationError("Authenticated ORKG profile could not be verified.")

    initial = preflight(token, plan)
    rows = initial["rows"]
    predicate_imports_planned = sum(
        1 for value in initial["predicate_results"].values()
        if value["import_required"]
    )
    literal_creations_planned = len({
        row["value"] for row in rows if row["literal_create_required"]
    })
    literal_reuses_planned = len({
        row["value"] for row in rows if not row["literal_create_required"]
    })
    statement_creations_planned = sum(
        1 for row in rows if row["statement_create_required"]
    )
    statement_reuses_planned = len(rows) - statement_creations_planned

    preview = {
        "mode": "production_apply" if apply else "read_only_dry_run",
        "vocabulary_version": planner.EXPECTED_VOCABULARY_VERSION,
        "reference_model_commit": planner.REFERENCE_MODEL_COMMIT,
        "mapping_registry_version": planner.EXPECTED_MAPPING_VERSION,
        "ols_ontology_id": OLS_ONTOLOGY_ID,
        "predicate_imports_planned": predicate_imports_planned,
        "predicate_results": initial["predicate_results"],
        "note_count": len(rows),
        "scope_note_count": EXPECTED_SCOPE_NOTE_COUNT,
        "history_note_count": EXPECTED_HISTORY_NOTE_COUNT,
        "datatype": DATATYPE,
        "target_resource_count": initial["verified_target_resource_count"],
        "literal_creations_planned": literal_creations_planned,
        "literal_reuses_planned": literal_reuses_planned,
        "statement_creations_planned": statement_creations_planned,
        "statement_reuses_planned": statement_reuses_planned,
        "candidates": rows,
        "production_writes_performed": False,
        "approval_reference": approval_reference if apply else None,
    }
    if not apply:
        return preview

    writes_may_have_started = False
    try:
        # Import each original SKOS predicate only if the exact URI is absent.
        # This is the first production-write phase; no Literal/Statement writes
        # begin until both predicate IDs have passed exact read-back.
        writes_may_have_started = predicate_imports_planned > 0
        predicates = import_predicates(token, initial)
        predicates_by_key = {
            key: predicate for key, predicate in predicates.items()
        }

        # Refresh the entire preflight after predicate resolution and before any
        # note Literal/Statement write.
        refreshed = preflight(token, plan)
        for row in refreshed["rows"]:
            predicate = predicates_by_key[row["property_key"]]
            if row.get("predicate_id") != predicate.get("id"):
                raise NotePublicationError(
                    "A note Predicate ID changed between import and final preflight."
                )

        if any(
            row["literal_create_required"] or row["statement_create_required"]
            for row in refreshed["rows"]
        ):
            writes_may_have_started = True
        result = publish(token, refreshed["rows"])
        return {
            **preview,
            **result,
            "predicate_results": {
                key: {
                    "source_property": config["source_property"],
                    "uri": config["uri"],
                    "label": config["label"],
                    "predicate_id": predicates_by_key[key]["id"],
                    "status": "verified_exact_uri",
                }
                for key, config in PREDICATE_CONFIG.items()
            },
            "production_writes_performed": (
                predicate_imports_planned > 0
                or result["created_literal_count"] > 0
                or result["created_statement_count"] > 0
            ),
            "approval_reference": approval_reference,
        }
    except NotePublicationError as exc:
        raise NotePublicationError(
            str(exc),
            writes_may_have_started=(
                writes_may_have_started or exc.writes_may_have_started
            ),
        ) from None
    except common.SafeFailure as exc:
        raise NotePublicationError(
            str(exc),
            writes_may_have_started=writes_may_have_started,
        ) from None
    except (OSError, ValueError, TypeError) as exc:
        raise NotePublicationError(
            f"Unexpected {type(exc).__name__} during guarded publication.",
            writes_may_have_started=writes_may_have_started,
        ) from None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Preflight or publish canonical SKOS scope/history notes to ORKG."
    )
    parser.add_argument("--apply", action="store_true", help="Perform production writes after full preflight.")
    parser.add_argument("--confirm", default="", help="Exact production-apply confirmation phrase.")
    parser.add_argument("--approval-reference", default="", help="Reference to explicit human production approval.")
    parser.add_argument("--inspect-predicate-id", action="append", default=[], metavar="P_ID", help="Read a specific ORKG Predicate ID without writes; repeat for multiple IDs.")
    args = parser.parse_args()
    try:
        result = run(
            apply=args.apply,
            confirmation=args.confirm,
            approval_reference=args.approval_reference,
            inspect_predicate_ids=args.inspect_predicate_id,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except NotePublicationError as exc:
        print(f"SKOS_NOTE_PUBLICATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if args.apply and exc.writes_may_have_started:
            print(
                "IMPORTANT: One or more ORKG writes may already have succeeded. "
                "Inspect the exact SKOS Predicates, Literals and Statements before retrying; "
                "do not blindly repeat the apply.",
                file=sys.stderr,
            )
        return 1
    except common.SafeFailure as exc:
        print(f"SKOS_NOTE_PUBLICATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if args.apply:
            print(
                "IMPORTANT: A production apply was requested. Check ORKG for partial writes "
                "before retrying if any request may have reached the server.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
