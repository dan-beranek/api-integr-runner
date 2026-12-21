#!/usr/bin/env python3
"""Build a draft-only ORKG Contribution payload plan for Comparison v2.

This program is deliberately offline: it performs no HTTP requests and never
writes to ORKG. It creates exactly five comparison-profile Contributions.
Supporting source Papers are represented as bibliography/reference evidence,
not as additional Contributions or comparison columns.

When predicate IDs and the GEO/AEO Paper IDs become available, the optional
resolution files can be supplied to build complete request bodies locally.
The fixed description/related-to predicates must also have been rechecked
read-only before the explicit confirmation flag is supplied.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTENTS = ROOT / "data/orkg-comparison-v2-contribution-contents-draft.json"
DEFAULT_PAPERS = ROOT / "data/orkg-comparison-v2-source-paper-payloads-draft.json"
DEFAULT_OUTPUT = ROOT / "data/orkg-comparison-v2-contribution-payloads-draft.json"

EXPECTED_PROFILES = ["SEO", "GEO", "AEO", "AIO", "DIO"]
EXPECTED_DIMENSIONS = 15
FIXED_PREDICATES = {
    "description": {"id": "P14", "label": "description"},
    "related_to": {"id": "P15001", "label": "related to"},
}
PROFILE_ANCHOR_KEYS = {
    "GEO": "geo_foundational_kdd_2024",
    "AEO": "aeo_field_study",
}
NEW_DIMENSION_LABELS = {
    "11. Visibility pathway / mechanism": "Visibility pathway / mechanism",
    "12. Entity resolution and reference integrity": "Entity resolution and reference integrity",
    "13. Temporal, relational and contextual continuity": "Temporal, relational and contextual continuity",
    "14. Reconstruction-failure coverage and diagnosis": "Reconstruction-failure coverage and diagnosis",
    "15. Measurement approach and evidence maturity": "Measurement approach and evidence maturity",
}
ALL_DIMENSION_LABELS = {
    "1. Primary optimization object": "Primary optimization object",
    "2. Visibility locus": "Where visibility or representation manifests",
    "3. Optimization objective": "Optimization objective",
    "4. Approach / intervention logic": "approach",
    "5. Boundedness of target": "Boundedness of the optimization target",
    "6. Transparency of system behaviour": "Transparency of relevant system behavior",
    "7. Measurability": "Measurability as described in the source",
    "8. Intervention scope": "Scope of intervention",
    "9. Correction of the failure described": "Correction of the failure described",
    "10. Skill requirements": "Skill requirements",
    **NEW_DIMENSION_LABELS,
}

def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Input file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"Top-level JSON value must be an object: {path}")
    return value

def write_or_check(path: Path, payload: dict[str, Any], check: bool) -> None:
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if check:
        try:
            actual = path.read_text(encoding="utf-8")
        except FileNotFoundError as exc:
            raise ValueError(f"Expected output file does not exist: {path}") from exc
        if actual != rendered:
            raise ValueError(f"Generated payload plan differs from checked-in file: {path}")
        print(f"CONTRIBUTION_PAYLOAD_PLAN_MATCHES: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(rendered, encoding="utf-8")
    print(f"CONTRIBUTION_PAYLOAD_PLAN_WRITTEN: {path}")

def normalize_resolution(raw: dict[str, Any] | None) -> tuple[dict[str, str], dict[str, str]]:
    if raw is None:
        return {}, {}
    dimensions = raw.get("dimensions", {})
    papers = raw.get("paper_ids", {})
    fixed = raw.get("fixed", {})
    if not isinstance(dimensions, dict) or not isinstance(papers, dict) or not isinstance(fixed, dict):
        raise ValueError("Resolution JSON must contain objects: dimensions, paper_ids and fixed.")
    predicates: dict[str, str] = {}
    for key, value in dimensions.items():
        if key not in NEW_DIMENSION_LABELS:
            raise ValueError(f"Unexpected dimension key in resolution file: {key}")
        if not isinstance(value, str) or not value.strip().startswith("P"):
            raise ValueError(f"Invalid predicate ID for {key}: {value!r}")
        predicates[key] = value.strip()
    for key, expected in FIXED_PREDICATES.items():
        if key in fixed:
            value = fixed[key]
            if value != expected["id"]:
                raise ValueError(f"Fixed predicate {key!r} must resolve to {expected['id']}, received {value!r}.")
            predicates["__" + key + "__"] = value
    paper_ids: dict[str, str] = {}
    for key, value in papers.items():
        if key not in EXPECTED_PROFILES:
            raise ValueError(f"Unexpected profile key in Paper-ID resolution file: {key}")
        if not isinstance(value, str) or not value.strip().startswith("R"):
            raise ValueError(f"Invalid Paper ID for {key}: {value!r}")
        paper_ids[key] = value.strip()
    return predicates, paper_ids

def build(
    contents: dict[str, Any],
    papers: dict[str, Any],
    resolved_predicates: dict[str, str],
    resolved_paper_ids: dict[str, str],
    fixed_preflight_confirmed: bool,
) -> dict[str, Any]:
    profiles = contents.get("profiles")
    if not isinstance(profiles, list):
        raise ValueError("Contribution content input has no profiles array.")
    keys = [p.get("profile", {}).get("key") for p in profiles]
    if keys != EXPECTED_PROFILES:
        raise ValueError(f"Expected profiles in this exact order: {EXPECTED_PROFILES}; received: {keys}")
    if any(len(p.get("values", [])) != EXPECTED_DIMENSIONS for p in profiles):
        raise ValueError("Each comparison profile must contain exactly 15 dimensions.")

    paper_items = papers.get("papers", [])
    papers_by_key = {p.get("source_key"): p for p in paper_items}
    if papers.get("source_count") != 13 or papers.get("doi_identifier_count") != 16:
        raise ValueError("Source Paper manifest must contain 13 works and 16 DOI identifiers.")

    predicate_map: dict[str, str | None] = {}
    existing = contents.get("predicates", {}).get("existing_v1", {})
    for dimension, predicate_id in existing.items():
        predicate_map[dimension] = predicate_id
    for dimension, label in NEW_DIMENSION_LABELS.items():
        predicate_map[dimension] = resolved_predicates.get(dimension)

    fixed_preflight = {
        "description": {
            **FIXED_PREDICATES["description"],
            "status": "READ_ONLY_GET_RECHECKED" if fixed_preflight_confirmed else "FINAL_READ_ONLY_GET_REQUIRED",
        },
        "related_to": {
            **FIXED_PREDICATES["related_to"],
            "status": "READ_ONLY_GET_RECHECKED" if fixed_preflight_confirmed else "FINAL_READ_ONLY_GET_REQUIRED",
        },
    }

    output_profiles: list[dict[str, Any]] = []
    for item in profiles:
        profile = item["profile"]
        key = profile["key"]
        concept_id = profile.get("concept_id")
        if not isinstance(concept_id, str) or not concept_id.startswith("R"):
            raise ValueError(f"Missing canonical concept ID for profile {key}.")

        anchor_key = PROFILE_ANCHOR_KEYS.get(key)
        anchor = {
            "paper_id": profile.get("paper_id") or resolved_paper_ids.get(key),
            "paper_source_key": anchor_key or "existing_dio_conceptual_framework",
            "doi_identifiers": profile.get("paper_doi", []),
            "status": "RESOLVED" if (profile.get("paper_id") or resolved_paper_ids.get(key)) else "PAPER_CREATE_AND_READ_BACK_REQUIRED",
        }
        if anchor_key:
            paper_item = papers_by_key.get(anchor_key)
            if not paper_item:
                raise ValueError(f"Missing profile-anchor Paper source key {anchor_key} for {key}.")
            manifest_dois = paper_item["paper_payload"]["identifiers"]["doi"]
            if list(manifest_dois) != list(profile.get("paper_doi", [])):
                raise ValueError(f"DOI mismatch between profile {key} and anchor Paper {anchor_key}.")
            anchor["paper_title"] = paper_item["paper_payload"]["title"]
            anchor["anchor_role"] = paper_item["source_role"]
        else:
            anchor["paper_title"] = "Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search"
            anchor["anchor_role"] = "existing_source_paper_R2000437"

        literal_plan = [{
            "literal_id": "#profile_description",
            "data_type": "xsd:string",
            "value": profile["description"],
            "predicate_id": FIXED_PREDICATES["description"]["id"],
            "predicate_label": FIXED_PREDICATES["description"]["label"],
        }]
        statement_plan = [{
            "statement_kind": "description",
            "predicate_id": FIXED_PREDICATES["description"]["id"],
            "predicate_label": FIXED_PREDICATES["description"]["label"],
            "literal_id": "#profile_description",
        }, {
            "statement_kind": "canonical_profile_link",
            "predicate_id": FIXED_PREDICATES["related_to"]["id"],
            "predicate_label": FIXED_PREDICATES["related_to"]["label"],
            "resource_id": concept_id,
            "nested_statements": None,
        }]

        missing_predicates: list[str] = []
        seen_literal_ids: set[str] = {"#profile_description"}
        seen_predicate_ids: set[str] = {
            FIXED_PREDICATES["description"]["id"],
            FIXED_PREDICATES["related_to"]["id"],
        }
        for cell in item["values"]:
            dimension = cell["dimension"]
            predicate_id = predicate_map.get(dimension)
            literal_id = "#value_" + str(int(dimension.split(".", 1)[0])).zfill(2)
            if literal_id in seen_literal_ids:
                raise ValueError(f"Duplicate literal key {literal_id} in profile {key}.")
            seen_literal_ids.add(literal_id)
            if not predicate_id:
                missing_predicates.append(dimension)
            elif predicate_id in seen_predicate_ids:
                raise ValueError(f"Duplicate predicate ID {predicate_id} in profile {key}.")
            else:
                seen_predicate_ids.add(predicate_id)

            if not cell.get("source_locators"):
                raise ValueError(f"Cell has no source-locator record: {key}/{dimension}")
            if not str(cell.get("value", "")).strip():
                raise ValueError(f"Cell value is empty: {key}/{dimension}")

            literal_plan.append({
                "literal_id": literal_id,
                "data_type": "xsd:string",
                "value": cell["value"],
                "dimension": dimension,
                "evidence_code": cell.get("evidence_code"),
                "source_locator_count": len(cell["source_locators"]),
            })
            statement_plan.append({
                "statement_kind": "dimension_value",
                "dimension": dimension,
                "predicate_id": predicate_id,
                "predicate_label": ALL_DIMENSION_LABELS[dimension],
                "literal_id": literal_id,
            })

        blocked_reasons: list[str] = []
        if missing_predicates:
            blocked_reasons.append("Five v2-specific dimension predicates are not yet created or resolved: " + "; ".join(missing_predicates))
        if not anchor["paper_id"]:
            blocked_reasons.append("Profile anchor Paper has not yet been created and read-back verified.")
        if not fixed_preflight_confirmed:
            blocked_reasons.append("Fixed predicates P14 (description) and P15001 (related to) require final exact-label GET rechecks before POST.")
        payload_ready = not blocked_reasons

        payload = None
        if payload_ready:
            literals: dict[str, dict[str, str]] = {}
            statements: dict[str, list[dict[str, Any]]] = {}
            for literal in literal_plan:
                literals[literal["literal_id"]] = {
                    "label": literal["value"],
                    "data_type": "xsd:string",
                }
            for statement in statement_plan:
                predicate_id = statement["predicate_id"]
                if statement["statement_kind"] == "canonical_profile_link":
                    statements[predicate_id] = [{
                        "id": statement["resource_id"],
                        "statements": None,
                    }]
                else:
                    statements[predicate_id] = [{"id": statement["literal_id"]}]
            payload = {
                "literals": literals,
                "contribution": {
                    "label": profile["contribution_label"],
                    "classes": ["Contribution"],
                    "statements": statements,
                },
            }

        output_profiles.append({
            "profile_key": key,
            "profile_label": profile["label"],
            "concept_resource_id": concept_id,
            "contribution_label": profile["contribution_label"],
            "contribution_description": profile["description"],
            "anchor_paper": anchor,
            "request": {
                "method": "POST",
                "endpoint": f"/api/papers/{anchor['paper_id']}/contributions" if anchor["paper_id"] else "/api/papers/{resolved_paper_id}/contributions",
                "content_type": "application/vnd.orkg.contribution.v2+json;charset=UTF-8",
                "accept": "application/vnd.orkg.contribution.v2+json",
            },
            "literal_plan": literal_plan,
            "statement_plan": statement_plan,
            "missing_predicates": missing_predicates,
            "blocked_reasons": blocked_reasons,
            "payload_ready": payload_ready,
            "payload": payload,
        })

    all_ready = all(p["payload_ready"] for p in output_profiles)
    return {
        "schema_version": "1.0",
        "purpose": "Offline-only draft of exactly five ORKG Comparison v2 profile Contributions. This file is not an executable write queue and does not authorize public ORKG changes.",
        "comparison": {
            "head_resource_id": contents.get("comparison_head"),
            "published_v1_snapshot_id": contents.get("published_v1_snapshot"),
            "published_v1_doi": contents.get("published_v1_doi"),
            "target_profiles": 5,
            "target_dimensions_per_profile": 15,
            "target_profile_value_statements": 75,
        },
        "orkg_request_format": {
            "endpoint": "POST /api/papers/{paper_id}/contributions",
            "media_type": "application/vnd.orkg.contribution.v2+json",
            "payload_shape_basis": "Existing ORKG v2 publisher implementation in scripts/orkg_publish_seo_aio_dio_comparison.py",
            "fixed_predicates": fixed_preflight,
        },
        "profile_contribution_policy": {
            "comparison_sources": EXPECTED_PROFILES,
            "contribution_count": 5,
            "one_contribution_per_profile": True,
            "source_paper_manifest_count": papers.get("source_count"),
            "source_paper_manifest_doi_identifier_count": papers.get("doi_identifier_count"),
            "profile_anchor_papers": ["existing Paper R2000437", "geo_foundational_kdd_2024", "aeo_field_study"],
            "non_profile_supporting_papers_are_reference_evidence_only": True,
            "non_profile_supporting_papers_get_own_contributions": False,
            "do_not_create_one_contribution_per_source_paper": True,
        },
        "predicate_mapping": predicate_map,
        "public_write_policy": {
            "public_orkg_writes_authorized": False,
            "create_papers": False,
            "create_contributions": False,
            "create_predicates": False,
            "update_comparison_head": False,
            "publish_v2": False,
            "preserve_v1_unchanged": True,
            "assign_new_v2_doi_only_at_authorized_publish": True,
        },
        "readiness": "READY_FOR_FINAL_PREFLIGHT" if all_ready else "BLOCKED_PENDING_PREDICATE_AND_ANCHOR_RESOLUTION",
        "all_five_payloads_ready": all_ready,
        "profiles": output_profiles,
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contents", type=Path, default=DEFAULT_CONTENTS)
    parser.add_argument("--papers", type=Path, default=DEFAULT_PAPERS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--resolved", type=Path, help="Optional JSON with dimensions, paper_ids and fixed predicate IDs after read-only preflight.")
    parser.add_argument("--confirm-fixed-predicate-preflight", action="store_true", help="Confirm that P14 and P15001 were rechecked by exact-label GET immediately before payload build.")
    parser.add_argument("--check", action="store_true", help="Compare generated JSON with the checked-in output without writing.")
    args = parser.parse_args()

    try:
        contents = read_json(args.contents)
        papers = read_json(args.papers)
        resolved, resolved_papers = normalize_resolution(read_json(args.resolved) if args.resolved else None)
        output = build(contents, papers, resolved, resolved_papers, args.confirm_fixed_predicate_preflight)
        write_or_check(args.output, output, args.check)
        print("PROFILE_COUNT=" + str(len(output["profiles"])))
        print("CONTRIBUTION_COUNT=" + str(output["profile_contribution_policy"]["contribution_count"]))
        print("PROFILE_VALUE_STATEMENTS=" + str(output["comparison"]["target_profile_value_statements"]))
        print("PAYLOADS_READY=" + str(output["all_five_payloads_ready"]).lower())
        print("PUBLIC_ORKG_WRITES=0")
        return 0
    except (ValueError, KeyError, TypeError) as exc:
        print("VALIDATION_ERROR: " + str(exc), file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
