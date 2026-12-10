#!/usr/bin/env python3
"""Publish the first minimal DIO Concept FW paper record to production ORKG.

This script is intentionally single-purpose and idempotent:
- all DOI and exact-title duplicates are checked immediately before writing;
- the paper and its one contribution are created in a single POST;
- a completed POST is never retried automatically;
- the created paper, contribution, and DIO framework resource are fetched back
  and verified before the workflow reports success.
"""
from __future__ import annotations

import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

ORKG_BASE = "https://orkg.org"
TOKEN_URL = "https://accounts.orkg.org/realms/orkg/protocol/openid-connect/token"
ZENODO_RECORD_URL = "https://zenodo.org/api/records/23305929"

PAPER_MEDIA = "application/vnd.orkg.paper.v2+json"
CONTRIBUTION_MEDIA = "application/vnd.orkg.contribution.v2+json"
CONCEPT_DOI = "10.5281/zenodo.21839422"
CONCEPT_DOI_URI = f"https://doi.org/{CONCEPT_DOI}"
VERSION_AND_REPOSITORY_DOIS = [
    "10.5281/zenodo.21839423",
    "10.2139/ssrn.7247578",
    "10.13140/RG.2.2.17127.41120",
    "10.6084/m9.figshare.33260481",
    "10.5281/zenodo.23305929",
]
ALL_DOIS = [CONCEPT_DOI, *VERSION_AND_REPOSITORY_DOIS]
EXPECTED_TITLE = (
    "Digital Identity Optimization (DIO): A Conceptual Framework for "
    "Entity-Based Visibility in the Age of AI-Mediated Search"
)

RESEARCH_FIELD_ID = "R278"
RESEARCH_FIELD_LABEL = "Information Science"
CONTRIBUTION_CLASS_ID = "Contribution"
CONTRIBUTION_CLASS_LABEL = "Contribution"
FRAMEWORK_CLASS_ID = "C123080"
FRAMEWORK_CLASS_LABEL = "theoretical framework"
INTRODUCES_PREDICATE_ID = "P20115"
INTRODUCES_PREDICATE_LABEL = "introduces"

AUTHOR_ID = "R2000438"
AUTHOR_NAME = "Daniel Beránek"
AUTHOR_ORCID = "0009-0004-0050-0264"
AUTHOR_HOMEPAGE = "https://danielberanek.cz/"
AUTHOR_METADATA = {
    "id": AUTHOR_ID,
    "name": AUTHOR_NAME,
    "identifiers": {
        "google_scholar": ["rCv4X9UAAAAJ"],
        "linked_in": ["danielberanek"],
        "research_gate": ["Daniel-Beranek"],
        "orcid": [AUTHOR_ORCID],
    },
    "homepage": AUTHOR_HOMEPAGE,
}

FRAMEWORK_LABEL = "Digital Identity Optimization (DIO)"
CONTRIBUTION_LABEL = "Digital Identity Optimization (DIO) as an entity-based visibility framework"


class SafeFailure(RuntimeError):
    """An expected failure whose message contains no credentials or tokens."""


def request_bytes(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    data: bytes | None = None,
) -> tuple[int, object, bytes]:
    request = Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urlopen(request, timeout=45) as response:
            return response.status, response.headers, response.read()
    except HTTPError as error:
        return error.code, error.headers, error.read()
    except (URLError, TimeoutError, OSError):
        raise SafeFailure(f"Network request failed for {url.split('?')[0]}.") from None


def parse_json(body: bytes, context: str) -> dict:
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise SafeFailure(f"{context} returned invalid JSON.") from None
    if not isinstance(payload, dict):
        raise SafeFailure(f"{context} returned an unexpected JSON structure.")
    return payload


def get_json(url: str, *, headers: dict[str, str] | None = None) -> dict:
    status, _, body = request_bytes(url, headers=headers)
    if status != 200:
        raise SafeFailure(f"GET failed with HTTP {status} for {url.split('?')[0]}.")
    return parse_json(body, "Remote API")


def obtain_token() -> str:
    username = os.environ.get("ORKG_EMAIL", "").strip()
    password = os.environ.get("ORKG_PASSWORD", "")
    if not username or not password:
        raise SafeFailure("ORKG_EMAIL or ORKG_PASSWORD repository secret is missing.")

    payload = urlencode({
        "grant_type": "password",
        "username": username,
        "password": password,
        "client_id": "orkg-client",
    }).encode("utf-8")
    status, _, body = request_bytes(
        TOKEN_URL,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data=payload,
    )
    if status != 200:
        raise SafeFailure(
            f"ORKG identity provider rejected authentication (HTTP {status})."
        )
    token_response = parse_json(body, "ORKG identity provider")
    token = token_response.get("access_token")
    if not isinstance(token, str) or not token:
        raise SafeFailure("ORKG identity provider did not return an access token.")
    return token


def api_headers(token: str, media_type: str = "application/json") -> dict[str, str]:
    headers = {
        "Accept": media_type,
        "Authorization": f"Bearer {token}",
    }
    if media_type.startswith("application/vnd.orkg."):
        headers["Content-Type"] = f"{media_type};charset=UTF-8"
    else:
        headers["Content-Type"] = "application/json;charset=UTF-8"
    return headers


def verify_zenodo_metadata() -> dict:
    record = get_json(ZENODO_RECORD_URL, headers={"Accept": "application/json"})
    metadata = record.get("metadata") or {}
    concept_doi = record.get("conceptdoi")
    version_doi = record.get("doi") or metadata.get("doi")
    title = metadata.get("title")
    if title != EXPECTED_TITLE:
        raise SafeFailure("Zenodo title did not match the approved Concept FW paper.")
    if concept_doi != CONCEPT_DOI:
        raise SafeFailure("Zenodo Concept DOI no longer matches the configured primary DOI.")
    if version_doi != "10.5281/zenodo.23305929":
        raise SafeFailure("Zenodo version DOI no longer matches the selected v1.1 record.")
    publication_date = metadata.get("publication_date")
    if publication_date != "2026-10-11":
        raise SafeFailure("Zenodo publication date changed; refusing to publish stale metadata.")
    creators = metadata.get("creators") or []
    if not any("Beránek" in (creator.get("name") or "") for creator in creators):
        raise SafeFailure("Expected author was not found in the Zenodo creator metadata.")
    return {
        "title": title,
        "concept_doi": concept_doi,
        "version_doi": version_doi,
        "publication_date": publication_date,
    }


def verify_entity(token: str, endpoint: str, entity_id: str, expected_label: str) -> dict:
    entity = get_json(
        f"{ORKG_BASE}/api/{endpoint}/{entity_id}",
        headers=api_headers(token),
    )
    if entity.get("id") != entity_id or entity.get("label") != expected_label:
        raise SafeFailure(
            f"ORKG vocabulary item {entity_id} did not match expected label "
            f"{expected_label!r}; refusing to create the paper."
        )
    return entity


def paper_exists(token: str, parameter: str, value: str) -> tuple[bool, str | None]:
    params = {parameter: value}
    if parameter == "title":
        params["exact"] = "true"
    query = urlencode(params)
    url = f"{ORKG_BASE}/api/papers?{query}"
    status, response_headers, _ = request_bytes(
        url,
        method="HEAD",
        headers=api_headers(token, PAPER_MEDIA),
    )
    if status == 404:
        return False, None
    if status == 200:
        location = response_headers.get("Location")
        if not location:
            raise SafeFailure(
                f"ORKG reported an existing paper for {parameter}, but returned no Location."
            )
        return True, urljoin(ORKG_BASE, location)
    raise SafeFailure(
        f"ORKG duplicate check failed with HTTP {status} for {parameter}."
    )


def find_existing_framework_resource(token: str) -> dict | None:
    query = urlencode({
        "uri": CONCEPT_DOI_URI,
        "page": 0,
        "size": 100,
    })
    result = get_json(
        f"{ORKG_BASE}/api/resources?{query}",
        headers=api_headers(token),
    )
    content = result.get("content") or []
    matches = [
        item for item in content
        if item.get("uri") == CONCEPT_DOI_URI
    ]
    if len(matches) > 1:
        raise SafeFailure("Multiple ORKG resources already use the Concept DOI URI.")
    if matches:
        item = matches[0]
        if item.get("label") != FRAMEWORK_LABEL:
            raise SafeFailure(
                "The Concept DOI URI is already used by a resource with a different label."
            )
        if FRAMEWORK_CLASS_ID not in (item.get("classes") or []):
            raise SafeFailure(
                "An ORKG resource with the Concept DOI URI exists but has an unexpected class."
            )
        return item

    label_query = urlencode({
        "q": FRAMEWORK_LABEL,
        "exact": "true",
        "page": 0,
        "size": 100,
    })
    label_result = get_json(
        f"{ORKG_BASE}/api/resources?{label_query}",
        headers=api_headers(token),
    )
    label_matches = [
        item for item in (label_result.get("content") or [])
        if item.get("label") == FRAMEWORK_LABEL
    ]
    if label_matches:
        raise SafeFailure(
            "A DIO framework resource with the exact label already exists but is not "
            "linked to the selected Concept DOI. Manual identity resolution is required."
        )
    return None


def build_paper_payload(existing_framework: dict | None) -> dict:
    if existing_framework:
        framework_id = existing_framework["id"]
        resources = None
    else:
        framework_id = "#dio_framework"
        resources = {
            "#dio_framework": {
                "label": FRAMEWORK_LABEL,
                "classes": [FRAMEWORK_CLASS_ID],
                "uri": CONCEPT_DOI_URI,
            }
        }

    contents = {
        "contributions": [
            {
                "label": CONTRIBUTION_LABEL,
                "classes": [CONTRIBUTION_CLASS_ID],
                "statements": {
                    INTRODUCES_PREDICATE_ID: [
                        {
                            "id": framework_id,
                            "statements": None,
                        }
                    ]
                },
            }
        ]
    }
    if resources:
        contents["resources"] = resources

    return {
        "title": EXPECTED_TITLE,
        "research_fields": [RESEARCH_FIELD_ID],
        # The production API currently requires these collection fields explicitly,
        # even when this Paper does not belong to an organization or observatory.
        "sdgs": [],
        "mentionings": [],
        "observatories": [],
        "organizations": [],
        "identifiers": {
            "doi": ALL_DOIS,
        },
        "publication_info": {
            "published_month": 10,
            "published_year": 2026,
            "url": CONCEPT_DOI_URI,
        },
        "authors": [AUTHOR_METADATA],
        "contents": contents,
        "extraction_method": "AI_GENERATED",
    }


def extract_id_from_location(location: str) -> str:
    path = location.split("?", 1)[0].rstrip("/")
    entity_id = path.rsplit("/", 1)[-1]
    if not entity_id or entity_id in {"papers", "api"}:
        raise SafeFailure("ORKG create response did not contain a valid paper ID.")
    return entity_id



def parse_created_paper_response(location: str, body: bytes) -> tuple[str, dict]:
    """Use Location as authoritative when ORKG returns an empty 201 body."""
    paper_url = urljoin(ORKG_BASE, location)
    paper_id = extract_id_from_location(paper_url)
    if body.strip():
        try:
            paper = parse_json(body, "ORKG create-paper endpoint")
        except SafeFailure:
            paper = {}
    else:
        paper = {}
    paper_id = paper.get("id") or paper_id
    return paper_id, paper

def publish_paper(token: str, payload: dict) -> tuple[str, dict]:
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    status, response_headers, body = request_bytes(
        f"{ORKG_BASE}/api/papers",
        method="POST",
        headers=api_headers(token, PAPER_MEDIA),
        data=encoded,
    )
    if status != 201:
        # Keep the error diagnostic non-sensitive: don't print a full response body.
        problem = {}
        try:
            candidate = json.loads(body.decode("utf-8"))
            if isinstance(candidate, dict):
                problem = {
                    "type": candidate.get("type"),
                    "title": candidate.get("title"),
                    "pointer": candidate.get("pointer"),
                    "detail": candidate.get("detail"),
                    "instance": candidate.get("instance"),
                }
        except (UnicodeDecodeError, json.JSONDecodeError):
            pass
        raise SafeFailure(
            f"ORKG paper creation returned HTTP {status}. "
            f"Structured validation detail: {json.dumps(problem, ensure_ascii=False)}. "
            "No automatic retry was attempted."
        )

    location = response_headers.get("Location")
    if not location:
        raise SafeFailure(
            "ORKG returned 201 Created but omitted Location. "
            "The paper may exist; do not retry before checking by DOI."
        )
    # Production ORKG may return 201 Created with a valid Location header
    # but an empty or non-JSON response body. Location is authoritative;
    # always fetch the Paper back through GET for the actual verification.
    return parse_created_paper_response(location, body)


def verify_created_record(
    token: str,
    paper_id: str,
    expected_framework_resource: dict | None,
) -> dict:
    paper_url = f"{ORKG_BASE}/api/papers/{paper_id}"
    paper = get_json(paper_url, headers=api_headers(token, PAPER_MEDIA))

    if paper.get("id") != paper_id or paper.get("title") != EXPECTED_TITLE:
        raise SafeFailure(
            f"Paper {paper_id} was created, but its fetched title or ID did not verify."
        )
    if paper.get("authors") != [AUTHOR_METADATA]:
        raise SafeFailure(
            f"Paper {paper_id} was created, but its native author metadata did not verify."
        )

    found_dois = (paper.get("identifiers") or {}).get("doi") or []
    missing_dois = [doi for doi in ALL_DOIS if doi not in found_dois]
    if missing_dois:
        raise SafeFailure(
            f"Paper {paper_id} was created, but DOI read-back was incomplete. "
            f"Missing identifiers: {json.dumps(missing_dois)}"
        )

    fields = paper.get("research_fields") or []
    if not any(
        item.get("id") == RESEARCH_FIELD_ID
        and item.get("label") == RESEARCH_FIELD_LABEL
        for item in fields if isinstance(item, dict)
    ):
        raise SafeFailure(
            f"Paper {paper_id} was created, but Information Science did not verify."
        )

    contributions = paper.get("contributions") or []
    if len(contributions) != 1 or not contributions[0].get("id"):
        raise SafeFailure(
            f"Paper {paper_id} was created, but the expected single Contribution did not verify."
        )
    contribution_id = contributions[0]["id"]
    contribution = get_json(
        f"{ORKG_BASE}/api/contributions/{contribution_id}",
        headers=api_headers(token, CONTRIBUTION_MEDIA),
    )
    if contribution.get("id") != contribution_id:
        raise SafeFailure(
            f"Paper {paper_id} exists, but the Contribution {contribution_id} could not be verified."
        )
    if contribution.get("label") != CONTRIBUTION_LABEL:
        raise SafeFailure(
            f"Paper {paper_id} exists, but its Contribution label did not verify."
        )

    framework_resource_id = (
        expected_framework_resource.get("id")
        if expected_framework_resource
        else None
    )
    if not framework_resource_id:
        # Resolve the newly created resource via its exact URI.
        query = urlencode({
            "uri": CONCEPT_DOI_URI,
            "page": 0,
            "size": 100,
        })
        result = get_json(
            f"{ORKG_BASE}/api/resources?{query}",
            headers=api_headers(token),
        )
        matches = [
            item for item in (result.get("content") or [])
            if item.get("uri") == CONCEPT_DOI_URI
            and item.get("label") == FRAMEWORK_LABEL
        ]
        if len(matches) != 1:
            raise SafeFailure(
                f"Paper {paper_id} exists, but its DIO framework resource could not be uniquely verified."
            )
        framework_resource_id = matches[0]["id"]

    framework = get_json(
        f"{ORKG_BASE}/api/resources/{framework_resource_id}",
        headers=api_headers(token),
    )
    if (
        framework.get("id") != framework_resource_id
        or framework.get("label") != FRAMEWORK_LABEL
        or framework.get("uri") != CONCEPT_DOI_URI
        or FRAMEWORK_CLASS_ID not in (framework.get("classes") or [])
    ):
        raise SafeFailure(
            f"Paper {paper_id} exists, but the DIO framework resource did not verify."
        )

    properties = contribution.get("properties") or {}
    introduced_ids = properties.get(INTRODUCES_PREDICATE_ID) or []
    if framework_resource_id not in introduced_ids:
        raise SafeFailure(
            f"Paper {paper_id} exists, but the introduces relationship did not verify."
        )

    return {
        "paper_id": paper_id,
        "paper_title": paper.get("title"),
        "paper_url": f"{ORKG_BASE}/paper/{paper_id}",
        "doi_count": len(found_dois),
        "research_field": RESEARCH_FIELD_LABEL,
        "contribution_id": contribution_id,
        "contribution_label": contribution.get("label"),
        "framework_resource_id": framework_resource_id,
        "framework_resource_label": framework.get("label"),
        "relationship": INTRODUCES_PREDICATE_LABEL,
        "verification": "VERIFIED",
    }


def main() -> int:
    paper_id: str | None = None
    post_started = False
    try:
        print("ORKG Concept FW publication — PRODUCTION")
        print("PREFLIGHT: validating Zenodo metadata and ORKG vocabulary")

        zenodo = verify_zenodo_metadata()
        print(f"ZENODO_CONCEPT_DOI: {zenodo['concept_doi']}")
        print(f"ZENODO_VERSION_DOI: {zenodo['version_doi']}")
        print(f"ZENODO_PUBLICATION_DATE: {zenodo['publication_date']}")

        token = obtain_token()
        user = get_json(
            f"{ORKG_BASE}/api/user",
            headers=api_headers(token),
        )
        if not user.get("id"):
            raise SafeFailure("Authenticated ORKG profile could not be verified.")

        verify_entity(token, "research-fields", RESEARCH_FIELD_ID, RESEARCH_FIELD_LABEL)
        verify_entity(token, "classes", CONTRIBUTION_CLASS_ID, CONTRIBUTION_CLASS_LABEL)
        verify_entity(token, "classes", FRAMEWORK_CLASS_ID, FRAMEWORK_CLASS_LABEL)
        verify_entity(token, "predicates", INTRODUCES_PREDICATE_ID, INTRODUCES_PREDICATE_LABEL)

        print("DUPLICATE_CHECK: checking exact title and all six DOIs")
        existing_locations: set[str] = set()
        for doi in ALL_DOIS:
            exists, location = paper_exists(token, "doi", doi)
            if exists and location:
                print(f"EXISTING_PAPER_FOUND: doi={doi}; location={location}")
                existing_locations.add(location)

        title_exists, title_location = paper_exists(token, "title", EXPECTED_TITLE)
        if title_exists and title_location:
            print(f"EXISTING_PAPER_FOUND: exact_title; location={title_location}")
            existing_locations.add(title_location)

        if len(existing_locations) > 1:
            raise SafeFailure(
                "Duplicate lookup found more than one ORKG Paper for this DOI/title family. "
                "No write was attempted."
            )

        if existing_locations:
            existing_location = next(iter(existing_locations))
            paper_id = extract_id_from_location(existing_location)
            print(f"EXISTING_PAPER: {paper_id}; verifying graph instead of creating a duplicate.")
            verified = verify_created_record(token, paper_id, None)
            print("PUBLICATION_RESULT: ALREADY_PRESENT_AND_VERIFIED")
            print(json.dumps(verified, ensure_ascii=False, indent=2))
            print("NO_WRITE: The existing Paper, Contribution and framework resource were verified.")
            print("TOKEN_HANDLING: Access token remained in memory and was not logged or persisted.")
            return 0

        existing_framework = find_existing_framework_resource(token)
        payload = build_paper_payload(existing_framework)
        print("PAPER_PLAN: one Paper, one Contribution, one framework resource")
        print(f"PRIMARY_DOI: {CONCEPT_DOI}")
        print(f"RELATED_DOI_COUNT: {len(VERSION_AND_REPOSITORY_DOIS)}")
        print(f"RESEARCH_FIELD: {RESEARCH_FIELD_ID} — {RESEARCH_FIELD_LABEL}")
        print(f"CONTRIBUTION_CLASS: {CONTRIBUTION_CLASS_ID}")
        print(
            f"FRAMEWORK_CLASS: {FRAMEWORK_CLASS_ID} — {FRAMEWORK_CLASS_LABEL}"
        )
        print(f"RELATIONSHIP: {INTRODUCES_PREDICATE_ID} — {INTRODUCES_PREDICATE_LABEL}")

        # This is the single non-idempotent write. Never retry this POST automatically.
        post_started = True
        paper_id, _ = publish_paper(token, payload)
        print(f"CREATE_RESPONSE: 201 Created; paper_id={paper_id}")

        verified = verify_created_record(token, paper_id, existing_framework)
        print("PUBLICATION_RESULT: SUCCESS")
        print(json.dumps(verified, ensure_ascii=False, indent=2))
        print("SAFETY: One Paper was created. No other Paper records were created.")
        print("TOKEN_HANDLING: Access token remained in memory and was not logged or persisted.")
        return 0

    except SafeFailure as error:
        print(f"PUBLICATION_RESULT: FAILED — {error}", file=sys.stderr)
        if post_started:
            print(
                f"IMPORTANT: The create POST was attempted. Paper ID if recovered: {paper_id or 'unknown'}. "
                "Do not rerun this job until the ORKG DOI/title lookup has been checked.",
                file=sys.stderr,
            )
        return 1
    except Exception as error:
        print(
            f"PUBLICATION_RESULT: FAILED — unexpected {type(error).__name__}; "
            "no sensitive details were logged.",
            file=sys.stderr,
        )
        if post_started:
            print(
                f"IMPORTANT: The create POST was attempted. Paper ID if recovered: {paper_id or 'unknown'}. "
                "Check ORKG by all DOI identifiers and exact title before any retry.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
