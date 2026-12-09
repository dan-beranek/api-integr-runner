#!/usr/bin/env python3
"""Read-only preflight for the DIO Conceptual Framework DOI family."""
from __future__ import annotations

import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

EXPECTED_TITLE = (
    "Digital Identity Optimization (DIO): A Conceptual Framework for "
    "Entity-Based Visibility in the Age of AI-Mediated Search"
)

# ORKG's primary identifier represents the intellectual work across its versions.
CONCEPT_DOI = "10.5281/zenodo.21839422"
VERSION_AND_REPOSITORY_DOIS = [
    "10.5281/zenodo.21839423",  # Zenodo version record
    "10.2139/ssrn.7247578",     # SSRN copy
    "10.13140/RG.2.2.17127.41120",  # ResearchGate copy
    "10.6084/m9.figshare.33260481",  # Figshare copy
    "10.5281/zenodo.23305929",  # Zenodo version 1.1.0
]
DOIS = [CONCEPT_DOI, *VERSION_AND_REPOSITORY_DOIS]
ZENODO_RECORDS = ["21839423", "23305929"]

TOKEN_URL = "https://accounts.orkg.org/realms/orkg/protocol/openid-connect/token"
ORKG_BASE = "https://orkg.org"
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


def zenodo_metadata(record_id: str) -> dict:
    record = get_json(
        f"https://zenodo.org/api/records/{record_id}",
        headers={"Accept": "application/json"},
    )
    metadata = record.get("metadata") or {}
    title = metadata.get("title")
    doi = record.get("doi") or metadata.get("doi")
    if title != EXPECTED_TITLE or doi not in DOIS:
        raise RuntimeError(f"Zenodo record {record_id} did not match the expected DIO paper.")
    creators = metadata.get("creators") or []
    authors = [item.get("name", "") for item in creators if item.get("name")]
    links = record.get("links") or {}
    return {
        "title": title,
        "version_doi": doi,
        "concept_doi": record.get("conceptdoi") or links.get("parent_doi"),
        "publication_date": metadata.get("publication_date"),
        "version": metadata.get("version"),
        "authors": authors,
        "resource_type": (metadata.get("resource_type") or {}).get("type"),
    }


def lookup_paper(token: str, doi: str) -> dict:
    query = urlencode({"doi": doi})
    url = f"{ORKG_BASE}/api/papers?{query}"
    headers = {
        "Accept": PAPER_MEDIA,
        "Content-Type": f"{PAPER_MEDIA};charset=UTF-8",
        "Authorization": f"Bearer {token}",
    }
    status, response_headers, _ = request_bytes(url, method="HEAD", headers=headers)
    if status == 404:
        return {"doi": doi, "exists": False, "location": None, "paper": None}
    if status != 200:
        raise RuntimeError(f"ORKG DOI lookup failed for {doi} (HTTP {status}).")
    location = response_headers.get("Location")
    if not location:
        raise RuntimeError(f"ORKG found {doi} but returned no Location header.")
    paper_url = urljoin(ORKG_BASE, location)
    paper = get_json(
        paper_url,
        headers={
            "Accept": PAPER_MEDIA,
            "Content-Type": f"{PAPER_MEDIA};charset=UTF-8",
            "Authorization": f"Bearer {token}",
        },
    )
    return {"doi": doi, "exists": True, "location": paper_url, "paper": paper}


def research_field_candidates(token: str) -> list[dict]:
    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
    }
    candidates: list[dict] = []
    page = 0
    total_pages = 1
    while page < total_pages and page < 12:
        query = urlencode({"page": page, "size": 100, "visibility": "ALL_LISTED"})
        result = get_json(f"{ORKG_BASE}/api/research-fields?{query}", headers=headers)
        for item in result.get("content") or []:
            resource = item.get("resource", item)
            if not isinstance(resource, dict):
                continue
            label = resource.get("label") or ""
            if any(term in label.casefold() for term in FIELD_TERMS):
                candidates.append({"id": resource.get("id"), "label": label})
        page_info = result.get("page") or {}
        total_pages = int(page_info.get("total_pages") or (page + 1))
        page += 1

    def score(item: dict) -> tuple[int, str]:
        label = item["label"].casefold()
        priority = (
            "information science", "information systems", "information retrieval",
            "computer science", "communication", "digital",
        )
        rank = next((i for i, phrase in enumerate(priority) if phrase in label), len(priority))
        return rank, label

    return sorted(candidates, key=score)[:20]


def vocabulary_candidates(token: str, endpoint: str, terms: list[str]) -> list[dict]:
    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
    }
    found: dict[str, dict] = {}
    for term in terms:
        query = urlencode({"q": term, "page": 0, "size": 50})
        result = get_json(f"{ORKG_BASE}/api/{endpoint}?{query}", headers=headers)
        for item in result.get("content") or []:
            entity_id = item.get("id")
            label = item.get("label") or ""
            if entity_id:
                found[entity_id] = {"id": entity_id, "label": label}
    return sorted(found.values(), key=lambda item: (item["label"].casefold(), item["id"]))


def contribution_vocabulary(token: str) -> dict:
    return {
        "classes": vocabulary_candidates(
            token, "classes",
            ["Contribution", "Research contribution", "Concept", "Framework", "Theory"],
        ),
        "predicates": vocabulary_candidates(
            token, "predicates",
            ["proposes", "introduces", "describes", "has result", "research contribution", "contribution"],
        ),
    }


def lookup_paper_by_title(token: str) -> dict:
    query = urlencode({"title": EXPECTED_TITLE, "exact": "true"})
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
        raise RuntimeError(f"ORKG exact-title lookup failed (HTTP {status}).")
    location = response_headers.get("Location")
    if not location:
        raise RuntimeError("ORKG found an exact-title match but returned no Location header.")
    paper_url = urljoin(ORKG_BASE, location)
    paper = get_json(paper_url, headers=headers)
    return {"exists": True, "location": paper_url, "paper": paper}


def dio_resource_candidates(token: str) -> list[dict]:
    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
    }
    results: dict[str, dict] = {}
    queries = [
        {"q": "Digital Identity Optimization", "page": 0, "size": 50},
        {"uri": "https://doi.org/10.5281/zenodo.21839422", "page": 0, "size": 50},
    ]
    for params in queries:
        result = get_json(
            f"{ORKG_BASE}/api/resources?{urlencode(params)}",
            headers=headers,
        )
        for item in result.get("content") or []:
            label = item.get("label") or ""
            uri = item.get("uri")
            if (
                label.casefold() == "digital identity optimization"
                or label.casefold() == "digital identity optimization (dio)"
                or uri == "https://doi.org/10.5281/zenodo.21839422"
            ):
                results[item["id"]] = {
                    "id": item.get("id"),
                    "label": label,
                    "classes": item.get("classes") or [],
                    "uri": uri,
                }
    return list(results.values())


def fetch_contribution(token: str, contribution_id: str) -> dict:
    return get_json(
        f"{ORKG_BASE}/api/contributions/{contribution_id}",
        headers={
            "Accept": "application/vnd.orkg.contribution.v2+json",
            "Authorization": f"Bearer {token}",
        },
    )


def fetch_resource(token: str, resource_id: str) -> dict:
    return get_json(
        f"{ORKG_BASE}/api/resources/{resource_id}",
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
        },
    )


def main() -> int:
    try:
        print("ORKG Concept FW DOI-family audit — READ ONLY")
        print(f"PRIMARY_CONCEPT_DOI: {CONCEPT_DOI}")
        print("VERSION_AND_REPOSITORY_DOIS: " + json.dumps(VERSION_AND_REPOSITORY_DOIS))
        print("ZENODO_RECORD_METADATA")
        for record_id in ZENODO_RECORDS:
            print(json.dumps(zenodo_metadata(record_id), ensure_ascii=False))

        token = obtain_token()
        results = [lookup_paper(token, doi) for doi in DOIS]
        title_match = lookup_paper_by_title(token)

        print("ORKG_EXACT_TITLE_LOOKUP")
        if title_match["exists"]:
            paper = title_match["paper"] or {}
            print(json.dumps({
                "status": "EXISTS",
                "paper_id": paper.get("id"),
                "title": paper.get("title"),
                "paper_url": title_match["location"],
                "identifiers": (paper.get("identifiers") or {}).get("doi") or [],
                "research_fields": paper.get("research_fields") or [],
                "contributions": paper.get("contributions") or [],
                "extraction_method": paper.get("extraction_method"),
            }, ensure_ascii=False))
        else:
            print("NOT_FOUND")

        if title_match["exists"]:
            paper = title_match["paper"] or {}
            for contribution_ref in paper.get("contributions") or []:
                contribution_id = contribution_ref.get("id")
                if not contribution_id:
                    continue
                contribution = fetch_contribution(token, contribution_id)
                print("ORKG_CONTRIBUTION_READBACK")
                print(json.dumps({
                    "id": contribution.get("id"),
                    "label": contribution.get("label"),
                    "classes": contribution.get("classes"),
                    "properties": contribution.get("properties"),
                }, ensure_ascii=False, indent=2))

            for resource in dio_resource_candidates(token):
                resource_detail = fetch_resource(token, resource["id"])
                print("ORKG_DIO_RESOURCE_READBACK")
                print(json.dumps({
                    "id": resource_detail.get("id"),
                    "label": resource_detail.get("label"),
                    "uri": resource_detail.get("uri"),
                    "classes": resource_detail.get("classes"),
                }, ensure_ascii=False, indent=2))

        print("ORKG_DOI_LOOKUP_RESULTS")
        for result in results:
            if result["exists"]:
                paper = result["paper"] or {}
                print(json.dumps({
                    "doi": result["doi"],
                    "status": "EXISTS",
                    "paper_id": paper.get("id"),
                    "title": paper.get("title"),
                    "paper_url": result["location"],
                    "identifiers": (paper.get("identifiers") or {}).get("doi") or [],
                    "research_fields": paper.get("research_fields") or [],
                    "contributions": paper.get("contributions") or [],
                    "extraction_method": paper.get("extraction_method"),
                }, ensure_ascii=False))
            else:
                print(json.dumps({"doi": result["doi"], "status": "NOT_FOUND"}, ensure_ascii=False))

        found_ids = sorted({
            str((result["paper"] or {}).get("id"))
            for result in results if result["exists"] and (result["paper"] or {}).get("id")
        })
        print(f"UNIQUE_ORKG_PAPER_IDS: {json.dumps(found_ids)}")
        print("ORKG_RESEARCH_FIELD_CANDIDATES")
        print(json.dumps(research_field_candidates(token), ensure_ascii=False, indent=2))
        print("ORKG_CONTRIBUTION_VOCABULARY_CANDIDATES")
        print(json.dumps(contribution_vocabulary(token), ensure_ascii=False, indent=2))
        print("ORKG_EXISTING_DIO_RESOURCES")
        print(json.dumps(dio_resource_candidates(token), ensure_ascii=False, indent=2))
        print("SAFETY: No ORKG POST, PUT, PATCH, or DELETE request was sent.")
        print("IDENTIFIER_POLICY: Concept DOI is the primary ORKG paper identifier; version and repository DOIs identify related copies/versions.")
        print("SAFETY: No ORKG POST, PUT, PATCH, or DELETE request was sent.")
        return 0
    except RuntimeError as error:
        print(f"ORKG Concept FW DOI audit failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
