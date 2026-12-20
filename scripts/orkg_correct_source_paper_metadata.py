#!/usr/bin/env python3
"""Correct the Zenodo DOI and canonical URL on ORKG Paper R2000437.

Preserves all existing DOI identifiers, authors, research fields, publication
metadata, and Contributions. The ResearchGate DOI remains an additional
identifier; the Zenodo DOI is added and the canonical publication URL is set
to the exact Zenodo record.
"""
from __future__ import annotations
import json
import sys
import time
import orkg_publish_manifest_dataset as common

PAPER_ID = "R2000437"
PAPER_TITLE = "Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search"
ZENODO_DOI = "10.5281/zenodo.23305929"
ZENODO_URL = "https://zenodo.org/records/23305929"
RG_DOI = "10.13140/RG.2.2.17127.41120"
MEDIA = "application/vnd.orkg.paper.v2+json"

def get_json_with_retry(url, *, headers):
    last_error = None
    for attempt in range(1, 4):
        try:
            return common.get_json(url, headers=headers)
        except common.SafeFailure as exc:
            last_error = exc
            if attempt < 3:
                time.sleep(5 * attempt)
    raise common.SafeFailure(f"ORKG GET failed after three attempts: {url.split('?')[0]}.") from last_error

def main():
    token = common.obtain_token()
    headers = {"Authorization": f"Bearer {token}", "Accept": MEDIA}
    paper = get_json_with_retry(f"{common.ORKG_BASE}/api/papers/{PAPER_ID}", headers=headers)
    if paper.get("id") != PAPER_ID or paper.get("title") != PAPER_TITLE:
        raise common.SafeFailure("Paper identity check failed; no update performed.")
    if paper.get("modifiable") is not True:
        raise common.SafeFailure("Paper is not modifiable; no update performed.")
    ids = paper.get("identifiers") or {}
    dois = ids.get("doi") or []
    if isinstance(dois, str):
        dois = [dois]
    if RG_DOI not in dois:
        raise common.SafeFailure("Expected ResearchGate DOI was not present; refusing to overwrite identifiers.")
    if ZENODO_DOI not in dois:
        dois.append(ZENODO_DOI)
    info = paper.get("publication_info") or {}
    if not isinstance(info, dict):
        raise common.SafeFailure("Unexpected publication_info shape.")
    updated_info = dict(info)
    venue = info.get("published_in")
    if isinstance(venue, dict):
        venue_label = venue.get("label")
        if not isinstance(venue_label, str) or not venue_label.strip():
            raise common.SafeFailure("Publication venue object has no usable label; no update performed.")
        updated_info["published_in"] = venue_label
    updated_info["url"] = ZENODO_URL
    payload = {"identifiers": {**ids, "doi": dois}, "publication_info": updated_info}
    print(json.dumps({"pre_update": {
        "id": PAPER_ID, "identifiers": ids, "publication_info": info,
        "proposed_identifiers": payload["identifiers"],
        "proposed_publication_info": updated_info,
        "contribution_ids": [c.get("id") for c in paper.get("contributions", []) if isinstance(c, dict)]
    }}, ensure_ascii=False))
    status, _, body = common.request_bytes(
        f"{common.ORKG_BASE}/api/papers/{PAPER_ID}",
        method="PUT", headers={
            "Authorization": f"Bearer {token}",
            "Accept": MEDIA,
            "Content-Type": f"{MEDIA};charset=UTF-8",
        }, data=json.dumps(payload, ensure_ascii=False).encode("utf-8")
    )
    if status not in (200, 204):
        body_text = body.decode("utf-8", errors="replace")[:1200]
        body_text = body_text.replace(token, "[redacted-token]")
        raise common.SafeFailure(f"Paper metadata update returned HTTP {status}; response: {body_text!r}")
    check = get_json_with_retry(f"{common.ORKG_BASE}/api/papers/{PAPER_ID}", headers=headers)
    final_ids = check.get("identifiers") or {}
    final_dois = final_ids.get("doi") or []
    if isinstance(final_dois, str):
        final_dois = [final_dois]
    final_url = (check.get("publication_info") or {}).get("url")
    if ZENODO_DOI not in final_dois or RG_DOI not in final_dois or final_url != ZENODO_URL:
        raise common.SafeFailure("Read-back verification failed after update.")
    if [c.get("id") for c in check.get("contributions", []) if isinstance(c, dict)] != [
        c.get("id") for c in paper.get("contributions", []) if isinstance(c, dict)
    ]:
        raise common.SafeFailure("Contribution list changed unexpectedly.")
    print(json.dumps({
        "status": "UPDATED_AND_VERIFIED", "paper_id": PAPER_ID,
        "identifiers": final_ids, "publication_info": check.get("publication_info"),
        "contributions_preserved": True
    }, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    try:
        main()
    except common.SafeFailure as exc:
        print(f"Paper metadata correction failed: {exc}")
        sys.exit(1)

# [ORKG_WRITE] Trigger the guarded metadata correction workflow.
