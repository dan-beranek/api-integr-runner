#!/usr/bin/env python3
"""Idempotent DIO/ODI publication adapter for SocioPortal.

Operations:
  create_ontology   Create the DIO-ODI ontology record, then read it back.
  create_submission Create version 0.2.2 from the canonical remote Turtle URL,
                    then read it back and wait for RDF parsing.

The API key is read only from SOCIOPORTAL_API_KEY and sent in the Authorization
header. Request bodies, contact details, account e-mail values, and credentials
are never logged. There is deliberately no update/delete operation.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

# The workflow executes this file by path, which puts scripts/ rather than
# the repository root at sys.path[0]. Add the sibling module directory once.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import socioportal_publication_preflight as preflight


API_BASE_URL = "https://api.socioportal.org"
API_KEY_ENV = "SOCIOPORTAL_API_KEY"
ACRONYM = "DIO-ODI"
ONTOLOGY_NAME = "DIO/ODI Reference Vocabulary"
ONTOLOGY_URI = "https://vocab.danielberanek.cz/dio-odi/#ReferenceVocabulary"
NAMESPACE_URI = "https://vocab.danielberanek.cz/dio-odi/#"
NAMESPACE_PREFIX = "dio-odi"
LANDING_PAGE = "https://vocab.danielberanek.cz/dio-odi/"
SOURCE_URL = "https://vocab.danielberanek.cz/vocabulary/dio-odi-skos.ttl"
VERSION = "0.2.2"
RELEASE_DATE = "2026-11-09"
LICENSE_URI = "https://creativecommons.org/licenses/by/4.0/"
CONTACT_NAME = "Daniel Beránek"
CONTACT_EMAIL = preflight.PUBLIC_CONTACT_EMAIL
DESCRIPTION = (
    "Canonical SKOS reference vocabulary for Digital Identity Optimization (DIO) "
    "and Ontology of Digital Identity (ODI), containing 40 concepts with stable "
    "concept URIs, preferred and alternative labels, definitions, semantic "
    "relations, provenance and historical notes."
)
POLL_INTERVAL_SECONDS = 10
POLL_ATTEMPTS = 24
TIMEOUT_SECONDS = 45


class AdapterError(RuntimeError):
    """Sanitized, user-safe adapter failure."""


def api_request(
    method: str,
    path: str,
    api_key: str,
    payload: dict[str, Any] | None = None,
) -> tuple[int | None, Any]:
    """Make an API request and return status plus parsed body.

    Do not include raw API response content in raised errors or stdout; the
    response may contain personal contact data.
    """
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    headers = {
        "Accept": "application/json, application/ld+json;q=0.9, */*;q=0.8",
        "Authorization": f"apikey token={api_key}",
        "User-Agent": "api-integr-runner/1.0 (DIO-ODI SocioPortal publisher)",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = Request(f"{API_BASE_URL}{path}", data=data, headers=headers, method=method)
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            status = int(getattr(response, "status", 200))
            raw = response.read()
    except HTTPError as error:
        status = int(error.code)
        raw = error.read()
    except (URLError, TimeoutError, OSError):
        return None, None

    if not raw:
        return status, None
    try:
        return status, json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return status, None


def collection_items(payload: Any) -> list[dict[str, Any]] | None:
    if isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict) and isinstance(payload.get("collection"), list):
        items = payload["collection"]
    else:
        return None
    return items if all(isinstance(item, dict) for item in items) else None


def id_tail(value: Any) -> str:
    """Extract the local identifier from a URI or serialized resource."""
    if isinstance(value, dict):
        value = value.get("username") or value.get("acronym") or value.get("@id") or value.get("id")
    if not isinstance(value, str):
        return ""
    return value.rstrip("/").rsplit("/", 1)[-1]


def administered_usernames(ontology: dict[str, Any]) -> set[str]:
    value = ontology.get("administeredBy", [])
    if not isinstance(value, list):
        value = [value]
    return {id_tail(item) for item in value if id_tail(item)}


def verify_ontology_record(ontology: Any, username: str) -> bool:
    if not isinstance(ontology, dict):
        return False
    acronym = ontology.get("acronym")
    name = ontology.get("name")
    admins = administered_usernames(ontology)
    return (
        acronym == ACRONYM
        and name == ONTOLOGY_NAME
        and username in admins
    )


def fetch_ontology(api_key: str) -> tuple[int | None, Any]:
    query = urlencode({"display": "acronym,name,administeredBy,viewingRestriction"})
    return api_request("GET", f"/ontologies/{ACRONYM}?{query}", api_key)


def require_ready_preflight(api_key: str) -> dict[str, Any]:
    result = preflight.perform_check(api_key)
    if result.get("status") != "AUTHENTICATED":
        raise AdapterError(f"SocioPortal API preflight failed: {result.get('status')}.")
    if result.get("target_acronym") != ACRONYM:
        raise AdapterError("Preflight returned an unexpected ontology acronym.")
    username = result.get("admin_username")
    if not isinstance(username, str) or not username.strip():
        raise AdapterError("The author's SocioPortal administrator account could not be resolved.")

    # An existing record is expected after create_ontology. Permit IN_USE at
    # this stage, but the caller must then verify that the exact record belongs
    # to the matched administrator before creating any submission.
    common_checks = (
        result.get("target_acronym_status") in {"AVAILABLE", "IN_USE"}
        and result.get("target_name_status") in {"AVAILABLE", "IN_USE"}
        and result.get("admin_user_status") in {"MATCHED_BY_ORCID", "MATCHED_BY_PUBLIC_CONTACT_EMAIL"}
        and result.get("source_url_status") == 200
        and result.get("source_head_status") == 200
        and result.get("source_version") == VERSION
        and result.get("source_concept_count") == preflight.EXPECTED_CONCEPT_COUNT
        and result.get("source_scheme_structure") == "VALID"
        and result.get("openapi", {}).get("status") == "AVAILABLE"
    )
    if not common_checks:
        details = (
            f"acronym={result.get('target_acronym_status')}, "
            f"name={result.get('target_name_status')}, "
            f"administrator={result.get('admin_user_status')}, "
            f"source_get={result.get('source_url_status')}, "
            f"source_head={result.get('source_head_status')}, "
            f"source_version={result.get('source_version')}, "
            f"concepts={result.get('source_concept_count')}, "
            f"scheme={result.get('source_scheme_structure')}, "
            f"openapi={result.get('openapi', {}).get('status')}"
        )
        raise AdapterError(f"SocioPortal publication preflight is not ready ({details}).")
    return result


def create_ontology(api_key: str) -> dict[str, Any]:
    """Create or safely re-read the canonical ontology record."""
    readiness = require_ready_preflight(api_key)
    username = readiness["admin_username"]

    status, current = fetch_ontology(api_key)
    if status == 200:
        if not verify_ontology_record(current, username):
            raise AdapterError(
                "DIO-ODI already exists, but its name or administrator differs from the intended record; no changes made."
            )
        return {
            "provider": "socioportal",
            "operation": "create_ontology",
            "result": "ALREADY_EXISTS_VERIFIED",
            "acronym": ACRONYM,
            "name": ONTOLOGY_NAME,
            "administrator": username,
            "write_performed": False,
        }
    if status != 404:
        raise AdapterError(f"Could not safely check the ontology record (HTTP {status}).")
    if readiness.get("target_acronym_status") != "AVAILABLE" or readiness.get("target_name_status") != "AVAILABLE":
        raise AdapterError("DIO-ODI or its name is already in use, but the exact ontology record could not be verified; no POST attempted.")

    payload = {
        "acronym": ACRONYM,
        "name": ONTOLOGY_NAME,
        "administeredBy": [username],
        "viewingRestriction": "public",
        "summaryOnly": False,
    }
    post_status, post_body = api_request("POST", "/ontologies", api_key, payload)

    # Read-after-write is authoritative, including when a network failure or
    # conflict obscures the POST response. Never blindly repeat the POST.
    read_status, record = fetch_ontology(api_key)
    if read_status == 200 and verify_ontology_record(record, username):
        return {
            "provider": "socioportal",
            "operation": "create_ontology",
            "result": "CREATED_AND_VERIFIED" if post_status in (200, 201) else "CREATED_READBACK_VERIFIED",
            "http_status": post_status,
            "acronym": ACRONYM,
            "name": ONTOLOGY_NAME,
            "administrator": username,
            "write_performed": True,
        }
    if post_status in (200, 201) and read_status == 200:
        raise AdapterError("Ontology creation returned success, but the read-back identity did not match; no retry attempted.")
    if post_status is None:
        raise AdapterError("The ontology creation request had an indeterminate network outcome; the read-back did not find the resource. Do not retry until rechecked.")
    if post_status == 409:
        raise AdapterError("SocioPortal reported a conflict, but the exact DIO-ODI record could not be verified.")
    raise AdapterError(f"Ontology creation failed (HTTP {post_status}); no automatic retry or cleanup was attempted.")


def submission_id(record: dict[str, Any]) -> str:
    value = record.get("submissionId")
    if value is None:
        value = record.get("submission_id")
    return str(value) if value is not None else ""


def uri_value(value: Any) -> str:
    if isinstance(value, dict):
        value = value.get("@id") or value.get("id") or value.get("uri")
    return str(value) if value is not None else ""


def field_uri_tail(value: Any) -> str:
    if isinstance(value, list):
        return field_uri_tail(value[0]) if value else ""
    if isinstance(value, dict):
        value = value.get("acronym") or value.get("code") or value.get("@id") or value.get("id")
    return id_tail(value)


def version_submissions(api_key: str) -> list[dict[str, Any]]:
    query = urlencode({
        "include_status": "ANY",
        "display": "submissionId,version,URI,hasOntologyLanguage,pullLocation,submissionStatus,contact,description",
    })
    status, body = api_request("GET", f"/ontologies/{ACRONYM}/submissions?{query}", api_key)
    items = collection_items(body)
    if status != 200 or items is None:
        raise AdapterError(f"Could not retrieve existing submissions (HTTP {status}).")
    return items


def verify_existing_submission(record: dict[str, Any]) -> bool:
    return (
        str(record.get("version", "")) == VERSION
        and uri_value(record.get("URI")) == ONTOLOGY_URI
        and field_uri_tail(record.get("hasOntologyLanguage")) == "SKOS"
        and uri_value(record.get("pullLocation")) == SOURCE_URL
    )


def status_codes(record: dict[str, Any]) -> set[str]:
    value = record.get("submissionStatus", [])
    if not isinstance(value, list):
        value = [value]
    result: set[str] = set()
    for item in value:
        if isinstance(item, dict):
            code = item.get("code") or item.get("@id") or item.get("id")
        else:
            code = item
        tail = id_tail(code)
        if tail:
            result.add(tail.upper())
    return result


def fetch_submission(api_key: str, identifier: str) -> tuple[int | None, Any]:
    query = urlencode({
        "display": "submissionId,version,URI,hasOntologyLanguage,pullLocation,submissionStatus,contact,description"
    })
    return api_request("GET", f"/ontologies/{ACRONYM}/submissions/{identifier}?{query}", api_key)


def create_submission(api_key: str) -> dict[str, Any]:
    """Create version 0.2.2 by URL, verify read-back, and watch RDF parsing."""
    readiness = require_ready_preflight(api_key)
    username = readiness["admin_username"]

    ontology_status, ontology = fetch_ontology(api_key)
    if ontology_status != 200 or not verify_ontology_record(ontology, username):
        raise AdapterError("The DIO-ODI ontology record is missing or is not administered by the matched author account.")

    existing = version_submissions(api_key)
    matching = [item for item in existing if str(item.get("version", "")) == VERSION]
    if matching:
        if len(matching) != 1 or not verify_existing_submission(matching[0]):
            raise AdapterError(
                "A submission with version 0.2.2 already exists but does not match the canonical URI, SKOS format, and source URL; no duplicate was created."
            )
        identifier = submission_id(matching[0])
        if not identifier:
            raise AdapterError("Version 0.2.2 exists, but its submission ID could not be resolved.")
        return wait_for_parse(api_key, identifier, "ALREADY_EXISTS_VERIFIED", write_performed=False)

    payload = {
        "URI": ONTOLOGY_URI,
        "version": VERSION,
        "status": "production",
        "hasOntologyLanguage": "SKOS",
        "released": RELEASE_DATE,
        "description": DESCRIPTION,
        "homepage": LANDING_PAGE,
        "hasLicense": LICENSE_URI,
        "preferredNamespaceUri": NAMESPACE_URI,
        "preferredNamespacePrefix": NAMESPACE_PREFIX,
        "pullLocation": SOURCE_URL,
        "contact": [{"name": CONTACT_NAME, "email": CONTACT_EMAIL}],
    }

    post_status, post_body = api_request(
        "POST",
        f"/ontologies/{ACRONYM}/submissions",
        api_key,
        payload,
    )

    # First discover by version to handle a lost POST response without
    # blindly creating another submission.
    latest = version_submissions(api_key)
    matching = [item for item in latest if str(item.get("version", "")) == VERSION]
    if len(matching) != 1 or not verify_existing_submission(matching[0]):
        if post_status is None:
            raise AdapterError(
                "The submission request had an indeterminate network outcome and no exact version 0.2.2 read-back was found. Do not retry until rechecked."
            )
        if post_status == 409:
            raise AdapterError(
                "SocioPortal returned a submission conflict, but no matching version 0.2.2 could be verified."
            )
        raise AdapterError(
            f"Submission creation failed or could not be verified (HTTP {post_status}); no automatic retry or cleanup was attempted."
        )

    identifier = submission_id(matching[0])
    if not identifier:
        raise AdapterError("Submission was created, but the API did not return a readable submission ID.")
    return wait_for_parse(
        api_key,
        identifier,
        "CREATED_AND_VERIFIED" if post_status in (200, 201) else "CREATED_READBACK_VERIFIED",
        write_performed=True,
    )


def sanitize_log_message(value: Any) -> str:
    """Remove contact details and credential-like values from API log text."""
    text_value = str(value or "").replace("\\r", " ").replace("\\n", " ").strip()
    text_value = re.sub(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", "[email redacted]", text_value, flags=re.IGNORECASE)
    text_value = re.sub(
        r"(?i)(authorization|apikey|api[_ -]?key|token)(\s*[:=]\s*)(?:bearer\s+)?[^\s,;]+",
        r"\1\2[redacted]",
        text_value,
    )
    return text_value[:500]


def inspect_admin_log(api_key: str) -> dict[str, Any]:
    """Read only parser ERROR/INFO entries from the ontology admin log."""
    query = urlencode({"severity": "ERROR,INFO"})
    status, payload = api_request("GET", f"/ontologies/{ACRONYM}/admin/log?{query}", api_key)
    if status != 200 or not isinstance(payload, list):
        return {
            "http_status": status,
            "available": False,
            "error_count": None,
            "entries": [],
        }
    entries = []
    error_count = 0
    for item in payload[-20:]:
        if not isinstance(item, dict):
            continue
        severity = str(item.get("severity") or "").upper()
        message = sanitize_log_message(item.get("message"))
        if severity == "ERROR":
            error_count += 1
        if severity in {"ERROR", "INFO"} and message:
            entries.append({"severity": severity, "message": message})
    return {
        "http_status": status,
        "available": True,
        "error_count": error_count,
        "entries": entries,
    }


def inspect_submission(api_key: str) -> dict[str, Any]:
    """Read the current state of the exact canonical v0.2.2 submission.

    This operation performs GET requests only and is safe to run repeatedly.
    """
    readiness = require_ready_preflight(api_key)
    username = readiness["admin_username"]

    ontology_status, ontology = fetch_ontology(api_key)
    if ontology_status != 200 or not verify_ontology_record(ontology, username):
        raise AdapterError("The DIO-ODI ontology record is missing or is not administered by the matched author account.")

    existing = version_submissions(api_key)
    matching = [item for item in existing if str(item.get("version", "")) == VERSION]
    if not matching:
        return {
            "provider": "socioportal",
            "operation": "inspect_submission",
            "result": "SUBMISSION_NOT_FOUND",
            "acronym": ACRONYM,
            "version": VERSION,
            "read_only": True,
        }
    if len(matching) != 1 or not verify_existing_submission(matching[0]):
        raise AdapterError("The SocioPortal version list contains an ambiguous or non-canonical 0.2.2 submission.")

    identifier = submission_id(matching[0])
    if not identifier:
        raise AdapterError("The 0.2.2 submission has no readable submission ID.")
    status, record = fetch_submission(api_key, identifier)
    if status != 200 or not isinstance(record, dict):
        raise AdapterError(f"Could not read back submission {identifier} (HTTP {status}).")

    codes = status_codes(record)
    errors = sorted(code for code in codes if code.startswith("ERROR_"))
    admin_log = inspect_admin_log(api_key)
    if "RDF" in codes:
        state = "PARSED_RDF"
    elif errors or admin_log.get("error_count", 0):
        state = "PARSER_ERROR"
    elif "UPLOADED" in codes:
        state = "UPLOADED_PARSING_PENDING"
    else:
        state = "PROCESSING"

    return {
        "provider": "socioportal",
        "operation": "inspect_submission",
        "result": state,
        "acronym": ACRONYM,
        "version": VERSION,
        "submission_id": identifier,
        "submission_status": sorted(codes),
        "parser_errors": errors,
        "admin_log_available": admin_log.get("available"),
        "admin_log_http_status": admin_log.get("http_status"),
        "admin_log_error_count": admin_log.get("error_count"),
        "admin_log_entries": admin_log.get("entries", []),
        "read_only": True,
        "write_performed": False,
    }


def wait_for_parse(
    api_key: str,
    identifier: str,
    result_label: str,
    write_performed: bool,
) -> dict[str, Any]:
    last_codes: set[str] = set()
    for attempt in range(POLL_ATTEMPTS):
        status, record = fetch_submission(api_key, identifier)
        if status == 200 and isinstance(record, dict):
            last_codes = status_codes(record)
            if "RDF" in last_codes:
                return {
                    "provider": "socioportal",
                    "operation": "create_submission",
                    "result": result_label,
                    "parse_status": "RDF",
                    "version": VERSION,
                    "submission_id": identifier,
                    "acronym": ACRONYM,
                    "write_performed": write_performed,
                }
            errors = sorted(code for code in last_codes if code.startswith("ERROR_"))
            if errors:
                return {
                    "provider": "socioportal",
                    "operation": "create_submission",
                    "result": "SUBMISSION_CREATED_PARSING_FAILED",
                    "parse_status": errors,
                    "version": VERSION,
                    "submission_id": identifier,
                    "acronym": ACRONYM,
                    "write_performed": write_performed,
                }
        elif status in (401, 403, 404):
            raise AdapterError(f"Submission read-back failed (HTTP {status}) for submission {identifier}.")
        if attempt + 1 < POLL_ATTEMPTS:
            time.sleep(POLL_INTERVAL_SECONDS)

    return {
        "provider": "socioportal",
        "operation": "create_submission",
        "result": "SUBMISSION_CREATED_PARSE_PENDING",
        "parse_status": sorted(last_codes) if last_codes else ["NO_STATUS_RETURNED"],
        "version": VERSION,
        "submission_id": identifier,
        "acronym": ACRONYM,
        "write_performed": write_performed,
    }


def write_summary(result: dict[str, Any]) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    lines = [
        f"## SocioPortal {result.get('operation')}",
        "",
        f"- Result: **{result.get('result')}**",
        f"- Ontology: `{ACRONYM}`",
    ]
    if result.get("administrator"):
        lines.append(f"- Administrator: `{result['administrator']}`")
    if result.get("version"):
        lines.append(f"- Version: `{result['version']}`")
    if result.get("submission_id"):
        lines.append(f"- Submission ID: `{result['submission_id']}`")
    if result.get("parse_status"):
        lines.append(f"- Parser status: `{result['parse_status']}`")
    lines.append(f"- Write performed by this run: **{result.get('write_performed')}**")
    with open(path, "a", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in {"create_ontology", "create_submission", "inspect_submission"}:
        print("Usage: python scripts/socioportal_publish.py create_ontology|create_submission|inspect_submission", file=sys.stderr)
        return 2
    api_key = os.environ.get(API_KEY_ENV, "").strip()
    if not api_key:
        print(f"Required GitHub Actions secret is missing: {API_KEY_ENV}", file=sys.stderr)
        return 2
    try:
        if sys.argv[1] == "create_ontology":
            result = create_ontology(api_key)
        elif sys.argv[1] == "create_submission":
            result = create_submission(api_key)
        else:
            result = inspect_submission(api_key)
    except AdapterError as error:
        print(f"SocioPortal publication failed safely: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    write_summary(result)
    if result.get("result") in {"SUBMISSION_CREATED_PARSING_FAILED", "PARSER_ERROR"}:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
