#!/usr/bin/env python3
"""Run the central, bounded Bing Webmaster + Brave Answers pilot.

Canonical DIO/ODI metadata and existing provider adapters are loaded from the
checked-out Reference Model repository. This runner writes review-only output
and never changes SCF, External Reception, or query-rotation state.
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CENTRAL_ROOT = str(Path(__file__).resolve().parents[1])
if CENTRAL_ROOT not in sys.path:
    sys.path.insert(0, CENTRAL_ROOT)
from scripts.dio_discovery_delta import analyse_delta, build_delta_prompt, load_baseline

QUESTIONS = [
    {"id": "dio-term", "country": "US", "question": 'Identify public academic and technical references to the exact term "Digital Identity Optimization" (DIO). Find publications, authors, dates, repositories, citations and stable identifiers. Distinguish this specific concept from unrelated uses of the acronym DIO. Provide source URLs and identify gaps in the available evidence.'},
    {"id": "odi-term", "country": "US", "question": 'Find public references to "Ontology of Digital Identity" (ODI), especially academic publications, ontology and vocabulary registries, repositories, datasets and technical catalogues. Provide exact record URLs, identifiers, versions and authors. Exclude unrelated ontologies of personal or digital identity.'},
    {"id": "independent-reception", "country": "US", "question": 'Which independent third-party sources discuss, cite, index, review or implement the Digital Identity Optimization (DIO) or Ontology of Digital Identity (ODI) work authored by Daniel Beránek? Exclude the author\'s own websites, repositories and publications. Classify each result as a citation, catalogue record, independent mention, review or implementation. Do not infer evidence where no source exists.'},
    {"id": "registries", "country": "US", "question": 'Which external registries and research catalogues currently contain records for the DIO/ODI Reference Model or its vocabulary? Check BARTOC, FAIRsharing, BioRegistry, Semantic Farm, TIB and other relevant registries. Return direct record URLs, identifiers, versions and current record status.'},
    {"id": "reference-model-doi", "country": "US", "question": 'Find external references to the DIO/ODI Reference Model, DOI 10.5281/zenodo.24085589. Identify citations, repository references, mirrors, catalogue records and other mentions outside the original Zenodo record. Distinguish the primary publication record from independent external reception.'},
    {"id": "semantic-connectome", "country": "US", "question": 'Is the term "Semantic Connectome" used in academic or technical literature in connection with digital identity, semantic relationships or the DIO/ODI framework? Find exact phrase matches and distinguish them from unrelated uses. Provide source URLs and evidence for each connection.'},
    {"id": "dio-mf", "country": "US", "question": 'Are there independent academic or technical references to the "DIO Measurement Framework" or "DIO-MF" authored by Daniel Beránek? Look for citations, methodological references, repository records and third-party mentions. Do not conflate this framework with generic uses of the acronym DIO.'},
    {"id": "multilingual", "country": "CZ", "question": 'Search for references to Digital Identity Optimization (DIO), Ontology of Digital Identity (ODI) and their related research artifacts in languages other than English, especially Czech and other Central European languages. Return original-language titles, source URLs and available evidence. Distinguish independent sources from author-controlled publications.'},
]

RELEVANCE_PHRASES = (
    "digital identity optimization", "ontology of digital identity",
    "semantic connectome", "dio measurement framework",
    "entity resolution crisis", "reconstruction failure",
    "semantic fragmentation", "daniel beranek", "daniel beránek",
)
RELEVANCE_CONTEXT = {
    "digital", "identity", "optimization", "ontology", "semantic", "connectome",
    "measurement", "framework", "reconstruction", "fragmentation", "beranek",
    "beránek", "daniel", "zenodo", "arxiv", "vocabulary", "registry",
    "reference", "model", "manifest", "dio-mf",
}
VALID_COUNTRIES = {"CZ", "US", "GB", "DE", "PL", "SK", "AT", "FR", "NL", "CA", "AU"}


class PilotError(RuntimeError):
    """A safe, non-secret-bearing pilot error."""


def is_relevant_bing_query(value: str) -> bool:
    folded = value.casefold()
    if any(phrase in folded for phrase in RELEVANCE_PHRASES):
        return True
    words = set(re.findall(r"[a-z0-9á-ž]+", folded))
    has_dio = bool(re.search(r"\bdio\b|\bdio-mf\b", folded))
    has_odi = bool(re.search(r"\bodi\b", folded))
    return bool((has_dio or has_odi) and (words & RELEVANCE_CONTEXT))


def load_reference_modules(source_repo_dir: Path) -> tuple[Any, Any, Any]:
    source_repo_dir = source_repo_dir.resolve()
    if not (source_repo_dir / "metadata/works.json").is_file():
        raise PilotError("Canonical Reference Model checkout is missing or incomplete")
    source_path = str(source_repo_dir)
    if source_path not in sys.path:
        sys.path.insert(0, source_path)
    try:
        bing_module = importlib.import_module("scripts.bing_webmaster_backlinks")
        answers_module = importlib.import_module("scripts.run_brave_answers")
        discovery_module = importlib.import_module("scripts.prepare_scf_discovery_candidates")
    except ImportError as exc:
        raise PilotError("A required canonical provider adapter is unavailable") from exc
    return bing_module, answers_module, discovery_module


def collect_answers(
    api_key: str, answers_client: Any, baseline: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Reuse the source adapter, adding a canonical baseline to each delta query."""
    invalid_countries = {
        item.get("country") for item in QUESTIONS
        if item.get("country") not in VALID_COUNTRIES
    }
    if invalid_countries:
        raise PilotError(
            "Unsupported country code in the fixed question profile: "
            + ", ".join(sorted(str(code) for code in invalid_countries))
        )
    results: list[dict[str, Any]] = []
    last_request_at = None
    for index, item in enumerate(QUESTIONS):
        try:
            request_question = (
                build_delta_prompt(item, baseline) if baseline else item["question"]
            )
            answer, last_request_at = answers_client.request_answer(
                request_question, api_key, country=item["country"],
                last_request_at=last_request_at,
            )
            answer["question"] = item["question"]
            results.append({
                "id": item["id"], **answer, "status": "success",
                "baseline_context_included": baseline is not None,
                "request_question_length": len(request_question),
            })
        except answers_client.BraveAnswersError as exc:
            error_text = str(exc)
            results.append({
                "id": item["id"], "question": item["question"],
                "status": "error", "error": error_text, "citations": [],
            })
            last_request_at = time.monotonic()
            lowered = error_text.casefold()
            stop_markers = (
                "http 400", "http 401", "http 403", "http 422",
                "quota has been exhausted", "spending or credit limit",
            )
            if any(marker in lowered for marker in stop_markers):
                for skipped in QUESTIONS[index + 1:]:
                    results.append({
                        "id": skipped["id"], "question": skipped["question"],
                        "status": "not-attempted",
                        "error": "Stopped after a preceding authentication, plan, or quota error.",
                        "citations": [],
                    })
                break
    return results


def _unwrap_bing(payload: Any) -> Any:
    return payload.get("d") if isinstance(payload, dict) and "d" in payload else payload


def collect_bing_data(
    api_key: str, source_repo_dir: Path, bing_client: Any, discovery_helpers: Any,
) -> dict[str, Any]:
    sites = _unwrap_bing(bing_client.fetch_bing_json("GetUserSites", {}, api_key))
    if not isinstance(sites, list):
        raise PilotError("Bing Webmaster GetUserSites response is malformed")
    verified = [
        item for item in sites
        if isinstance(item, dict) and item.get("IsVerified") is True
        and isinstance(item.get("Url"), str) and item["Url"].strip()
    ]
    works = json.loads((source_repo_dir / "metadata/works.json").read_text(encoding="utf-8"))
    distributions = json.loads((source_repo_dir / "metadata/distributions.json").read_text(encoding="utf-8"))
    mappings = json.loads((source_repo_dir / "metadata/application-mappings.json").read_text(encoding="utf-8"))
    targets = discovery_helpers.canonical_link_targets(works, distributions, mappings)
    targets = {
        discovery_helpers.normalise_url(url) for url in targets
        if discovery_helpers.is_first_party_url(url) and discovery_helpers.normalise_url(url)
    }
    relevant_sites = sorted({
        item["Url"].strip() for item in verified
        if any(
            bing_client._site_url_matches_target(item["Url"].strip(), target)
            for target in targets
        )
    })
    query_rows: list[dict[str, Any]] = []
    query_errors: list[str] = []
    for site_url in relevant_sites:
        try:
            rows = _unwrap_bing(
                bing_client.fetch_bing_json("GetQueryStats", {"siteUrl": site_url}, api_key)
            )
            if not isinstance(rows, list):
                raise PilotError("Bing Webmaster GetQueryStats response is malformed")
            for row in rows:
                if isinstance(row, dict) and isinstance(row.get("Query"), str):
                    if is_relevant_bing_query(row["Query"]):
                        query_rows.append({
                            "site_url": site_url, "query": row["Query"],
                            "date": row.get("Date"), "impressions": row.get("Impressions"),
                            "clicks": row.get("Clicks"),
                            "average_impression_position": row.get("AvgImpressionPosition"),
                            "average_click_position": row.get("AvgClickPosition"),
                        })
        except bing_client.BingWebmasterError as exc:
            query_errors.append(f"{site_url}: {exc}")

    links, link_check = bing_client.collect_inbound_links(api_key, targets)
    safe_links = []
    for link in links:
        source_url = discovery_helpers.normalise_url(link.get("source_url", ""))
        target_url = discovery_helpers.normalise_url(link.get("target_url", ""))
        if source_url and target_url and not discovery_helpers.is_first_party_url(source_url):
            safe_links.append({
                "source_url": source_url, "target_url": target_url,
                "anchor_text": str(link.get("anchor_text") or "")[:300],
                "evidence_type": "bing-reported-inbound-link",
                "verified_html_href": False,
            })
    return {
        "properties_visible": len(sites),
        "properties_verified": len(verified),
        "relevant_verified_properties": relevant_sites,
        "query_stats_relevant_rows": query_rows,
        "query_stats_relevant_rows_count": len(query_rows),
        "query_stats_errors": query_errors,
        "inbound_links": safe_links,
        "inbound_links_count": len(safe_links),
        "inbound_links_check": link_check,
        "interpretation": (
            "GetQueryStats reports queries that generated traffic to verified first-party "
            "properties; this is not a general Bing web-index search. GetUrlLinks reports "
            "inbound links to canonical first-party pages. Neither proves independent "
            "reception until the source page and its context are reviewed."
        ),
    }


def render_markdown(report: dict[str, Any]) -> str:
    answers = report.get("answers", [])
    successful = sum(item.get("status") == "success" for item in answers)
    attempted = sum(item.get("status") in {"success", "error"} for item in answers)
    lines = [
        "# Bing Webmaster + Brave Answers pilot", "",
        f"Generated: {report['generated_at']}",
        "Answers search localization: " + "; ".join(
            f"{country} ({count} {'prompt' if count == 1 else 'prompts'})"
            for country, count in report.get("answers_localization", {}).items()
        ),
        "Response language is auto-detected from the English question prompts.", "",
        "> Review-only output. Cited URLs and reported inbound links are leads, not verified independent reception, citations or adoption.",
        "", "## Brave Answers", "",
        f"- Requests attempted: **{attempted} / {len(QUESTIONS)}**",
        f"- Successful answers: **{successful}**",
        f"- Unique cited URLs: **{len(report.get('unique_answer_citations', []))}**", "",
    ]
    for item in answers:
        lines.extend([f"### {item['id']}", "", f"**Question:** {item.get('question', '')}", ""])
        if item.get("status") == "success":
            lines.extend([item.get("answer", "_No answer text returned._"), "", "Citations:"])
            for cite in item.get("citations", []):
                snippet = f" — {cite['snippet']}" if cite.get("snippet") else ""
                lines.append(f"- [{cite['url']}]({cite['url']}){snippet}")
            usage = item.get("usage", {})
            if usage:
                lines.extend(["", f"Usage metadata: {json.dumps(usage, ensure_ascii=False, sort_keys=True)}"])
            lines.append("")
        else:
            status = "Not attempted" if item.get("status") == "not-attempted" else "Request error"
            lines.extend([f"**{status}:** {item.get('error', 'unknown')}", ""])
    delta = report.get("delta_discovery")
    if isinstance(delta, dict):
        meta = delta.get("baseline", {})
        lines.extend([
            "## Delta against canonical baseline", "",
            f"- External Reception: v{meta.get('external_reception_version')} "
            f"({meta.get('external_reception_generated_on')}), "
            f"{meta.get('external_reception_entries')} entries.",
            f"- SCF latest event: {meta.get('latest_scf_event_id')} "
            f"({meta.get('latest_scf_event_date')}) — {meta.get('latest_scf_event_title')}.",
            f"- Citations compared: **{delta.get('unique_citations_compared', 0)}**.",
        ])
        for label, count in sorted(delta.get("citation_counts", {}).items()):
            lines.append(f"- {label}: **{count}**")
        new_candidates = [
            item for item in delta.get("citations", [])
            if item.get("classification") == "new-external-candidate"
        ]
        lines.extend(["", "### New external URL candidates", ""])
        if new_candidates:
            for item in new_candidates:
                lines.append(f"- {item['url']} (queries: {', '.join(item.get('query_ids', []))})")
        else:
            lines.append("No citations fell outside the known URL/DOI baseline.")
        flags = delta.get("consistency_flags", [])
        lines.extend(["", "### Automated consistency flags", ""])
        if flags:
            for flag in flags:
                lines.append(
                    f"- **{flag.get('severity')} / {flag.get('code')}** "
                    f"({flag.get('query_id')}): {flag.get('detail')}"
                )
        else:
            lines.append("No rule-based baseline conflicts detected.")
        lines.extend(["", delta.get("review_policy", ""), ""])
    bing = report.get("bing")
    lines.extend(["## Bing Webmaster", ""])
    if isinstance(bing, dict) and "error" not in bing:
        lines.extend([
            f"- Properties visible: **{bing.get('properties_visible', 0)}**",
            f"- Verified properties: **{bing.get('properties_verified', 0)}**",
            f"- Relevant verified properties queried: **{len(bing.get('relevant_verified_properties', []))}**",
            f"- Relevant query-stat rows: **{bing.get('query_stats_relevant_rows_count', 0)}**",
            f"- Inbound-link candidates: **{bing.get('inbound_links_count', 0)}**", "",
            "| Property | Query | Date | Impressions | Clicks | Average impression position |",
            "|---|---|---|---:|---:|---:|",
        ])
        for row in bing.get("query_stats_relevant_rows", []):
            lines.append(
                f"| {row['site_url']} | {row['query']} | {row.get('date')} | "
                f"{row.get('impressions')} | {row.get('clicks')} | "
                f"{row.get('average_impression_position')} |"
            )
        lines.append("")
        if bing.get("inbound_links"):
            lines.extend(["### Inbound-link candidates", ""])
            for link in bing["inbound_links"]:
                anchor = f" (anchor: {link['anchor_text']})" if link.get("anchor_text") else ""
                lines.append(f"- {link['source_url']} → {link['target_url']}{anchor}")
            lines.append("")
        for error in bing.get("query_stats_errors", []):
            lines.append(f"- Query-stat error: {error}")
        for error in bing.get("inbound_links_check", {}).get("errors", []):
            lines.append(f"- Inbound-link error: {error}")
        lines.extend(["", bing.get("interpretation", ""), ""])
    else:
        lines.extend([f"**Bing request error:** {bing.get('error') if isinstance(bing, dict) else 'not run'}", ""])
    if report.get("errors"):
        lines.extend(["## Request errors", ""])
        for error in report["errors"]:
            lines.append(f"- **{error.get('provider')}** ({error.get('query_id', 'run')}): {error.get('error')}")
        lines.append("")
    lines.extend(["## Unique Answers citations", ""])
    for item in report.get("unique_answer_citations", []):
        lines.append(f"- {item['url']} (queries: {', '.join(item['query_ids'])})")
    return "\n".join(lines) + "\n"


def run_pilot(
    source_repo_dir: Path, output_dir: Path, *,
    answers_key: str, bing_key: str,
) -> dict[str, Any]:
    bing_client, answers_client, discovery_helpers = load_reference_modules(source_repo_dir)
    try:
        baseline = load_baseline(source_repo_dir)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise PilotError(f"Canonical delta baseline could not be loaded: {exc}") from exc
    report: dict[str, Any] = {
        "report_version": "0.2.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "bing-webmaster-plus-brave-answers",
        "answers_localization": {
            country: sum(item["country"] == country for item in QUESTIONS)
            for country in dict.fromkeys(item["country"] for item in QUESTIONS)
        },
        "review_only": True,
        "baseline": baseline["baseline_metadata"],
        "answers": [], "bing": None, "errors": [],
    }
    if answers_key:
        report["answers"] = collect_answers(answers_key, answers_client, baseline)
        for item in report["answers"]:
            if item.get("status") != "success":
                report["errors"].append({
                    "provider": "Brave Answers", "query_id": item["id"],
                    "error": item.get("error", "unknown error"),
                })
    else:
        report["errors"].append({"provider": "Brave Answers", "error": "BRAVE_ANSWERS_API_KEY is not configured"})
    if bing_key:
        try:
            report["bing"] = collect_bing_data(
                bing_key, source_repo_dir, bing_client, discovery_helpers
            )
        except (bing_client.BingWebmasterError, PilotError) as exc:
            report["bing"] = {"error": str(exc)}
            report["errors"].append({"provider": "Bing Webmaster", "error": str(exc)})
    else:
        report["errors"].append({"provider": "Bing Webmaster", "error": "BING_WEBMASTER_API_KEY is not configured"})

    citation_map: dict[str, dict[str, Any]] = {}
    for answer in report["answers"]:
        for citation in answer.get("citations", []):
            url = citation.get("url")
            if not isinstance(url, str):
                continue
            entry = citation_map.setdefault(url, {"url": url, "query_ids": [], "snippets": []})
            if answer["id"] not in entry["query_ids"]:
                entry["query_ids"].append(answer["id"])
            snippet = citation.get("snippet")
            if snippet and snippet not in entry["snippets"]:
                entry["snippets"].append(snippet)
    report["unique_answer_citations"] = list(citation_map.values())
    report["delta_discovery"] = analyse_delta(report["answers"], baseline)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "bing-answers-discovery.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output_dir / "bing-answers-discovery.md").write_text(
        render_markdown(report), encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-repo-dir", type=Path, default=Path("dio-odi-reference-model"))
    parser.add_argument("--output-dir", type=Path, default=Path("bing-answers-output"))
    args = parser.parse_args()
    try:
        report = run_pilot(
            args.source_repo_dir, args.output_dir,
            answers_key=os.environ.get("BRAVE_ANSWERS_API_KEY", ""),
            bing_key=os.environ.get("BING_WEBMASTER_API_KEY", ""),
        )
    except (OSError, json.JSONDecodeError, PilotError) as exc:
        print(f"Pilot failed: {exc}", file=sys.stderr)
        return 1
    success = sum(item.get("status") == "success" for item in report["answers"])
    attempted = sum(item.get("status") in {"success", "error"} for item in report["answers"])
    bing = report.get("bing") or {}
    print(f"Answers: {success}/{attempted} successful; {len(report.get('unique_answer_citations', []))} unique citations")
    print(f"Bing: {bing.get('properties_visible', 0)} visible properties; {bing.get('query_stats_relevant_rows_count', 0)} relevant queries; {bing.get('inbound_links_count', 0)} inbound-link candidates")
    print(f"Review report: {args.output_dir}")
    return 0 if not report["errors"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
