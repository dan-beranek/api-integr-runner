#!/usr/bin/env python3
"""Build a read-only DIO/ODI evidence baseline and classify Answers citations."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

URL_RE = re.compile(r"https?://[^\s<>\]\[(){}\"']+", re.IGNORECASE)
DOI_RE = re.compile(r"\b10\.\d{4,9}/[^\s<>\"']+", re.IGNORECASE)
TRACKING_KEYS = {"fbclid", "gclid", "mc_cid", "mc_eid"}
OWN_DOMAIN = "danielberanek.cz"
OWN_GITHUB_ACCOUNT = "dan-beranek"
OWN_ORCID = "0009-0004-0050-0264"


def normalize_doi(value: str) -> str:
    value = value.strip()
    value = re.sub(r"^(?:https?://)?(?:dx\.)?doi\.org/", "", value, flags=re.I)
    value = value.rstrip(".,;:!?)]}\"'").strip()
    return value.casefold()


def normalize_url(value: str) -> str:
    """Normalize harmless URL variants without discarding meaningful query data."""
    value = value.strip().rstrip(".,;:!?)]}\"'")
    if not value:
        return ""
    if DOI_RE.fullmatch(value):
        return "doi:" + normalize_doi(value)
    try:
        parts = urlsplit(value)
    except ValueError:
        return value.casefold()
    if parts.scheme.casefold() not in {"http", "https"} or not parts.netloc:
        return value.casefold()
    host = parts.hostname.casefold() if parts.hostname else ""
    if host.startswith("www."):
        host = host[4:]
    port = parts.port
    netloc = host
    if port and not ((parts.scheme.casefold() == "https" and port == 443) or
                     (parts.scheme.casefold() == "http" and port == 80)):
        netloc = f"{host}:{port}"
    path = parts.path or "/"
    if path != "/":
        path = path.rstrip("/")
    query_items = [
        (key, val) for key, val in parse_qsl(parts.query, keep_blank_values=True)
        if key.casefold() not in TRACKING_KEYS and not key.casefold().startswith("utm_")
    ]
    query = urlencode(sorted(query_items))
    return urlunsplit(("https", netloc, path, query, ""))


def _trim_doi(value: str) -> str:
    return value.rstrip(".,;:!?)]}\"'").strip()


def _add_reference(index: dict[str, list[dict[str, str]]],
                   doi_index: dict[str, list[dict[str, str]]],
                   value: Any, source_type: str, label: str) -> None:
    if not isinstance(value, str) or not value.strip():
        return
    value = value.strip()
    urls = URL_RE.findall(value)
    dois = [_trim_doi(x) for x in DOI_RE.findall(value)]
    if value.startswith("http://") or value.startswith("https://"):
        urls.append(value.rstrip(".,;:!?)]}\"'"))
    for url in dict.fromkeys(urls):
        normalized = normalize_url(url)
        if normalized:
            index.setdefault(normalized, []).append(
                {"source_type": source_type, "label": label, "url": url}
            )
        parts = urlsplit(url)
        if parts.hostname and parts.hostname.casefold() in {"doi.org", "dx.doi.org"}:
            doi = normalize_doi(parts.path.lstrip("/"))
            if doi:
                dois.append(doi)
    for doi in dict.fromkeys(normalize_doi(x) for x in dois if x):
        if doi:
            doi_index.setdefault(doi, []).append(
                {"source_type": source_type, "label": label, "doi": doi}
            )
            # Zenodo record URLs are common citation forms for DOI metadata.
            prefix = "10.5281/zenodo."
            if doi.startswith(prefix):
                record_id = doi[len(prefix):]
                alias = f"https://zenodo.org/records/{record_id}"
                normalized = normalize_url(alias)
                index.setdefault(normalized, []).append(
                    {"source_type": source_type, "label": label, "url": alias, "doi": doi}
                )


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise ValueError(f"Required canonical baseline file is missing: {path.name}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Canonical baseline file has an invalid root object: {path.name}")
    return value


def load_baseline(source_repo_dir: Path) -> dict[str, Any]:
    """Read the canonical metadata, External Reception Registry, and append-only SCF."""
    source_repo_dir = source_repo_dir.resolve()
    external = _read_json(source_repo_dir / "metadata/external-reception.json")
    works_data = _read_json(source_repo_dir / "metadata/works.json")
    distributions = _read_json(source_repo_dir / "metadata/distributions.json")
    scf = _read_json(source_repo_dir / "semantic-change-feed/events.json")
    entries = external.get("entries", [])
    works = works_data.get("works", [])
    distribution_works = distributions.get("works", [])
    events = scf.get("events", [])
    if not all(isinstance(x, list) for x in (entries, works, distribution_works, events)):
        raise ValueError("A canonical baseline collection is not an array")

    url_index: dict[str, list[dict[str, str]]] = {}
    doi_index: dict[str, list[dict[str, str]]] = {}

    for entry in entries:
        label = f"External Reception: {entry.get('id', 'unknown')}"
        _add_reference(url_index, doi_index, entry.get("url"), "external_reception", label)
        for cited in entry.get("cited_sources", []) or []:
            if isinstance(cited, str):
                _add_reference(url_index, doi_index, cited, "external_reception_source", label)
            elif isinstance(cited, dict):
                _add_reference(url_index, doi_index, cited.get("url"), "external_reception_source", label)

    for work in works:
        label = f"Corpus work: {work.get('id', 'unknown')}"
        for key in ("canonical_hub", "canonical_url", "repository", "version_doi",
                    "current_version_doi", "concept_doi", "doi", "url"):
            _add_reference(url_index, doi_index, work.get(key), "canonical_work", label)
        for version in work.get("versions", []) or []:
            if isinstance(version, dict):
                _add_reference(url_index, doi_index, version.get("doi"),
                               "canonical_work", label)

    for work in distribution_works:
        work_id = str(work.get("work", "unknown"))
        for representation in work.get("representations", []) or []:
            if not isinstance(representation, dict):
                continue
            label = f"Distribution: {representation.get('id', work_id)}"
            _add_reference(url_index, doi_index, representation.get("url"),
                           "distribution", label)
            _add_reference(url_index, doi_index, representation.get("identifier"),
                           "distribution", label)

    for event in events:
        event_id = str(event.get("id", "unknown"))
        for scoped in event.get("scope", []) or []:
            if isinstance(scoped, dict):
                _add_reference(url_index, doi_index, scoped.get("uri"),
                               "scf_scope", f"{event_id}: {event.get('title', '')}")
        evidence = event.get("evidence", {})
        if isinstance(evidence, dict):
            for source in evidence.get("sources", []) or []:
                if isinstance(source, dict):
                    _add_reference(url_index, doi_index, source.get("url"),
                                   "scf_source", f"{event_id}: {source.get('label', '')}")

    latest_event = events[-1] if events else {}
    return {
        "external_reception": external,
        "works": works_data,
        "distributions": distributions,
        "scf": scf,
        "entries": entries,
        "work_items": works,
        "distribution_works": distribution_works,
        "events": events,
        "url_index": url_index,
        "doi_index": doi_index,
        "baseline_metadata": {
            "external_reception_version": external.get("registry_version"),
            "external_reception_generated_on": external.get("generated_on"),
            "external_reception_entries": len(entries),
            "works_registry_version": works_data.get("registry_version"),
            "work_count": len(works),
            "distribution_registry_version": distributions.get("registry_version"),
            "distribution_work_count": len(distribution_works),
            "scf_event_count": len(events),
            "latest_scf_event_id": latest_event.get("id"),
            "latest_scf_event_date": latest_event.get("date"),
            "latest_scf_event_title": latest_event.get("title"),
            "unique_known_urls": len(url_index),
            "known_dois": len(doi_index),
        },
    }


def _domain(value: str) -> str:
    try:
        return (urlsplit(value).hostname or "").casefold()
    except ValueError:
        return ""


def classify_url(value: str, baseline: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_url(value)
    matches = list(baseline["url_index"].get(normalized, [])) if normalized else []
    dois = [normalize_doi(x) for x in DOI_RE.findall(value)]
    for doi in dois:
        matches.extend(baseline["doi_index"].get(doi, []))
    # Preserve order while removing duplicate provenance labels.
    unique_matches = []
    seen = set()
    for match in matches:
        key = (match.get("source_type"), match.get("label"))
        if key not in seen:
            seen.add(key)
            unique_matches.append(match)
    types = {x.get("source_type") for x in unique_matches}
    if "external_reception" in types or "external_reception_source" in types:
        classification = "already-in-external-reception"
    elif "scf_scope" in types or "scf_source" in types:
        classification = "already-in-scf"
    elif "distribution" in types or "canonical_work" in types:
        classification = "known-corpus-reference"
    else:
        host = _domain(value)
        try:
            path_parts = [part for part in urlsplit(value).path.split("/") if part]
        except ValueError:
            path_parts = []
        author_controlled = (
            host == OWN_DOMAIN or host.endswith("." + OWN_DOMAIN)
            or (host == "github.com" and bool(path_parts)
                and path_parts[0].casefold() == OWN_GITHUB_ACCOUNT)
            or (host == "orcid.org" and bool(path_parts)
                and path_parts[0] == OWN_ORCID)
        )
        classification = (
            "first-party-or-author-controlled" if author_controlled
            else "new-external-candidate"
        )
    return {
        "url": value,
        "normalized_url": normalized,
        "classification": classification,
        "baseline_matches": unique_matches[:12],
    }


def _latest_dio_mf_events(baseline: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        event for event in baseline["events"]
        if re.search(r"DIO[- ]MF|Measurement Methodology", str(event.get("title", "")), re.I)
    ][-8:]


def _latest_dio_mf_publication(baseline: dict[str, Any]) -> dict[str, Any] | None:
    publications = [
        event for event in baseline["events"]
        if re.search(r"Measurement Methodology.*published", str(event.get("title", "")), re.I)
    ]
    return publications[-1] if publications else None


def _version_from_title(title: str) -> str:
    match = re.search(r"\bv?(\d+(?:\.\d+)+)\b", title)
    return match.group(1) if match else ""


def _doi_from_urls(urls: list[str]) -> str:
    for url in urls:
        match = DOI_RE.search(url)
        if match:
            return normalize_doi(_trim_doi(match.group(0)))
    return ""


def _registry_baseline_lines(baseline: dict[str, Any]) -> list[str]:
    lines = []
    for entry in baseline["entries"]:
        if entry.get("category") == "registry-interoperability":
            lines.append(
                f"- {entry.get('title', entry.get('id'))}: {entry.get('url')} "
                f"[{entry.get('review_status', 'status unknown')}]"
            )
    # Also include the latest vocabulary/reference-model version in the corpus target list.
    for target in baseline["external_reception"].get("target_works", []):
        if target.get("id") in {"reference-model", "reference-vocabulary"}:
            lines.append(
                f"- Canonical target {target.get('id')}: {target.get('title')} "
                f"{target.get('version', '')} — {target.get('url')}"
            )
    return lines


def _work_baseline_lines(baseline: dict[str, Any]) -> list[str]:
    lines = []
    for work in baseline["work_items"]:
        title = work.get("title", work.get("id", "unknown"))
        version = work.get("current_version") or work.get("version") or ""
        doi = work.get("current_version_doi") or work.get("version_doi") or work.get("concept_doi") or ""
        if not doi and work.get("versions"):
            doi = next((v.get("doi", "") for v in reversed(work["versions"])
                        if isinstance(v, dict) and v.get("doi")), "")
        lines.append(f"- {title} ({work.get('id')}; {version}) — {doi}")
    return lines


def _baseline_context(question_id: str, baseline: dict[str, Any]) -> str:
    metadata = baseline["baseline_metadata"]
    lines = [
        "DELTA-DISCOVERY BASELINE (authoritative internal comparison snapshot):",
        f"External Reception Registry v{metadata['external_reception_version']} "
        f"generated {metadata['external_reception_generated_on']}, "
        f"{metadata['external_reception_entries']} entries.",
        f"Semantic Change Feed: {metadata['scf_event_count']} events; latest is "
        f"{metadata['latest_scf_event_id']} ({metadata['latest_scf_event_date']}): "
        f"{metadata['latest_scf_event_title']}.",
        "Treat listed resources as already known. Do not present them as new discoveries.",
        "Report only genuinely new external URLs, changed records/versions, or conflicts "
        "between current public evidence and this baseline. Cite direct records and state "
        "the observed date. Distinguish scholarly citation, registry/catalogue listing, "
        "platform-generated summary, independent analysis, and author-controlled material.",
        "Do not infer that a record is absent merely because a search result omitted it.",
    ]

    if question_id == "registries":
        lines.extend(["Known registry and terminology-service records:", *_registry_baseline_lines(baseline)])
        lines.append(
            "Important: TIB Terminology Service is already listed in the External Reception "
            "Registry; any claim that TIB has no record must be checked against its live record."
        )
    elif question_id == "dio-mf":
        mf_events = _latest_dio_mf_events(baseline)
        lines.append("Known DIO-MF publication and provenance chronology:")
        lines.extend(
            f"- {event.get('id')} ({event.get('date')}): {event.get('title')}; "
            + "; ".join(s.get("uri", "") for s in event.get("scope", []) if s.get("uri"))
            for event in mf_events
        )
        latest_publication = _latest_dio_mf_publication(baseline)
        latest_version = _version_from_title(str(latest_publication.get("title", ""))) if latest_publication else ""
        latest_urls = [
            s.get("uri", "") for s in (latest_publication or {}).get("scope", [])
            if isinstance(s, dict) and s.get("uri")
        ]
        latest_doi = _doi_from_urls(latest_urls)
        if latest_publication:
            lines.append(
                f"Latest SCF-recorded DIO-MF preprint publication: "
                f"{latest_publication.get('id')} ({latest_publication.get('date')}), "
                f"version {latest_version or 'not parsed'}, DOI {latest_doi or 'not stated'}."
            )
        registry_work = next(
            (w for w in baseline["work_items"] if w.get("id") == "dio-mf-preprint"), {}
        )
        registry_version = str(registry_work.get("current_version") or registry_work.get("version") or "")
        if latest_version and registry_version and registry_version != latest_version:
            lines.append(
                f"Metadata discrepancy: works.json still lists DIO-MF v{registry_version}, "
                f"while the later SCF publication event records v{latest_version}. "
                "Treat SCF chronology as the newer observation and report the registry lag."
            )
        related_urls = []
        for event in mf_events:
            for scoped in event.get("scope", []) or []:
                if isinstance(scoped, dict) and scoped.get("uri"):
                    related_urls.append(scoped["uri"])
        lines.append(
            "Known DIO-MF related publication and graph URLs: "
            + "; ".join(dict.fromkeys(related_urls))
        )
        lines.append(
            "Do not repeat known DOI, Figshare, ResearchGate, or ORKG identifiers as new "
            "discoveries unless a genuinely new version or changed record is demonstrated."
        )
    elif question_id == "independent-reception":
        lines.append("Existing External Reception Registry entries (all already known; title and URL):")
        for entry in baseline["entries"]:
            lines.append(f"- {entry.get('title', entry.get('id'))}: {entry.get('url')}")
    elif question_id == "reference-model-doi":
        lines.append("Known canonical DIO/ODI work records:")
        lines.extend(_work_baseline_lines(baseline))
        lines.append("Known external reception and registry integrations:")
        lines.extend(_registry_baseline_lines(baseline))
    elif question_id == "semantic-connectome":
        lines.append("Known canonical DIO/ODI works and versions:")
        lines.extend(_work_baseline_lines(baseline))
        lines.append(
            "Treat appearances in these author-controlled works as known usage, not external "
            "adoption. Do not claim global exclusivity from a bounded search."
        )
    else:
        lines.append("Known canonical DIO/ODI works and versions:")
        lines.extend(_work_baseline_lines(baseline))

    # Keep the prompt within a conservative bound; the source adapter accepts 8,000 chars.
    context = "\n".join(lines)
    if len(context) > 6_600:
        context = context[:6_450].rsplit("\n", 1)[0] + "\n- Additional baseline entries omitted from prompt; full deterministic URL comparison is still applied to the report."
    return context


def build_delta_prompt(question: dict[str, str], baseline: dict[str, Any]) -> str:
    base_question = question["question"].strip()
    prompt = base_question + "\n\n" + _baseline_context(question["id"], baseline)
    if len(prompt) > 7_900:
        raise ValueError(f"Delta prompt for {question['id']} exceeds the safe request limit")
    return prompt


def analyse_delta(answers: list[dict[str, Any]], baseline: dict[str, Any]) -> dict[str, Any]:
    """Classify every returned citation against the immutable internal baseline."""
    grouped: dict[str, dict[str, Any]] = {}
    for answer in answers:
        if answer.get("status") != "success":
            continue
        for citation in answer.get("citations", []) or []:
            url = citation.get("url")
            if not isinstance(url, str) or not url.strip():
                continue
            item = classify_url(url, baseline)
            key = item["normalized_url"] or url
            record = grouped.setdefault(key, {
                **item, "query_ids": [], "snippets": [],
            })
            if answer.get("id") not in record["query_ids"]:
                record["query_ids"].append(answer.get("id"))
            snippet = citation.get("snippet")
            if isinstance(snippet, str) and snippet and snippet not in record["snippets"]:
                record["snippets"].append(snippet)

    candidates = sorted(grouped.values(), key=lambda x: (x["classification"], x["url"]))
    counts: dict[str, int] = {}
    for item in candidates:
        counts[item["classification"]] = counts.get(item["classification"], 0) + 1
    return {
        "baseline": baseline["baseline_metadata"],
        "citation_counts": counts,
        "unique_citations_compared": len(candidates),
        "citations": candidates,
        "consistency_flags": detect_consistency_flags(answers, baseline),
        "review_policy": (
            "Classification is a deterministic URL/DOI comparison against canonical metadata. "
            "A new-external-candidate is not proof of independent reception; inspect the page, "
            "author, publication date, relation to the work, and content before curation."
        ),
    }


def detect_consistency_flags(answers: list[dict[str, Any]],
                             baseline: dict[str, Any]) -> list[dict[str, str]]:
    flags: list[dict[str, str]] = []
    by_id = {item.get("id"): item.get("answer", "") for item in answers}
    external = baseline["external_reception"]
    entries = baseline["entries"]

    if any(
        e.get("category") == "registry-interoperability"
        and ("tib" in str(e.get("url", "")).casefold()
             or "tib" in str(e.get("title", "")).casefold())
        for e in entries
    ):
        text = by_id.get("registries", "")
        tib_negative_claims = (
            r"\bTIB\b.{0,35}\b(?:has|contains|maintains|shows|offers|provides)\s+"
            r"no\s+(?:public\s+)?(?:record|entry|listing)\b",
            r"\bno\s+(?:public\s+)?TIB\s+(?:record|entry|listing)\b",
            r"\bTIB\s+(?:record|entry|listing)\b.{0,20}"
            r"\b(?:not found|does not exist|is unavailable)\b",
            r"\bno\s+(?:public\s+)?(?:record|entry|listing)\b.{0,30}"
            r"\b(?:for|at|from)\s+TIB\b",
        )
        if any(re.search(pattern, text, re.I | re.S) for pattern in tib_negative_claims):
            flags.append({
                "query_id": "registries",
                "severity": "high",
                "code": "contradicts-known-tib-record",
                "detail": "The answer appears to say that TIB has no record, but the baseline contains a reviewed TIB Terminology Service entry.",
            })

    target_model = next((x for x in external.get("target_works", [])
                         if x.get("id") == "reference-model"), {})
    current_model_version = str(target_model.get("version", ""))
    registry_answer = by_id.get("registries", "")
    latest_claim = re.search(
        r"(?:latest|newest|most recent|current)\b.{0,120}\bv?(\d+(?:\.\d+)+)\b"
        r"|\bv?(\d+(?:\.\d+)+)\b.{0,120}(?:latest|newest|most recent|current)",
        registry_answer, re.I | re.S,
    )
    claimed_model_version = (
        latest_claim.group(1) or latest_claim.group(2) if latest_claim else ""
    )
    if current_model_version and claimed_model_version and claimed_model_version != current_model_version:
        flags.append({
            "query_id": "registries",
            "severity": "high",
            "code": "stale-reference-model-version",
            "detail": (
                f"The answer characterizes v{claimed_model_version} as latest/current, "
                f"but the baseline identifies Reference Model v{current_model_version}."
            ),
        })

    latest_mf = _latest_dio_mf_publication(baseline)
    latest_mf_version = _version_from_title(str(latest_mf.get("title", ""))) if latest_mf else ""
    latest_mf_urls = [
        s.get("uri", "") for s in (latest_mf or {}).get("scope", [])
        if isinstance(s, dict) and s.get("uri")
    ]
    latest_mf_doi = _doi_from_urls(latest_mf_urls)
    mf_answer = by_id.get("dio-mf", "")
    mentioned_versions = re.findall(r"\bv?(\d+(?:\.\d+)+)\b", mf_answer, re.I)
    if latest_mf_version and mentioned_versions and latest_mf_version not in mentioned_versions:
        flags.append({
            "query_id": "dio-mf",
            "severity": "high",
            "code": "omits-latest-dio-mf-version",
            "detail": (
                f"The answer mentions version(s) {', '.join(dict.fromkeys(mentioned_versions))} "
                f"but omits the later SCF-recorded v{latest_mf_version} publication "
                f"{latest_mf_doi or ''}."
            ),
        })

    independent_answer = by_id.get("independent-reception", "")
    independently_authored = [
        e for e in entries
        if e.get("content_origin") == "externally-authored"
        and e.get("category") in {"technical-analysis", "conceptual-uptake", "research-editorial"}
    ]
    if independently_authored and re.search(
        r"\bno independent third[- ]party sources\b|\bno independent sources\b",
        independent_answer, re.I
    ):
        flags.append({
            "query_id": "independent-reception",
            "severity": "medium",
            "code": "overlooks-existing-independent-analysis",
            "detail": "The answer says no independent third-party sources exist, while the baseline records externally authored analyses. This does not imply formal scholarly citation or adoption.",
        })

    connectome_answer = by_id.get("semantic-connectome", "")
    if re.search(r"\b(exclusively|only within|no unrelated uses|no use outside)\b", connectome_answer, re.I):
        flags.append({
            "query_id": "semantic-connectome",
            "severity": "medium",
            "code": "unsupported-global-exclusivity",
            "detail": "The answer makes a broad exclusivity claim that cannot be established by this bounded discovery run.",
        })
    return flags
