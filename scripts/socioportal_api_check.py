#!/usr/bin/env python3
"""Read-only authentication check for the SocioPortal OntoPortal REST API.

The API key is read from the SOCIOPORTAL_API_KEY environment variable, sent
only in the Authorization header, and never printed, persisted, or added to
the request URL. This module performs no write operations.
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
TIMEOUT_SECONDS = 30


def perform_check(api_key: str) -> dict[str, Any]:
    """Make one bounded GET request and return a sanitized result."""
    query = urlencode({"page": 1, "pagesize": 1, "display": "acronym,name"})
    request = Request(
        f"{API_BASE_URL}{API_ENDPOINT}?{query}",
        headers={
            "Accept": "application/json",
            "Authorization": f"apikey token={api_key}",
            "User-Agent": "api-integr-runner/1.0 (read-only SocioPortal check)",
        },
        method="GET",
    )

    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            status_code = getattr(response, "status", 200)
            raw_body = response.read()
    except HTTPError as error:
        code = int(error.code)
        if code in (401, 403):
            status = "REJECTED"
        elif code == 429:
            status = "RATE_LIMITED"
        else:
            status = "HTTP_ERROR"
        return {
            "provider": "socioportal",
            "status": status,
            "http_status": code,
            "read_only": True,
        }
    except (URLError, TimeoutError, OSError):
        return {
            "provider": "socioportal",
            "status": "UNREACHABLE",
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

    if isinstance(payload, dict):
        if payload.get("error"):
            return {
                "provider": "socioportal",
                "status": "API_ERROR",
                "http_status": status_code,
                "read_only": True,
            }
        collection = payload.get("collection")
        item_count = len(collection) if isinstance(collection, list) else None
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

    result: dict[str, Any] = {
        "provider": "socioportal",
        "status": "AUTHENTICATED",
        "http_status": status_code,
        "read_only": True,
    }
    if item_count is not None:
        result["returned_items"] = item_count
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
        f"- Result: **{result['status']}**",
        f"- Endpoint: `GET {API_ENDPOINT}`",
        "- Access: read-only; no ontology or submission was created or changed.",
    ]
    if result.get("http_status") is not None:
        lines.append(f"- HTTP status: `{result['http_status']}`")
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
