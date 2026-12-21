#!/usr/bin/env python3
"""Validate the draft ORKG Paper payload manifest for Comparison v2.

This validator is local-only: it performs no network requests and no ORKG writes.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

MANIFEST_PATH = Path("data/orkg-comparison-v2-source-paper-payloads-draft.json")
EXPECTED_PAPERS = 13
EXPECTED_DOI_IDENTIFIERS = 16
EXPECTED_LINEAGE = {
    "geo_foundational_kdd_2024": {
        "10.1145/3637528.3671900",
        "10.48550/arXiv.2311.09735",
    },
    "geo_competitive_citation_sigir_2026": {
        "10.1145/3805712.3808445",
        "10.48550/arXiv.2605.25517",
    },
    "rag_error_taxonomy_eacl_2026": {
        "10.18653/v1/2026.eacl-long.147",
        "10.48550/arXiv.2510.13975",
    },
}


class ValidationError(RuntimeError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def main() -> int:
    data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    require(data.get("schema_version") == "1.0", "Unexpected schema_version.")
    require(data.get("policy", {}).get("public_orkg_writes_authorized") is False,
            "The draft manifest must not authorize public ORKG writes.")
    papers = data.get("papers")
    require(isinstance(papers, list), "papers must be a list.")
    require(len(papers) == EXPECTED_PAPERS, f"Expected {EXPECTED_PAPERS} scholarly works.")

    source_keys = set()
    all_dois: dict[str, str] = {}
    total_dois = 0

    for index, record in enumerate(papers, start=1):
        key = record.get("source_key")
        require(isinstance(key, str) and key, f"Paper {index} has no source_key.")
        require(key not in source_keys, f"Duplicate source_key: {key}")
        source_keys.add(key)

        require(record.get("metadata_sources"), f"{key}: no metadata_sources.")
        require(isinstance(record.get("evidence_qualification"), str),
                f"{key}: evidence_qualification must be a string.")

        payload = record.get("paper_payload")
        require(isinstance(payload, dict), f"{key}: paper_payload must be an object.")
        title = payload.get("title")
        require(isinstance(title, str) and title.strip(), f"{key}: missing title.")
        require(payload.get("research_fields") == ["R278"],
                f"{key}: expected the Information Science research-field assignment.")
        require(payload.get("extraction_method") == "MANUAL",
                f"{key}: extraction_method must be MANUAL.")
        require(payload.get("organizations") == [] and payload.get("observatories") == []
                and payload.get("sdgs") == [],
                f"{key}: optional ID collections must be explicit empty arrays.")

        identifiers = payload.get("identifiers") or {}
        dois = identifiers.get("doi") or []
        require(isinstance(dois, list) and dois, f"{key}: DOI identifiers missing.")
        total_dois += len(dois)
        for doi in dois:
            require(isinstance(doi, str) and re.fullmatch(r"10\\.\\d{4,9}/\\S+", doi),
                    f"{key}: malformed DOI {doi!r}.")
            if doi in all_dois:
                raise ValidationError(
                    f"DOI {doi} is duplicated across {all_dois[doi]} and {key}."
                )
            all_dois[doi] = key

        info = payload.get("publication_info") or {}
        require(isinstance(info.get("published_year"), int),
                f"{key}: published_year must be an integer.")
        month = info.get("published_month")
        require(month is None or 1 <= month <= 12, f"{key}: invalid published_month.")
        require(isinstance(info.get("published_in"), str) and info["published_in"].strip(),
                f"{key}: published_in must be stated (use arXiv for preprints).")
        require(isinstance(info.get("url"), str) and info["url"].startswith("https://"),
                f"{key}: source URL must be an HTTPS URL.")

        authors = payload.get("authors")
        require(isinstance(authors, list) and authors, f"{key}: author list is empty.")
        author_names = set()
        for author in authors:
            require(isinstance(author.get("name"), str) and author["name"].strip(),
                    f"{key}: author name missing.")
            require(author["name"] not in author_names, f"{key}: duplicate author name.")
            author_names.add(author["name"])
            require(author.get("identifiers") is not None, f"{key}: author identifiers missing.")

    require(total_dois == EXPECTED_DOI_IDENTIFIERS,
            f"Expected {EXPECTED_DOI_IDENTIFIERS} DOI identifiers, got {total_dois}.")
    require(data.get("source_count") == len(papers), "source_count does not match papers.")
    require(data.get("doi_identifier_count") == total_dois,
            "doi_identifier_count does not match actual DOI count.")

    for source_key, expected_dois in EXPECTED_LINEAGE.items():
        record = next((p for p in papers if p["source_key"] == source_key), None)
        require(record is not None, f"Missing DOI-lineage work {source_key}.")
        observed = set(record["paper_payload"]["identifiers"]["doi"])
        require(observed == expected_dois, f"{source_key}: DOI lineage mismatch.")

    result = {
        "status": "PAPER_PAYLOAD_MANIFEST_VALID",
        "paper_count": len(papers),
        "doi_identifier_count": total_dois,
        "distinct_dois": len(all_dois),
        "all_doi_lineage_groups_valid": True,
        "network_requests": 0,
        "orkg_writes": 0,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValidationError, json.JSONDecodeError, OSError) as exc:
        print(f"MANIFEST_VALIDATION_FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1)
