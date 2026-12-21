#!/usr/bin/env python3
"""Read-only monitor for the five approved Comparison v2 profile Contributions."""
from __future__ import annotations

import json
from pathlib import Path
import orkg_publish_manifest_dataset as common

ROOT = Path(__file__).resolve().parents[1]
CONTENTS = ROOT / "data/orkg-comparison-v2-contribution-contents-draft.json"
RESULTS = ROOT / "data/orkg-comparison-v2-execution-results.json"
PAPER_MEDIA = "application/vnd.orkg.paper.v2+json"

def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))

def main() -> int:
    token = common.obtain_token()
    contents = read_json(CONTENTS)
    results = read_json(RESULTS)
    rows = []
    for item in contents["profiles"]:
        profile = item["profile"]
        key = profile["key"]
        paper_id = profile.get("paper_id")
        if not paper_id:
            source_key = "geo_foundational_kdd_2024" if key == "GEO" else "aeo_field_study"
            paper_id = results.get("papers", {}).get(source_key, {}).get("paper_id")
        if not paper_id:
            rows.append({"profile": key, "status": "BLOCKED_NO_VERIFIED_PAPER_ID"})
            continue
        paper = common.get_json(
            f"{common.ORKG_BASE}/api/papers/{paper_id}",
            headers={"Authorization": f"Bearer {token}", "Accept": PAPER_MEDIA},
        )
        expected_label = profile["contribution_label"]
        matches = [
            contribution for contribution in (paper.get("contributions") or [])
            if isinstance(contribution, dict) and contribution.get("label") == expected_label
        ]
        rows.append({
            "profile": key,
            "paper_id": paper_id,
            "expected_contribution_label": expected_label,
            "status": "FOUND" if len(matches) == 1 else "MULTIPLE_MATCHES" if len(matches) > 1 else "NOT_FOUND",
            "contribution_ids": [item.get("id") for item in matches],
        })
    print(json.dumps({
        "status": "READ_ONLY_CONTRIBUTION_MONITOR_COMPLETE",
        "found_count": sum(1 for row in rows if row.get("status") == "FOUND"),
        "profile_count": len(rows),
        "rows": rows,
        "writes_performed": False,
    }, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (common.SafeFailure, KeyError, OSError, json.JSONDecodeError) as exc:
        print(f"CONTRIBUTION_MONITOR_STOPPED: {exc}", flush=True)
        raise SystemExit(1)
