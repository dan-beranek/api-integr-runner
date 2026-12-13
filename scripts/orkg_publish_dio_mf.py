#!/usr/bin/env python3
"""Publish and verify the DIO-MF v0.1.0 preprint in production ORKG.

The publisher is deliberately single-purpose and conservative:
- validates the published Zenodo record before touching ORKG;
- checks DOI and exact-title duplicates immediately before writing;
- creates the Paper, one Contribution, and its versioned Methodology resource
  in one ORKG Paper v2 request;
- never retries a write automatically;
- reads the Paper, Contribution and Methodology resource back from ORKG.
"""
from __future__ import annotations

import json
import sys
from urllib.parse import urlencode, urljoin, urlsplit

try:
    import orkg_publish_manifest_dataset as common
except ModuleNotFoundError:  # Tests may import this script from the repository root.
    from scripts import orkg_publish_manifest_dataset as common

ORKG_BASE = common.ORKG_BASE
ZENODO_RECORD_URL = "https://zenodo.org/api/records/25141904"

PAPER_MEDIA = "application/vnd.orkg.paper.v2+json"
CONTRIBUTION_MEDIA = "application/vnd.orkg.contribution.v2+json"

PAPER_TITLE = (
    "From Metric Values to Configurations: A Multi-Metric Methodology for "
    "Observing Digital Identity Representations within Digital Identity "
    "Optimization (DIO)"
)
PAPER_DOI = "10.5281/zenodo.25141904"
PAPER_DOI_URL = f"https://doi.org/{PAPER_DOI}"
PUBLICATION_DATE = "2026-12-13"

RESEARCH_FIELD_ID = "R278"
RESEARCH_FIELD_LABEL = "Information Science"
CONTRIBUTION_CLASS_ID = "Contribution"
CONTRIBUTION_CLASS_LABEL = "Contribution"
INTRODUCES_PREDICATE_ID = "P20115"
INTRODUCES_PREDICATE_LABEL = "introduces"

METHOD_LABEL = "DIO Measurement Methodology (DIO-MF), version 0.1.0"
METHOD_URI = (
    "https://method.danielberanek.cz/publications/"
    "dio-measurement-framework/0.1.0/"
)
CONTRIBUTION_LABEL = (
    "Metric configurations as the object of observation and cross-metric "
    "relationships as the subject of analysis"
)
METHOD_TEMP_ID = "#dio_mf_methodology"

AUTHOR_METADATA = common.PAPER_AUTHOR_METADATA[0]


def validate_zenodo_record(record: dict) -> dict:
    """Validate the exact published record from which the ORKG Paper is derived."""
    if record.get("id") != 25141904:
        raise common.SafeFailure("Zenodo returned an unexpected record ID.")

    metadata = record.get("metadata") or {}
    title = metadata.get("title")
    doi = record.get("doi") or metadata.get("doi")
    publication_date = metadata.get("publication_date")
    resource_type = metadata.get("resource_type") or {}
    creators = metadata.get("creators") or []

    if title != PAPER_TITLE:
        raise common.SafeFailure("Zenodo title does not match the approved DIO-MF preprint.")
    if doi != PAPER_DOI:
        raise common.SafeFailure("Zenodo DOI does not match the approved DIO-MF version DOI.")
    if publication_date != PUBLICATION_DATE:
        raise common.SafeFailure("Zenodo publication date changed; refusing stale metadata.")

    # Zenodo's API represents a preprint as type=publication, subtype=preprint.
    if not (
        resource_type.get("type") == "publication"
        and resource_type.get("subtype") == "preprint"
    ):
        raise common.SafeFailure("Zenodo no longer identifies this record as a preprint.")

    if not any(
        common.creator_matches_author(creator)
        for creator in creators
        if isinstance(creator, dict)
    ):
        raise common.SafeFailure(
            "Daniel Beránek was not verified in the Zenodo creator metadata by name or ORCID."
        )

    return {
        "record_id": record["id"],
        "title": title,
        "doi": doi,
        "publication_date": publication_date,
        "resource_type": "publication-preprint",
    }


def paper_headers(token: str, media_type: str = PAPER_MEDIA) -> dict[str, str]:
    return {
        "Accept": media_type,
        "Authorization": f"Bearer {token}",
    }


def parse_paper_id(location: str) -> str:
    """Extract an ORKG Paper ID from a Location URL without guessing."""
    path = urlsplit(urljoin(ORKG_BASE, location)).path.rstrip("/")
    paper_id = path.rsplit("/", 1)[-1]
    if not paper_id.startswith("R") or paper_id in {"resources", "papers"}:
        raise common.SafeFailure("ORKG response did not contain a valid Paper ID.")
    return paper_id


def paper_exists(token: str, parameter: str, value: str) -> str | None:
    """Use ORKG's HEAD duplicate endpoint; never infer identity from a title alone."""
    params = {parameter: value}
    if parameter == "title":
        params["exact"] = "true"
    url = f"{ORKG_BASE}/api/papers?{urlencode(params)}"
    status, headers, _ = common.request_bytes(
        url,
        method="HEAD",
        headers=paper_headers(token),
    )
    if status == 404:
        return None
    if status == 200:
        location = headers.get("Location")
        if not location:
            raise common.SafeFailure(
                f"ORKG found a Paper for {parameter}, but returned no Location."
            )
        return parse_paper_id(location)
    raise common.SafeFailure(
        f"ORKG duplicate check returned HTTP {status} for {parameter}; no write was attempted."
    )


def find_existing_method_resource(token: str) -> dict | None:
    """Resolve the versioned method node only by its exact canonical page URI."""
    matches = common.find_resources_by_uri(token, METHOD_URI)
    if len(matches) > 1:
        raise common.SafeFailure(
            "Multiple ORKG resources use the DIO-MF v0.1.0 overview URI; manual review is required."
        )
    if not matches:
        return None

    resource = matches[0]
    if resource.get("label") != METHOD_LABEL:
        raise common.SafeFailure(
            "The DIO-MF overview URI is already attached to a resource with a different label."
        )
    resource_id = resource.get("id")
    if not isinstance(resource_id, str) or not resource_id.startswith("R"):
        raise common.SafeFailure("The existing DIO-MF Methodology resource has no valid ORKG ID.")
    return resource


def build_paper_payload(existing_method: dict | None = None) -> dict:
    """Build the minimal ORKG Paper v2 graph for the released DIO-MF version."""
    if existing_method is not None:
        method_id = existing_method["id"]
        resources = None
    else:
        method_id = METHOD_TEMP_ID
        # The versioned overview URL identifies this specific released method
        # representation. The Methodology node intentionally has no guessed class.
        resources = {
            METHOD_TEMP_ID: {
                "label": METHOD_LABEL,
                "uri": METHOD_URI,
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
                            "id": method_id,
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
        "title": PAPER_TITLE,
        "research_fields": [RESEARCH_FIELD_ID],
        "sdgs": [],
        "mentionings": [],
        "observatories": [],
        "organizations": [],
        "identifiers": {"doi": [PAPER_DOI]},
        "publication_info": {
            "published_month": 12,
            "published_year": 2026,
            "url": PAPER_DOI_URL,
        },
        "authors": [AUTHOR_METADATA],
        "contents": contents,
        "extraction_method": "AI_GENERATED",
    }


def publish_paper(token: str, payload: dict) -> str:
    """Create the Paper exactly once; ambiguous outcomes are never retried."""
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    status, headers, body = common.request_bytes(
        f"{ORKG_BASE}/api/papers",
        method="POST",
        headers={
            "Accept": PAPER_MEDIA,
            "Content-Type": f"{PAPER_MEDIA};charset=UTF-8",
            "Authorization": f"Bearer {token}",
        },
        data=encoded,
    )
    if status != 201:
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
        raise common.SafeFailure(
            f"ORKG Paper creation returned HTTP {status}. "
            f"Structured validation detail: {json.dumps(problem, ensure_ascii=False)}. "
            "No automatic retry was attempted."
        )

    location = headers.get("Location")
    if not location:
        raise common.SafeFailure(
            "ORKG returned 201 Created without Location. The Paper may exist; "
            "check ORKG by DOI before any retry."
        )

    # The Location header is authoritative; production may return an empty body.
    paper_id = parse_paper_id(location)
    if body.strip():
        try:
            response = common.parse_json(body, "ORKG Paper creation")
        except common.SafeFailure:
            response = {}
        if isinstance(response, dict) and response.get("id") and response["id"] != paper_id:
            raise common.SafeFailure("ORKG create response body and Location contain different IDs.")
    return paper_id


def verify_created_record(token: str, paper_id: str) -> dict:
    """Read back and verify the Paper, its Contribution, and the Methodology node."""
    paper = common.get_json(
        f"{ORKG_BASE}/api/papers/{paper_id}",
        headers=paper_headers(token),
    )
    if paper.get("id") != paper_id or paper.get("title") != PAPER_TITLE:
        raise common.SafeFailure("ORKG Paper read-back did not match the expected ID and title.")

    found_dois = (paper.get("identifiers") or {}).get("doi") or []
    if PAPER_DOI not in found_dois:
        raise common.SafeFailure("ORKG Paper read-back did not contain the DIO-MF DOI.")

    publication_info = paper.get("publication_info") or {}
    if (
        publication_info.get("published_month") != 12
        or publication_info.get("published_year") != 2026
        or publication_info.get("url") != PAPER_DOI_URL
    ):
        raise common.SafeFailure("ORKG Paper publication metadata did not verify.")

    if paper.get("authors") != [AUTHOR_METADATA]:
        raise common.SafeFailure("ORKG Paper author metadata did not verify against the ORCID record.")

    fields = paper.get("research_fields") or []
    if not any(
        isinstance(item, dict)
        and item.get("id") == RESEARCH_FIELD_ID
        and item.get("label") == RESEARCH_FIELD_LABEL
        for item in fields
    ):
        raise common.SafeFailure("ORKG Paper research field did not verify.")

    contributions = paper.get("contributions") or []
    if len(contributions) != 1 or not contributions[0].get("id"):
        raise common.SafeFailure("ORKG Paper did not contain exactly one verified Contribution.")
    contribution_id = contributions[0]["id"]

    contribution = common.get_json(
        f"{ORKG_BASE}/api/contributions/{contribution_id}",
        headers=paper_headers(token, CONTRIBUTION_MEDIA),
    )
    if (
        contribution.get("id") != contribution_id
        or contribution.get("label") != CONTRIBUTION_LABEL
    ):
        raise common.SafeFailure("ORKG Contribution read-back did not verify.")

    introduced_ids = (
        (contribution.get("properties") or {}).get(INTRODUCES_PREDICATE_ID) or []
    )
    if len(introduced_ids) != 1:
        raise common.SafeFailure("ORKG Contribution did not contain exactly one introduces target.")
    method_id = introduced_ids[0]

    method = common.get_json(
        f"{ORKG_BASE}/api/resources/{method_id}",
        headers=common.api_headers(token),
    )
    if (
        method.get("id") != method_id
        or method.get("label") != METHOD_LABEL
        or method.get("uri") != METHOD_URI
    ):
        raise common.SafeFailure("ORKG DIO-MF Methodology resource failed exact URI/label read-back.")

    return {
        "paper_id": paper_id,
        "paper_url": f"{ORKG_BASE}/paper/{paper_id}",
        "paper_title": paper.get("title"),
        "doi": PAPER_DOI,
        "research_field": RESEARCH_FIELD_LABEL,
        "author": AUTHOR_METADATA["name"],
        "contribution_id": contribution_id,
        "contribution_label": contribution.get("label"),
        "methodology_resource_id": method_id,
        "methodology_resource_url": f"{ORKG_BASE}/resource/{method_id}",
        "methodology_resource_uri": METHOD_URI,
        "verification": "VERIFIED",
    }


def main() -> int:
    post_started = False
    try:
        print("ORKG DIO-MF v0.1.0 publication — PRODUCTION")
        print("PREFLIGHT: validate the published Zenodo record")
        zenodo = common.get_json(
            ZENODO_RECORD_URL,
            headers={"Accept": "application/json"},
        )
        verified_zenodo = validate_zenodo_record(zenodo)
        print(f"ZENODO_DOI: {verified_zenodo['doi']}")
        print(f"ZENODO_PUBLICATION_DATE: {verified_zenodo['publication_date']}")

        token = common.obtain_token()
        user = common.get_json(
            f"{ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        common.verify_entity(
            token, "research-fields", RESEARCH_FIELD_ID, RESEARCH_FIELD_LABEL
        )
        common.verify_entity(
            token, "classes", CONTRIBUTION_CLASS_ID, CONTRIBUTION_CLASS_LABEL
        )
        common.verify_entity(
            token, "predicates", INTRODUCES_PREDICATE_ID, INTRODUCES_PREDICATE_LABEL
        )
        common.verify_entity(
            token, "resources", AUTHOR_METADATA["id"], AUTHOR_METADATA["name"]
        )
        print("ORKG_IDENTITY_AND_VOCABULARY: VERIFIED")

        method_resource = find_existing_method_resource(token)

        doi_paper_id = paper_exists(token, "doi", PAPER_DOI)
        title_paper_id = paper_exists(token, "title", PAPER_TITLE)
        if doi_paper_id and title_paper_id and doi_paper_id != title_paper_id:
            raise common.SafeFailure(
                "The DIO-MF DOI and exact title resolve to different ORKG Papers; "
                "manual identity resolution is required."
            )
        if bool(doi_paper_id) != bool(title_paper_id):
            raise common.SafeFailure(
                "Only one of the DIO-MF DOI or exact title already exists in ORKG; "
                "no Paper was created."
            )

        if doi_paper_id:
            paper_id = doi_paper_id
            print(f"EXISTING_PAPER_CANDIDATE: {paper_id}")
        else:
            payload = build_paper_payload(method_resource)
            print("DUPLICATE_CHECK: CLEAR")
            post_started = True
            paper_id = publish_paper(token, payload)
            print(f"CREATED_PAPER_ID: {paper_id}")

        verification = verify_created_record(token, paper_id)
        print("PUBLICATION_RESULT: SUCCESS")
        print(json.dumps(verification, ensure_ascii=False, indent=2))
        return 0

    except common.SafeFailure as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        if post_started:
            print(
                "POST_OUTCOME: inspect ORKG by DOI before any retry; "
                "this publisher never repeats an uncertain write.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
