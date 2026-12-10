#!/usr/bin/env python3
"""Read-only, multi-query and attribute-based Google Knowledge Graph verification."""
from __future__ import annotations
import argparse, json, os, re, sys, unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlencode, urlsplit
from urllib.request import Request, urlopen

API_ENDPOINT = "https://kgsearch.googleapis.com/v1/entities:search"
EXPECTED_NAME = ("Manifest of Digital Identity Optimization (DIO) and Ontology of Digital "
                 "Identity (ODI): Canonical Multilingual Edition")
EXPECTED_DOI = "10.5281/zenodo.21610934"
EXPECTED_LINKS = (
    "https://zenodo.org/records/21610934",
    "https://doi.org/10.5281/zenodo.21610934",
    "https://orkg.org/resources/R2000442",
)
EXPECTED_TYPES = {"CreativeWork", "Dataset"}
# One request per identifying element. No MID is sent to the API.
SEARCH_QUERIES = (
    ("full_title", EXPECTED_NAME),
    ("doi", EXPECTED_DOI),
    ("zenodo_record", "https://zenodo.org/records/21610934"),
    ("distinctive_phrase", "Canonical Multilingual Edition"),
    ("dio_term", "Digital Identity Optimization"),
    ("odi_term", "Ontology of Digital Identity"),
)
API_LIMIT, API_LANGUAGE, TIMEOUT_SECONDS = 10, "en", 30


class ProbeError(Exception):
    """Safe, credential-free probe error."""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="artifacts/gkg/manifest-presence-snapshot.json")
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


def fetch_entities(api_key: str, query: str) -> dict[str, Any]:
    """Send one independent descriptive query; never include a MID."""
    if not api_key or not api_key.strip():
        raise ProbeError("GOOGLE_KG_API_KEY is missing or empty.")
    params = urlencode([
        ("query", query), ("languages", API_LANGUAGE),
        ("limit", str(API_LIMIT)), ("indent", "true"), ("key", api_key),
    ])
    request = Request(f"{API_ENDPOINT}?{params}",
                      headers={"Accept": "application/json"}, method="GET")
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            status, body = getattr(response, "status", 200), response.read()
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
        for key in ("url", "@id", "value", "identifier"):
            if key in value:
                yield from iter_strings(value[key])


def reference_values(entity: dict[str, Any]) -> list[str]:
    values = []
    for key in ("url", "sameAs", "mainEntityOfPage", "identifier"):
        values.extend(iter_strings(entity.get(key)))
    detail = entity.get("detailedDescription")
    if isinstance(detail, dict):
        values.extend(iter_strings(detail.get("url")))
    return values


def entity_types(entity: dict[str, Any]) -> set[str]:
    raw = entity.get("@type", [])
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list):
        return set()
    return {x.rsplit("/", 1)[-1].rsplit("#", 1)[-1] for x in raw if isinstance(x, str)}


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
    refs = sorted(normalize_url(x) or x for x in reference_values(entity))
    return "fallback:" + normalize_text(str(entity.get("name", ""))) + "|" + "|".join(refs)


def assess_entity(entity: dict[str, Any]) -> dict[str, Any]:
    name = entity.get("name")
    exact_title = isinstance(name, str) and normalize_text(name) == normalize_text(EXPECTED_NAME)
    refs = reference_values(entity)
    normalized_refs = {x for v in refs if (x := normalize_url(v)) is not None}
    expected_refs = {x for v in EXPECTED_LINKS if (x := normalize_url(v)) is not None}
    canonical_link_match = bool(normalized_refs & expected_refs)
    ref_text = " ".join(refs).casefold()
    description = entity_description(entity).casefold()
    doi_match = EXPECTED_DOI in ref_text or EXPECTED_DOI in description
    types = entity_types(entity)
    expected_type_match = bool(types & EXPECTED_TYPES)
    if exact_title and (canonical_link_match or doi_match):
        assessment = "VERIFIED_ATTRIBUTE_MATCH"
    elif exact_title and expected_type_match:
        assessment = "TITLE_AND_TYPE_MATCH_NEEDS_REFERENCE_REVIEW"
    elif exact_title:
        assessment = "TITLE_MATCH_NEEDS_CORROBORATION"
    elif canonical_link_match or doi_match:
        assessment = "REFERENCE_MATCH_NEEDS_TITLE_REVIEW"
    else:
        assessment = "RELATED_CANDIDATE_NOT_VERIFIED"
    return {
        "assessment": assessment,
        "signals": {
            "exact_title_match": exact_title,
            "canonical_link_match": canonical_link_match,
            "doi_match": doi_match,
            "expected_work_type_match": expected_type_match,
            "description_mentions_dio": "digital identity optimization" in description,
            "description_mentions_odi": "ontology of digital identity" in description,
        },
        "entity_id": entity.get("@id"),
        "name": name,
        "types": sorted(types),
        "reference_values": refs,
        "description": entity.get("description"),
    }


def build_snapshot(searches: list[dict[str, Any]], *, observed_at: str) -> dict[str, Any]:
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
                "entity": entity, "matched_queries": [], "result_scores": [],
            })
            query_info = {"name": search.get("query_name"), "value": search.get("query")}
            if query_info not in item["matched_queries"]:
                item["matched_queries"].append(query_info)
            score = element.get("resultScore")
            if isinstance(score, (int, float)):
                item["result_scores"].append(score)

    candidates = [
        {**item, "identity_assessment": assess_entity(item["entity"])}
        for item in aggregated.values()
    ]
    verified = [x for x in candidates
                if x["identity_assessment"]["assessment"] == "VERIFIED_ATTRIBUTE_MATCH"]
    title_matches = [x for x in candidates
                     if x["identity_assessment"]["signals"]["exact_title_match"]]
    if len(verified) == 1:
        status, selected = "VERIFIED_ATTRIBUTE_MATCH", verified[0]["entity"]
    elif len(verified) > 1:
        status, selected = "MULTIPLE_VERIFIED_CANDIDATES", None
    elif title_matches:
        status = "TITLE_MATCH_NEEDS_MANUAL_REVIEW"
        selected = title_matches[0]["entity"] if len(title_matches) == 1 else None
    elif candidates:
        status, selected = "RELATED_CANDIDATES_NEED_REVIEW", None
    else:
        status, selected = "NO_CANDIDATE_RETURNED_BY_INDEPENDENT_QUERIES", None

    return {
        "snapshot_schema": "dio:gkg-presence-snapshot:2",
        "provider": "Google Knowledge Graph Search API",
        "endpoint": API_ENDPOINT,
        "observed_at": observed_at,
        "lookup": {
            "method": "independent_attribute_queries",
            "queries": [{"name": n, "value": q} for n, q in SEARCH_QUERIES],
            "expected_name": EXPECTED_NAME,
            "expected_doi": EXPECTED_DOI,
            "expected_reference_urls": EXPECTED_LINKS,
            "expected_types": sorted(EXPECTED_TYPES),
            "language": API_LANGUAGE,
            "limit_per_query": API_LIMIT,
            "mid_used_for_lookup": False,
        },
        "status": status,
        "presence_confirmed": status == "VERIFIED_ATTRIBUTE_MATCH",
        "verified_candidate_count": len(verified),
        "exact_title_candidate_count": len(title_matches),
        "candidate_count": len(candidates),
        "selected_entity": selected,
        "candidates": candidates,
        "searches": [{
            "query_name": s.get("query_name"),
            "query": s.get("query"),
            "result_count": len(s.get("payload", {}).get("itemListElement", [])),
            "raw_response": s.get("payload"),
        } for s in searches],
        "interpretation_note": (
            "The requests are independent and contain no MID. An empty response "
            "does not prove that the entity is absent from Google Knowledge Graph."
        ),
    }


def write_step_summary(snapshot: dict[str, Any]) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if not summary_path:
        return
    lines = [
        "## Google Knowledge Graph — Manifest attribute verification",
        "",
        "- Assessment: " + snapshot["status"],
        "- Independent queries: " + str(len(snapshot["searches"])),
        "- Candidates: " + str(snapshot["candidate_count"]),
        "- Exact-title candidates: " + str(snapshot["exact_title_candidate_count"]),
        "- Attribute-verified candidates: " + str(snapshot["verified_candidate_count"]),
        "- Observed at: " + snapshot["observed_at"],
        "- Raw JSON-LD responses: manifest-presence-snapshot.json",
        "",
        "An empty API response is not evidence that the entity is absent from Google Knowledge Graph.",
        "",
    ]
    with Path(summary_path).open("a", encoding="utf-8") as handle:
        handle.write("\n".join(lines))


def run_probe(api_key: str, output_path: str | Path) -> dict[str, Any]:
    searches = []
    for name, query in SEARCH_QUERIES:
        searches.append({"query_name": name, "query": query,
                         "payload": fetch_entities(api_key, query)})
    snapshot = build_snapshot(searches, observed_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_step_summary(snapshot)
    return snapshot


def main() -> int:
    args = parse_args()
    try:
        snapshot = run_probe(os.environ.get("GOOGLE_KG_API_KEY", ""), args.output)
    except ProbeError as error:
        print("GKG_PROBE_RESULT: FAILED — " + str(error), file=sys.stderr)
        return 1
    except OSError:
        print("GKG_PROBE_RESULT: FAILED — snapshot could not be written.", file=sys.stderr)
        return 1
    print(json.dumps({
        "result": snapshot["status"],
        "independent_queries": len(snapshot["searches"]),
        "candidate_count": snapshot["candidate_count"],
        "exact_title_candidate_count": snapshot["exact_title_candidate_count"],
        "verified_candidate_count": snapshot["verified_candidate_count"],
        "selected_name": snapshot["selected_entity"].get("name") if snapshot.get("selected_entity") else None,
        "snapshot": args.output,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("GKG probe interrupted.", file=sys.stderr)
        raise SystemExit(130)
