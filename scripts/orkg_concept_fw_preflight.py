#!/usr/bin/env python3
"""Read-only preflight for adding the DIO Conceptual Framework paper to ORKG."""
from __future__ import annotations

import json
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

DOI = "10.5281/zenodo.23305929"
ZENODO_RECORD_ID = "23305929"
EXPECTED_TITLE = (
    "Digital Identity Optimization (DIO): A Conceptual Framework for "
    "Entity-Based Visibility in the Age of AI-Mediated Search"
)

TOKEN_URL = "https://accounts.orkg.org/realms/orkg/protocol/openid-connect/token"
ORKG_BASE = "https://orkg.org"
ZENODO_API = f"https://zenodo.org/api/records/{ZENODO_RECORD_ID}"
PAPER_MEDIA = "application/vnd.orkg.paper.v2+json"
FIELD_TERMS = (
    "information", "computer", "communication", "digital", "media",
    "knowledge", "information retrieval", "information systems",
    "business", "marketing", "linguistics",
)


def request_bytes(url: str, *, method: str = "GET", headers: dict[str, str] | None = None,
                  data: bytes | None = None) -> tuple[int, object, bytes]:
    request = Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urlopen(request, timeout=40) as response:
            return response.status, response.headers, response.read()
    except HTTPError as error:
        return error.code, error.headers, error.read()
    except (URLError, TimeoutError, OSError):
        raise RuntimeError(f"Network request failed for {url.split('?')[0]}") from None


def get_json(url: str, *, headers: dict[str, str] | None = None) -> dict:
    status, _, body = request_bytes(url, headers=headers)
    if status != 200:
        raise RuntimeError(f"GET request failed (HTTP {status}) for {url.split('?')[0]}")
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError("The remote service returned invalid JSON.") from None
    if not isinstance(payload, dict):
        raise RuntimeError("The remote service returned an unexpected JSON structure.")
    return payload


def obtain_token() -> str:
    username = os.environ.get("ORKG_EMAIL", "").strip()
    password = os.environ.get("ORKG_PASSWORD", "")
    if not username or not password:
        raise RuntimeError("ORKG_EMAIL or ORKG_PASSWORD repository secret is missing.")
    body = urlencode({
        "grant_type": "password",
        "username": username,
        "password": password,
        "client_id": "orkg-client",
    }).encode("utf-8")
    status, _, response = request_bytes(
        TOKEN_URL,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data=body,
    )
    if status != 200:
        raise RuntimeError(f"ORKG identity provider rejected authentication (HTTP {status}).")
    try:
        token_data = json.loads(response.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError("ORKG identity provider returned invalid token JSON.") from None
    token = token_data.get("access_token")
    if not isinstance(token, str) or not token:
        raise RuntimeError("ORKG did not return an access token.")
    return token


def zenodo_metadata() -> dict:
    record = get_json(ZENODO_API, headers={"Accept": "application/json"})
    metadata = record.get("metadata") or {}
    title = metadata.get("title")
    doi = record.get("doi") or metadata.get("doi")
    if title != EXPECTED_TITLE or doi != DOI:
        raise RuntimeError("Zenodo metadata did not match the expected Concept FW DOI and title.")
    creators = metadata.get("creators") or []
    authors = [item.get("name", "") for item in creators if item.get("name")]
    keywords = metadata.get("keywords") or []
    return {
        "title": title,
        "doi": doi,
        "publication_date": metadata.get("publication_date"),
        "version": metadata.get("version"),
        "authors": authors,
        "keywords": keywords,
    }


def lookup_paper(token: str) -> dict:
    query = urlencode({"doi": DOI})
    url = f"{ORKG_BASE}/api/papers?{query}"
    headers = {
        "Accept": PAPER_MEDIA,
        "Content-Type": f"{PAPER_MEDIA};charset=UTF-8",
        "Authorization": f"Bearer {token}",
    }
    status, response_headers, _ = request_bytes(url, method="HEAD", headers=headers)
    if status == 404:
        return {"exists": False, "location": None, "paper": None}
    if status != 200:
        raise RuntimeError(f"ORKG DOI lookup failed (HTTP {status}).")
    location = response_headers.get("Location")
    if not location:
        raise RuntimeError("ORKG found the DOI but returned no Location header.")
    paper_url = urljoin(ORKG_BASE, location)
    paper = get_json(
        paper_url,
        headers={
            "Accept": PAPER_MEDIA,
            "Content-Type": f"{PAPER_MEDIA};charset=UTF-8",
            "Authorization": f"Bearer {token}",
        },
    )
    return {"exists": True, "location": paper_url, "paper": paper}


def research_field_candidates(token: str) -> list[dict]:
    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
    }
    candidates: list[dict] = []
    page = 0
    total_pages = 1
    while page < total_pages and page < 12:
        query = urlencode({
            "page": page,
            "size": 100,
            "visibility": "ALL_LISTED",
        })
        result = get_json(f"{ORKG_BASE}/api/research-fields?{query}", headers=headers)
        content = result.get("content") or []
        for item in content:
            resource = item.get("resource", item)
            if not isinstance(resource, dict):
                continue
            label = resource.get("label") or ""
            if any(term in label.casefold() for term in FIELD_TERMS):
                candidates.append({
                    "id": resource.get("id"),
                    "label": label,
                })
        page_info = result.get("page") or {}
        total_pages = int(page_info.get("total_pages") or (page + 1))
        page += 1
    # Prefer the most directly relevant labels and keep the output manageable.
    def score(item: dict) -> tuple[int, str]:
        label = item["label"].casefold()
        priority = (
            "information science", "information systems", "information retrieval",
            "computer science", "communication", "digital",
        )
        rank = next((i for i, phrase in enumerate(priority) if phrase in label), len(priority))
        return rank, label
    return sorted(candidates, key=score)[:20]


def main() -> int:
    try:
        print("ORKG Concept FW preflight — READ ONLY")
        metadata = zenodo_metadata()
        print("ZENODO_METADATA")
        print(json.dumps(metadata, ensure_ascii=False, indent=2))

        token = obtain_token()
        lookup = lookup_paper(token)
        if lookup["exists"]:
            paper = lookup["paper"] or {}
            print("ORKG_PAPER_STATUS: EXISTS")
            print(f"ORKG_PAPER_URL: {lookup['location']}")
            print(f"ORKG_PAPER_ID: {paper.get('id', 'unknown')}")
            print(f"ORKG_PAPER_TITLE: {paper.get('title', 'unknown')}")
            print(f"ORKG_CONTRIBUTION_COUNT: {len(paper.get('contributions') or [])}")
        else:
            print("ORKG_PAPER_STATUS: NOT_FOUND_BY_DOI")
            print("No paper with this DOI is currently registered in the production ORKG API.")

        fields = research_field_candidates(token)
        print("ORKG_RESEARCH_FIELD_CANDIDATES")
        print(json.dumps(fields, ensure_ascii=False, indent=2))
        print("SAFETY: No ORKG POST, PUT, PATCH, or DELETE request was sent.")
        print("NEXT: Select exactly one existing ORKG research field before preparing any write request.")
        return 0
    except RuntimeError as error:
        print(f"ORKG Concept FW preflight failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
