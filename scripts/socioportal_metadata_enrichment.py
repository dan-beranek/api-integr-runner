#!/usr/bin/env python3
"""Idempotently enrich the existing DIO-ODI SocioPortal metadata.

Only blank metadata fields are filled. Existing release identity, version,
release date, canonical URI, and pullLocation are never changed. The script
never creates a new ontology submission.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts import socioportal_publish as publisher

API_KEY_ENV = "SOCIOPORTAL_API_KEY"
ACRONYM = "DIO-ODI"
ONTOLOGY_NAME = "DIO/ODI Reference Vocabulary"
SUBMISSION_ID = "1"
VERSION = "0.2.2"
ONTOLOGY_URI = "https://vocab.danielberanek.cz/dio-odi/#ReferenceVocabulary"
SOURCE_URL = "https://vocab.danielberanek.cz/vocabulary/dio-odi-skos.ttl"
ADMIN_USERNAME = "danielberanek"
ADMIN_URI = "https://api.socioportal.org/users/danielberanek"
AUTHOR_NAME = "Daniel Beránek"
AUTHOR_EMAIL = "dan@danielberanek.cz"
AUTHOR_ORCID = "0009-0004-0050-0264"
AUTHOR_HOMEPAGE = "https://danielberanek.cz/"
REPOSITORY = "https://github.com/dan-beranek/dio-odi-reference-model"
DOCUMENTATION = "https://github.com/dan-beranek/dio-odi-reference-model/blob/main/docs/terminology.md"
BUG_DATABASE = "https://github.com/dan-beranek/dio-odi-reference-model/issues"

SKOS = "http://www.w3.org/2004/02/skos/core#"
DCTERMS = "http://purl.org/dc/terms/"
XSD = "http://www.w3.org/2001/XMLSchema#"
OWL = "http://www.w3.org/2002/07/owl#"
SCHEMA = "https://schema.org/"
VANN = "http://purl.org/vocab/vann/"
FOAF = "http://xmlns.com/foaf/0.1/"

KEYWORDS = [
    "https://vocab.danielberanek.cz/dio-odi/#DIO",
    "https://vocab.danielberanek.cz/dio-odi/#ODI",
    "https://vocab.danielberanek.cz/dio-odi/#K6",
    "https://vocab.danielberanek.cz/dio-odi/#IdentityPreservingConstraints",
    "https://vocab.danielberanek.cz/dio-odi/#ReconstructionFailureMode",
    "https://vocab.danielberanek.cz/dio-odi/#SemanticFragmentation",
    "https://vocab.danielberanek.cz/dio-odi/#TemporalDiscontinuity",
    "https://vocab.danielberanek.cz/dio-odi/#EntityResolutionAnomaly",
]
METADATA_VOCABULARIES = [SKOS, DCTERMS, XSD, OWL, SCHEMA, VANN, FOAF]

ABSTRACT = (
    "The DIO/ODI Reference Vocabulary is a machine-readable SKOS ConceptScheme "
    "of 40 concepts with stable identifiers, preferred labels, definitions, "
    "and semantic relations for Digital Identity Optimization (DIO) and the "
    "Ontology of Digital Identity (ODI). It provides a semantic reference "
    "layer over a distributed research corpus, supports concept lookup and "
    "provenance tracing, and distinguishes core concepts, the Semantic "
    "Connectome, identity-preserving constraints, and reconstruction-failure "
    "modes. It is intentionally SKOS-based rather than a completed OWL "
    "ontology; stronger axioms are reserved for later formalisation where "
    "justified by the corpus. Derived application mappings are maintained "
    "separately and are not part of the canonical vocabulary."
)
AUDIENCE = (
    "Researchers and practitioners working in digital identity, semantic "
    "technologies, knowledge representation, entity resolution, and "
    "AI-mediated information systems."
)
COVERAGE = (
    "Conceptual vocabulary for digital identity and its reconstruction by "
    "human and machine observers, including identity representation, "
    "observation, referential continuity, identity-preserving constraints, "
    "and referential, semantic, temporal, and contextual reconstruction "
    "failure modes."
)
ACCRUAL_METHOD = [
    "Research-based conceptual analysis",
    "SKOS semantic modelling",
    "Editorial curation of the published DIO/ODI corpus",
]
ACCRUAL_PERIODICITY = "As needed, through reviewed and versioned releases."
ACCRUAL_POLICY = (
    "Concepts are added or revised only after semantic review against the "
    "published DIO/ODI corpus. Existing concept IRIs are treated as stable "
    "identifiers. Changes to editorial labels are recorded as historical "
    "notes where needed, while the preferred label reflects the current "
    "designation. Definitions and semantic relations are supported by "
    "source references where available."
)
COMPETENCY_QUESTIONS = [
    "Which concepts distinguish Digital Identity Optimization (DIO) from the Ontology of Digital Identity (ODI)?",
    "Which dimensions and semantic relations constitute the Semantic Connectome?",
    "Which constraints and variations preserve referential continuity across identity reconstructions?",
    "Which referential, semantic, temporal, and contextual failure modes can be distinguished in digital identity reconstruction?",
]
SAMPLE_QUERIES = [
    "Semantic Connectome",
    "Identity-Preserving Constraints",
    "Reconstruction Failure Mode",
]

SINGLE_FIELDS: dict[str, Any] = {
    "abstract": ABSTRACT,
    "hasFormalityLevel": "http://w3id.org/nkos/nkostype#terminology",
    "hasOntologySyntax": "http://www.w3.org/ns/formats/Turtle",
    "isOfType": "http://omv.ontoware.org/2005/05/ontology#Vocabulary",
    "documentation": DOCUMENTATION,
    "repository": REPOSITORY,
    "bugDatabase": BUG_DATABASE,
    "audience": AUDIENCE,
    "coverage": COVERAGE,
    "accrualPeriodicity": ACCRUAL_PERIODICITY,
    "accrualPolicy": ACCRUAL_POLICY,
    "exampleIdentifier": "https://vocab.danielberanek.cz/dio-odi/#DIO",
    "uriRegexPattern": r"^https://vocab\.danielberanek\.cz/dio-odi/#[A-Za-z][A-Za-z0-9._~-]*$",
}
LIST_FIELDS: dict[str, list[Any]] = {
    "naturalLanguage": ["http://lexvo.org/id/iso639-1/en"],
    "keywords": KEYWORDS,
    "metadataVoc": METADATA_VOCABULARIES,
    "publication": [
        "https://doi.org/10.5281/zenodo.23272897",
        "https://doi.org/10.5281/zenodo.21610934",
    ],
    "accrualMethod": ACCRUAL_METHOD,
    "competencyQuestion": COMPETENCY_QUESTIONS,
}


class EnrichmentError(RuntimeError):
    """Raised when an existing record cannot be safely enriched."""


def empty(value: Any) -> bool:
    return value is None or value == "" or value == [] or value == {}


def item_key(value: Any) -> str:
    if isinstance(value, dict):
        for key in ("@id", "id", "uri", "notation", "value"):
            if value.get(key) is not None:
                return str(value[key])
    return str(value)


def collection_items(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict) and isinstance(payload.get("collection"), list):
        return [item for item in payload["collection"] if isinstance(item, dict)]
    if isinstance(payload, dict) and isinstance(payload.get("member"), list):
        return [item for item in payload["member"] if isinstance(item, dict)]
    return []


def require_get(path: str, api_key: str) -> Any:
    status, payload = publisher.api_request("GET", path, api_key)
    if status != 200 or payload is None:
        raise EnrichmentError(f"SocioPortal GET {path.split('?')[0]} returned HTTP {status}.")
    return payload


def fetch_ontology(api_key: str) -> dict[str, Any]:
    query = urlencode({
        "display": "acronym,name,administeredBy,viewingRestriction,summaryOnly,hasDomain,group,sampleQueries,ontologyType"
    })
    record = require_get(f"/ontologies/{ACRONYM}?{query}", api_key)
    if not publisher.verify_ontology_record(record, ADMIN_USERNAME):
        raise EnrichmentError("The DIO-ODI ontology identity or administrator did not match; no metadata was changed.")
    return record


def fetch_submission(api_key: str) -> dict[str, Any]:
    fields = (
        "submissionId,version,URI,hasOntologyLanguage,pullLocation,submissionStatus,"
        "contact,hasCreator,curatedBy,copyrightHolder,abstract,hasFormalityLevel,"
        "hasOntologySyntax,naturalLanguage,isOfType,documentation,repository,"
        "bugDatabase,audience,coverage,accrualPeriodicity,accrualPolicy,"
        "exampleIdentifier,uriRegexPattern,keywords,metadataVoc,publication,"
        "accrualMethod,competencyQuestion,description,homepage,hasLicense,"
        "preferredNamespaceUri,preferredNamespacePrefix,released,versionIRI"
    )
    query = urlencode({"display": fields})
    record = require_get(
        f"/ontologies/{ACRONYM}/submissions/{SUBMISSION_ID}?{query}",
        api_key,
    )
    if str(record.get("submissionId", "")) != SUBMISSION_ID:
        raise EnrichmentError("The requested submission ID did not match the returned record.")
    if str(record.get("version", "")) != VERSION:
        raise EnrichmentError("Submission 1 is not version 0.2.2; no metadata was changed.")
    if publisher.uri_value(record.get("URI")) != ONTOLOGY_URI:
        raise EnrichmentError("Submission 1 has a different canonical URI; no metadata was changed.")
    if publisher.field_uri_tail(record.get("hasOntologyLanguage")) != "SKOS":
        raise EnrichmentError("Submission 1 is not a SKOS submission; no metadata was changed.")
    if publisher.uri_value(record.get("pullLocation")) != SOURCE_URL:
        raise EnrichmentError("Submission 1 uses a different source URL; no metadata was changed.")
    return record


def agent_matches(record: dict[str, Any]) -> bool:
    if (
        record.get("name") != AUTHOR_NAME
        or str(record.get("email", "")).casefold() != AUTHOR_EMAIL.casefold()
        or str(record.get("agentType", "")).casefold() != "person"
    ):
        return False
    identifiers = record.get("identifiers") or []
    expected_notation = f"ORCID:{AUTHOR_ORCID}"
    for item in identifiers:
        if not isinstance(item, dict):
            continue
        if item.get("notation") == AUTHOR_ORCID and item.get("schemaAgency") == "ORCID":
            return True
        # SocioPortal may serialize an embedded Agent identifier as only its
        # identifier resource URI instead of its notation/schemaAgency fields.
        identifier_uri = str(item.get("id") or item.get("@id") or "")
        if identifier_uri.rstrip("/").rsplit("/", 1)[-1] == expected_notation:
            return True
    return False


def fetch_author_agents(api_key: str) -> list[dict[str, Any]]:
    query = urlencode({
        "email": AUTHOR_EMAIL,
        "display": "name,email,agentType,homepage,identifiers,creator",
        "page": 1,
        "pagesize": 100,
    })
    payload = require_get(f"/agents?{query}", api_key)
    return collection_items(payload)


def agent_uri(record: dict[str, Any]) -> str:
    value = record.get("@id") or record.get("id")
    return str(value) if value is not None else ""


def summarize_agent_candidate(record: dict[str, Any]) -> dict[str, Any]:
    identifiers = record.get("identifiers") or []
    identifier_summaries = []
    for item in identifiers:
        if isinstance(item, dict):
            identifier_summaries.append({
                key: item.get(key)
                for key in ("notation", "schemaAgency", "@id", "id")
                if item.get(key) is not None
            })
        else:
            identifier_summaries.append({"value": str(item)})
    return {
        "id": agent_uri(record),
        "name": record.get("name"),
        "agent_type": record.get("agentType"),
        "homepage": record.get("homepage"),
        "identifiers": identifier_summaries,
        "orcid_identifiers": [
            item for item in identifier_summaries
            if item.get("schemaAgency") == "ORCID"
            or str(item.get("id", item.get("@id", ""))).rstrip("/").rsplit("/", 1)[-1].startswith("ORCID:")
        ],
        "identifier_count": len(identifier_summaries),
    }


def ensure_author_agent(api_key: str) -> tuple[str | None, str, list[dict[str, Any]]]:
    matches = fetch_author_agents(api_key)
    exact = [item for item in matches if agent_matches(item)]
    if len(exact) == 1:
        uri = agent_uri(exact[0])
        return (uri, "EXISTING_VERIFIED", []) if uri else (None, "EXISTING_WITHOUT_READABLE_URI", [])
    if len(exact) > 1:
        return None, "AMBIGUOUS_EXISTING_AGENT", [
            summarize_agent_candidate(item) for item in exact
        ]

    # An e-mail match with different identity details is a conflict, not a cue
    # to create a second author record or overwrite the existing one.
    if matches:
        return None, "EMAIL_MATCH_IDENTITY_CONFLICT", [
            summarize_agent_candidate(item) for item in matches
        ]

    payload = {
        "agentType": "person",
        "name": AUTHOR_NAME,
        "homepage": AUTHOR_HOMEPAGE,
        "email": AUTHOR_EMAIL,
        "identifiers": [{
            "notation": AUTHOR_ORCID,
            "schemaAgency": "ORCID",
            "creator": ADMIN_URI,
        }],
        "affiliations": [],
        "creator": ADMIN_URI,
    }
    # Always read back after POST. A non-2xx response may still have written.
    publisher.api_request("POST", "/agents", api_key, payload)
    after = fetch_author_agents(api_key)
    exact_after = [item for item in after if agent_matches(item)]
    if len(exact_after) == 1 and agent_uri(exact_after[0]):
        return agent_uri(exact_after[0]), "CREATED_READBACK_VERIFIED", []
    if len(exact_after) > 1:
        return None, "AMBIGUOUS_AFTER_CREATE", [
            summarize_agent_candidate(item) for item in exact_after
        ]
    return None, "CREATE_NOT_VERIFIED", [
        summarize_agent_candidate(item) for item in after
    ]


def build_submission_patch(
    current: dict[str, Any],
    creator_uri: str | None,
) -> dict[str, Any]:
    patch: dict[str, Any] = {}

    for field, desired in SINGLE_FIELDS.items():
        if empty(current.get(field)):
            patch[field] = desired

    for field, desired_items in LIST_FIELDS.items():
        existing = current.get(field)
        existing_items = existing if isinstance(existing, list) else ([] if empty(existing) else [existing])
        existing_keys = {item_key(item) for item in existing_items}
        merged = list(existing_items)
        changed = False
        for item in desired_items:
            if item_key(item) not in existing_keys:
                merged.append(item)
                existing_keys.add(item_key(item))
                changed = True
        if changed:
            patch[field] = merged

    if empty(current.get("contact")):
        patch["contact"] = [{"name": AUTHOR_NAME, "email": AUTHOR_EMAIL}]

    if creator_uri:
        for field in ("hasCreator", "curatedBy"):
            existing = current.get(field)
            existing_items = existing if isinstance(existing, list) else ([] if empty(existing) else [existing])
            existing_keys = {item_key(item) for item in existing_items}
            if creator_uri not in existing_keys:
                patch[field] = list(existing_items) + [creator_uri]
        if empty(current.get("copyrightHolder")):
            patch["copyrightHolder"] = creator_uri

    # Release identity is deliberately immutable in this operation.
    protected = {"version", "versionIRI", "URI", "pullLocation", "released", "status"}
    if protected.intersection(patch):
        raise EnrichmentError("Internal safeguard: attempted to patch protected release metadata.")
    return patch


def build_ontology_patch(current: dict[str, Any]) -> dict[str, Any]:
    if empty(current.get("sampleQueries")):
        return {"sampleQueries": SAMPLE_QUERIES}
    return {}


def verify_list_contains(actual: Any, expected: list[Any]) -> bool:
    items = actual if isinstance(actual, list) else ([] if empty(actual) else [actual])
    keys = {item_key(item) for item in items}
    return all(item_key(item) in keys for item in expected)


def verify_submission_metadata(record: dict[str, Any], expected: dict[str, Any]) -> list[str]:
    missing: list[str] = []
    for field, value in expected.items():
        actual = record.get(field)
        if field == "contact":
            contacts = actual if isinstance(actual, list) else ([actual] if actual else [])
            if not any(
                isinstance(item, dict)
                and item.get("name") == AUTHOR_NAME
                and str(item.get("email", "")).casefold() == AUTHOR_EMAIL.casefold()
                for item in contacts
            ):
                missing.append(field)
        elif isinstance(value, list):
            if not verify_list_contains(actual, value):
                missing.append(field)
        elif field == "copyrightHolder":
            if item_key(actual) != item_key(value):
                missing.append(field)
        elif item_key(actual) != item_key(value):
            missing.append(field)
    return missing


def verify_ontology_metadata(record: dict[str, Any], expected: dict[str, Any]) -> list[str]:
    missing: list[str] = []
    for field, value in expected.items():
        if field == "sampleQueries" and not verify_list_contains(record.get(field), value):
            missing.append(field)
    return missing


def patch_and_verify(
    path: str,
    payload: dict[str, Any],
    api_key: str,
    read_back: Callable[[str], dict[str, Any]],
    verify: Callable[[dict[str, Any], dict[str, Any]], list[str]],
    label: str,
) -> int | None:
    status, _ = publisher.api_request("PATCH", path, api_key, payload)
    # A server-side error can occur after persistence (e.g. post-save indexing).
    # Read-after-write is authoritative; never blindly repeat a PATCH.
    updated = read_back(api_key)
    missing = verify(updated, payload)
    if missing:
        raise EnrichmentError(
            f"{label} PATCH returned HTTP {status}; read-back verification is incomplete for: "
            + ", ".join(sorted(set(missing)))
        )
    return status


def perform_enrichment(api_key: str) -> dict[str, Any]:
    ontology = fetch_ontology(api_key)
    submission = fetch_submission(api_key)

    creator_uri, agent_status, agent_candidates = ensure_author_agent(api_key)
    submission_patch = build_submission_patch(submission, creator_uri)
    ontology_patch = build_ontology_patch(ontology)

    writes: list[str] = []
    expected = dict(submission_patch)

    response_statuses: dict[str, int | None] = {}

    if ontology_patch:
        response_statuses["ontology"] = patch_and_verify(
            f"/ontologies/{ACRONYM}",
            ontology_patch,
            api_key,
            fetch_ontology,
            verify_ontology_metadata,
            "Ontology metadata",
        )
        writes.extend(ontology_patch.keys())

    if submission_patch:
        response_statuses["submission"] = patch_and_verify(
            f"/ontologies/{ACRONYM}/submissions/{SUBMISSION_ID}",
            submission_patch,
            api_key,
            fetch_submission,
            verify_submission_metadata,
            "Submission metadata",
        )
        writes.extend(submission_patch.keys())

    # Read-after-write verification; no release identity field was patched.
    updated_ontology = fetch_ontology(api_key)
    updated_submission = fetch_submission(api_key)
    missing = verify_submission_metadata(updated_submission, expected)
    if ontology_patch and not verify_list_contains(
        updated_ontology.get("sampleQueries"), SAMPLE_QUERIES
    ):
        missing.append("ontology.sampleQueries")

    if missing:
        raise EnrichmentError(
            "Metadata PATCH was accepted but read-back verification is incomplete for: "
            + ", ".join(sorted(set(missing)))
        )

    return {
        "provider": "socioportal",
        "operation": "enrich_metadata",
        "result": "METADATA_ENRICHED_AND_VERIFIED" if writes else "ALREADY_COMPLETE",
        "acronym": ACRONYM,
        "submission_id": SUBMISSION_ID,
        "version": VERSION,
        "agent_status": agent_status,
        "agent_candidates": agent_candidates,
        "ontology_fields_updated": sorted(ontology_patch),
        "submission_fields_updated": sorted(submission_patch),
        "read_back_verified": True,
        "protected_release_fields_unchanged": True,
        "write_performed": bool(writes) or agent_status == "CREATED_READBACK_VERIFIED",
        "api_http_statuses": response_statuses,
        "readback_authoritative": True,
    }


def main() -> int:
    api_key = os.environ.get(API_KEY_ENV, "").strip()
    if not api_key:
        print(json.dumps({"provider": "socioportal", "status": "API_KEY_ABSENT"}))
        return 2
    try:
        result = perform_enrichment(api_key)
    except EnrichmentError as exc:
        # Never print raw API payloads; the exception contains no request body.
        print(json.dumps({
            "provider": "socioportal",
            "operation": "enrich_metadata",
            "result": "FAILED_SAFE",
            "error": str(exc),
            "write_performed": "unknown_or_partial",
        }))
        return 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as handle:
            handle.write("\n## SocioPortal metadata enrichment — DIO-ODI\n\n")
            handle.write(f"- Result: **{result['result']}**\n")
            handle.write(f"- Submission: {result['submission_id']} / v{result['version']}\n")
            handle.write(f"- Author Agent: {result['agent_status']}\n")
            handle.write(f"- Ontology metadata fields updated: {', '.join(result['ontology_fields_updated']) or 'none'}\n")
            handle.write(f"- Submission metadata fields updated: {', '.join(result['submission_fields_updated']) or 'none'}\n")
            handle.write("- Read-back verification: **passed**\n")
            handle.write("- Release identity and pull URL: **not changed**\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
