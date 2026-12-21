#!/usr/bin/env python3
"""Controlled, staged ORKG Comparison v2 execution.

Stages are driven only by ops/orkg-comparison-v2-execution-control.json.
Every stage is idempotent where possible, performs read-back checks, and
stops on ambiguous matches. This executor does not touch the published v1
snapshot R2005107.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

ROOT = Path(__file__).resolve().parents[1]
CONTROL = ROOT / "ops/orkg-comparison-v2-execution-control.json"
RESULTS = ROOT / "data/orkg-comparison-v2-execution-results.json"
PAPERS_MANIFEST = ROOT / "data/orkg-comparison-v2-source-paper-payloads-draft.json"
PREDICATE_MANIFEST = ROOT / "data/orkg-comparison-v2-predicate-definitions-draft.json"

PAPER_MEDIA = "application/vnd.orkg.paper.v2+json"
COMPARISON_ID = "R2004571"
V1_SNAPSHOT_ID = "R2005107"
V1_DOI = "10.48366/R2005107"

# Candidate IDs returned by the final predicate preflight for dimensions 11
# and 14. They were reviewed as non-equivalent. Any new candidates stop the run.
REVIEWED_NON_EQUIVALENT = {
    "11. Visibility pathway / mechanism": {
        "P174197", "P186050", "P203085", "P218024", "P166058", "P200156",
        "P215004", "P215005", "P174278", "P197009", "P176025", "P210010",
        "P185003", "P183136", "P183094", "P15277", "P174062", "P204006",
        "P34032", "P34033", "P34034", "P34035", "P34036", "P186049",
        "P191010", "P209024", "P230002", "P40020", "P218014", "P218016",
        "P191007", "P41525", "P15055", "P37233", "P7172", "P174439",
        "P183097", "P229000", "P218015", "P204010", "P166040", "P200734",
        "P200743", "P200757", "P200768", "P200775", "P200782", "P200789",
        "P200796", "P200744",
        "P142007", "P142012", "P166006", "P180063",
        "P188051", "P200758", "P203094", "P203104",
    },
    "14. Reconstruction-failure coverage and diagnosis": {"P197089"},
}

DIMENSION_SEARCH_TERMS = {
    "11. Visibility pathway / mechanism": ["visibility pathway", "visibility mechanism", "pathway", "mechanism"],
    "12. Entity resolution and reference integrity": ["entity resolution", "reference integrity", "entity matching", "referential continuity"],
    "13. Temporal, relational and contextual continuity": ["temporal continuity", "relational continuity", "contextual continuity", "contextual adequacy"],
    "14. Reconstruction-failure coverage and diagnosis": ["reconstruction failure", "failure mode", "failure diagnosis", "diagnostic coverage"],
    "15. Measurement approach and evidence maturity": ["measurement approach", "measurement methodology", "evidence maturity", "measurement validity"],
}

FIXED_PREDICATES = {"description": ("P14", "description"), "related_to": ("P15001", "related to")}

def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise common.SafeFailure(f"Could not read required JSON input: {path.name}.") from None
    if not isinstance(value, dict):
        raise common.SafeFailure(f"JSON input is not an object: {path.name}.")
    return value

def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def load_results() -> dict:
    if RESULTS.exists():
        return read_json(RESULTS)
    return {
        "schema_version": "1.0", "comparison_head": COMPARISON_ID,
        "published_v1_snapshot": V1_SNAPSHOT_ID, "published_v1_doi": V1_DOI,
        "stages": {}, "papers": {}, "predicates": {}, "contributions": {},
    }

def normalized_name(value: str) -> str:
    value = unicodedata.normalize("NFKC", value or "").casefold()
    return re.sub(r"\s+", " ", value).strip()

def doi_values(paper: dict) -> list[str]:
    value = ((paper.get("identifiers") or {}).get("doi")) or []
    if isinstance(value, str):
        value = [value]
    return [str(item).strip() for item in value if str(item).strip()]

def lookup_papers(token: str, *, doi: str | None = None, title: str | None = None) -> list[dict]:
    params = {"page": 0, "size": 100}
    if doi:
        params["doi"] = doi
    if title:
        params["title"] = title
        params["exact"] = "true"
    url = f"{common.ORKG_BASE}/api/papers?{urlencode(params)}"
    response = common.get_json(url, headers={"Authorization": f"Bearer {token}", "Accept": PAPER_MEDIA})
    return common.page_content(response, "ORKG Paper lookup")

def get_paper(token: str, paper_id: str) -> dict:
    paper = common.get_json(
        f"{common.ORKG_BASE}/api/papers/{paper_id}",
        headers={"Authorization": f"Bearer {token}", "Accept": PAPER_MEDIA},
    )
    if paper.get("id") != paper_id or paper.get("_class") != "paper":
        raise common.SafeFailure(f"Paper read-back failed for {paper_id}.")
    return paper

def verify_paper(paper: dict, expected: dict, source_key: str) -> None:
    if paper.get("title") != expected.get("title"):
        raise common.SafeFailure(f"Paper title mismatch for {source_key}; stopped without continuing.")
    expected_dois = list((expected.get("identifiers") or {}).get("doi") or [])
    actual_dois = doi_values(paper)
    if any(doi not in actual_dois for doi in expected_dois):
        raise common.SafeFailure(f"Paper DOI read-back incomplete for {source_key}.")
    expected_authors = [normalized_name(item.get("name", "")) for item in expected.get("authors") or []]
    actual_authors = [normalized_name(item.get("name", "")) for item in paper.get("authors") or []]
    if expected_authors and expected_authors != actual_authors:
        raise common.SafeFailure(f"Paper author read-back mismatch for {source_key}; manual reconciliation required.")
    expected_year = (expected.get("publication_info") or {}).get("published_year")
    actual_year = (paper.get("publication_info") or {}).get("published_year")
    if expected_year and actual_year and int(expected_year) != int(actual_year):
        raise common.SafeFailure(f"Paper publication year mismatch for {source_key}.")

def stage_a_papers(token: str, results: dict) -> None:
    manifest = read_json(PAPERS_MANIFEST)
    papers = manifest.get("papers")
    if manifest.get("source_count") != 13 or manifest.get("doi_identifier_count") != 16:
        raise common.SafeFailure("Source Paper manifest count differs from the approved 13-work / 16-DOI plan.")
    if not isinstance(papers, list) or len(papers) != 13:
        raise common.SafeFailure("Source Paper manifest does not contain exactly 13 works.")

    for entry in papers:
        key = entry["source_key"]
        expected = entry["paper_payload"]
        expected_title = expected["title"]
        expected_dois = list((expected.get("identifiers") or {}).get("doi") or [])
        if not expected_dois:
            raise common.SafeFailure(f"Source Paper {key} has no DOI; refusing unanchored creation.")

        stored = results["papers"].get(key)
        if stored and stored.get("paper_id"):
            paper = get_paper(token, stored["paper_id"])
            verify_paper(paper, expected, key)
            continue

        candidates: dict[str, dict] = {}
        for doi in expected_dois:
            for item in lookup_papers(token, doi=doi):
                paper_id = item.get("id")
                if paper_id:
                    candidates[paper_id] = item
        for item in lookup_papers(token, title=expected_title):
            paper_id = item.get("id")
            if paper_id:
                candidates[paper_id] = item

        if len(candidates) > 1:
            raise common.SafeFailure(f"Paper duplicate collision for {key}: {sorted(candidates)}. No resource was created or merged.")

        if candidates:
            paper_id = next(iter(candidates))
            paper = get_paper(token, paper_id)
            if paper.get("title") != expected_title:
                raise common.SafeFailure(f"DOI/title collision for {key}: {paper_id} has a different title. Manual reconciliation required.")
            actual_authors = [normalized_name(item.get("name", "")) for item in paper.get("authors") or []]
            expected_authors = [normalized_name(item.get("name", "")) for item in expected.get("authors") or []]
            if expected_authors and actual_authors != expected_authors:
                raise common.SafeFailure(f"Existing Paper authors differ for {key}; manual reconciliation required.")
            existing_dois = doi_values(paper)
            merged_dois = list(dict.fromkeys(existing_dois + expected_dois))
            action = "reused"
            if merged_dois != existing_dois:
                if paper.get("modifiable") is False:
                    raise common.SafeFailure(f"Existing Paper {paper_id} needs DOI reconciliation but is not modifiable.")
                payload = {
                    "title": None, "research_fields": None, "identifiers": {"doi": merged_dois},
                    "publication_info": None, "authors": None, "organizations": None,
                    "observatories": None, "sdgs": None,
                }
                status, _, _ = common.request_bytes(
                    f"{common.ORKG_BASE}/api/papers/{paper_id}",
                    method="PUT",
                    headers={"Authorization": f"Bearer {token}", "Accept": PAPER_MEDIA, "Content-Type": f"{PAPER_MEDIA};charset=UTF-8"},
                    data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                )
                if not 200 <= status < 300:
                    raise common.SafeFailure(f"Paper DOI reconciliation failed with HTTP {status} for {key}.")
                action = "reused_and_doi_reconciled"
            paper = get_paper(token, paper_id)
            verify_paper(paper, expected, key)
        else:
            status, headers, body = common.request_bytes(
                f"{common.ORKG_BASE}/api/papers",
                method="POST",
                headers={"Authorization": f"Bearer {token}", "Accept": PAPER_MEDIA, "Content-Type": f"{PAPER_MEDIA};charset=UTF-8"},
                data=json.dumps(expected, ensure_ascii=False).encode("utf-8"),
            )
            if status != 201:
                diagnostic = {}
                try:
                    parsed = json.loads(body.decode("utf-8"))
                    if isinstance(parsed, dict):
                        diagnostic = {k: parsed.get(k) for k in ("type", "title", "detail") if parsed.get(k) is not None}
                except (UnicodeDecodeError, json.JSONDecodeError):
                    pass
                raise common.SafeFailure(f"Paper create for {key} returned HTTP {status}: {json.dumps(diagnostic, ensure_ascii=False)}")
            paper_id = common.extract_created_id(headers, body, "R", f"Paper creation for {key}")
            paper = get_paper(token, paper_id)
            verify_paper(paper, expected, key)
            action = "created"

        results["papers"][key] = {
            "paper_id": paper_id, "action": action, "title": expected_title,
            "doi": doi_values(paper), "url": f"https://orkg.org/paper/{paper_id}",
        }
        write_json(RESULTS, results)
        print(f"PAPER_VERIFIED {key} {paper_id} {action}")

    if len(results["papers"]) != 13:
        raise common.SafeFailure("Not all 13 source Papers reached verified read-back.")
    results["stages"]["A"] = {
        "status": "complete", "verified_paper_count": 13,
        "doi_identifier_count": 16, "writes_performed": True,
    }
    write_json(RESULTS, results)

def predicate_lookup(token: str, label: str, exact: bool) -> list[dict]:
    params = {"q": label, "page": 0, "size": 100}
    if exact:
        params["exact"] = "true"
    response = common.get_json(
        f"{common.ORKG_BASE}/api/predicates?{urlencode(params)}",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
    )
    return [item for item in common.page_content(response, "ORKG predicate lookup")
            if (item.get("label") == label if exact else True)]

def stage_b_predicates(token: str, results: dict) -> None:
    manifest = read_json(PREDICATE_MANIFEST)
    definitions = manifest.get("predicates")
    if not isinstance(definitions, list) or len(definitions) != 5:
        raise common.SafeFailure("Predicate definition manifest does not contain exactly five definitions.")

    for definition in definitions:
        label = definition["label"]
        exact = predicate_lookup(token, label, exact=True)
        if len(exact) > 1:
            raise common.SafeFailure(f"More than one exact predicate already exists for {label!r}.")
        if exact:
            predicate_id = exact[0].get("id")
            if not predicate_id:
                raise common.SafeFailure(f"Exact predicate for {label!r} has no ID.")
            predicate = common.get_json(f"{common.ORKG_BASE}/api/predicates/{predicate_id}", headers=common.api_headers(token))
            if predicate.get("label") != label:
                raise common.SafeFailure(f"Predicate read-back mismatch for {label!r}.")
            action = "reused"
        else:
            reviewed = REVIEWED_NON_EQUIVALENT.get(definition["dimension"], set())
            found: set[str] = set()
            for term in DIMENSION_SEARCH_TERMS[definition["dimension"]]:
                for item in predicate_lookup(token, term, exact=False):
                    if item.get("id"):
                        found.add(item["id"])
            unexpected = found - reviewed
            if unexpected:
                raise common.SafeFailure(f"New predicate candidates require semantic review for {label!r}: {sorted(unexpected)[:30]}")
            payload = {"label": label, "extraction_method": "MANUAL"}
            status, headers, body = common.request_bytes(
                f"{common.ORKG_BASE}/api/predicates",
                method="POST",
                headers={"Authorization": f"Bearer {token}", "Accept": "application/json", "Content-Type": "application/json;charset=UTF-8"},
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            )
            if status != 201:
                raise common.SafeFailure(f"Predicate create for {label!r} returned HTTP {status}.")
            predicate_id = common.extract_created_id(headers, body, "P", f"Predicate creation for {label}")
            predicate = common.get_json(f"{common.ORKG_BASE}/api/predicates/{predicate_id}", headers=common.api_headers(token))
            if predicate.get("id") != predicate_id or predicate.get("label") != label:
                raise common.SafeFailure(f"Created predicate failed read-back for {label!r}.")
            action = "created"

        results["predicates"][definition["dimension"]] = {
            "predicate_id": predicate_id, "label": label, "action": action,
            "url": f"https://orkg.org/predicate/{predicate_id}",
        }
        write_json(RESULTS, results)
        print(f"PREDICATE_VERIFIED {definition['dimension']} {predicate_id} {action}")

    if len(results["predicates"]) != 5:
        raise common.SafeFailure("Not all five comparison predicates reached verified read-back.")
    results["stages"]["B"] = {
        "status": "complete", "verified_predicate_count": 5, "writes_performed": True,
        "predicate_description_note": (
            "The ORKG predicate creation API accepts label, id, uri and extraction_method. "
            "Full semantic definitions remain in the versioned project manifest."
        ),
    }
    write_json(RESULTS, results)

def main() -> int:
    control = read_json(CONTROL)
    if control.get("execution_approved") is not True:
        raise common.SafeFailure("Execution control does not contain explicit approval.")
    if set(control.get("approved_stages") or []) != {"A", "B", "C", "D", "E"}:
        raise common.SafeFailure("Execution control does not authorize exactly stages A–E.")
    stage = control.get("stage")
    if stage not in {"A", "B"}:
        raise common.SafeFailure(f"Stage {stage!r} is not implemented in this executor revision.")
    token = common.obtain_token()
    results = load_results()
    results["active_stage"] = stage
    results["updated_at"] = "2026-12-21"
    write_json(RESULTS, results)
    try:
        if stage == "A":
            stage_a_papers(token, results)
        elif stage == "B":
            if results.get("stages", {}).get("A", {}).get("status") != "complete":
                raise common.SafeFailure("Stage B is blocked until all source Papers in stage A are verified.")
            stage_b_predicates(token, results)
        print(f"STAGE_{stage}_COMPLETE")
        return 0
    except Exception as exc:
        results.setdefault("stages", {})[stage] = {
            "status": "stopped", "error": str(exc)[:1000],
            "writes_performed": bool(results.get("papers") if stage == "A" else results.get("predicates")),
        }
        write_json(RESULTS, results)
        if isinstance(exc, common.SafeFailure):
            print(f"SAFE_STOP_STAGE_{stage}: {exc}", file=sys.stderr)
        else:
            print(f"UNEXPECTED_STOP_STAGE_{stage}: {type(exc).__name__}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
