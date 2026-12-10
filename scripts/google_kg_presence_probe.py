#!/usr/bin/env python3
"""Read-only Google Knowledge Graph lookup for the DIO/ODI Manifest MID."""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_ENDPOINT = "https://kgsearch.googleapis.com/v1/entities:search"
TARGET_MID = "/g/11nvyf2y1y"
EXPECTED_NAME = (
    "Manifest of Digital Identity Optimization (DIO) and Ontology of Digital "
    "Identity (ODI): Canonical Multilingual Edition"
)
API_LIMIT = 10
TIMEOUT_SECONDS = 30


class ProbeError(Exception):
    """Safe, credential-free probe error."""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        default="artifacts/gkg/manifest-presence-snapshot.json",
        help="Path for the raw-response evidence snapshot.",
    )
    return parser.parse_args()


def _contains_mid(value: Any, mid: str) -> bool:
    if isinstance(value, str):
        candidate = value.strip()
        if candidate.startswith("kg:"):
            candidate = candidate[3:]
        if candidate.endswith(mid) or candidate == mid:
            return True
        if candidate.startswith(("https://g.co/kg", "http://g.co/kg")):
            return candidate.rstrip("/").endswith(mid)
    return False


def result_matches_mid(result: dict[str, Any], mid: str) -> bool:
    """Match the requested MID in the JSON-LD entity identifier."""
    if _contains_mid(result.get("@id"), mid):
        return True

    identifiers = result.get("identifier")
    if isinstance(identifiers, list):
        for identifier in identifiers:
            if isinstance(identifier, dict) and _contains_mid(identifier.get("value"), mid):
                return True
    elif isinstance(identifiers, str):
        return _contains_mid(identifiers, mid)
    return False


def fetch_entity(api_key: str, mid: str = TARGET_MID) -> dict[str, Any]:
    """Fetch one public Knowledge Graph entity by its exact Google KG MID."""
    if not api_key or not api_key.strip():
        raise ProbeError("GOOGLE_KG_API_KEY is missing or empty.")

    query = urlencode(
        [
            ("ids", mid),
            ("limit", str(API_LIMIT)),
            ("indent", "true"),
            ("key", api_key),
        ]
    )
    request = Request(
        f"{API_ENDPOINT}?{query}",
        headers={"Accept": "application/json"},
        method="GET",
    )

    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            status = getattr(response, "status", 200)
            body = response.read()
    except HTTPError as error:
        # Never include the request URL or raw exception: the key is a query parameter.
        raise ProbeError(f"Google Knowledge Graph API returned HTTP {error.code}.") from None
    except (URLError, TimeoutError, OSError):
        raise ProbeError("Google Knowledge Graph API request failed at the transport layer.") from None

    if status != 200:
        raise ProbeError(f"Google Knowledge Graph API returned HTTP {status}.")

    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ProbeError("Google Knowledge Graph API returned invalid JSON.") from None

    if not isinstance(payload, dict):
        raise ProbeError("Google Knowledge Graph API returned an unexpected JSON structure.")
    elements = payload.get("itemListElement", [])
    if not isinstance(elements, list):
        raise ProbeError("Google Knowledge Graph API returned an invalid itemListElement.")
    return payload


def build_snapshot(
    payload: dict[str, Any],
    *,
    observed_at: str,
    mid: str = TARGET_MID,
    expected_name: str = EXPECTED_NAME,
) -> dict[str, Any]:
    elements = payload.get("itemListElement", [])
    matches: list[dict[str, Any]] = []

    for element in elements:
        if not isinstance(element, dict):
            continue
        result = element.get("result")
        if isinstance(result, dict) and result_matches_mid(result, mid):
            matches.append(element)

    # Exact-ID lookup should identify one entity. Multiple matches are retained
    # in the snapshot but explicitly flagged for review.
    entity = matches[0].get("result") if len(matches) == 1 else None
    actual_name = entity.get("name") if isinstance(entity, dict) else None
    name_matches = actual_name == expected_name if isinstance(actual_name, str) else False

    if not matches:
        status = "NOT_FOUND"
    elif len(matches) > 1:
        status = "MULTIPLE_ID_MATCHES"
    elif name_matches:
        status = "EXACT_ID_AND_NAME_MATCH"
    else:
        status = "ID_FOUND_NAME_VARIANCE"

    return {
        "snapshot_schema": "dio:gkg-presence-snapshot:1",
        "provider": "Google Knowledge Graph Search API",
        "endpoint": API_ENDPOINT,
        "observed_at": observed_at,
        "lookup": {
            "mid": mid,
            "expected_name": expected_name,
            "limit": API_LIMIT,
        },
        "status": status,
        "presence": bool(matches),
        "matched_entity_count": len(matches),
        "matched_entity": entity,
        "matched_result_score": (
            matches[0].get("resultScore") if len(matches) == 1 else None
        ),
        "raw_response": payload,
    }


def write_step_summary(snapshot: dict[str, Any]) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if not summary_path:
        return

    entity = snapshot.get("matched_entity") or {}
    name = entity.get("name") if isinstance(entity, dict) else None
    lines = [
        "## Google Knowledge Graph — Manifest presence probe",
        "",
        f"- **Status:** `{snapshot['status']}`",
        f"- **MID:** `{snapshot['lookup']['mid']}`",
        f"- **Returned name:** {name or 'Not returned'}",
        f"- **Observed at:** {snapshot['observed_at']}",
        f"- **Raw response artifact:** `manifest-presence-snapshot.json`",
        "",
    ]
    with Path(summary_path).open("a", encoding="utf-8") as handle:
        handle.write("\n".join(lines))


def run_probe(api_key: str, output_path: str | Path) -> dict[str, Any]:
    payload = fetch_entity(api_key)
    observed_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    snapshot = build_snapshot(payload, observed_at=observed_at)

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    write_step_summary(snapshot)
    return snapshot


def main() -> int:
    args = parse_args()
    api_key = os.environ.get("GOOGLE_KG_API_KEY", "")
    try:
        snapshot = run_probe(api_key, args.output)
    except ProbeError as error:
        print(f"GKG_PROBE_RESULT: FAILED — {error}", file=sys.stderr)
        return 1
    except OSError:
        print("GKG_PROBE_RESULT: FAILED — snapshot could not be written.", file=sys.stderr)
        return 1

    print(json.dumps({
        "result": snapshot["status"],
        "mid": snapshot["lookup"]["mid"],
        "name": (
            snapshot["matched_entity"].get("name")
            if snapshot.get("matched_entity") else None
        ),
        "result_count": len(snapshot["raw_response"].get("itemListElement", [])),
        "snapshot": args.output,
    }, ensure_ascii=False, indent=2))

    return 0 if snapshot["status"] == "EXACT_ID_AND_NAME_MATCH" else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("GKG probe interrupted.", file=sys.stderr)
        raise SystemExit(130)
