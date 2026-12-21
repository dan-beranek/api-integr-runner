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
import hashlib
import unicodedata
from pathlib import Path
from urllib.parse import urlencode, urljoin, urlparse

import orkg_publish_manifest_dataset as common
import orkg_comparison_v2_build_contribution_payloads as contribution_builder

ROOT = Path(__file__).resolve().parents[1]
CONTROL = ROOT / "ops/orkg-comparison-v2-execution-control.json"
RESULTS = ROOT / "data/orkg-comparison-v2-execution-results.json"
PAPERS_MANIFEST = ROOT / "data/orkg-comparison-v2-source-paper-payloads-draft.json"
PREDICATE_MANIFEST = ROOT / "data/orkg-comparison-v2-predicate-definitions-draft.json"

PAPER_MEDIA = "application/vnd.orkg.paper.v2+json"
COMPARISON_MEDIA = "application/vnd.orkg.comparison.v3+json"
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

DIMENSION_KEYS = [
    "11. Visibility pathway / mechanism",
    "12. Entity resolution and reference integrity",
    "13. Temporal, relational and contextual continuity",
    "14. Reconstruction-failure coverage and diagnosis",
    "15. Measurement approach and evidence maturity",
]
EXISTING_DIMENSIONS = {
    "1. Primary optimization object": "P233014",
    "2. Visibility locus": "P233015",
    "3. Optimization objective": "P228003",
    "4. Approach / intervention logic": "P33",
    "5. Boundedness of target": "P233016",
    "6. Transparency of system behaviour": "P233017",
    "7. Measurability": "P233018",
    "8. Intervention scope": "P233019",
    "9. Correction of the failure described": "P233020",
    "10. Skill requirements": "P233021",
}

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


CONCEPTS = {
    "SEO": ("R2004566", "Search Engine Optimization (SEO)"),
    "GEO": ("R2004579", "Generative Engine Optimization (GEO)"),
    "AEO": ("R2004580", "Answer Engine Optimization (AEO)"),
    "AIO": ("R2004567", "AI Optimization (AIO)"),
    "DIO": ("R2000483", "Digital Identity Optimization"),
}

PROFILE_ORDER = ["SEO", "GEO", "AEO", "AIO", "DIO"]

def verify_v2_contribution(token: str, contribution_id: str, payload_profile: dict, predicate_ids: dict[str, str]) -> dict:
    contribution_label = payload_profile["contribution_label"]
    concept_id = payload_profile["concept_resource_id"]
    resource = common.get_json(
        f"{common.ORKG_BASE}/api/resources/{contribution_id}",
        headers=common.api_headers(token),
    )
    if (
        resource.get("id") != contribution_id
        or resource.get("label") != contribution_label
        or "Contribution" not in (resource.get("classes") or [])
    ):
        raise common.SafeFailure(f"Contribution {contribution_id} failed exact ID, label or class verification.")

    statements = common.get_statements(token, subject_id=contribution_id)
    expected_literals = {
        predicate_ids["description"]: payload_profile["contribution_description"],
    }
    for statement in payload_profile["statement_plan"]:
        if statement.get("statement_kind") == "dimension_value":
            expected_literals[statement["predicate_id"]] = next(
                item["value"]
                for item in payload_profile["literal_plan"]
                if item["literal_id"] == statement["literal_id"]
            )

    expected_predicate_ids = set(expected_literals) | {predicate_ids["related_to"]}
    observed: dict[str, list[dict]] = {}
    for statement in statements:
        predicate_id = (statement.get("predicate") or {}).get("id")
        observed.setdefault(predicate_id, []).append(statement.get("object") or {})

    if (
        len(statements) != 17
        or set(observed) != expected_predicate_ids
        or any(len(values) != 1 for values in observed.values())
    ):
        raise common.SafeFailure(f"Contribution {contribution_id} does not contain exactly 17 expected statements.")

    for predicate_id, expected_value in expected_literals.items():
        literal_id = observed[predicate_id][0].get("id")
        if not literal_id:
            raise common.SafeFailure(f"Contribution {contribution_id} has a missing literal for {predicate_id}.")
        literal = common.get_json(
            f"{common.ORKG_BASE}/api/literals/{literal_id}",
            headers=common.api_headers(token),
        )
        if literal.get("label") != expected_value or literal.get("datatype") != "xsd:string":
            raise common.SafeFailure(f"Contribution {contribution_id} literal verification failed for {predicate_id}.")

    related_object = observed[predicate_ids["related_to"]][0]
    if related_object.get("id") != concept_id:
        raise common.SafeFailure(f"Contribution {contribution_id} points to the wrong canonical Concept.")

    return {
        "contribution_id": contribution_id,
        "contribution_label": contribution_label,
        "concept_id": concept_id,
        "statement_count": len(statements),
        "literal_count": len(expected_literals),
        "verified": True,
    }

def stage_c_contributions(token: str, results: dict) -> None:
    if results.get("stages", {}).get("A", {}).get("status") != "complete":
        raise common.SafeFailure("Stage C is blocked until batch A Papers are complete.")
    if results.get("stages", {}).get("B", {}).get("status") != "complete":
        raise common.SafeFailure("Stage C is blocked until batch B predicates are complete.")
    if len(results.get("papers", {})) != 13:
        raise common.SafeFailure("Stage C requires all 13 verified source Papers.")
    if len(results.get("predicates", {})) != 5:
        raise common.SafeFailure("Stage C requires all five verified new predicates.")

    contents = read_json(ROOT / "data/orkg-comparison-v2-contribution-contents-draft.json")
    paper_manifest = read_json(PAPERS_MANIFEST)

    # Re-check all ten existing Comparison predicates by exact ID and label.
    for dimension, predicate_id in EXISTING_DIMENSIONS.items():
        expected_label = contribution_builder.ALL_DIMENSION_LABELS[dimension]
        common.verify_entity(token, "predicates", predicate_id, expected_label)

    # Verify the five newly created predicates by exact ID and label.
    resolved_dimensions: dict[str, str] = {}
    for dimension in DIMENSION_KEYS:
        record = results["predicates"].get(dimension)
        if not record or not record.get("predicate_id"):
            raise common.SafeFailure(f"Missing verified predicate result for {dimension!r}.")
        predicate_id = record["predicate_id"]
        common.verify_entity(token, "predicates", predicate_id, dimension.split(". ", 1)[1])
        resolved_dimensions[dimension] = predicate_id

    # Final exact-label GET checks immediately before any Contribution POST.
    fixed = {}
    fixed_label_lookup_audit = {}
    for key, (predicate_id, label) in FIXED_PREDICATES.items():
        matches = predicate_lookup(token, label, exact=True)
        canonical_matches = [
            item for item in matches
            if item.get("id") == predicate_id and item.get("label") == label
        ]
        if len(canonical_matches) != 1:
            raise common.SafeFailure(
                f"Final exact-label lookup did not return canonical predicate {predicate_id} for {label!r}."
            )
        # ORKG may contain same-label Properties from distinct namespaces or
        # historical imports. Reuse the canonical, already-approved ID rather
        # than incorrectly requiring global label uniqueness.
        common.verify_entity(token, "predicates", predicate_id, label)
        fixed[key] = predicate_id
        fixed_label_lookup_audit[key] = {
            "canonical_predicate_id": predicate_id,
            "canonical_label": label,
            "same_label_candidate_ids": sorted({
                item.get("id") for item in matches if item.get("id")
            }),
            "canonical_id_present": True,
        }

    # Verify all five canonical Concept nodes and their exact expected classes.
    concept_ids = {}
    for profile_key in PROFILE_ORDER:
        concept_id, concept_label = CONCEPTS[profile_key]
        concept = common.verify_entity(
            token, "resources", concept_id, concept_label,
            expected_class="C139003",
        )
        concept_ids[profile_key] = concept["id"]

    # Resolve GEO and AEO anchor Papers from the read-back results of batch A.
    geo_paper_id = results["papers"].get("geo_foundational_kdd_2024", {}).get("paper_id")
    aeo_paper_id = results["papers"].get("aeo_field_study", {}).get("paper_id")
    if geo_paper_id != "R2005120" or aeo_paper_id != "R2005129":
        raise common.SafeFailure("GEO/AEO anchor Paper IDs differ from the verified batch A results.")

    resolution = {
        "dimensions": resolved_dimensions,
        "paper_ids": {"GEO": geo_paper_id, "AEO": aeo_paper_id},
        "fixed": fixed,
    }
    resolved_predicates, resolved_papers = contribution_builder.normalize_resolution(resolution)
    payload_plan = contribution_builder.build(
        contents,
        paper_manifest,
        resolved_predicates,
        resolved_papers,
        fixed_preflight_confirmed=True,
    )
    if (
        payload_plan.get("all_five_payloads_ready") is not True
        or len(payload_plan.get("profiles") or []) != 5
        or payload_plan.get("comparison", {}).get("target_profile_value_statements") != 75
        or any(profile.get("payload_ready") is not True or not profile.get("payload") for profile in payload_plan["profiles"])
    ):
        raise common.SafeFailure("Offline builder did not produce exactly five complete ready payloads.")

    # Verify profile order, Paper anchors, Concepts, and all Paper modifiability before the first POST.
    paper_cache: dict[str, dict] = {}
    paper_to_profile: dict[str, list[dict]] = {}
    for profile in payload_plan["profiles"]:
        key = profile["profile_key"]
        if key not in PROFILE_ORDER:
            raise common.SafeFailure(f"Unexpected profile key in payload plan: {key!r}.")
        anchor = profile["anchor_paper"]
        paper_id = anchor.get("paper_id")
        if not paper_id:
            raise common.SafeFailure(f"Missing Paper anchor for profile {key}.")
        expected_title = anchor.get("paper_title")
        if not expected_title:
            raise common.SafeFailure(f"Missing Paper title for profile {key}.")
        if paper_id not in paper_cache:
            paper = get_paper(token, paper_id)
            if paper.get("title") != expected_title or paper.get("modifiable") is not True:
                raise common.SafeFailure(f"Paper anchor identity or modifiability check failed for {key}.")
            expected_dois = anchor.get("doi_identifiers") or []
            actual_dois = doi_values(paper)
            if any(doi not in actual_dois for doi in expected_dois):
                raise common.SafeFailure(f"Paper anchor DOI verification failed for {key}.")
            paper_cache[paper_id] = paper
        paper_to_profile.setdefault(paper_id, []).append(profile)

    if [profile["profile_key"] for profile in payload_plan["profiles"]] != PROFILE_ORDER:
        raise common.SafeFailure("Payload profile order differs from the approved five-profile order.")

    # Resolve existing Contributions and verify them before the first write.
    existing_by_profile: dict[str, str | None] = {}
    for paper_id, profiles in paper_to_profile.items():
        for profile in profiles:
            label = profile["contribution_label"]
            matches = [
                item for item in (paper_cache[paper_id].get("contributions") or [])
                if isinstance(item, dict) and item.get("label") == label
            ]
            if len(matches) > 1:
                raise common.SafeFailure(f"Multiple exact-label Contributions already exist for {label!r}.")
            existing_by_profile[profile["profile_key"]] = matches[0].get("id") if matches else None

    # Predicate mapping used by the independent read-back verifier.
    predicate_ids = {
        "description": fixed["description"],
        "related_to": fixed["related_to"],
    }
    predicate_ids.update(EXISTING_DIMENSIONS)
    predicate_ids.update(resolved_dimensions)

    results["payload_plan"] = {
        "profile_count": 5,
        "dimensions_per_profile": 15,
        "value_statement_count": 75,
        "statements_per_contribution": 17,
        "literals_per_contribution": 16,
        "all_payloads_ready": True,
        "payload_plan_sha256": hashlib.sha256(
            json.dumps(payload_plan, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "fixed_predicates_final_exact_label_get": fixed_label_lookup_audit,
    }
    write_json(RESULTS, results)

    for profile in payload_plan["profiles"]:
        key = profile["profile_key"]
        paper_id = profile["anchor_paper"]["paper_id"]
        existing_id = existing_by_profile.get(key)
        if existing_id:
            verification = verify_v2_contribution(token, existing_id, profile, predicate_ids)
            contribution_id = existing_id
            action = "reused"
        else:
            results["pending_write"] = {
                "stage": "C",
                "profile_key": key,
                "paper_id": paper_id,
                "contribution_label": profile["contribution_label"],
                "note": "POST may have reached ORKG; inspect this Paper and exact label before any retry if the run stops here.",
            }
            write_json(RESULTS, results)
            status, headers, body = common.request_bytes(
                f"{common.ORKG_BASE}/api/papers/{paper_id}/contributions",
                method="POST",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/vnd.orkg.contribution.v2+json",
                    "Content-Type": "application/vnd.orkg.contribution.v2+json;charset=UTF-8",
                },
                data=json.dumps(profile["payload"], ensure_ascii=False).encode("utf-8"),
            )
            if status != 201:
                raise common.SafeFailure(
                    f"Contribution creation for {key} returned HTTP {status}; inspect the exact Paper before retrying."
                )
            contribution_id = common.extract_created_id(
                headers, body, "R", f"Contribution creation for profile {key}"
            )
            verification = verify_v2_contribution(token, contribution_id, profile, predicate_ids)
            paper_after = get_paper(token, paper_id)
            attached = {
                item.get("id")
                for item in (paper_after.get("contributions") or [])
                if isinstance(item, dict)
            }
            if contribution_id not in attached:
                raise common.SafeFailure(
                    f"Contribution {contribution_id} is not attached to its expected Paper {paper_id}."
                )
            action = "created"
            results.pop("pending_write", None)

        results["contributions"][key] = {
            "contribution_id": contribution_id,
            "action": action,
            "label": profile["contribution_label"],
            "paper_id": paper_id,
            "concept_id": profile["concept_resource_id"],
            "statement_count": verification["statement_count"],
            "literal_count": verification["literal_count"],
            "url": f"https://orkg.org/resource/{contribution_id}",
            "verified": True,
        }
        write_json(RESULTS, results)
        print(f"CONTRIBUTION_VERIFIED {key} {contribution_id} {action}", flush=True)

    if len(results["contributions"]) != 5 or any(
        item.get("verified") is not True for item in results["contributions"].values()
    ):
        raise common.SafeFailure("Not all five profile Contributions reached verified read-back.")

    results.pop("pending_write", None)
    results["stages"]["C"] = {
        "status": "complete",
        "verified_contribution_count": 5,
        "value_statement_count": 75,
        "statements_per_contribution": 17,
        "literals_per_contribution": 16,
        "writes_performed": True,
    }
    write_json(RESULTS, results)



COMPARISON_V2_TITLE = "SEO vs. GEO vs. AIO: Where DIO Fits"
COMPARISON_V2_DESCRIPTION = (
    "This multi-source Comparison examines SEO, Generative Engine Optimization (GEO), "
    "Answer Engine Optimization (AEO), AI Optimization (AIO), and Digital Identity "
    "Optimization (DIO) across fifteen analytical dimensions. It retains the ten "
    "dimensions of the earlier Comparison and adds visibility pathways, entity "
    "resolution and reference integrity, temporal/relational/contextual continuity, "
    "reconstruction-failure diagnosis, and measurement approach/evidence maturity.\n\n"
    "The comparison draws on the original Beránek (2026) conceptual characterization, "
    "subsequent DIO/ODI publications and research artifacts, and independent literature "
    "on SEO, GEO, AEO, entity matching and AI-search measurement. AIO is retained as a "
    "source-scoped term used in Beránek (2026), Chapter 2; it is not presented as a "
    "universally standardized category. GEO and AEO are separately described, with AEO "
    "explicitly expanded as Answer Engine Optimization. Other uses of the acronym AEO "
    "exist and are not treated as equivalent.\n\n"
    "The comparison's profiles are not asserted to be mutually exclusive or taxonomically "
    "equivalent. The table describes the scope and documented properties of selected "
    "approaches; it does not rank them or estimate comparative effectiveness. DIO's "
    "proposed object is an entity's distributed digital identity and representation, "
    "not the entity itself.\n\n"
    "Cell-level evidence is identified as primary-source statement (P), cross-source "
    "synthesis (S), interpretation (I), or independent external evidence (E). AI-assisted "
    "secondary interpretations (A) may inform the discussion but are not treated as "
    "independent support. All claims remain bounded by the cited source, study design, "
    "version and observation context.\n\n"
    "The Comparison is a structured conceptual synthesis, not a systematic literature "
    "review, empirical benchmark or validation of DIO. Its measurement dimension "
    "compares the methodological orientation of each approach—what phenomenon or "
    "construct it seeks to observe, what its unit of analysis is, and what kind of "
    "evidence it relies on. It does not set individual metric catalogues against one "
    "another. The DIO Measurement Methodology is a draft that articulates an "
    "entity-centred, configuration-oriented way of observing distributed identity "
    "representations, their provenance, relations and cross-layer coherence; it does "
    "not prescribe a validated composite DIO score."
)

COMPARISON_V2_REFERENCES = [
    # Independent SEO/GEO/AEO and technical literature (13 scholarly works / 16 DOI identifiers).
    "https://doi.org/10.3390/fi12010006",
    "https://doi.org/10.1344/bid2024.53.02",
    "https://doi.org/10.1145/3637528.3671900",
    "https://doi.org/10.48550/arXiv.2311.09735",
    "https://doi.org/10.3390/fi18110610",
    "https://doi.org/10.48550/arXiv.2604.25707",
    "https://doi.org/10.48550/arXiv.2604.07585",
    "https://doi.org/10.48550/arXiv.2606.04362",
    "https://doi.org/10.48550/arXiv.2607.14035",
    "https://doi.org/10.1145/3805712.3808445",
    "https://doi.org/10.48550/arXiv.2605.25517",
    "https://doi.org/10.1016/j.datak.2026.102575",
    "https://doi.org/10.1016/j.knosys.2023.110631",
    "https://doi.org/10.1145/3329781.3332266",
    "https://doi.org/10.18653/v1/2026.eacl-long.147",
    "https://doi.org/10.48550/arXiv.2510.13975",
    # DIO/ODI primary sources and versioned methodological artifacts.
    "https://doi.org/10.5281/zenodo.21610934",
    "https://doi.org/10.5281/zenodo.23305929",
    "https://doi.org/10.5281/zenodo.22416026",
    "https://doi.org/10.5281/zenodo.22257504",
    "https://doi.org/10.5281/zenodo.23226205",
    "https://doi.org/10.5281/zenodo.23269323",
    "https://doi.org/10.5281/zenodo.23272897",
    "https://doi.org/10.5281/zenodo.24085589",
    "https://doi.org/10.5281/zenodo.25141903",
    "https://doi.org/10.5281/zenodo.25141904",
    "https://doi.org/10.5281/zenodo.25264409",
    "https://doi.org/10.48550/arXiv.2610.37407",
    "https://doi.org/10.5281/zenodo.23580733",
    "https://vocab.danielberanek.cz/dio-odi/",
]

V1_HEAD_PROFILE_IDS = ["R2004568", "R2004569", "R2004570"]
V1_DIMENSION_IDS = list(EXISTING_DIMENSIONS.values())
V2_PROFILE_ORDER = ["SEO", "GEO", "AEO", "AIO", "DIO"]
V2_EXPECTED_PAPER_COLUMNS = ["R2000437", "R2005120", "R2005129", "R2000437", "R2000437"]

def get_comparison(token: str, comparison_id: str) -> dict:
    return common.get_json(
        f"{common.ORKG_BASE}/api/comparisons/{comparison_id}",
        headers={"Authorization": f"Bearer {token}", "Accept": COMPARISON_MEDIA},
    )

def get_comparison_contents(token: str, comparison_id: str) -> dict:
    return common.get_json(
        f"{common.ORKG_BASE}/api/comparisons/{comparison_id}/contents",
        headers={"Authorization": f"Bearer {token}", "Accept": COMPARISON_MEDIA},
    )

def contents_projection(contents: dict) -> dict:
    return {
        "selected_path_ids": [
            item.get("id") for item in (contents.get("selected_paths") or [])
            if isinstance(item, dict)
        ],
        "titles": [
            item.get("id") if isinstance(item, dict) else None
            for item in (contents.get("titles") or [])
        ],
        "values": contents.get("values") or {},
    }

def verify_v1_snapshot(token: str) -> dict:
    comparison = get_comparison(token, V1_SNAPSHOT_ID)
    if comparison.get("id") != V1_SNAPSHOT_ID or comparison.get("published") is not True:
        raise common.SafeFailure("Published v1 snapshot R2005107 is not confirmed as immutable/published.")
    dois = (comparison.get("identifiers") or {}).get("doi") or []
    if V1_DOI not in dois:
        raise common.SafeFailure("Published v1 snapshot DOI no longer matches 10.48366/R2005107.")
    sources = [
        item.get("id") for item in (comparison.get("sources") or [])
        if isinstance(item, dict)
    ]
    if sources != V1_HEAD_PROFILE_IDS:
        raise common.SafeFailure("Published v1 snapshot source list differs from the preserved three-profile baseline.")
    contents = get_comparison_contents(token, V1_SNAPSHOT_ID)
    projection = contents_projection(contents)
    if projection["selected_path_ids"] != V1_DIMENSION_IDS:
        raise common.SafeFailure("Published v1 snapshot does not retain the ten original dimensions.")
    if projection["titles"] != ["R2000437", "R2000437", "R2000437"]:
        raise common.SafeFailure("Published v1 snapshot column sources differ from the original DIO Paper.")
    cell_count = 0
    empty_count = 0
    for predicate_id in V1_DIMENSION_IDS:
        rows = projection["values"].get(predicate_id)
        if not isinstance(rows, list) or len(rows) != 1:
            raise common.SafeFailure(f"Published v1 snapshot row shape changed for {predicate_id}.")
        cells = rows[0].get("values") if isinstance(rows[0], dict) else None
        if not isinstance(cells, list) or len(cells) != 3:
            raise common.SafeFailure(f"Published v1 snapshot cell count changed for {predicate_id}.")
        cell_count += len(cells)
        empty_count += sum(
            1 for cell in cells
            if not isinstance(cell, dict) or not isinstance(cell.get("label"), str) or not cell["label"].strip()
        )
    if cell_count != 30 or empty_count != 0:
        raise common.SafeFailure("Published v1 snapshot cell integrity changed.")
    return {
        "comparison_id": V1_SNAPSHOT_ID,
        "doi": V1_DOI,
        "published": True,
        "source_ids": sources,
        "dimension_count": 10,
        "cell_count": 30,
        "empty_cell_count": 0,
        "projection": projection,
    }

def verify_v2_head_metadata(token: str, expected_authors: list[dict]) -> dict:
    comparison = get_comparison(token, COMPARISON_ID)
    if comparison.get("id") != COMPARISON_ID:
        raise common.SafeFailure("Comparison head ID read-back failed.")
    if comparison.get("published") is not False:
        raise common.SafeFailure("Comparison head is no longer an unpublished mutable head.")
    if comparison.get("title") != COMPARISON_V2_TITLE:
        raise common.SafeFailure("Comparison v2 title read-back failed.")
    if comparison.get("description") != COMPARISON_V2_DESCRIPTION:
        raise common.SafeFailure("Comparison v2 description read-back failed.")
    sources = [
        item.get("id") for item in (comparison.get("sources") or [])
        if isinstance(item, dict)
    ]
    expected_sources = [results_id for results_id in V2_PROFILE_CONTRIBUTION_IDS]
    if sources != expected_sources:
        raise common.SafeFailure("Comparison v2 source list read-back failed.")
    if comparison.get("references") != COMPARISON_V2_REFERENCES:
        raise common.SafeFailure("Comparison v2 references read-back failed.")
    if comparison.get("authors") != expected_authors:
        raise common.SafeFailure("Comparison author metadata changed during the v2 update.")
    return {
        "id": comparison.get("id"),
        "title": comparison.get("title"),
        "published": comparison.get("published"),
        "source_ids": sources,
        "reference_count": len(comparison.get("references") or []),
        "authors": comparison.get("authors") or [],
        "doi": (comparison.get("identifiers") or {}).get("doi"),
        "modifiable": comparison.get("modifiable"),
    }

def verify_v2_contents_for(token: str, comparison_id: str) -> dict:
    contents = get_comparison_contents(token, comparison_id)
    projection = contents_projection(contents)
    if projection["selected_path_ids"] != V2_DIMENSION_IDS:
        raise common.SafeFailure("Comparison v2 selected-path read-back does not match the 15 approved dimensions.")
    if projection["titles"] != V2_EXPECTED_PAPER_COLUMNS:
        raise common.SafeFailure("Comparison v2 column order does not match the five approved Paper anchors.")
    cell_count = 0
    empty_count = 0
    for predicate_id in V2_DIMENSION_IDS:
        rows = projection["values"].get(predicate_id)
        if not isinstance(rows, list) or len(rows) != 1:
            raise common.SafeFailure(f"Comparison v2 row shape invalid for {predicate_id}.")
        cells = rows[0].get("values") if isinstance(rows[0], dict) else None
        if not isinstance(cells, list) or len(cells) != 5:
            raise common.SafeFailure(f"Comparison v2 cell count invalid for {predicate_id}.")
        cell_count += len(cells)
        empty_count += sum(
            1 for cell in cells
            if not isinstance(cell, dict) or not isinstance(cell.get("label"), str) or not cell["label"].strip()
        )
    if cell_count != 75 or empty_count != 0:
        raise common.SafeFailure("Comparison v2 must have exactly 75 non-empty cells.")
    return {
        "selected_path_ids": projection["selected_path_ids"],
        "dimension_count": 15,
        "column_paper_ids": projection["titles"],
        "column_count": len(projection["titles"]),
        "cell_count": cell_count,
        "empty_cell_count": empty_count,
        "projection": projection,
    }

def verify_v2_contents(token: str) -> dict:
    return verify_v2_contents_for(token, COMPARISON_ID)

def stage_d_update_comparison(token: str, results: dict) -> None:
    if results.get("stages", {}).get("A", {}).get("status") != "complete":
        raise common.SafeFailure("Stage D is blocked until batch A is complete.")
    if results.get("stages", {}).get("B", {}).get("status") != "complete":
        raise common.SafeFailure("Stage D is blocked until batch B is complete.")
    if results.get("stages", {}).get("C", {}).get("status") != "complete":
        raise common.SafeFailure("Stage D is blocked until batch C is complete.")
    if len(results.get("contributions", {})) != 5:
        raise common.SafeFailure("Stage D requires exactly five verified profile Contributions.")

    contribution_ids = []
    for key in V2_PROFILE_ORDER:
        item = results["contributions"].get(key)
        if not item or item.get("verified") is not True:
            raise common.SafeFailure(f"Profile Contribution {key} is not read-back verified.")
        contribution_ids.append(item["contribution_id"])
    if contribution_ids != ["R2005145", "R2005146", "R2005147", "R2005148", "R2005149"]:
        raise common.SafeFailure("V2 Contribution IDs differ from the five verified Stage C results.")
    global V2_PROFILE_CONTRIBUTION_IDS, V2_DIMENSION_IDS
    V2_PROFILE_CONTRIBUTION_IDS = contribution_ids
    V2_DIMENSION_IDS = V1_DIMENSION_IDS + [
        results["predicates"][dimension]["predicate_id"]
        for dimension in DIMENSION_KEYS
    ]

    # Verify the only published v1 snapshot before any update. Its exact
    # projection is captured and compared again after the head updates.
    v1_before = verify_v1_snapshot(token)

    head_before = get_comparison(token, COMPARISON_ID)
    if head_before.get("id") != COMPARISON_ID or head_before.get("published") is not False:
        raise common.SafeFailure("Comparison head R2004571 is not an unpublished draft.")
    if head_before.get("modifiable") is False:
        raise common.SafeFailure("Comparison head is not modifiable for the authenticated user.")
    original_sources = [
        item.get("id") for item in (head_before.get("sources") or [])
        if isinstance(item, dict)
    ]
    expected_old_title = "SEO, AIO, and DIO as Characterized in Beránek (2026), Chapter 2"
    if head_before.get("title") not in {expected_old_title, COMPARISON_V2_TITLE}:
        raise common.SafeFailure("Comparison head title changed unexpectedly; manual review required.")
    if original_sources not in [V1_HEAD_PROFILE_IDS, V2_PROFILE_CONTRIBUTION_IDS]:
        raise common.SafeFailure("Comparison head source list changed unexpectedly; manual review required.")
    published_versions = ((head_before.get("versions") or {}).get("published") or [])
    published_version_ids = [
        item.get("id") for item in published_versions if isinstance(item, dict)
    ]
    if published_version_ids != [V1_SNAPSHOT_ID]:
        raise common.SafeFailure("Comparison published-version lineage is not exactly the preserved v1 snapshot.")
    head_dois = (head_before.get("identifiers") or {}).get("doi") or []
    if head_dois:
        raise common.SafeFailure("Unpublished Comparison head unexpectedly has a DOI; refusing to alter it.")

    authors_before = head_before.get("authors") or []
    if len(authors_before) != 1 or authors_before[0].get("id") != "R2000438":
        raise common.SafeFailure("Comparison author identity differs from the approved original author.")

    metadata_matches = (
        head_before.get("title") == COMPARISON_V2_TITLE
        and head_before.get("description") == COMPARISON_V2_DESCRIPTION
        and original_sources == V2_PROFILE_CONTRIBUTION_IDS
        and head_before.get("references") == COMPARISON_V2_REFERENCES
    )
    if not metadata_matches:
        if head_before.get("title") != expected_old_title or original_sources != V1_HEAD_PROFILE_IDS:
            raise common.SafeFailure("Comparison metadata is partially changed but not in an expected state.")
        metadata_payload = {
            "title": COMPARISON_V2_TITLE,
            "description": COMPARISON_V2_DESCRIPTION,
            "sources": [{"id": cid, "type": "THING"} for cid in V2_PROFILE_CONTRIBUTION_IDS],
            "references": COMPARISON_V2_REFERENCES,
        }
        results["pending_write"] = {
            "stage": "D",
            "operation": "comparison_metadata",
            "comparison_id": COMPARISON_ID,
            "target_source_ids": V2_PROFILE_CONTRIBUTION_IDS,
            "note": "PUT may have reached ORKG; inspect the head metadata before any retry if this run stops here.",
        }
        write_json(RESULTS, results)
        status, _, _ = common.request_bytes(
            f"{common.ORKG_BASE}/api/comparisons/{COMPARISON_ID}",
            method="PUT",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": COMPARISON_MEDIA,
                "Content-Type": f"{COMPARISON_MEDIA};charset=UTF-8",
            },
            data=json.dumps(metadata_payload, ensure_ascii=False).encode("utf-8"),
        )
        if status != 204:
            raise common.SafeFailure(f"Comparison metadata update returned HTTP {status}; inspect head before retry.")
        verify_v2_head_metadata(token, authors_before)
        results.pop("pending_write", None)
        write_json(RESULTS, results)

    # Re-check the current metadata before the table PUT, preventing overwrites
    # after an unrelated external update.
    verify_v2_head_metadata(token, authors_before)

    current_contents = get_comparison_contents(token, COMPARISON_ID)
    current_projection = contents_projection(current_contents)
    if current_projection["selected_path_ids"] == V2_DIMENSION_IDS:
        verify_v2_contents(token)
        contents_updated = False
    else:
        if current_projection["selected_path_ids"] != V1_DIMENSION_IDS:
            raise common.SafeFailure("Comparison table is partially changed or differs from the expected v1 head.")
        selected_paths = [
            {"id": predicate_id, "type": "PREDICATE", "children": []}
            for predicate_id in V2_DIMENSION_IDS
        ]
        results["pending_write"] = {
            "stage": "D",
            "operation": "comparison_table_paths",
            "comparison_id": COMPARISON_ID,
            "selected_path_ids": V2_DIMENSION_IDS,
            "note": "PUT may have reached ORKG; inspect selected_paths before any retry if this run stops here.",
        }
        write_json(RESULTS, results)
        status, _, _ = common.request_bytes(
            f"{common.ORKG_BASE}/api/comparisons/{COMPARISON_ID}/contents",
            method="PUT",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": COMPARISON_MEDIA,
                "Content-Type": f"{COMPARISON_MEDIA};charset=UTF-8",
            },
            data=json.dumps({"selected_paths": selected_paths}).encode("utf-8"),
        )
        if status != 204:
            raise common.SafeFailure(f"Comparison table configuration update returned HTTP {status}; inspect head before retry.")
        verify_v2_contents(token)
        results.pop("pending_write", None)
        write_json(RESULTS, results)
        contents_updated = True

    metadata_readback = verify_v2_head_metadata(token, authors_before)
    contents_readback = verify_v2_contents(token)
    v1_after = verify_v1_snapshot(token)
    if v1_after["projection"] != v1_before["projection"]:
        raise common.SafeFailure("Published v1 snapshot R2005107 changed during batch D; stop and inspect immediately.")
    if v1_after["doi"] != V1_DOI or v1_after["source_ids"] != V1_HEAD_PROFILE_IDS:
        raise common.SafeFailure("Published v1 snapshot identity or DOI changed during batch D.")

    results.pop("pending_write", None)
    results["comparison_head_update"] = {
        "comparison_id": COMPARISON_ID,
        "url": f"https://orkg.org/resource/{COMPARISON_ID}",
        "title": COMPARISON_V2_TITLE,
        "source_contribution_ids": V2_PROFILE_CONTRIBUTION_IDS,
        "reference_count": len(COMPARISON_V2_REFERENCES),
        "selected_path_ids": V2_DIMENSION_IDS,
        "dimension_count": 15,
        "cell_count": contents_readback["cell_count"],
        "empty_cell_count": contents_readback["empty_cell_count"],
        "authors_preserved": metadata_readback["authors"] == authors_before,
        "published": False,
        "metadata_update_performed": not metadata_matches,
        "contents_update_performed": contents_updated,
        "published_v1_snapshot_preserved": True,
        "published_v1_doi_preserved": V1_DOI,
        "read_back_verified": True,
    }
    results["stages"]["D"] = {
        "status": "complete",
        "comparison_id": COMPARISON_ID,
        "verified_profile_sources": 5,
        "verified_dimensions": 15,
        "verified_cells": 75,
        "writes_performed": bool(not metadata_matches or contents_updated),
        "published_v1_snapshot_preserved": True,
    }
    write_json(RESULTS, results)



def published_version_ids(comparison: dict) -> list[str]:
    versions = comparison.get("versions") or {}
    published = versions.get("published") or []
    return [
        item.get("id") for item in published
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    ]

def entity_doi_values(entity: dict) -> list[str]:
    raw = (entity.get("identifiers") or {}).get("doi") or []
    if isinstance(raw, str):
        raw = [raw]
    return [str(item).strip() for item in raw if str(item).strip()]

def set_v2_runtime_ids(results: dict) -> None:
    global V2_PROFILE_CONTRIBUTION_IDS, V2_DIMENSION_IDS
    contribution_ids = []
    for key in V2_PROFILE_ORDER:
        item = results.get("contributions", {}).get(key)
        if not item or item.get("verified") is not True:
            raise common.SafeFailure(f"Publication gate: profile Contribution {key} is not verified.")
        contribution_ids.append(item.get("contribution_id"))
    if contribution_ids != ["R2005145", "R2005146", "R2005147", "R2005148", "R2005149"]:
        raise common.SafeFailure("Publication gate: the five profile Contribution IDs do not match the approved read-back.")
    if results.get("stages", {}).get("D", {}).get("status") != "complete":
        raise common.SafeFailure("Publication is blocked until batch D is complete.")
    V2_PROFILE_CONTRIBUTION_IDS = contribution_ids
    V2_DIMENSION_IDS = V1_DIMENSION_IDS + [
        results["predicates"][dimension]["predicate_id"]
        for dimension in DIMENSION_KEYS
    ]

def validate_publication_author(authors: list[dict]) -> None:
    if len(authors) != 1:
        raise common.SafeFailure("Publication gate requires exactly one preserved author.")
    author = authors[0]
    if (
        author.get("id") != "R2000438"
        or author.get("name") != "Daniel Beránek"
        or (author.get("identifiers") or {}).get("orcid") != ["0009-0004-0050-0264"]
        or author.get("homepage") != "https://danielberanek.cz/"
    ):
        raise common.SafeFailure("Publication gate: author metadata differs from the verified original author.")

def stage_e_preflight(token: str, results: dict) -> dict:
    if results.get("stages", {}).get("A", {}).get("status") != "complete":
        raise common.SafeFailure("Publication gate blocked: batch A is incomplete.")
    if results.get("stages", {}).get("B", {}).get("status") != "complete":
        raise common.SafeFailure("Publication gate blocked: batch B is incomplete.")
    if results.get("stages", {}).get("C", {}).get("status") != "complete":
        raise common.SafeFailure("Publication gate blocked: batch C is incomplete.")
    if results.get("stages", {}).get("D", {}).get("status") != "complete":
        raise common.SafeFailure("Publication gate blocked: batch D is incomplete.")
    if results.get("stages", {}).get("D", {}).get("published_v1_snapshot_preserved") is not True:
        raise common.SafeFailure("Publication gate: Stage D did not verify v1 snapshot preservation.")

    set_v2_runtime_ids(results)
    head = get_comparison(token, COMPARISON_ID)
    if head.get("id") != COMPARISON_ID or head.get("published") is not False:
        raise common.SafeFailure("Publication gate: mutable head is not an unpublished Comparison draft.")
    if head.get("modifiable") is False:
        raise common.SafeFailure("Publication gate: mutable head is not modifiable.")
    if head.get("title") != COMPARISON_V2_TITLE or head.get("description") != COMPARISON_V2_DESCRIPTION:
        raise common.SafeFailure("Publication gate: head title/description differ from approved v2 metadata.")
    source_ids = [
        item.get("id") for item in (head.get("sources") or [])
        if isinstance(item, dict)
    ]
    if source_ids != V2_PROFILE_CONTRIBUTION_IDS:
        raise common.SafeFailure("Publication gate: head source list differs from the five approved Contributions.")
    if head.get("references") != COMPARISON_V2_REFERENCES:
        raise common.SafeFailure("Publication gate: reference list differs from the approved 30 references.")
    authors = head.get("authors") or []
    validate_publication_author(authors)
    if entity_doi_values(head):
        raise common.SafeFailure("Publication gate: mutable head already has a DOI; refusing to publish another.")
    current_version_ids = published_version_ids(head)
    if current_version_ids != [V1_SNAPSHOT_ID]:
        raise common.SafeFailure(
            f"Publication gate: expected exactly the preserved v1 snapshot before publishing; found {current_version_ids!r}."
        )

    head_contents = verify_v2_contents(token)
    v1_snapshot = verify_v1_snapshot(token)
    if (
        head_contents.get("dimension_count") != 15
        or head_contents.get("column_count") != 5
        or head_contents.get("cell_count") != 75
        or head_contents.get("empty_cell_count") != 0
    ):
        raise common.SafeFailure("Publication gate: head contents are not exactly 15 dimensions × 5 non-empty cells.")

    fingerprint_payload = {
        "comparison_id": COMPARISON_ID,
        "title": head.get("title"),
        "description": head.get("description"),
        "sources": source_ids,
        "references": head.get("references") or [],
        "authors": authors,
        "version_ids": current_version_ids,
        "head_contents": head_contents["projection"],
        "v1_snapshot_id": V1_SNAPSHOT_ID,
        "v1_doi": V1_DOI,
        "v1_contents": v1_snapshot["projection"],
    }
    fingerprint = hashlib.sha256(
        json.dumps(fingerprint_payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()

    return {
        "status": "READY_FOR_ONE_SHOT_PUBLICATION",
        "writes_performed": False,
        "comparison_head_id": COMPARISON_ID,
        "title": COMPARISON_V2_TITLE,
        "source_contribution_ids": source_ids,
        "reference_count": len(head.get("references") or []),
        "dimension_count": head_contents["dimension_count"],
        "column_count": head_contents["column_count"],
        "cell_count": head_contents["cell_count"],
        "empty_cell_count": head_contents["empty_cell_count"],
        "preserved_author": authors,
        "existing_published_version_ids": current_version_ids,
        "v1_snapshot_id": V1_SNAPSHOT_ID,
        "v1_doi": V1_DOI,
        "v1_cell_count": v1_snapshot["cell_count"],
        "v1_empty_cell_count": v1_snapshot["empty_cell_count"],
        "fingerprint_sha256": fingerprint,
    }

def stage_e_record_preflight(token: str, results: dict) -> None:
    if results.get("pending_write"):
        raise common.SafeFailure("A previous write remains pending; publication preflight will not proceed.")
    if results.get("publication"):
        raise common.SafeFailure("A publication result is already recorded; publication will not be repeated.")
    preflight = stage_e_preflight(token, results)
    results["publication_preflight"] = preflight
    results["stages"]["E_PREFLIGHT"] = {
        "status": "complete",
        "writes_performed": False,
        "fingerprint_sha256": preflight["fingerprint_sha256"],
        "cell_count": preflight["cell_count"],
        "v1_snapshot_preserved": True,
    }
    write_json(RESULTS, results)
    print("PUBLICATION_PREFLIGHT_READY", flush=True)

def published_snapshot_contents(token: str, snapshot_id: str) -> dict:
    contents = get_comparison_contents(token, snapshot_id)
    projection = contents_projection(contents)
    if projection["selected_path_ids"] != V2_DIMENSION_IDS:
        raise common.SafeFailure("Published v2 snapshot selected paths differ from the approved 15 dimensions.")
    if projection["titles"] != V2_EXPECTED_PAPER_COLUMNS:
        raise common.SafeFailure("Published v2 snapshot columns differ from the five approved Paper anchors.")
    cell_count = 0
    empty_count = 0
    for predicate_id in V2_DIMENSION_IDS:
        rows = projection["values"].get(predicate_id)
        if not isinstance(rows, list) or len(rows) != 1:
            raise common.SafeFailure(f"Published v2 snapshot row shape invalid for {predicate_id}.")
        cells = rows[0].get("values") if isinstance(rows[0], dict) else None
        if not isinstance(cells, list) or len(cells) != 5:
            raise common.SafeFailure(f"Published v2 snapshot cell count invalid for {predicate_id}.")
        cell_count += len(cells)
        empty_count += sum(
            1 for cell in cells
            if not isinstance(cell, dict) or not isinstance(cell.get("label"), str) or not cell["label"].strip()
        )
    if cell_count != 75 or empty_count != 0:
        raise common.SafeFailure("Published v2 snapshot must contain exactly 75 non-empty cells.")
    return {
        "dimension_count": 15,
        "column_count": 5,
        "cell_count": cell_count,
        "empty_cell_count": empty_count,
        "selected_path_ids": projection["selected_path_ids"],
        "column_paper_ids": projection["titles"],
    }

def stage_e_publish(token: str, results: dict) -> None:
    if results.get("pending_write"):
        raise common.SafeFailure(
            "A previous publication attempt is pending/ambiguous. Do not retry POST; inspect ORKG head and published versions first."
        )
    if results.get("publication"):
        raise common.SafeFailure("A v2 publication result is already recorded. A second publication is forbidden.")
    if results.get("stages", {}).get("E_PREFLIGHT", {}).get("status") != "complete":
        raise common.SafeFailure("Publication requires a completed read-only E_PREFLIGHT stage.")
    stored_preflight = results.get("publication_preflight") or {}
    if stored_preflight.get("status") != "READY_FOR_ONE_SHOT_PUBLICATION":
        raise common.SafeFailure("A valid release-gate fingerprint is missing.")
    
    # Repeat every release-gate GET immediately before the single publish POST.
    current_preflight = stage_e_preflight(token, results)
    if current_preflight["fingerprint_sha256"] != stored_preflight.get("fingerprint_sha256"):
        raise common.SafeFailure("The Comparison head changed after preflight; publication is blocked.")
    v1_before = verify_v1_snapshot(token)
    head_before = get_comparison(token, COMPARISON_ID)
    authors = head_before.get("authors") or []

    # Persist the ambiguity barrier before making the one-shot POST.
    results["pending_write"] = {
        "stage": "E_PUBLISH",
        "operation": "POST /api/comparisons/R2004571/publish",
        "comparison_id": COMPARISON_ID,
        "assign_doi": True,
        "pre_publish_version_ids": published_version_ids(head_before),
        "preflight_fingerprint_sha256": current_preflight["fingerprint_sha256"],
        "note": "The one-shot publish POST may have reached ORKG. Never retry until head versions and published snapshots have been inspected.",
    }
    write_json(RESULTS, results)

    payload = {
        "subject": COMPARISON_V2_TITLE,
        "description": COMPARISON_V2_DESCRIPTION,
        "authors": authors,
        "assign_doi": True,
    }
    status, headers, body = common.request_bytes(
        f"{common.ORKG_BASE}/api/comparisons/{COMPARISON_ID}/publish",
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "Content-Type": "application/json;charset=UTF-8",
        },
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )
    if status != 201:
        raise common.SafeFailure(
            f"Comparison publish endpoint returned HTTP {status}. No retry was attempted; inspect the head's published versions and DOI first."
        )

    location = headers.get("Location") if hasattr(headers, "get") else None
    location_id = None
    if location:
        resolved_location = urljoin(common.ORKG_BASE, location)
        candidate = urlparse(resolved_location).path.rstrip("/").rsplit("/", 1)[-1]
        if candidate.startswith("R"):
            location_id = candidate

    head_after = get_comparison(token, COMPARISON_ID)
    versions_after = published_version_ids(head_after)
    versions_before = results["pending_write"]["pre_publish_version_ids"]
    new_ids = [item for item in versions_after if item not in versions_before]
    if V1_SNAPSHOT_ID not in versions_after or len(new_ids) != 1:
        raise common.SafeFailure(
            f"Publish returned 201, but read-back found {len(new_ids)} new published version(s); inspect manually and do not retry."
        )
    snapshot_id = new_ids[0]
    if location_id and location_id not in {snapshot_id, COMPARISON_ID}:
        raise common.SafeFailure(
            f"Publish Location {location_id} does not match the new published version {snapshot_id}; inspect manually."
        )

    snapshot = get_comparison(token, snapshot_id)
    if snapshot.get("id") != snapshot_id or snapshot.get("published") is not True:
        raise common.SafeFailure("The new published snapshot did not pass its direct GET/published check.")
    if snapshot.get("title") != COMPARISON_V2_TITLE or snapshot.get("description") != COMPARISON_V2_DESCRIPTION:
        raise common.SafeFailure("The published snapshot title/description differ from approved v2 metadata.")
    snapshot_sources = [
        item.get("id") for item in (snapshot.get("sources") or [])
        if isinstance(item, dict)
    ]
    if snapshot_sources != V2_PROFILE_CONTRIBUTION_IDS:
        raise common.SafeFailure("The published snapshot source Contributions differ from the five approved profiles.")
    if snapshot.get("references") != COMPARISON_V2_REFERENCES:
        raise common.SafeFailure("The published snapshot reference list differs from the approved v2 references.")
    if (snapshot.get("authors") or []) != authors:
        raise common.SafeFailure("The published snapshot author metadata differs from the pre-publish head.")

    new_dois = entity_doi_values(snapshot)
    if not new_dois or V1_DOI in new_dois:
        raise common.SafeFailure("The published v2 snapshot has no new DOI or appears to reuse the v1 DOI.")
    v2_doi = new_dois[0]
    snapshot_contents = published_snapshot_contents(token, snapshot_id)

    # Re-verify both the mutable head and the immutable v1 snapshot after publication.
    head_after_contents = verify_v2_contents(token)
    if (
        head_after.get("title") != COMPARISON_V2_TITLE
        or head_after.get("description") != COMPARISON_V2_DESCRIPTION
        or [
            item.get("id") for item in (head_after.get("sources") or [])
            if isinstance(item, dict)
        ] != V2_PROFILE_CONTRIBUTION_IDS
        or head_after.get("references") != COMPARISON_V2_REFERENCES
        or head_after_contents["cell_count"] != 75
    ):
        raise common.SafeFailure("The mutable Comparison head failed post-publication read-back.")
    v1_after = verify_v1_snapshot(token)
    if (
        v1_after["projection"] != v1_before["projection"]
        or v1_after["doi"] != V1_DOI
        or v1_after["source_ids"] != V1_HEAD_PROFILE_IDS
    ):
        raise common.SafeFailure("Published v1 snapshot changed during the v2 publication; stop and inspect immediately.")

    results.pop("pending_write", None)
    results["publication"] = {
        "status": "PUBLISHED_AND_VERIFIED",
        "comparison_head_id": COMPARISON_ID,
        "comparison_head_url": f"https://orkg.org/resource/{COMPARISON_ID}",
        "published_v2_snapshot_id": snapshot_id,
        "published_v2_snapshot_url": f"https://orkg.org/resource/{snapshot_id}",
        "v2_doi": v2_doi,
        "v1_snapshot_id": V1_SNAPSHOT_ID,
        "v1_doi": V1_DOI,
        "v1_snapshot_preserved": True,
        "published_version_ids_after": versions_after,
        "published_version_count_after": len(versions_after),
        "location_header": location,
        "dimension_count": snapshot_contents["dimension_count"],
        "cell_count": snapshot_contents["cell_count"],
        "empty_cell_count": snapshot_contents["empty_cell_count"],
        "read_back_verified": True,
    }
    results["stages"]["E_PUBLISH"] = {
        "status": "complete",
        "published_v2_snapshot_id": snapshot_id,
        "v2_doi": v2_doi,
        "writes_performed": True,
        "v1_snapshot_preserved": True,
    }
    results["stages"]["E"] = {
        "status": "complete",
        "writes_performed": True,
        "published_v2_snapshot_id": snapshot_id,
        "v2_doi": v2_doi,
    }
    write_json(RESULTS, results)
    print("COMPARISON_V2_PUBLISHED_AND_VERIFIED", flush=True)


def main() -> int:
    control = read_json(CONTROL)
    if control.get("execution_approved") is not True:
        raise common.SafeFailure("Execution control does not contain explicit approval.")
    if set(control.get("approved_stages") or []) != {"A", "B", "C", "D", "E"}:
        raise common.SafeFailure("Execution control does not authorize exactly stages A–E.")
    stage = control.get("stage")
    if stage == "COMPLETE":
        results = load_results()
        if results.get("publication", {}).get("status") != "PUBLISHED_AND_VERIFIED":
            raise common.SafeFailure("COMPLETE control state requires a verified publication record.")
        print("EXECUTION_ALREADY_COMPLETE_NO_OP")
        return 0
    if stage not in {"A", "B", "C", "D", "E_PREFLIGHT", "E_PUBLISH"}:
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
        elif stage == "C":
            stage_c_contributions(token, results)
        elif stage == "D":
            stage_d_update_comparison(token, results)
        elif stage == "E_PREFLIGHT":
            stage_e_record_preflight(token, results)
        elif stage == "E_PUBLISH":
            stage_e_publish(token, results)
        print(f"STAGE_{stage}_COMPLETE")
        return 0
    except Exception as exc:
        stage_writes = False
        if stage == "A":
            stage_writes = bool(results.get("papers"))
        elif stage == "B":
            stage_writes = bool(results.get("predicates"))
        elif stage == "C":
            stage_writes = bool(results.get("contributions")) or (
                (results.get("pending_write") or {}).get("stage") == "C"
            )
        elif stage == "D":
            stage_writes = bool(results.get("comparison_head_update")) or (
                (results.get("pending_write") or {}).get("stage") == "D"
            )
        elif stage == "E_PUBLISH":
            stage_writes = bool(results.get("publication")) or (
                (results.get("pending_write") or {}).get("stage") == "E_PUBLISH"
            )
        results.setdefault("stages", {})[stage] = {
            "status": "stopped", "error": str(exc)[:1000],
            "writes_performed": stage_writes,
        }
        write_json(RESULTS, results)
        if isinstance(exc, common.SafeFailure):
            print(f"SAFE_STOP_STAGE_{stage}: {exc}", file=sys.stderr)
        else:
            print(f"UNEXPECTED_STOP_STAGE_{stage}: {type(exc).__name__}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
