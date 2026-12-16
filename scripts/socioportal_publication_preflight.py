#!/usr/bin/env python3
"""Read-only preflight for publishing DIO/ODI v0.2.2 to SocioPortal.

No write methods are used. The API key is sent only in the Authorization
header and is never logged. Output intentionally excludes user e-mail values.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_BASE_URL = "https://api.socioportal.org"
API_KEY_ENV = "SOCIOPORTAL_API_KEY"
TARGET_ACRONYM = "DIO-ODI"
TARGET_NAME = "DIO/ODI Reference Vocabulary"
TARGET_ORCID = "0009-0004-0050-0264"
PUBLIC_CONTACT_EMAIL = "dan@danielberanek.cz"
SOURCE_URL = "https://vocab.danielberanek.cz/vocabulary/dio-odi-skos.ttl"
OPENAPI_URL = f"{API_BASE_URL}/openapi.json"
EXPECTED_VERSION = "0.2.2"
EXPECTED_CONCEPT_COUNT = 40
TIMEOUT_SECONDS = 30


def get_response(url: str, api_key: str | None = None, method: str = "GET") -> tuple[int | None, bytes | None]:
    headers = {
        "Accept": "application/json, text/turtle;q=0.9, */*;q=0.8",
        "User-Agent": "api-integr-runner/1.0 (read-only SocioPortal publication preflight)",
    }
    if api_key:
        headers["Authorization"] = f"apikey token={api_key}"
    request = Request(url, headers=headers, method=method)
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return int(getattr(response, "status", 200)), response.read()
    except HTTPError as error:
        return int(error.code), None
    except (URLError, TimeoutError, OSError):
        return None, None


def decode_collection(raw_body: bytes | None) -> tuple[list[dict[str, Any]] | None, int | None]:
    if raw_body is None:
        return None, None
    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, None
    if isinstance(payload, dict) and isinstance(payload.get("collection"), list):
        items = payload["collection"]
        total = payload.get("totalCount")
    elif isinstance(payload, list):
        items = payload
        total = None
    else:
        return None, None
    if not all(isinstance(item, dict) for item in items):
        return None, None
    return items, total if isinstance(total, int) else None


def normalize_orcid(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip().removeprefix("https://orcid.org/").removeprefix("http://orcid.org/")


def match_admin_user(users: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, str]:
    for user in users:
        if normalize_orcid(user.get("orcidId")) == TARGET_ORCID:
            return user, "MATCHED_BY_ORCID"
    for user in users:
        email = user.get("email")
        if isinstance(email, str) and email.strip().casefold() == PUBLIC_CONTACT_EMAIL.casefold():
            return user, "MATCHED_BY_PUBLIC_CONTACT_EMAIL"
    return None, "NO_MATCH"


def inspect_openapi() -> dict[str, Any]:
    status, body = get_response(OPENAPI_URL)
    if status != 200 or body is None:
        return {"status": "UNAVAILABLE", "http_status": status}
    try:
        spec = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {"status": "INVALID_JSON", "http_status": status}
    paths = spec.get("paths", {}) if isinstance(spec, dict) else {}
    selected = {}
    for path in ("/ontologies", "/ontologies/{acronym}/submissions", "/users", "/ontology_formats", "/ontologies/formats"):
        if path in paths:
            selected[path] = sorted(
                method.upper() for method in paths[path]
                if method.lower() in {"get", "post", "put", "patch", "delete"}
            )
    operations = {}
    for path in ("/ontologies", "/ontologies/{acronym}/submissions"):
        for method in ("get", "post"):
            operation = paths.get(path, {}).get(method)
            if not isinstance(operation, dict):
                continue
            request_body = operation.get("requestBody", {})
            content_types = sorted(request_body.get("content", {}).keys()) if isinstance(request_body, dict) else []
            parameters = [
                {
                    "name": item.get("name"),
                    "in": item.get("in"),
                    "required": item.get("required", False),
                    "schema": item.get("schema", {}),
                }
                for item in operation.get("parameters", [])
                if isinstance(item, dict)
            ]
            operations[f"{method.upper()} {path}"] = {
                "summary": operation.get("summary"),
                "request_content_types": content_types,
                "parameters": parameters,
                "responses": sorted(operation.get("responses", {}).keys()),
            }
    return {
        "status": "AVAILABLE",
        "http_status": status,
        "api_version": spec.get("info", {}).get("version") if isinstance(spec, dict) else None,
        "relevant_paths": selected,
        "operations": operations,
        "all_format_paths": [
            path for path in paths
            if "format" in path.lower() or "language" in path.lower()
        ],
    }


def perform_check(api_key: str) -> dict[str, Any]:
    ontology_query = urlencode({
        "page": 1,
        "pagesize": 100,
        "display": "acronym,name",
    })
    status, body = get_response(f"{API_BASE_URL}/ontologies?{ontology_query}", api_key)
    if status is None:
        return {"provider": "socioportal", "status": "UNREACHABLE", "read_only": True}
    if status in (401, 403):
        return {"provider": "socioportal", "status": "REJECTED", "http_status": status, "read_only": True}
    if status != 200:
        return {"provider": "socioportal", "status": "HTTP_ERROR", "http_status": status, "read_only": True}

    ontologies, total_count = decode_collection(body)
    if ontologies is None:
        return {"provider": "socioportal", "status": "INVALID_RESPONSE", "http_status": status, "read_only": True}

    acronym_status_code, _ = get_response(f"{API_BASE_URL}/ontologies/{TARGET_ACRONYM}", api_key)
    acronym_status = "AVAILABLE" if acronym_status_code == 404 else "IN_USE" if acronym_status_code == 200 else "INDETERMINATE"
    name_status = "IN_USE" if any(
        isinstance(item.get("name"), str)
        and item["name"].strip().casefold() == TARGET_NAME.casefold()
        for item in ontologies
    ) else "AVAILABLE"

    user_query = urlencode({
        "page": 1,
        "pagesize": 100,
        "display": "username,firstName,lastName,orcidId,email",
    })
    users_status, users_body = get_response(f"{API_BASE_URL}/users?{user_query}", api_key)
    users, user_total = decode_collection(users_body) if users_status == 200 else (None, None)
    matched_user, user_match_status = match_admin_user(users) if users is not None else (None, "USER_LOOKUP_UNAVAILABLE")
    username = matched_user.get("username") if matched_user else None
    email_match = bool(matched_user and isinstance(matched_user.get("email"), str) and matched_user["email"].strip())

    source_status, source_body = get_response(SOURCE_URL)
    source_head_status, _ = get_response(SOURCE_URL, method="HEAD")
    source_text = source_body.decode("utf-8", "replace") if source_body is not None else ""
    concept_count = len(re.findall(r"(?m)^dio-odi:[A-Za-z0-9_-]+\s+a\s+skos:Concept\s*;", source_text))
    version_ok = f'owl:versionInfo "{EXPECTED_VERSION}"' in source_text
    scheme_ok = "a skos:ConceptScheme" in source_text and "skos:hasTopConcept" in source_text
    source_ok = source_status == 200 and source_head_status == 200 and concept_count == EXPECTED_CONCEPT_COUNT and version_ok and scheme_ok
    source_sha = hashlib.sha256(source_body).hexdigest() if source_body is not None else None

    openapi = inspect_openapi()
    ready = (
        acronym_status == "AVAILABLE"
        and name_status == "AVAILABLE"
        and matched_user is not None
        and source_ok
        and openapi.get("status") == "AVAILABLE"
    )
    result: dict[str, Any] = {
        "provider": "socioportal",
        "status": "AUTHENTICATED",
        "read_only": True,
        "target_acronym": TARGET_ACRONYM,
        "target_acronym_status": acronym_status,
        "target_name_status": name_status,
        "admin_user_status": user_match_status,
        "admin_username": username,
        "admin_orcid_match": user_match_status == "MATCHED_BY_ORCID",
        "contact_email_available": bool(PUBLIC_CONTACT_EMAIL),
        "account_email_available": email_match,
        "ontology_collection_status": status,
        "ontology_collection_items": len(ontologies),
        "source_url_status": source_status,
        "source_head_status": source_head_status,
        "source_concept_count": concept_count,
        "source_version": EXPECTED_VERSION if version_ok else "MISMATCH",
        "source_scheme_structure": "VALID" if scheme_ok else "INVALID",
        "source_sha256": source_sha,
        "openapi": openapi,
        "ready_for_record_creation": ready,
    }
    if total_count is not None:
        result["reported_ontology_total"] = total_count
    if users_status is not None:
        result["users_http_status"] = users_status
    if user_total is not None:
        result["reported_user_total"] = user_total
    return result


def write_summary(result: dict[str, Any]) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    lines = [
        "## SocioPortal publication preflight",
        "",
        f"- API authentication: **{result.get('status')}**",
        f"- Canonical acronym `{TARGET_ACRONYM}`: **{result.get('target_acronym_status', 'NOT_CHECKED')}**",
        f"- Ontology name: **{result.get('target_name_status', 'NOT_CHECKED')}**",
        f"- Administrator mapping: **{result.get('admin_user_status', 'NOT_CHECKED')}**",
        f"- Public contact e-mail available in matched account: **{result.get('contact_email_available', False)}**",
        f"- SKOS URL GET status: `{result.get('source_url_status', 'NOT_CHECKED')}`",
        f"- SKOS URL HEAD status: `{result.get('source_head_status', 'NOT_CHECKED')}`",
        f"- Concepts detected: `{result.get('source_concept_count', 'NOT_CHECKED')}`",
        f"- SKOS version: `{result.get('source_version', 'NOT_CHECKED')}`",
        f"- OpenAPI description: **{result.get('openapi', {}).get('status', 'NOT_CHECKED')}**",
        f"- Ready for ontology record creation: **{result.get('ready_for_record_creation', False)}**",
        "- Access: read-only; no ontology or submission was created or changed.",
    ]
    if result.get("admin_username"):
        lines.insert(6, f"- Matched administrator username: `{result['admin_username']}`")
    if result.get("source_sha256"):
        lines.append(f"- Source SHA-256: `{result['source_sha256']}`")
    openapi = result.get("openapi", {})
    if openapi.get("relevant_paths"):
        lines.extend(["", "### Relevant API paths"])
        lines.extend(f"- `{path}`: {', '.join(methods)}" for path, methods in openapi["relevant_paths"].items())
    if openapi.get("all_format_paths"):
        lines.append(f"- Format/language paths: {', '.join(openapi['all_format_paths'])}")
    with open(summary_path, "a", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def main() -> int:
    api_key = os.environ.get(API_KEY_ENV, "").strip()
    if not api_key:
        result: dict[str, Any] = {"provider": "socioportal", "status": "ABSENT", "read_only": True}
        print(json.dumps(result, sort_keys=True))
        write_summary(result)
        return 2
    result = perform_check(api_key)
    print(json.dumps(result, sort_keys=True))
    write_summary(result)
    return 0 if result.get("status") == "AUTHENTICATED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
