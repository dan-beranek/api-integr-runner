#!/usr/bin/env python3
"""Guarded DIO-MF DOI reconciliation for existing ORKG Paper R2003153.

Default mode is read-only. An update requires --operation update and an exact
confirmation string. The script never creates a duplicate Paper and never
retries an ambiguous PUT.
"""
from __future__ import annotations

import argparse
import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

PAPER_ID = "R2003153"
PAPER_MEDIA = "application/vnd.orkg.paper.v2+json"
EXPECTED_TITLE = (
    "From Metric Values to Configurations: A Multi-Metric Methodology for "
    "Observing Digital Identity Representations within Digital Identity "
    "Optimization (DIO)"
)
EXPECTED_PUBLICATION_URL = (
    "https://method.danielberanek.cz/publications/dio-measurement-framework/"
    "0.1.0/full-text/"
)
EXISTING_DOI = "10.13140/RG.2.2.13999.37285"
TARGET_DOIS = [
    EXISTING_DOI,
    "10.5281/zenodo.25141903",  # work-level Concept DOI
    "10.5281/zenodo.25141904",  # pinned v0.1.0 Version DOI
    "10.5281/zenodo.25264409",  # pinned v0.1.1 Version DOI
]
CONFIRMATION = "UPDATE-R2003153-DIO-MF-DOIS"


class SafeFailure(RuntimeError):
    """Expected failure with no credentials or access tokens in its message."""


def paper_headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": PAPER_MEDIA,
    }


def fetch_paper(token: str) -> dict:
    return common.get_json(
        f"{common.ORKG_BASE}/api/papers/{PAPER_ID}",
        headers=paper_headers(token),
    )


def fetch_papers_by_doi(token: str, doi: str) -> list[dict]:
    query = urlencode({"doi": doi, "page": 0, "size": 100})
    data = common.get_json(
        f"{common.ORKG_BASE}/api/papers?{query}",
        headers=paper_headers(token),
    )
    return common.page_content(data, f"Paper lookup for DOI {doi}")


def verify_zenodo_record(record_id: str, expected_doi: str) -> dict:
    data = common.get_json(f"https://zenodo.org/api/records/{record_id}")
    metadata = data.get("metadata") or {}
    observed_ids = {
        value for value in (
            metadata.get("doi"),
            data.get("doi"),
            data.get("conceptdoi"),
        ) if isinstance(value, str) and value
    }
    if expected_doi not in observed_ids:
        raise SafeFailure(
            f"Zenodo record {record_id} does not expose expected DOI {expected_doi} "
            "as its version DOI or concept DOI."
        )
    return {
        "record_id": record_id,
        "doi": data.get("doi") or metadata.get("doi"),
        "conceptdoi": data.get("conceptdoi"),
        "title": metadata.get("title"),
        "version": metadata.get("version"),
        "url": f"https://zenodo.org/records/{record_id}",
    }


def validate(token: str) -> dict:
    paper = fetch_paper(token)
    if paper.get("id") != PAPER_ID:
        raise SafeFailure("ORKG Paper ID mismatch.")
    if paper.get("title") != EXPECTED_TITLE:
        raise SafeFailure("ORKG Paper title differs from the verified existing record.")
    if paper.get("_class") != "paper":
        raise SafeFailure("ORKG record is not a Paper.")
    publication = paper.get("publication_info") or {}
    if publication.get("url") != EXPECTED_PUBLICATION_URL:
        raise SafeFailure(
            "ORKG Paper full-text URL differs from the expected existing URL; "
            "no update will be attempted."
        )

    identifiers = paper.get("identifiers") or {}
    current_dois = identifiers.get("doi") or []
    if isinstance(current_dois, str):
        current_dois = [current_dois]
    if current_dois != [EXISTING_DOI] and current_dois != TARGET_DOIS:
        raise SafeFailure(
            "ORKG Paper DOI list has changed from the expected baseline; "
            "manual reconciliation is required."
        )

    duplicate_checks = {}
    for doi in TARGET_DOIS[1:]:
        matches = fetch_papers_by_doi(token, doi)
        foreign = [item.get("id") for item in matches if item.get("id") != PAPER_ID]
        if foreign:
            raise SafeFailure(
                f"DOI {doi} is already assigned to another ORKG Paper; refusing update."
            )
        duplicate_checks[doi] = {
            "matching_paper_ids": [item.get("id") for item in matches],
            "safe_to_add_to_existing_paper": not matches or all(
                item.get("id") == PAPER_ID for item in matches
            ),
        }

    zenodo = {
        "concept_doi_latest_record": verify_zenodo_record(
            "25141903", "10.5281/zenodo.25141903"
        ),
        "version_0_1_0": verify_zenodo_record(
            "25141904", "10.5281/zenodo.25141904"
        ),
        "version_0_1_1": verify_zenodo_record(
            "25141903", "10.5281/zenodo.25264409"
        ),
    }

    merged_identifiers = dict(identifiers)
    merged_identifiers["doi"] = TARGET_DOIS
    return {
        "paper_id": PAPER_ID,
        "title": paper.get("title"),
        "current_dois": current_dois,
        "target_dois": TARGET_DOIS,
        "identifiers_before": identifiers,
        "identifiers_after": merged_identifiers,
        "publication_url_preserved": publication.get("url"),
        "author_count": len(paper.get("authors") or []),
        "doi_duplicate_checks": duplicate_checks,
        "zenodo_records": zenodo,
        "already_reconciled": current_dois == TARGET_DOIS,
    }


def apply_update(token: str, plan: dict) -> dict:
    if plan["already_reconciled"]:
        return {
            "status": "ALREADY_RECONCILED",
            "writes_performed": False,
            "paper_id": PAPER_ID,
            "doi_values": TARGET_DOIS,
        }

    payload = {
        "title": None,
        "research_fields": None,
        "identifiers": plan["identifiers_after"],
        "publication_info": None,
        "authors": None,
        "organizations": None,
        "observatories": None,
        "sdgs": None,
    }
    status, _, _ = common.request_bytes(
        f"{common.ORKG_BASE}/api/papers/{PAPER_ID}",
        method="PUT",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": PAPER_MEDIA,
            "Content-Type": f"{PAPER_MEDIA};charset=UTF-8",
        },
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )
    if not 200 <= status < 300:
        raise SafeFailure(
            f"ORKG Paper metadata update returned HTTP {status}. "
            "No retry was attempted; inspect the Paper directly."
        )

    readback = fetch_paper(token)
    identifiers = readback.get("identifiers") or {}
    observed_dois = identifiers.get("doi") or []
    if isinstance(observed_dois, str):
        observed_dois = [observed_dois]
    publication_url = (readback.get("publication_info") or {}).get("url")
    if (
        readback.get("title") != EXPECTED_TITLE
        or observed_dois != TARGET_DOIS
        or publication_url != EXPECTED_PUBLICATION_URL
    ):
        raise SafeFailure(
            "Paper update returned success but the metadata read-back did not "
            "match all expected values. Do not retry; inspect R2003153."
        )
    return {
        "status": "UPDATED_AND_READBACK_VERIFIED",
        "writes_performed": True,
        "paper_id": PAPER_ID,
        "doi_values": observed_dois,
        "publication_url_preserved": publication_url,
        "url": f"https://orkg.org/paper/{PAPER_ID}",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--operation", choices=("preflight", "update"), default="preflight")
    parser.add_argument("--confirmation", default="")
    args = parser.parse_args()

    token = common.obtain_token()
    plan = validate(token)
    if args.operation == "preflight":
        print(json.dumps({
            "status": "PREFLIGHT_PASSED_NO_WRITES",
            "writes_performed": False,
            **plan,
        }, ensure_ascii=False, indent=2))
        return 0

    if args.confirmation != CONFIRMATION:
        raise SafeFailure(
            f"Update requires the exact confirmation string {CONFIRMATION}."
        )
    result = apply_update(token, plan)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (SafeFailure, common.SafeFailure) as error:
        print(f"DIO-MF Paper DOI reconciliation stopped safely: {error}")
        raise SystemExit(1)
