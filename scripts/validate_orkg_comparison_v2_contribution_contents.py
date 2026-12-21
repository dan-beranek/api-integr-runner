#!/usr/bin/env python3
"""Validate the editorial draft manifest for Comparison v2 Contributions.

Local validation only: no network requests and no ORKG writes.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

PATH = Path("data/orkg-comparison-v2-contribution-contents-draft.json")

EXPECTED_PROFILES = ["SEO", "GEO", "AEO", "AIO", "DIO"]
EXPECTED_CONCEPTS = {
    "SEO": "R2004566",
    "GEO": "R2004579",
    "AEO": "R2004580",
    "AIO": "R2004567",
    "DIO": "R2000483",
}
EXPECTED_DIMENSIONS = [
    "1. Primary optimization object",
    "2. Visibility locus",
    "3. Optimization objective",
    "4. Approach / intervention logic",
    "5. Boundedness of target",
    "6. Transparency of system behaviour",
    "7. Measurability",
    "8. Intervention scope",
    "9. Correction of the failure described",
    "10. Skill requirements",
    "11. Visibility pathway / mechanism",
    "12. Entity resolution and reference integrity",
    "13. Temporal, relational and contextual continuity",
    "14. Reconstruction-failure coverage and diagnosis",
    "15. Measurement approach and evidence maturity",
]
VALID_EVIDENCE_ATOMS = {"P", "E", "S", "I", "NS"}


class ValidationError(RuntimeError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def main() -> int:
    data = json.loads(PATH.read_text(encoding="utf-8"))
    require(data.get("comparison_head") == "R2004571", "Unexpected Comparison head.")
    require(data.get("published_v1_snapshot") == "R2005107", "Published v1 snapshot mismatch.")
    require(data.get("published_v1_doi") == "10.48366/R2005107", "Published v1 DOI mismatch.")
    require(data.get("target_profile_count") == 5, "Expected five target profiles.")
    require(data.get("target_dimension_count") == 15, "Expected 15 dimensions.")
    require(data.get("target_cell_count") == 75, "Expected 75 cells.")
    require(data.get("release_readiness") == "NOT_READY_FOR_ORKG_IMPORT",
            "Draft must remain non-importable until source locators are complete.")

    policy = data.get("write_policy") or {}
    for key in ("public_orkg_writes_authorized", "create_contributions",
                "create_predicates", "update_comparison_head", "publish_v2"):
        require(policy.get(key) is False, f"Write guard must be false: {key}")
    require(policy.get("assign_new_v2_doi_only_at_authorized_publish") is True,
            "The DOI rule must mint a new DOI only at authorized publication.")
    require(policy.get("preserve_v1_unchanged") is True, "V1 preservation guard missing.")

    profiles = data.get("profiles")
    require(isinstance(profiles, list) and len(profiles) == 5,
            "Expected five profile objects.")
    keys = [item.get("profile", {}).get("key") for item in profiles]
    require(keys == EXPECTED_PROFILES, f"Profile order mismatch: {keys!r}")

    total_cells = 0
    pending_predicates = set()
    for profile_entry in profiles:
        profile = profile_entry.get("profile") or {}
        key = profile.get("key")
        require(profile.get("concept_id") == EXPECTED_CONCEPTS[key],
                f"{key}: incorrect reusable concept ID.")
        require(isinstance(profile.get("contribution_label"), str)
                and profile["contribution_label"].strip(),
                f"{key}: missing v2-specific Contribution label.")
        require(isinstance(profile.get("description"), str)
                and len(profile["description"]) >= 80,
                f"{key}: missing/too-short scope description.")
        require(isinstance(profile.get("paper_doi"), list) and profile["paper_doi"],
                f"{key}: source Paper DOI lineage missing.")
        cells = profile_entry.get("values")
        require(isinstance(cells, list) and len(cells) == 15,
                f"{key}: expected 15 dimension values.")
        labels = [cell.get("dimension") for cell in cells]
        require(labels == EXPECTED_DIMENSIONS, f"{key}: dimension order/labels mismatch.")

        for cell in cells:
            total_cells += 1
            require(isinstance(cell.get("value"), str) and cell["value"].strip(),
                    f"{key}/{cell.get('dimension')}: blank value.")
            code = cell.get("evidence_code")
            require(isinstance(code, str) and code != "UNSPECIFIED",
                    f"{key}/{cell.get('dimension')}: missing evidence code.")
            atoms = set(code.split("/"))
            require(atoms and atoms <= VALID_EVIDENCE_ATOMS,
                    f"{key}/{cell.get('dimension')}: invalid evidence code {code!r}.")
            status = cell.get("locator_status")
            require(status in {"VERIFIED_FULL_TEXT_PAGES", "VERIFIED_FULL_TEXT_LOCATORS"},
                    f"{key}/{cell.get('dimension')}: expected a verified full-text locator status, got {status!r}.")
            locators = cell.get("source_locators")
            require(isinstance(locators, list) and locators,
                    f"{key}/{cell.get('dimension')}: source-locator records are missing.")
            for locator in locators:
                require(isinstance(locator, dict)
                        and isinstance(locator.get("source"), str) and locator["source"].strip()
                        and isinstance(locator.get("locator"), str) and locator["locator"].strip()
                        and isinstance(locator.get("verification"), str) and locator["verification"].strip(),
                        f"{key}/{cell.get('dimension')}: malformed source-locator record.")
            if cell.get("predicate_id") is None:
                pending_predicates.add(cell.get("proposed_predicate"))

    require(total_cells == 75, f"Expected 75 cells, got {total_cells}.")
    expected_pending = {
        "11. Visibility pathway / mechanism",
        "12. Entity resolution and reference integrity",
        "13. Temporal, relational and contextual continuity",
        "14. Reconstruction-failure coverage and diagnosis",
        "15. Measurement approach and evidence maturity",
    }
    require(pending_predicates == expected_pending,
            "The five new predicate labels are missing, extra, or mis-keyed.")

    print(json.dumps({
        "status": "CONTRIBUTION_CONTENTS_DRAFT_VALID",
        "profile_count": len(profiles),
        "dimension_count": 15,
        "cell_count": total_cells,
        "reusable_concept_nodes": len(EXPECTED_CONCEPTS),
        "new_predicates_pending": len(expected_pending),
        "all_cell_locators_verified": True,
        "source_locator_record_count": sum(len(cell["source_locators"]) for profile in profiles for cell in profile["values"]),
        "public_orkg_writes": 0,
        "network_requests": 0,
        "v1_preservation": True,
        "v2_new_doi_at_publish": True,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValidationError, json.JSONDecodeError, OSError) as exc:
        print(f"CONTRIBUTION_CONTENTS_VALIDATION_FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1)
