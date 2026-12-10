#!/usr/bin/env python3
"""Read-only Google Knowledge Graph verification using independent attribute queries."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlencode, urlsplit
from urllib.request import Request, urlopen

API_ENDPOINT = "https://kgsearch.googleapis.com/v1/entities:search"
API_LIMIT = 10
API_LANGUAGE = "en"
TIMEOUT_SECONDS = 30

MANIFEST = {
    "label": "Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition",
    "expected_names": (
        "Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition",
    ),
    "expected_dois": ("10.5281/zenodo.21610934",),
    "expected_links": (
        "https://zenodo.org/records/21610934",
        "https://doi.org/10.5281/zenodo.21610934",
        "https://orkg.org/resources/R2000442",
    ),
    "expected_identifiers": {},
    "expected_types": {"CreativeWork", "Dataset"},
    "type_filter": (),
    "queries": (
        ("full_title", "Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition"),
        ("doi", "10.5281/zenodo.21610934"),
        ("zenodo_record", "https://zenodo.org/records/21610934"),
        ("distinctive_phrase", "Canonical Multilingual Edition"),
        ("dio_term", "Digital Identity Optimization"),
        ("odi_term", "Ontology of Digital Identity"),
    ),
    "expected_search_mid": "/g/11nvyf2y1y",
    "description_terms": ("digital identity optimization", "ontology of digital identity"),
}

AUTHOR_CONTROL = {
    "label": "Daniel Beránek",
    "expected_names": ("Daniel Beránek", "Daniel Beranek"),
    "expected_dois": (),
    "expected_links": (
        "https://danielberanek.cz/",
        "https://orcid.org/0009-0004-0050-0264",
    ),
    "expected_identifiers": {"orcid": ("0009-0004-0050-0264",)},
    "expected_types": {"Person"},
    "type_filter": ("Person",),
    "queries": (
        ("full_name_accented", "Daniel Beránek"),
        ("full_name_ascii", "Daniel Beranek"),
        ("orcid", "0009-0004-0050-0264"),
        ("orcid_url", "https://orcid.org/0009-0004-0050-0264"),
        ("homepage", "https://danielberanek.cz/"),
        ("homepage_domain", "danielberanek.cz"),
    ),
    "expected_search_mid": None,
    "description_terms": (),
}

PROFILES = {
    "author-control": AUTHOR_CONTROL,
    "manifest": MANIFEST,
}

# These are explicit Schema.org-style relation properties, not inferred relationships.
RELATIONSHIP_PROPERTIES = (
    "about",
    "affiliation",
    "alumniOf",
    "author",
    "citation",
    "creator",
    "hasPart",
    "isPartOf",
    "knowsAbout",
    "mainEntity",
    "mainEntityOfPage",
    "memberOf",
    "mentions",
    "relatedTo",
    "sameAs",
    "subjectOf",
    "worksFor",
)


class ProbeError(Exception):
    """Safe, credential-free probe error."""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--target",
        choices=tuple(PROFILES),
        default="author-control",
        help="Entity profile to query. Run author-control first, then manifest.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Path for the raw-response evidence snapshot.",
    )
    return parser.parse_args()


def normalize_text(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(re.sub(r"[^\w]+", " ", value, flags=re.UNICODE).split())


def normalize_url(value: str) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    candidate = value.strip()
    if candidate.startswith("doi:"):
        candidate = "https://doi.org/" + candidate[4:].strip()
    if not candidate.startswith(("http://", "https://")):
        return None
    parts = urlsplit(candidate)
    host = (parts.hostname or "").casefold()
    if host.startswith("www."):
        host = host[4:]
    path = unquote(parts.path).rstrip("/")
    if host in {"doi.org", "dx.doi.org"}:
        host, path = "doi.org", path.casefold()
    return (host + path).casefold()


def fetch_entities(
    api_key: str,
    query: str,
    *,
    types: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Send one independent descriptive query; never include a Google MID."""
    if not api_key or not api_key.strip():
        raise ProbeError("GOOGLE_KG_API_KEY is missing or empty.")
    if not query or not query.strip():
        raise ProbeError("Google Knowledge Graph search query is empty.")

    params: list[tuple[str, str]] = [
        ("query", query),
        ("languages", API_LANGUAGE),
        ("limit", str(API_LIMIT)),
        ("indent", "true"),
    ]
    params.extend(("types", item) for item in types)
    params.append(("key", api_key))
    request = Request(
        f"{API_ENDPOINT}?{urlencode(params)}",
        headers={"Accept": "application/json"},
        method="GET",
    )
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            status = getattr(response, "status", 200)
            body = response.read()
    except HTTPError as error:
        raise ProbeError(f"Google Knowledge Graph API returned HTTP {error.code}.") from None
    except (URLError, TimeoutError, OSError):
        raise ProbeError("Google Knowledge Graph API request failed at the transport layer.") from None
    if status != 200:
        raise ProbeError(f"Google Knowledge Graph API returned HTTP {status}.")
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ProbeError("Google Knowledge Graph API returned invalid JSON.") from None
    if not isinstance(payload, dict) or not isinstance(payload.get("itemListElement", []), list):
        raise ProbeError("Google Knowledge Graph API returned an unexpected JSON structure.")
    return payload


def iter_strings(value: Any):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from iter_strings(item)
    elif isinstance(value, dict):
        for key in ("url", "@id", "value", "identifier", "name"):
            if key in value:
                yield from iter_strings(value[key])


def reference_values(entity: dict[str, Any]) -> list[str]:
    values: list[str] = []
    for key in ("url", "sameAs", "mainEntityOfPage", "identifier"):
        values.extend(iter_strings(entity.get(key)))
    detail = entity.get("detailedDescription")
    if isinstance(detail, dict):
        values.extend(iter_strings(detail.get("url")))
    return values


def identifier_records(entity: dict[str, Any]) -> list[dict[str, Any]]:
    raw = entity.get("identifier")
    if isinstance(raw, dict):
        raw = [raw]
    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, dict)]


def google_kg_mids(entity: dict[str, Any]) -> list[str]:
    found = []
    for item in identifier_records(entity):
        prop = str(item.get("propertyID", "")).casefold()
        name = str(item.get("name", "")).casefold()
        if "googlekgmid" in prop or "google kg mid" in name:
            value = item.get("value")
            if isinstance(value, str) and value.strip():
                found.append(value.strip())
    return sorted(set(found))


def entity_types(entity: dict[str, Any]) -> set[str]:
    raw = entity.get("@type", [])
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list):
        return set()
    return {
        item.rsplit("/", 1)[-1].rsplit("#", 1)[-1]
        for item in raw
        if isinstance(item, str)
    }


def entity_description(entity: dict[str, Any]) -> str:
    values = [entity["description"]] if isinstance(entity.get("description"), str) else []
    detail = entity.get("detailedDescription")
    if isinstance(detail, dict) and isinstance(detail.get("articleBody"), str):
        values.append(detail["articleBody"])
    return " ".join(values)


def candidate_key(entity: dict[str, Any]) -> str:
    entity_id = entity.get("@id")
    if isinstance(entity_id, str) and entity_id.strip():
        return "id:" + entity_id.strip()
    refs = sorted(normalize_url(value) or value for value in reference_values(entity))
    return "fallback:" + normalize_text(str(entity.get("name", ""))) + "|" + "|".join(refs)


def manifest_reference_match(entity: dict[str, Any], profile: dict[str, Any]) -> bool:
    refs = reference_values(entity)
    normalized_refs = {
        item for value in refs if (item := normalize_url(value)) is not None
    }
    expected_refs = {
        item for value in profile["expected_links"]
        if (item := normalize_url(value)) is not None
    }
    if normalized_refs & expected_refs:
        return True
    all_text = " ".join(refs + [entity_description(entity)]).casefold()
    return any(doi.casefold() in all_text for doi in profile["expected_dois"])


def identifier_match(entity: dict[str, Any], profile: dict[str, Any]) -> bool:
    records = identifier_records(entity)
    serialized = json.dumps(records, ensure_ascii=False).casefold()
    return any(
        value.casefold() in serialized
        for values in profile["expected_identifiers"].values()
        for value in values
    )


def assess_entity(
    entity: dict[str, Any],
    *,
    target: str,
) -> dict[str, Any]:
    profile = PROFILES[target]
    name = entity.get("name")
    normalized_expected_names = {
        normalize_text(item) for item in profile["expected_names"]
    }
    name_match = isinstance(name, str) and normalize_text(name) in normalized_expected_names
    types = entity_types(entity)
    type_match = bool(types & profile["expected_types"])
    reference_match = manifest_reference_match(entity, profile)
    id_match = identifier_match(entity, profile)
    description = entity_description(entity).casefold()
    description_term_matches = [
        term for term in profile["description_terms"] if term in description
    ]
    mids = google_kg_mids(entity)
    expected_mid = profile.get("expected_search_mid")
    returned_entity_id = entity.get("@id")
    normalized_entity_id = returned_entity_id[3:] if isinstance(returned_entity_id, str) and returned_entity_id.startswith("kg:") else returned_entity_id
    if isinstance(normalized_entity_id, str) and normalized_entity_id.startswith(("https://g.co/kg/", "http://g.co/kg/")):
        normalized_entity_id = "/" + normalized_entity_id.split("/kg/", 1)[1]
    entity_id_mid_match = (
        isinstance(normalized_entity_id, str)
        and expected_mid is not None
        and (normalized_entity_id == expected_mid or normalized_entity_id.rstrip("/").endswith(expected_mid))
    )
    observed_mid_match = (
        expected_mid in mids or entity_id_mid_match
        if expected_mid
        else None
    )

    if target == "author-control":
        verified = name_match and type_match and (reference_match or id_match)
        if verified:
            assessment = "VERIFIED_PERSON_NAME_AND_REFERENCE"
        elif name_match and type_match:
            assessment = "PERSON_NAME_MATCH_NEEDS_REFERENCE_REVIEW"
        elif name_match:
            assessment = "NAME_MATCH_NEEDS_PERSON_TYPE_REVIEW"
        elif reference_match or id_match:
            assessment = "IDENTIFIER_OR_REFERENCE_MATCH_NEEDS_NAME_REVIEW"
        else:
            assessment = "RELATED_CANDIDATE_NOT_VERIFIED"
    else:
        # The MID is only corroborating evidence from the returned entity;
        # it is never sent as a lookup parameter.
        verified = name_match and (reference_match or id_match or observed_mid_match is True)
        if verified:
            assessment = "VERIFIED_MANIFEST_NAME_AND_REFERENCE"
        elif name_match and type_match:
            assessment = "TITLE_AND_TYPE_MATCH_NEEDS_REFERENCE_REVIEW"
        elif name_match:
            assessment = "TITLE_MATCH_NEEDS_CORROBORATION"
        elif reference_match or id_match:
            assessment = "REFERENCE_MATCH_NEEDS_TITLE_REVIEW"
        else:
            assessment = "RELATED_CANDIDATE_NOT_VERIFIED"

    return {
        "assessment": assessment,
        "verified": verified,
        "signals": {
            "expected_name_match": name_match,
            "expected_type_match": type_match,
            "canonical_reference_match": reference_match,
            "expected_identifier_match": id_match,
            "description_terms_matched": description_term_matches,
            "observed_search_mid_match": observed_mid_match,
            "entity_id_matches_observed_search_mid": entity_id_mid_match,
        },
        "entity_id": entity.get("@id"),
        "google_kg_mids_returned": mids,
        "name": name,
        "types": sorted(types),
        "description": entity.get("description"),
        "detailed_description": entity.get("detailedDescription"),
        "url": entity.get("url"),
        "identifier": entity.get("identifier"),
        "same_as": entity.get("sameAs"),
        "relation_properties": extract_relation_properties(entity, profile),
        "raw_entity": entity,
    }


def _mentions_manifest(value: Any) -> bool:
    text = json.dumps(value, ensure_ascii=False).casefold()
    return (
        "10.5281/zenodo.21610934" in text
        or "zenodo.org/records/21610934" in text
        or "canonical multilingual edition" in text
        or "manifest of digital identity optimization" in text
    )


def extract_relation_properties(
    entity: dict[str, Any],
    profile: dict[str, Any],
) -> list[dict[str, Any]]:
    """Capture explicit relationship properties returned by Google, without inferring edges."""
    relations = []
    for property_name in RELATIONSHIP_PROPERTIES:
        if property_name not in entity:
            continue
        value = entity[property_name]
        relations.append({
            "property": property_name,
            "value": value,
            "mentions_manifest": _mentions_manifest(value),
        })
    # Preserve all identifiers as linked identity claims, but do not mislabel them as graph edges.
    if entity.get("identifier") is not None:
        relations.append({
            "property": "identifier",
            "value": entity["identifier"],
            "mentions_manifest": _mentions_manifest(entity["identifier"]),
            "interpretation": "linked identifier metadata, not necessarily a semantic relation",
        })
    return relations


def build_snapshot(
    searches: list[dict[str, Any]],
    *,
    target: str,
    observed_at: str,
) -> dict[str, Any]:
    profile = PROFILES[target]
    aggregated: dict[str, dict[str, Any]] = {}

    for search in searches:
        payload = search.get("payload", {})
        elements = payload.get("itemListElement", []) if isinstance(payload, dict) else []
        for element in elements if isinstance(elements, list) else []:
            entity = element.get("result") if isinstance(element, dict) else None
            if not isinstance(entity, dict):
                continue
            key = candidate_key(entity)
            item = aggregated.setdefault(key, {
                "entity": entity,
                "matched_queries": [],
                "result_scores": [],
            })
            query_info = {"name": search.get("query_name"), "value": search.get("query")}
            if query_info not in item["matched_queries"]:
                item["matched_queries"].append(query_info)
            score = element.get("resultScore")
            if isinstance(score, (int, float)):
                item["result_scores"].append(score)

    candidates = []
    for item in aggregated.values():
        candidates.append({
            **item,
            "identity_assessment": assess_entity(item["entity"], target=target),
        })

    verified = [
        item for item in candidates
        if item["identity_assessment"]["verified"]
    ]
    name_matches = [
        item for item in candidates
        if item["identity_assessment"]["signals"]["expected_name_match"]
    ]
    if len(verified) == 1:
        status = "VERIFIED_CONTROL_ENTITY" if target == "author-control" else "VERIFIED_MANIFEST"
        selected = verified[0]["entity"]
    elif len(verified) > 1:
        status, selected = "MULTIPLE_VERIFIED_CANDIDATES", None
    elif name_matches:
        status = "NAME_MATCH_NEEDS_MANUAL_REVIEW"
        selected = name_matches[0]["entity"] if len(name_matches) == 1 else None
    elif candidates:
        status, selected = "RELATED_CANDIDATES_NEED_REVIEW", None
    else:
        status, selected = "NO_CANDIDATE_RETURNED_BY_INDEPENDENT_QUERIES", None

    return {
        "snapshot_schema": "dio:gkg-entity-verification:3",
        "provider": "Google Knowledge Graph Search API",
        "endpoint": API_ENDPOINT,
        "target": target,
        "target_label": profile["label"],
        "observed_at": observed_at,
        "lookup": {
            "method": "independent_attribute_queries",
            "queries": [{"name": name, "value": query} for name, query in profile["queries"]],
            "expected_names": profile["expected_names"],
            "expected_links": profile["expected_links"],
            "expected_identifiers": profile["expected_identifiers"],
            "expected_types": sorted(profile["expected_types"]),
            "type_filter": profile["type_filter"],
            "language": API_LANGUAGE,
            "limit_per_query": API_LIMIT,
            "known_manifest_search_mid": profile.get("expected_search_mid"),
            "mid_used_for_lookup": False,
        },
        "status": status,
        "presence_confirmed": len(verified) == 1,
        "verified_candidate_count": len(verified),
        "name_match_candidate_count": len(name_matches),
        "candidate_count": len(candidates),
        "selected_entity": selected,
        "candidates": candidates,
        "relationship_evidence": [
            {
                "entity_name": item["identity_assessment"]["name"],
                "entity_id": item["identity_assessment"]["entity_id"],
                "properties": item["identity_assessment"]["relation_properties"],
            }
            for item in candidates
        ],
        "searches": [{
            "query_name": search.get("query_name"),
            "query": search.get("query"),
            "types_filter": search.get("types_filter", []),
            "result_count": len(search.get("payload", {}).get("itemListElement", [])),
            "raw_response": search.get("payload"),
        } for search in searches],
        "interpretation_note": (
            "The requests are independent and contain no MID. The MID in the Google "
            "Search URL is recorded as an external observation for the Manifest profile, "
            "not used as a query key. The API returns individual entities, not a complete "
            "interconnected graph. Empty results do not prove entity absence."
        ),
    }


def write_step_summary(snapshot: dict[str, Any]) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if not summary_path:
        return
    lines = [
        "## Google Knowledge Graph — " + snapshot["target_label"],
        "",
        "- Assessment: " + snapshot["status"],
        "- Independent queries: " + str(len(snapshot["searches"])),
        "- Candidates: " + str(snapshot["candidate_count"]),
        "- Name-match candidates: " + str(snapshot["name_match_candidate_count"]),
        "- Verified candidates: " + str(snapshot["verified_candidate_count"]),
        "- Observed at: " + snapshot["observed_at"],
        "- Raw JSON-LD responses: " + snapshot["target"] + "-presence-snapshot.json",
        "",
        "An empty API response is not evidence that the entity is absent from Google Knowledge Graph.",
        "",
    ]
    with Path(summary_path).open("a", encoding="utf-8") as handle:
        handle.write("\n".join(lines))


def run_probe(
    api_key: str,
    output_path: str | Path,
    *,
    target: str,
) -> dict[str, Any]:
    profile = PROFILES[target]
    searches = []
    for query_name, query in profile["queries"]:
        payload = fetch_entities(api_key, query, types=profile["type_filter"])
        searches.append({
            "query_name": query_name,
            "query": query,
            "types_filter": list(profile["type_filter"]),
            "payload": payload,
        })
    snapshot = build_snapshot(
        searches,
        target=target,
        observed_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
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
    output_path = args.output or f"artifacts/gkg/{args.target}-presence-snapshot.json"
    try:
        snapshot = run_probe(
            os.environ.get("GOOGLE_KG_API_KEY", ""),
            output_path,
            target=args.target,
        )
    except ProbeError as error:
        print("GKG_PROBE_RESULT: FAILED — " + str(error), file=sys.stderr)
        return 1
    except OSError:
        print("GKG_PROBE_RESULT: FAILED — snapshot could not be written.", file=sys.stderr)
        return 1

    print(json.dumps({
        "result": snapshot["status"],
        "target": snapshot["target"],
        "independent_queries": len(snapshot["searches"]),
        "candidate_count": snapshot["candidate_count"],
        "name_match_candidate_count": snapshot["name_match_candidate_count"],
        "verified_candidate_count": snapshot["verified_candidate_count"],
        "selected_name": snapshot["selected_entity"].get("name") if snapshot.get("selected_entity") else None,
        "snapshot": output_path,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("GKG probe interrupted.", file=sys.stderr)
        raise SystemExit(130)
