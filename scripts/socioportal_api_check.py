#!/usr/bin/env python3
"""Read-only authentication and acronym-availability check for SocioPortal.

The API key is read from SOCIOPORTAL_API_KEY, sent only in the Authorization
header, and never printed, persisted, or added to a request URL. No writes occur.
"""
from __future__ import annotations

import json
import os
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_BASE_URL = "https://api.socioportal.org"
API_ENDPOINT = "/ontologies"
TARGET_ACRONYM = "DIO-ODI"
TIMEOUT_SECONDS = 30


def get_response(path: str, api_key: str) -> tuple[int | None, bytes | None]:
    """Return HTTP status and body; never expose response bodies from errors."""
    request = Request(
        f"{API_BASE_URL}{path}",
        headers={
            "Accept": "application/json",
            "Authorization": f"apikey token={api_key}",
            "User-Agent": "api-integr-runner/1.0 (read-only SocioPortal check)",
        },
        method="GET",
    )
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return int(getattr(response, "status", 200)), response.read()
    except HTTPError as error:
        return int(error.code), None
    except (URLError, TimeoutError, OSError):
        return None, None


def perform_check(api_key: str) -> dict[str, Any]:
    """Authenticate with one collection GET and check the planned acronym."""
    query = urlencode({"page": 1, "pagesize": 1, "display": "acronym,name"})
    status_code, raw_body = get_response(f"{API_ENDPOINT}?{query}", api_key)

    if status_code is None:
        return {"provider": "socioportal", "status": "UNREACHABLE", "read_only": True}
    if status_code in (401, 403):
        return {
            "provider": "socioportal",
            "status": "REJECTED",
            "http_status": status_code,
            "read_only": True,
        }
    if status_code == 429:
        return {
            "provider": "socioportal",
            "status": "RATE_LIMITED",
            "http_status": status_code,
            "read_only": True,
        }
    if status_code != 200 or raw_body is None:
        return {
            "provider": "socioportal",
            "status": "HTTP_ERROR",
            "http_status": status_code,
            "read_only": True,
        }

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {
            "provider": "socioportal",
            "status": "INVALID_RESPONSE",
            "http_status": status_code,
            "read_only": True,
        }

    if isinstance(payload, dict) and isinstance(payload.get("collection"), list):
        item_count = len(payload["collection"])
        total_count = payload.get("totalCount")
    elif isinstance(payload, list):
        item_count = len(payload)
        total_count = None
    else:
        return {
            "provider": "socioportal",
            "status": "INVALID_RESPONSE",
            "http_status": status_code,
            "read_only": True,
        }

    acronym_code, _ = get_response(f"{API_ENDPOINT}/{TARGET_ACRONYM}", api_key)
    if acronym_code == 404:
        acronym_status = "AVAILABLE"
    elif acronym_code == 200:
        acronym_status = "IN_USE"
    else:
        acronym_status = "INDETERMINATE"

    result: dict[str, Any] = {
        "provider": "socioportal",
        "status": "AUTHENTICATED",
        "http_status": status_code,
        "read_only": True,
        "target_acronym": TARGET_ACRONYM,
        "target_acronym_status": acronym_status,
        "returned_items": item_count,
    }
    if isinstance(total_count, int):
        result["reported_total"] = total_count
    return result


def write_summary(result: dict[str, Any]) -> None:
    """Append a minimal, credential-free GitHub Actions job summary."""
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    lines = [
        "## SocioPortal API check",
        "",
        f"- Authentication: **{result['status']}**",
        f"- Endpoint: `GET {API_ENDPOINT}`",
        "- Access: read-only; no ontology or submission was created or changed.",
    ]
    if result.get("http_status") is not None:
        lines.append(f"- HTTP status: `{result['http_status']}`")
    if result.get("target_acronym_status") is not None:
        lines.append(
            f"- Acronym `{TARGET_ACRONYM}`: **{result['target_acronym_status']}**"
        )
    if result.get("returned_items") is not None:
        lines.append(f"- Returned items in sample page: `{result['returned_items']}`")
    if result.get("reported_total") is not None:
        lines.append(f"- API-reported total: `{result['reported_total']}`")
    with open(summary_path, "a", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def main() -> int:
    api_key = os.environ.get("SOCIOPORTAL_API_KEY", "").strip()
    if not api_key:
        result: dict[str, Any] = {
            "provider": "socioportal",
            "status": "ABSENT",
            "read_only": True,
        }
        print(json.dumps(result, sort_keys=True))
        write_summary(result)
        return 2

    result = perform_check(api_key)
    print(json.dumps(result, sort_keys=True))
    write_summary(result)
    return 0 if result["status"] == "AUTHENTICATED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
