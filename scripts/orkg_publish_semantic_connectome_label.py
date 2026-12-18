#!/usr/bin/env python3
"""Safely rename the Semantic Connectome Resource in ORKG.

Default operation is read-only. Production update requires --apply, the exact
confirmation phrase, and a non-empty approval reference. The update preserves
the live Resource's classes, URI, observatory, organization, extraction method,
and visibility; only the label is changed.
"""
from __future__ import annotations

import argparse
import json
import sys

import orkg_publish_manifest_dataset as common

RESOURCE_ID = "R2000486"
CONCEPT_URI = "https://vocab.danielberanek.cz/dio-odi/#K6"
OLD_LABEL = "K6 Semantic Connectome"
NEW_LABEL = "Semantic Connectome"
CONFIRMATION_PHRASE = "APPLY-SEMANTIC-CONNECTOME-LABEL"
EXPECTED_CLASSES = None  # The live class set is read and preserved, not hard-coded.


class LabelUpdateError(common.SafeFailure):
    """Expected safe failure during the guarded Resource label update."""


def fetch_resource(token: str) -> dict:
    resource = common.get_json(
        f"{common.ORKG_BASE}/api/resources/{RESOURCE_ID}",
        headers=common.api_headers(token),
    )
    if resource.get("id") != RESOURCE_ID:
        raise LabelUpdateError("The live ORKG Resource ID did not match the approved target.")
    if resource.get("uri") != CONCEPT_URI:
        raise LabelUpdateError("The live Resource URI did not match the canonical #K6 concept URI.")
    if resource.get("label") not in (OLD_LABEL, NEW_LABEL):
        raise LabelUpdateError("The live Resource label is neither the expected old nor new label.")
    if not resource.get("modifiable"):
        raise LabelUpdateError("The live Resource is not marked modifiable.")
    for key in ("classes", "observatory_id", "organization_id", "extraction_method", "visibility"):
        if key not in resource:
            raise LabelUpdateError(f"The live Resource is missing required preservation field: {key}.")
    if not isinstance(resource["classes"], list):
        raise LabelUpdateError("The live Resource classes field has an unexpected shape.")
    return resource


def update_resource_label(token: str, before: dict) -> dict:
    payload = {
        "id": RESOURCE_ID,
        "label": NEW_LABEL,
        "classes": before["classes"],
        "uri": None,
        "observatory_id": before["observatory_id"],
        "organization_id": before["organization_id"],
        "extraction_method": before["extraction_method"],
        "visibility": before["visibility"],
    }
    status, _, body = common.request_bytes(
        f"{common.ORKG_BASE}/api/resources/{RESOURCE_ID}",
        method="PUT",
        headers=common.api_headers(token),
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )
    if status not in (200, 204):
        raise LabelUpdateError(f"ORKG Resource update failed with HTTP {status}.")
    after = fetch_resource(token)
    if after.get("label") != NEW_LABEL:
        raise LabelUpdateError("Read-back verification failed: the preferred label was not updated.")
    for key in ("id", "uri", "classes", "observatory_id", "organization_id", "extraction_method", "visibility"):
        if after.get(key) != before.get(key):
            raise LabelUpdateError(f"Read-back verification detected an unintended change to {key}.")
    return {
        "resource_id": RESOURCE_ID,
        "old_label": before["label"],
        "new_label": after["label"],
        "canonical_uri": after["uri"],
        "preserved_fields_verified": ["id", "uri", "classes", "observatory_id", "organization_id", "extraction_method", "visibility"],
        "verification": "VERIFIED",
    }


def run(*, apply: bool = False, confirmation: str = "", approval_reference: str = "") -> dict:
    if apply and (confirmation != CONFIRMATION_PHRASE or not approval_reference.strip()):
        raise LabelUpdateError("Production apply requires the exact confirmation phrase and a non-empty approval reference.")
    if not apply and (confirmation or approval_reference):
        raise LabelUpdateError("Confirmation and approval reference are accepted only with --apply.")

    token = common.obtain_token()
    user = common.get_json(f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token))
    if not user.get("id"):
        raise LabelUpdateError("Authenticated ORKG profile could not be verified.")
    before = fetch_resource(token)
    preview = {
        "mode": "production_apply" if apply else "read_only_dry_run",
        "resource_id": RESOURCE_ID,
        "canonical_uri": CONCEPT_URI,
        "current_label": before["label"],
        "target_label": NEW_LABEL,
        "label_change_required": before["label"] != NEW_LABEL,
        "preserved_fields": ["id", "uri", "classes", "observatory_id", "organization_id", "extraction_method", "visibility"],
        "production_writes_performed": False,
        "approval_reference": approval_reference if apply else None,
    }
    if not apply or before["label"] == NEW_LABEL:
        return preview
    result = update_resource_label(token, before)
    return {**preview, **result, "production_writes_performed": True, "approval_reference": approval_reference}


def main() -> int:
    parser = argparse.ArgumentParser(description="Preflight or rename the Semantic Connectome ORKG Resource.")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm", default="")
    parser.add_argument("--approval-reference", default="")
    args = parser.parse_args()
    try:
        print(json.dumps(run(apply=args.apply, confirmation=args.confirm, approval_reference=args.approval_reference), ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"SEMANTIC_CONNECTOME_LABEL_UPDATE: FAILED — {exc}", file=sys.stderr)
        if args.apply:
            print("IMPORTANT: The PUT may have succeeded despite a failed response or read-back. Inspect Resource R2000486 before retrying.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
