#!/usr/bin/env python3
"""Read-only live preflight for DIO/ODI concept identities and ORKG relations.

This script performs GET requests only. It never authenticates with a write
scope and never creates, updates, or deletes ORKG resources or statements.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import sys
from collections import Counter
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common
import orkg_publish_reference_model_relations as relation_mapper


REFERENCE_MODEL_COMMIT = "b725a4e5a67ea700eb53b93a361807b8cb78802b"
REFERENCE_MODEL_BASE = (
    "https://raw.githubusercontent.com/dan-beranek/dio-odi-reference-model/"
    f"{REFERENCE_MODEL_COMMIT}/"
)
VOCABULARY_PATH = "vocabulary/dio-odi-skos.ttl"
MAPPING_PATH = "integrations/orkg/concept-mapping.json"
EXPECTED_VOCABULARY_VERSION = "0.2.3"
EXPECTED_MAPPING_VERSION = "0.4.4"
CONCEPT_CLASS_ID = "C139003"
RESOURCE_BASE = f"{common.ORKG_BASE}/api"
USER_AGENT = "DIO-ODI-ORKG-Live-Preflight/0.1.0"
PAGE_SIZE = 100
MAX_PAGES = 20
WORKERS = 8

RELATION_PREDICATES = {
    relation_mapper.RELATED_TO_PREDICATE[0]: relation_mapper.RELATED_TO_PREDICATE[1],
    relation_mapper.HAS_PART_PREDICATE[0]: relation_mapper.HAS_PART_PREDICATE[1],
    relation_mapper.HAS_SUBCATEGORY_PREDICATE[0]: relation_mapper.HAS_SUBCATEGORY_PREDICATE[1],
}
PREDICATE_PREFLIGHT = {
    **RELATION_PREDICATES,
    "P24009": "Has definition",
    "P36018": "alternative label",
    "P26": "doi",
    "P0": "addresses",
    "hasSubject": "has subject",
}

EXTRA_RESOURCE_IDS = {
    "R2001008": "Constraining the Commit Boundary paper candidate",
    "R2001070": "Existing Reconstruction Failures contribution",
    "R2000482": "MVDIO source paper; legacy predicate audit",
    "R2000463": "Crisis of Entity Resolution paper; DOI crosswalk",
    "R2000524": "Reconstruction Failures Taxonomic Note paper; DOI crosswalk",
}

class PreflightError(common.SafeFailure):
    """Expected preflight failure with safe diagnostics."""


def fetch_bytes(url: str, accept: str = "application/json") -> bytes:
    status, _, body = common.request_bytes(
        url,
        headers={"Accept": accept, "User-Agent": USER_AGENT},
    )
    if status != 200:
        raise PreflightError(f"GET returned HTTP {status} for {url.split('?')[0]}.")
    return body


def fetch_json_url(url: str) -> dict:
    payload = common.parse_json(fetch_bytes(url), "ORKG preflight API")
    if not isinstance(payload, dict):
        raise PreflightError("ORKG returned an unexpected JSON object.")
    return payload


def fetch_api(path: str, params: dict | None = None) -> dict:
    url = f"{RESOURCE_BASE}{path}"
    if params:
        url += "?" + urlencode(params)
    return fetch_json_url(url)


def fetch_collection(path: str, params: dict | None = None) -> list[dict]:
    """Fetch all pages from an ORKG collection, bounded against runaway paging."""
    base_params = dict(params or {})
    items: list[dict] = []
    for page in range(MAX_PAGES):
        query = {**base_params, "page": page, "size": PAGE_SIZE}
        payload = fetch_api(path, query)
        content = payload.get("content")
        if not isinstance(content, list) or not all(isinstance(x, dict) for x in content):
            raise PreflightError(f"ORKG collection {path} returned an invalid content list.")
        items.extend(content)
        page_info = payload.get("page") or {}
        total_pages = page_info.get("total_pages")
        if isinstance(total_pages, int):
            if page + 1 >= total_pages:
                return items
        elif len(content) < PAGE_SIZE:
            return items
    raise PreflightError(f"ORKG collection {path} exceeded the {MAX_PAGES}-page safety limit.")


def fetch_reference_sources() -> tuple[str, dict]:
    ttl = fetch_bytes(REFERENCE_MODEL_BASE + VOCABULARY_PATH, accept="text/turtle").decode("utf-8")
    registry = common.parse_json(
        fetch_bytes(REFERENCE_MODEL_BASE + MAPPING_PATH, accept="application/json"),
        "DIO/ODI ORKG mapping registry",
    )
    if not isinstance(registry, dict):
        raise PreflightError("The pinned ORKG mapping registry is not a JSON object.")
    return ttl, registry


def resource_identity(mapping: dict) -> dict:
    resource_id = mapping["orkg_resource_id"]
    result = {
        "expected": {
            "id": resource_id,
            "label": mapping["preferred_label"],
            "uri": mapping["concept_uri"],
            "class": CONCEPT_CLASS_ID,
        },
        "resource": None,
        "status": "not_checked",
        "errors": [],
    }
    try:
        resource = fetch_api(f"/resources/{resource_id}")
        result["resource"] = {
            "id": resource.get("id"),
            "label": resource.get("label"),
            "uri": resource.get("uri"),
            "classes": resource.get("classes") or [],
            "created_at": resource.get("created_at"),
        }
        expected = result["expected"]
        if resource.get("id") != expected["id"]:
            result["errors"].append("resource_id_mismatch")
        if resource.get("label") != expected["label"]:
            result["errors"].append("preferred_label_mismatch")
        if resource.get("uri") != expected["uri"]:
            result["errors"].append("canonical_uri_mismatch")
        if CONCEPT_CLASS_ID not in (resource.get("classes") or []):
            result["errors"].append("concept_class_missing")
        result["status"] = "verified_live" if not result["errors"] else "mismatch"
    except common.SafeFailure as exc:
        result["status"] = "unavailable"
        result["errors"].append(str(exc))
    return result


def fetch_paper_metadata(resource_id: str) -> dict:
    url = f"{RESOURCE_BASE}/papers/{resource_id}"
    try:
        status, _, body = common.request_bytes(
            url,
            headers={
                "Accept": common.PAPER_MEDIA_TYPE,
                "User-Agent": USER_AGENT,
            },
        )
        if status != 200:
            return {"status": "unavailable", "http_status": status}
        payload = common.parse_json(body, "ORKG Paper metadata")
        if not isinstance(payload, dict):
            return {"status": "invalid_response"}
        title = payload.get("title")
        identifiers = payload.get("identifiers") or {}
        doi_values = identifiers.get("doi") if isinstance(identifiers, dict) else []
        if isinstance(doi_values, str):
            doi_values = [doi_values]
        if not isinstance(doi_values, list):
            doi_values = []
        normalized_dois = sorted({
            item.strip()
            for item in doi_values
            if isinstance(item, str) and item.strip()
        })
        return {
            "status": "available",
            "title": title,
            "doi_values": normalized_dois,
            "identifiers": {
                "doi": normalized_dois,
            },
            "response_keys": sorted(payload.keys()),
            "metadata": payload,
        }
    except common.SafeFailure as exc:
        return {"status": "request_failed", "error": str(exc)}



def resource_record(resource_id: str) -> dict:
    result = {"resource_id": resource_id, "resource": None, "paper_record": None, "status": "not_checked", "errors": []}
    try:
        resource = fetch_api(f"/resources/{resource_id}")
        result["resource"] = {
            "id": resource.get("id"),
            "label": resource.get("label"),
            "uri": resource.get("uri"),
            "classes": resource.get("classes") or [],
            "created_at": resource.get("created_at"),
        }
        result["status"] = "resource_available"
    except common.SafeFailure as exc:
        result["status"] = "unavailable"
        result["errors"].append(str(exc))

    # Paper metadata endpoint is separate from the underlying Resource endpoint.
    # A 404 is recorded, not treated as an identity failure for non-Paper resources.
    try:
        result["paper_record"] = fetch_api(f"/papers/{resource_id}")
    except common.SafeFailure as exc:
        result["paper_record"] = {"unavailable": str(exc)}
    return result


def statement_fields(statement: dict) -> dict:
    subject = statement.get("subject") or {}
    predicate = statement.get("predicate") or {}
    obj = statement.get("object") or {}
    return {
        "statement_id": statement.get("id"),
        "subject_id": subject.get("id"),
        "subject_label": subject.get("label"),
        "predicate_id": predicate.get("id"),
        "predicate_label": predicate.get("label"),
        "object_id": obj.get("id"),
        "object_label": obj.get("label"),
        "object_datatype": obj.get("datatype"),
        "object_type": obj.get("_class") or obj.get("type"),
    }


def outgoing_statements(resource_id: str) -> dict:
    try:
        statements = fetch_collection("/statements", {"subject_id": resource_id})
        fields = [statement_fields(item) for item in statements]
        return {
            "resource_id": resource_id,
            "status": "available",
            "statement_count": len(fields),
            "statements": fields,
        }
    except common.SafeFailure as exc:
        return {
            "resource_id": resource_id,
            "status": "unavailable",
            "statement_count": 0,
            "statements": [],
            "error": str(exc),
        }


def verify_predicate(predicate_id: str, expected_label: str) -> dict:
    try:
        predicate = fetch_api(f"/predicates/{predicate_id}")
        actual_label = predicate.get("label")
        return {
            "id": predicate_id,
            "expected_label": expected_label,
            "actual_label": actual_label,
            "description": predicate.get("description"),
            "status": "verified" if actual_label == expected_label else "label_mismatch",
        }
    except common.SafeFailure as exc:
        return {
            "id": predicate_id,
            "expected_label": expected_label,
            "actual_label": None,
            "description": None,
            "status": "unavailable",
            "error": str(exc),
        }


def normalize_relation_projection(ttl: str, registry: dict) -> tuple[list[dict], dict, dict[str, str]]:
    version_match = re.search(r'owl:versionInfo\s+"([^"]+)"', ttl)
    if not version_match:
        raise PreflightError("The pinned Reference Vocabulary is missing owl:versionInfo.")
    vocabulary_version = version_match.group(1)
    concepts, source_triples = relation_mapper.parse_vocabulary_ttl(
        ttl, require_canonical_concepts=True
    )
    if vocabulary_version != EXPECTED_VOCABULARY_VERSION:
        raise PreflightError(
            f"Expected vocabulary {EXPECTED_VOCABULARY_VERSION}; found {vocabulary_version}."
        )
    if registry.get("registry_version") != EXPECTED_MAPPING_VERSION:
        raise PreflightError(
            f"Expected mapping registry {EXPECTED_MAPPING_VERSION}; found {registry.get('registry_version')!r}."
        )
    if (registry.get("vocabulary") or {}).get("version") != vocabulary_version:
        raise PreflightError("The mapping registry and Reference Vocabulary versions do not match.")

    mappings = registry.get("concept_mappings", [])
    by_uri = {item.get("concept_uri"): item for item in mappings}
    expected_uris = {f"{relation_mapper.VOCAB_NAMESPACE}{local_id}" for local_id in concepts}
    if set(by_uri) != expected_uris:
        raise PreflightError("The pinned mapping registry does not cover the exact 40-concept vocabulary.")
    if any(item.get("status") != "verified" for item in mappings):
        raise PreflightError("The pinned concept mapping registry contains a non-verified concept mapping.")

    resource_ids = {
        local_id: by_uri[f"{relation_mapper.VOCAB_NAMESPACE}{local_id}"]["orkg_resource_id"]
        for local_id in concepts
    }
    projection, summary = relation_mapper.project_relations(source_triples, require_canonical_shape=True)
    expected_edges = []
    for edge in projection:
        expected_edges.append({
            **edge,
            "subject_resource_id": resource_ids[edge["subject_local_id"]],
            "object_resource_id": resource_ids[edge["object_local_id"]],
        })
    return expected_edges, summary, resource_ids


def relation_audit(
    expected_edges: list[dict],
    concept_resource_ids: set[str],
    statement_records: dict[str, dict],
) -> dict:
    expected_counter = Counter(
        (edge["subject_resource_id"], edge["predicate_id"], edge["object_resource_id"])
        for edge in expected_edges
    )
    actual_counter: Counter = Counter()
    statement_index: dict[tuple[str, str, str], list[str]] = {}

    for resource_id in concept_resource_ids:
        record = statement_records.get(resource_id, {})
        for statement in record.get("statements", []):
            subject_id = statement.get("subject_id")
            predicate_id = statement.get("predicate_id")
            object_id = statement.get("object_id")
            key = (subject_id, predicate_id, object_id)
            if (
                subject_id in concept_resource_ids
                and object_id in concept_resource_ids
                and predicate_id in RELATION_PREDICATES
            ):
                actual_counter[key] += 1
                statement_index.setdefault(key, []).append(statement.get("statement_id"))

    missing = []
    for key, count in expected_counter.items():
        actual_count = actual_counter.get(key, 0)
        if actual_count < count:
            missing.append({
                "subject_resource_id": key[0],
                "predicate_id": key[1],
                "predicate_label": RELATION_PREDICATES[key[1]],
                "object_resource_id": key[2],
                "expected_count": count,
                "actual_count": actual_count,
            })

    extras = []
    for key, count in actual_counter.items():
        if key not in expected_counter:
            extras.append({
                "subject_resource_id": key[0],
                "predicate_id": key[1],
                "predicate_label": RELATION_PREDICATES[key[1]],
                "object_resource_id": key[2],
                "actual_count": count,
                "statement_ids": statement_index.get(key, []),
            })

    duplicates = [
        {
            "subject_resource_id": key[0],
            "predicate_id": key[1],
            "object_resource_id": key[2],
            "count": count,
            "statement_ids": statement_index.get(key, []),
        }
        for key, count in actual_counter.items()
        if count > 1
    ]

    return {
        "expected_edge_count": sum(expected_counter.values()),
        "actual_edge_count": sum(actual_counter.values()),
        "missing_edges": missing,
        "extra_edges": extras,
        "duplicate_edges": duplicates,
        "status": "exact_match" if not missing and not extras and not duplicates else "drift_detected",
    }


def identifier_statements(statement_records: dict[str, dict], resource_ids: list[str]) -> dict:
    result = {}
    for resource_id in resource_ids:
        record = statement_records.get(resource_id, {})
        identifiers = []
        for statement in record.get("statements", []):
            predicate_id = statement.get("predicate_id")
            predicate_label = (statement.get("predicate_label") or "").lower()
            value = statement.get("object_label")
            if predicate_id == "P26" or predicate_label in {"doi", "url", "website", "has url"}:
                identifiers.append({
                    "predicate_id": predicate_id,
                    "predicate_label": statement.get("predicate_label"),
                    "value": value,
                    "statement_id": statement.get("statement_id"),
                })
        result[resource_id] = identifiers
    return result


def plan_legacy_subject_migration(
    statements: list[dict],
    concept_resource_ids: set[str],
    replacement_predicate: dict,
    *,
    source_paper_resource_id: str,
    source_paper_title: str | None = None,
) -> dict:
    """Describe candidate in-place corrections for legacy P0 concept links.

    This function prepares a review manifest only. It never writes statements.
    """
    candidates = []
    excluded = []
    for statement in statements:
        if statement.get("predicate_id") != "P0":
            continue
        object_id = statement.get("object_id")
        row = {
            "statement_id": statement.get("statement_id"),
            "subject_resource_id": statement.get("subject_id"),
            "current_predicate_id": "P0",
            "current_predicate_label": "addresses",
            "object_resource_id": object_id,
            "object_label": statement.get("object_label"),
            "proposed_predicate_id": "hasSubject",
            "proposed_predicate_label": "has subject",
            "proposed_operation": "update_existing_statement_predicate_in_place",
            "production_write_performed": False,
        }
        if object_id not in concept_resource_ids:
            excluded.append({**row, "decision": "excluded_non_vocabulary_object"})
            continue
        if replacement_predicate.get("status") != "verified":
            candidates.append({
                **row,
                "decision": "blocked_replacement_predicate_not_live_verified",
                "review_required": True,
            })
        else:
            candidates.append({
                **row,
                "decision": "candidate_for_content_review",
                "review_required": True,
                "semantic_basis": (
                    "The live ORKG definition for P0 is a physical address; "
                    "the target is a canonical DIO/ODI concept resource. "
                    "hasSubject is the existing subject-link predicate used "
                    "for equivalent Paper-to-concept relations."
                ),
            })
    return {
        "source_paper_resource_id": source_paper_resource_id,
        "source_paper_title": source_paper_title,
        "current_predicate": {"id": "P0", "label": "addresses"},
        "proposed_replacement_predicate": replacement_predicate,
        "migration_strategy": "in_place_update",
        "candidate_count": len(candidates),
        "excluded_count": len(excluded),
        "production_writes_performed": False,
        "candidates": candidates,
        "excluded": excluded,
        "policy_note": (
            "Do not execute automatically. Review each concept against the source Paper "
            "before any production mutation. Preserve statement IDs and object targets; "
            "do not delete/recreate statements."
        ),
    }


def plan_legacy_p0_by_paper(
    statement_records: dict[str, dict],
    resource_payloads: dict[str, dict],
    concept_resource_ids: set[str],
    replacement_predicate: dict,
) -> dict:
    """Audit P0 subject-link errors and detect existing hasSubject duplicates."""
    plans = {}
    for resource_id, payload in sorted(resource_payloads.items()):
        if "Paper" not in (payload.get("classes") or []):
            continue
        statements = statement_records.get(resource_id, {}).get("statements", [])
        p0_statements = [
            statement for statement in statements
            if statement.get("predicate_id") == "P0"
        ]
        if not p0_statements:
            continue
        plan = plan_legacy_subject_migration(
            p0_statements,
            concept_resource_ids,
            replacement_predicate,
            source_paper_resource_id=resource_id,
            source_paper_title=payload.get("label"),
        )

        existing_subject_by_object: dict[str, list[str]] = {}
        for statement in statements:
            if statement.get("predicate_id") != "hasSubject":
                continue
            object_id = statement.get("object_id")
            if object_id:
                existing_subject_by_object.setdefault(object_id, []).append(
                    statement.get("statement_id")
                )

        duplicates = []
        clear_candidates = []
        for candidate in plan["candidates"]:
            existing_ids = [
                sid for sid in existing_subject_by_object.get(candidate["object_resource_id"], [])
                if sid and sid != candidate["statement_id"]
            ]
            candidate["existing_hasSubject_statement_ids"] = existing_ids
            if existing_ids:
                candidate["decision"] = "blocked_existing_hasSubject_duplicate"
                candidate["duplicate_statement_ids"] = existing_ids
                candidate["review_required"] = True
                duplicates.append(candidate)
            else:
                clear_candidates.append(candidate)

        plan["existing_hasSubject_duplicate_count"] = len(duplicates)
        plan["clear_candidate_count"] = len(clear_candidates)
        plans[resource_id] = plan

    all_candidates = [
        candidate
        for plan in plans.values()
        for candidate in plan["candidates"]
    ]
    all_excluded = [
        excluded
        for plan in plans.values()
        for excluded in plan["excluded"]
    ]
    all_duplicates = [
        candidate
        for plan in plans.values()
        for candidate in plan["candidates"]
        if candidate.get("decision") == "blocked_existing_hasSubject_duplicate"
    ]
    return {
        "paper_count_with_P0": len(plans),
        "paper_ids_with_P0": sorted(plans),
        "statement_count": sum(
            plan["candidate_count"] + plan["excluded_count"]
            for plan in plans.values()
        ),
        "candidate_count": len(all_candidates),
        "excluded_count": len(all_excluded),
        "existing_hasSubject_duplicate_count": len(all_duplicates),
        "clear_candidate_count": len(all_candidates) - len(all_duplicates),
        "production_writes_performed": False,
        "plans_by_paper": plans,
        "policy_note": (
            "Repository publisher code shows that P0 was selected by the label 'addresses' "
            "for Paper-to-concept subject links. Live P0 semantics describe a physical address. "
            "Potential duplicate hasSubject statements are blocked; every remaining candidate "
            "still requires explicit approval before a mutation."
        ),
    }



def build_preflight(ttl: str, registry: dict, max_workers: int = WORKERS) -> dict:
    expected_edges, relation_summary, concept_resource_by_local_id = normalize_relation_projection(ttl, registry)
    concept_mappings = registry["concept_mappings"]
    concept_resource_ids = {item["orkg_resource_id"] for item in concept_mappings}

    publication_mappings = registry.get("publication_mappings", [])
    publication_resource_ids = {
        item["orkg_resource_id"] for item in publication_mappings
        if item.get("orkg_resource_id")
    }
    extra_resource_ids = set(EXTRA_RESOURCE_IDS)
    all_resource_ids = sorted(concept_resource_ids | publication_resource_ids | extra_resource_ids)

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        resource_futures = {
            pool.submit(fetch_api, f"/resources/{resource_id}"): resource_id
            for resource_id in all_resource_ids
        }
        resource_payloads = {}
        for future, resource_id in resource_futures.items():
            try:
                resource_payloads[resource_id] = future.result()
            except common.SafeFailure as exc:
                resource_payloads[resource_id] = {"_preflight_error": str(exc)}

        paper_resource_ids = {
            item["orkg_resource_id"]
            for item in publication_mappings
            if item.get("resource_type") == "Paper"
        } | {"R2001008", "R2000463", "R2000524", "R2000482"}
        paper_futures = {
            pool.submit(fetch_paper_metadata, resource_id): resource_id
            for resource_id in sorted(paper_resource_ids)
        }
        paper_records = {}
        for future, resource_id in paper_futures.items():
            paper_records[resource_id] = future.result()

        statement_futures = {
            pool.submit(outgoing_statements, resource_id): resource_id
            for resource_id in all_resource_ids
        }
        statement_records = {}
        for future, resource_id in statement_futures.items():
            statement_records[resource_id] = future.result()

        predicate_futures = {
            pool.submit(verify_predicate, predicate_id, label): predicate_id
            for predicate_id, label in PREDICATE_PREFLIGHT.items()
        }
        predicate_records = {}
        for future, predicate_id in predicate_futures.items():
            predicate_records[predicate_id] = future.result()

    concept_results = []
    identity_mismatches = []
    for mapping in concept_mappings:
        resource_id = mapping["orkg_resource_id"]
        resource = resource_payloads.get(resource_id, {})
        errors = []
        if resource.get("_preflight_error"):
            errors.append("resource_unavailable")
        else:
            if resource.get("id") != resource_id:
                errors.append("resource_id_mismatch")
            if resource.get("label") != mapping["preferred_label"]:
                errors.append("preferred_label_mismatch")
            if resource.get("uri") != mapping["concept_uri"]:
                errors.append("canonical_uri_mismatch")
            if CONCEPT_CLASS_ID not in (resource.get("classes") or []):
                errors.append("concept_class_missing")
        item = {
            "concept_uri": mapping["concept_uri"],
            "preferred_label": mapping["preferred_label"],
            "orkg_resource_id": resource_id,
            "expected_orkg_resource_uri": mapping["orkg_resource_uri"],
            "actual": (
                {
                    "id": resource.get("id"),
                    "label": resource.get("label"),
                    "uri": resource.get("uri"),
                    "classes": resource.get("classes") or [],
                    "created_at": resource.get("created_at"),
                }
                if not resource.get("_preflight_error") else None
            ),
            "identity_status": "verified_live" if not errors else "mismatch",
            "errors": errors,
            "outgoing_statement_count": statement_records.get(resource_id, {}).get("statement_count", 0),
        }
        concept_results.append(item)
        if errors:
            identity_mismatches.append(item)

    relation_result = relation_audit(expected_edges, concept_resource_ids, statement_records)

    publication_results = []
    for publication in publication_mappings:
        resource_id = publication["orkg_resource_id"]
        resource = resource_payloads.get(resource_id, {})
        record = {
            "publication_key": publication["publication_key"],
            "title": publication["title"],
            "doi": publication["doi"],
            "concept_doi": publication.get("concept_doi"),
            "version_doi": publication.get("version_doi"),
            "expected_resource_type": publication["resource_type"],
            "orkg_resource_id": resource_id,
            "resource": (
                {
                    "id": resource.get("id"),
                    "label": resource.get("label"),
                    "uri": resource.get("uri"),
                    "classes": resource.get("classes") or [],
                    "created_at": resource.get("created_at"),
                }
                if not resource.get("_preflight_error") else None
            ),
            "outgoing_statement_count": statement_records.get(resource_id, {}).get("statement_count", 0),
            "identifier_statements": identifier_statements(statement_records, [resource_id]).get(resource_id, []),
            "paper_metadata": paper_records.get(resource_id),
            "status": "resource_available" if resource.get("id") == resource_id else "resource_mismatch_or_unavailable",
        }
        publication_results.append(record)

    source_paper_ids = sorted(set(EXTRA_RESOURCE_IDS) | {"R2003153"})
    source_crosswalk = {
        resource_id: {
            "role": EXTRA_RESOURCE_IDS.get(resource_id, "DIO-MF publication"),
            "resource": (
                {
                    "id": resource_payloads[resource_id].get("id"),
                    "label": resource_payloads[resource_id].get("label"),
                    "uri": resource_payloads[resource_id].get("uri"),
                    "classes": resource_payloads[resource_id].get("classes") or [],
                }
                if not resource_payloads.get(resource_id, {}).get("_preflight_error") else None
            ),
            "status": "available" if resource_payloads.get(resource_id, {}).get("id") == resource_id else "unavailable_or_mismatched",
            "identifier_statements": identifier_statements(statement_records, [resource_id]).get(resource_id, []),
            "paper_metadata": paper_records.get(resource_id),
            "outgoing_statement_count": statement_records.get(resource_id, {}).get("statement_count", 0),
        }
        for resource_id in source_paper_ids
    }

    legacy_p0_migration_audit = plan_legacy_p0_by_paper(
        statement_records,
        resource_payloads,
        concept_resource_ids,
        predicate_records.get("hasSubject", {}),
    )
    mvdio_resource_id = "R2000482"
    mvdio_legacy_address_edges = [
        statement for statement in statement_records.get(mvdio_resource_id, {}).get("statements", [])
        if statement.get("predicate_id") == "P0"
    ]
    mvdio_p0_migration_plan = legacy_p0_migration_audit["plans_by_paper"].get(
        mvdio_resource_id,
        {
            "source_paper_resource_id": mvdio_resource_id,
            "candidate_count": 0,
            "excluded_count": 0,
            "candidates": [],
            "excluded": [],
            "production_writes_performed": False,
        },
    )

    summary = {
        "concept_count": len(concept_results),
        "concept_identity_verified_live": sum(1 for item in concept_results if item["identity_status"] == "verified_live"),
        "concept_identity_mismatches": len(identity_mismatches),
        "publication_resource_count": len(publication_results),
        "publication_resources_available": sum(1 for item in publication_results if item["status"] == "resource_available"),
        "relationship_edge_count_expected": relation_summary["projected_edge_count"],
        "relationship_edge_count_actual": relation_result["actual_edge_count"],
        "relationship_status": relation_result["status"],
        "missing_relation_edges": len(relation_result["missing_edges"]),
        "extra_relation_edges": len(relation_result["extra_edges"]),
        "duplicate_relation_edges": len(relation_result["duplicate_edges"]),
        "mvdio_outgoing_P0_statement_count": len(mvdio_legacy_address_edges),
        "mvdio_P0_concept_migration_candidates": mvdio_p0_migration_plan["candidate_count"],
        "all_paper_P0_statement_count": legacy_p0_migration_audit["statement_count"],
        "all_paper_P0_migration_candidates": legacy_p0_migration_audit["candidate_count"],
        "all_paper_P0_hasSubject_duplicates": legacy_p0_migration_audit["existing_hasSubject_duplicate_count"],
        "all_paper_P0_clear_candidates": legacy_p0_migration_audit["clear_candidate_count"],
        "all_papers_with_P0_statements": legacy_p0_migration_audit["paper_ids_with_P0"],
        "mvdio_P0_replacement_predicate_verified": predicate_records.get("hasSubject", {}).get("status") == "verified",
        "mvdio_P0_migration_is_plan_only": not mvdio_p0_migration_plan["production_writes_performed"],
        "predicate_count_checked": len(predicate_records),
        "predicate_mismatches_or_unavailable": sum(1 for item in predicate_records.values() if item["status"] != "verified"),
        "production_writes_performed": False,
    }
    return {
        "schema": "dio-odi-orkg-live-preflight/0.1.0",
        "mode": "read_only_live_preflight",
        "source": {
            "reference_model_repository": "https://github.com/dan-beranek/dio-odi-reference-model",
            "reference_model_commit": REFERENCE_MODEL_COMMIT,
            "vocabulary_version": EXPECTED_VOCABULARY_VERSION,
            "mapping_registry_version": EXPECTED_MAPPING_VERSION,
        },
        "summary": summary,
        "concepts": concept_results,
        "relationship_projection": {
            "source_triple_counts": relation_summary["source_triple_counts"],
            "normalized_edge_count": relation_summary["projected_edge_count"],
            "audit": relation_result,
            "expected_edges": expected_edges,
        },
        "predicates": predicate_records,
        "publication_resources": publication_results,
        "source_crosswalk_resources": source_crosswalk,
        "mvdio_P0_statements": mvdio_legacy_address_edges,
        "mvdio_P0_migration_plan": mvdio_p0_migration_plan,
        "legacy_P0_migration_audit": legacy_p0_migration_audit,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only live preflight of DIO/ODI ORKG concept identities and relationships."
    )
    parser.add_argument("--output", help="Optional JSON output path.")
    parser.add_argument("--workers", type=int, default=WORKERS, choices=range(1, 17))
    args = parser.parse_args()
    try:
        ttl, registry = fetch_reference_sources()
        result = build_preflight(ttl, registry, max_workers=args.workers)
        encoded = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            output_dir = os.path.dirname(args.output)
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
            with open(args.output, "w", encoding="utf-8") as handle:
                handle.write(encoded)
        else:
            sys.stdout.write(encoded)

        print(json.dumps({"preflight_summary": result["summary"]}, ensure_ascii=False, indent=2))
        return 1 if (
            result["summary"]["concept_identity_mismatches"]
            or result["summary"]["predicate_mismatches_or_unavailable"]
            or result["summary"]["relationship_status"] != "exact_match"
        ) else 0
    except common.SafeFailure as exc:
        print(f"PRELIGHT_RESULT: FAILED — {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(
            f"PREFLIGHT_RESULT: FAILED — unexpected {type(exc).__name__}; "
            "sensitive details omitted.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
