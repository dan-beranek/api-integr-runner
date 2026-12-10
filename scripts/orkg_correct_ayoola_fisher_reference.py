"""Correct the verified legacy label of ORKG bibliography resource R2000464."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import orkg_publish_manifest_dataset as common  # noqa: E402

RESOURCE_ID = "R2000464"
RESOURCE_URI = "https://www.amazon.science/blog/improving-entity-linking-between-texts-and-knowledge-bases"
OLD_LABEL = 'Ayoala & Fisher (2022) — Improving "entity linking" between texts and knowledge bases'
NEW_LABEL = "Ayoola & Fisher (2022) — Improving entity linking between texts and knowledge bases"


def main() -> None:
    token = common.obtain_token()
    url = f"{common.ORKG_BASE}/api/resources/{RESOURCE_ID}"
    headers = common.api_headers(token)
    current = common.get_json(url, headers=headers)

    if current.get("id") != RESOURCE_ID or current.get("uri") != RESOURCE_URI:
        raise common.SafeFailure(
            "R2000464 identity preflight failed: ID or canonical URI differs."
        )

    label = current.get("label")
    if label == NEW_LABEL:
        print("RESOURCE_LABEL_ALREADY_CORRECT: R2000464")
        print("RESOURCE_LABEL_RESULT: SUCCESS")
        return
    if label != OLD_LABEL:
        raise common.SafeFailure(
            f"R2000464 has an unexpected label {label!r}; refusing to overwrite it."
        )

    # Update only the label. Preserve URI, classes, visibility, and all other metadata.
    status, _, body = common.request_bytes(
        url,
        method="PUT",
        headers=headers,
        data=json.dumps({"label": NEW_LABEL}).encode("utf-8"),
    )
    if status not in {200, 204}:
        raise common.SafeFailure(
            f"ORKG resource label update failed with HTTP {status}."
        )

    verified = common.get_json(url, headers=headers)
    if (
        verified.get("id") != RESOURCE_ID
        or verified.get("uri") != RESOURCE_URI
        or verified.get("label") != NEW_LABEL
    ):
        raise common.SafeFailure("R2000464 label correction failed read-back verification.")

    print("RESOURCE_ID: R2000464")
    print("RESOURCE_URI_PRESERVED: VERIFIED")
    print("RESOURCE_LABEL_RESULT: SUCCESS")
    print("RESOURCE_LABEL_VERIFICATION: VERIFIED")


if __name__ == "__main__":
    try:
        main()
    except common.SafeFailure as exc:
        print(f"RESOURCE_LABEL_RESULT: FAILED — {exc}")
        raise SystemExit(1)
