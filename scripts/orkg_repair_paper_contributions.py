#!/usr/bin/env python3
"""Add evidence-grounded ORKG Contributions to existing DIO/ODI Papers.

This is a manual-only repair publisher. It preserves Paper IDs and metadata,
creates each Contribution atomically through the ORKG Paper Contribution API,
and stops rather than retrying an ambiguous write.
"""
from __future__ import annotations

import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

PAPER_MEDIA_TYPE = "application/vnd.orkg.paper.v2+json"
CONTRIBUTION_MEDIA_TYPE = "application/vnd.orkg.contribution.v2+json"
PAPER_CLASS_ID = "Paper"
CONTRIBUTION_CLASS_ID = "Contribution"
PROBLEM_CLASS_ID = "Problem"
DESCRIPTION_PREDICATE_ID = "P14"
RESEARCH_PROBLEM_PREDICATE_ID = "P32"

TARGETS = [
    {
        "paper_id": "R2000482",
        "title": (
            "Minimum Viable Digital Identity Optimization (DIO): From Adversarial "
            "Reduction to the Semantic Field Dynamics of Digital Identity"
        ),
        "contribution_label": "MVDIO: Adversarial Reduction and Semantic Field Dynamics",
        "description": (
            "Presents Minimum Viable Digital Identity Optimization (MVDIO) as a "
            "coarse-grained analytical model developed through adversarial reduction "
            "of Digital Identity Optimization. It distinguishes the reconstruction "
            "mechanism, the optimizable identity problem, and deliberate DIO "
            "intervention. Its minimal analytical distinction concerns a referentially "
            "continuous entity, a distributed digital representational state, and "
            "identity reconstruction by a human or machine observer. The paper "
            "clarifies boundaries and constraints for identity-preserving "
            "reconstruction and outlines conditions for empirical operationalization "
            "and falsification. The K6 dimensions are treated as a candidate model "
            "of synchronous configuration and diachronic dynamics, not as a validated "
            "causal pipeline."
        ),
        "problem": (
            "How can identity reconstruction mechanisms, optimizable identity "
            "problems, and deliberate identity-optimization interventions be "
            "analytically distinguished in heterogeneous digital environments "
            "while preserving referential continuity?"
        ),
    },
    {
        "paper_id": "R2000463",
        "title": (
            "The Crisis of Entity Resolution in Heterogeneous AI Environments: "
            "Data, Financial, and Semantic Dimensions"
        ),
        "contribution_label": (
            "Entity Resolution Crisis in Heterogeneous AI Environments"
        ),
        "description": (
            "Examines entity resolution failures across data, financial, and semantic "
            "dimensions in heterogeneous AI environments. It identifies four "
            "interconnected anomalies: identity collapse under name ambiguity or "
            "popularity bias, semantic fragmentation across silos, temporal "
            "discontinuity when entities change while indexes remain static, and "
            "semantic vulnerability under incomplete, conflicting, or manipulated "
            "context. In retrieval-augmented generation and agentic systems, these "
            "failures can propagate from indexing and retrieval through generation "
            "to subsequent tool calls and apparent verification. DIO/ODI is proposed "
            "as a testable integrity hypothesis, not as an empirically validated "
            "technical solution."
        ),
        "problem": (
            "How can entities be identified and reconstructed reliably across "
            "heterogeneous data sources, financial contexts, languages, time, and "
            "semantic environments when ambiguity, siloed representations, temporal "
            "change, and incomplete or conflicting context can distort identity?"
        ),
    },
    {
        "paper_id": "R2000524",
        "title": (
            "From Entity Resolution Anomalies to Reconstruction Failure Modes: "
            "A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)"
        ),
        "contribution_label": "Reconstruction Failure Modes Taxonomy: Diagnostic Refinement",
        "description": (
            "Refines the vocabulary of Entity Resolution Anomalies into a non-exclusive, "
            "multi-level diagnostic taxonomy of Reconstruction Failure Modes. It "
            "distinguishes four analytical domains: Referential Reconstruction Failures, "
            "Semantic Coherence Failures, Temporal Reconstruction Failures, and "
            "Contextual Adequacy Failures. It places Entity Substitution, Merge Failure, "
            "Split Failure, and Entity Omission under referential failures; Semantic "
            "Fragmentation under semantic coherence failures; Temporal Discontinuity "
            "and Temporal Misalignment under temporal reconstruction failures; and "
            "Contextual Displacement under contextual adequacy failures. Identity "
            "Collapse remains a phenomenon-level concept rather than a branch of the "
            "failure taxonomy. Semantic Vulnerability is not treated as a realized "
            "failure but as a robustness-related property, with Semantic Robustness "
            "as its direct conceptual counterpart. The taxonomy increases diagnostic "
            "resolution and distinguishes realized reconstruction failures from "
            "susceptibility to destabilization, without retroactively replacing the "
            "earlier anomaly vocabulary."
        ),
        "problem": (
            "How can entity-resolution anomalies be organized into a non-exclusive, "
            "multi-level diagnostic taxonomy of referential, semantic, temporal, and "
            "contextual reconstruction failures while distinguishing realized "
            "failures from susceptibility to destabilization?"
        ),
    },
]


def get_paper(token: str, paper_id: str, expected_title: str, target: dict) -> dict:
    """Fetch the native Paper representation, including its contribution list."""
    query = urlencode({"title": expected_title, "exact": "true", "page": 0, "size": 100})
    result = common.get_json(
        f"{common.ORKG_BASE}/api/papers?{query}",
        headers={"Authorization": f"Bearer {token}", "Accept": PAPER_MEDIA_TYPE},
    )
    papers = common.page_content(result, "ORKG Paper lookup")
    matches = [paper for paper in papers if paper.get("id") == paper_id]
    if len(matches) != 1:
        raise common.SafeFailure(
            f"Expected exactly one Paper {paper_id} with the approved title; "
            f"found {len(matches)}."
        )
    paper = matches[0]
    if paper.get("title") != expected_title:
        raise common.SafeFailure(f"ORKG Paper {paper_id} title mismatch.")
    if paper.get("modifiable") is False:
        raise common.SafeFailure(f"ORKG Paper {paper_id} is not modifiable.")
    if paper.get("visibility") not in {"UNLISTED", "DEFAULT"}:
        raise common.SafeFailure(
            f"ORKG Paper {paper_id} returned an unsupported visibility state; refusing repair."
        )
    contributions = paper.get("contributions") or []
    if not isinstance(contributions, list):
        raise common.SafeFailure(f"ORKG Paper {paper_id} returned an invalid contribution list.")
    if contributions:
        if (
            len(contributions) != 1
            or not isinstance(contributions[0], dict)
            or contributions[0].get("label") != target["contribution_label"]
            or not contributions[0].get("id")
        ):
            raise common.SafeFailure(
                f"ORKG Paper {paper_id} has an unexpected contribution list; "
                "refusing to create or modify anything."
            )
    return paper


def create_contribution(token: str, target: dict) -> str:
    paper_id = target["paper_id"]
    description = target["description"]
    problem = target["problem"]
    payload = {
        "literals": {
            "#contribution_description": {
                "label": description,
                "data_type": "xsd:string",
            }
        },
        "resources": {
            "#research_problem": {
                "label": problem,
                "classes": [PROBLEM_CLASS_ID],
            }
        },
        "contribution": {
            "label": target["contribution_label"],
            "classes": [CONTRIBUTION_CLASS_ID],
            "statements": {
                DESCRIPTION_PREDICATE_ID: [{"id": "#contribution_description"}],
                RESEARCH_PROBLEM_PREDICATE_ID: [{"id": "#research_problem"}],
            },
        },
    }
    status, headers, body = common.request_bytes(
        f"{common.ORKG_BASE}/api/papers/{paper_id}/contributions",
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": CONTRIBUTION_MEDIA_TYPE,
            "Content-Type": f"{CONTRIBUTION_MEDIA_TYPE};charset=UTF-8",
        },
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )
    if status != 201:
        # A non-201 response is never retried. A transport-level ambiguity is
        # handled separately by the shared request helper's SafeFailure.
        message = body.decode("utf-8", errors="replace")[:500]
        raise common.SafeFailure(
            f"Contribution creation for {paper_id} returned HTTP {status}: {message}"
        )
    contribution_id = common.extract_created_id(
        headers, body, "R", "ORKG Contribution creation"
    )
    return contribution_id


def verify_contribution(token: str, paper_id: str, target: dict, contribution_id: str) -> dict:
    contribution = common.verify_entity(
        token,
        "resources",
        contribution_id,
        target["contribution_label"],
        expected_class=CONTRIBUTION_CLASS_ID,
    )
    statements = common.get_statements(token, subject_id=contribution_id)
    expected = {
        DESCRIPTION_PREDICATE_ID: target["description"],
        RESEARCH_PROBLEM_PREDICATE_ID: target["problem"],
    }
    observed = {}
    for statement in statements:
        predicate_id = (statement.get("predicate") or {}).get("id")
        obj = statement.get("object") or {}
        if predicate_id in expected:
            observed.setdefault(predicate_id, []).append(obj)
    if set(observed) != set(expected) or any(len(v) != 1 for v in observed.values()):
        raise common.SafeFailure(
            f"Contribution {contribution_id} did not return exactly the two expected statements."
        )

    description_object = observed[DESCRIPTION_PREDICATE_ID][0]
    problem_object = observed[RESEARCH_PROBLEM_PREDICATE_ID][0]
    description_id = description_object.get("id")
    problem_id = problem_object.get("id")
    if not description_id or not problem_id:
        raise common.SafeFailure(f"Contribution {contribution_id} has an incomplete statement object.")

    description_literal = common.get_json(
        f"{common.ORKG_BASE}/api/literals/{description_id}",
        headers=common.api_headers(token),
    )
    problem_resource = common.verify_entity(
        token,
        "resources",
        problem_id,
        target["problem"],
        expected_class=PROBLEM_CLASS_ID,
    )
    if (
        description_literal.get("label") != target["description"]
        or description_literal.get("datatype") != "xsd:string"
    ):
        raise common.SafeFailure(
            f"Contribution {contribution_id} description literal failed read-back."
        )

    # Confirm the contribution is now attached to the original Paper.
    paper_query = urlencode({
        "title": target["title"],
        "exact": "true",
        "page": 0,
        "size": 100,
    })
    result = common.get_json(
        f"{common.ORKG_BASE}/api/papers?{paper_query}",
        headers={"Authorization": f"Bearer {token}", "Accept": PAPER_MEDIA_TYPE},
    )
    papers = [
        item for item in common.page_content(result, "ORKG Paper verification")
        if item.get("id") == paper_id
    ]
    if len(papers) != 1:
        raise common.SafeFailure(f"Paper {paper_id} could not be re-read after contribution creation.")
    contribution_ids = {
        item.get("id") for item in (papers[0].get("contributions") or [])
        if isinstance(item, dict)
    }
    if contribution_id not in contribution_ids:
        raise common.SafeFailure(
            f"Contribution {contribution_id} is not attached to Paper {paper_id} on read-back."
        )

    return {
        "paper_id": paper_id,
        "contribution_id": contribution_id,
        "contribution_label": contribution.get("label"),
        "description_literal_id": description_id,
        "problem_resource_id": problem_resource.get("id"),
        "verified_statement_count": 2,
    }


def main() -> int:
    write_started = False
    created = []
    try:
        print("ORKG Paper Contribution repair — MANUAL PRODUCTION WORKFLOW")
        token = common.obtain_token()
        user = common.get_json(
            f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token)
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        for entity_id, label in [
            (PAPER_CLASS_ID, "Paper"),
            (CONTRIBUTION_CLASS_ID, "Contribution"),
            (PROBLEM_CLASS_ID, "Problem"),
        ]:
            common.verify_entity(token, "classes", entity_id, label)
        common.verify_entity(
            token, "predicates", DESCRIPTION_PREDICATE_ID, "description"
        )
        common.verify_entity(
            token, "predicates", RESEARCH_PROBLEM_PREDICATE_ID, "research problem"
        )

        # Complete all identity and state checks before the first production write.
        paper_states = {}
        for target in TARGETS:
            common.verify_entity(
                token, "resources", target["paper_id"], target["title"],
                expected_class=PAPER_CLASS_ID,
            )
            paper_states[target["paper_id"]] = get_paper(
                token, target["paper_id"], target["title"], target
            )

        # A previous interrupted run may have created a Contribution before its
        # Paper read-back failed. Verify every such existing Contribution before
        # making any further production write; never create a duplicate.
        verified_ids = []
        for target in TARGETS:
            contributions = paper_states[target["paper_id"]].get("contributions") or []
            if contributions:
                contribution_id = contributions[0]["id"]
                print(f"VERIFY_EXISTING_CONTRIBUTION: {target['paper_id']} {contribution_id}")
                result = verify_contribution(
                    token, target["paper_id"], target, contribution_id
                )
                verified_ids.append(contribution_id)
                print("CONTRIBUTION_VERIFIED: " + json.dumps(result, ensure_ascii=False))

        skipped_papers = []
        for target in TARGETS:
            paper_id = target["paper_id"]
            contributions = paper_states[paper_id].get("contributions") or []
            if contributions:
                continue
            visibility = paper_states[paper_id].get("visibility")
            if visibility == "DEFAULT":
                skipped_papers.append(paper_id)
                print(f"SKIP_ALREADY_LISTED_WITHOUT_CONTRIBUTION: {paper_id}")
                continue
            if visibility != "UNLISTED":
                raise common.SafeFailure(
                    f"ORKG Paper {paper_id} cannot be safely repaired from visibility={visibility!r}."
                )
            write_started = True
            print(f"CREATE_CONTRIBUTION: {paper_id}")
            contribution_id = create_contribution(token, target)
            created.append(contribution_id)
            result = verify_contribution(
                token, paper_id, target, contribution_id
            )
            verified_ids.append(contribution_id)
            print("CONTRIBUTION_VERIFIED: " + json.dumps(result, ensure_ascii=False))

        print("REPAIR_RESULT: SUCCESS")
        print(json.dumps({
            "target_papers": [target["paper_id"] for target in TARGETS],
            "contribution_ids": verified_ids,
            "created_count": len(created),
            "verified_contribution_count": len(verified_ids),
            "skipped_already_listed_without_contribution": skipped_papers,
            "verification": "VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"REPAIR_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(
                "IMPORTANT: A production write may have been attempted. "
                f"Contribution IDs confirmed so far: {created or 'none'}. "
                "Do not rerun until the ORKG Paper contribution lists have been checked.",
                file=sys.stderr,
            )
        return 1
    except Exception as exc:
        print(
            f"REPAIR_RESULT: FAILED — unexpected {type(exc).__name__}; "
            "sensitive details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print(
                "IMPORTANT: A production write may have been attempted. "
                f"Contribution IDs confirmed so far: {created or 'none'}. "
                "Check ORKG before any retry.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
