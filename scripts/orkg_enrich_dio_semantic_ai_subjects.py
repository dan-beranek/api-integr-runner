#!/usr/bin/env python3
"""Add evidence-scoped topical links for the DIO paper and its cited sources."""
from __future__ import annotations

import json
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    exact_object_ids,
    ensure_edge,
    get_all_statements,
)

PAPER = "R2000437"
MANIFEST = "R2000442"
CITES = "P121000"
CONTRIBUTION = "P31"
HAS_SUBJECT = "hasSubject"

EXPECTED_PAPER_CITES = 16
EXPECTED_PAPER_CONTRIBUTIONS = 5
EXPECTED_EXISTING_SUBJECTS = {
    "R2004566",  # Search Engine Optimization
    "R2004567",  # AI Optimization
    "R2000483",  # Digital Identity Optimization
    "R2000487",  # Entity
    "R2000488",  # Representation
    "R2000489",  # Interpretation
    "R2000492",  # Reconstruction
}

# These subject links are limited to topics explicitly represented by the
# paper's abstract, keywords, or directly cited literature.
TOPICS = {
    "knowledge_graph": {
        "id": "wikidata:Q33002955",
        "label": "knowledge graph",
        "class": "External",
    },
    "named_entity_recognition": {
        "id": "wikidata:Q403574",
        "label": "named-entity recognition",
        "class": "External",
    },
    "entity_resolution": {
        "id": "R124266",
        "label": "Entity Resolution",
        "class": "Problem",
    },
    "information_retrieval": {
        "id": "wikidata:Q816826",
        "label": "information retrieval",
        "class": "External",
    },
    "large_language_models": {
        "id": "wikidata:Q115305900",
        "label": "large language model",
        "class": "External",
    },
    "generative_engine_optimization": {
        "id": "R2004579",
        "label": "Generative Engine Optimization (GEO)",
        "class": "C139003",
    },
    "semantic_web": {
        "id": "wikidata:Q54837",
        "label": "Semantic Web",
        "class": "External",
    },
}

# Each statement has an explicit provenance rationale. No citation is created
# or removed; these are topical annotations over already represented works.
EDGES = [
    # DIO paper topic scope.
    (PAPER, "knowledge_graph"),
    (PAPER, "named_entity_recognition"),
    (PAPER, "entity_resolution"),
    (PAPER, "information_retrieval"),
    (PAPER, "large_language_models"),
    (PAPER, "generative_engine_optimization"),

    # Manifest intellectual-legacy domains explicitly include the Semantic Web
    # and LLMs; keep this association on the Manifest dataset.
    (MANIFEST, "semantic_web"),
    (MANIFEST, "large_language_models"),

    # Directly cited works, classified by the topic identified in their titles.
    ("R2005007", "knowledge_graph"),       # Hogan et al. (2021)
    ("R2005009", "knowledge_graph"),       # Noy et al. (2019)
    ("R2005011", "knowledge_graph"),       # Singhal (2012)
    ("R2005008", "named_entity_recognition"),  # Nadeau & Sekine (2007)
    ("R2005013", "large_language_models"),     # Zhao et al. (2023)
    ("R2005000", "generative_engine_optimization"),  # Aggarwal et al. (2024)
    ("R2005006", "information_retrieval"),     # Google Search Central (2024)
}

WORKS = {
    "R2005007": "Hogan et al. (2021) — Knowledge Graphs",
    "R2005009": "Noy et al. (2019) — Industry-Scale Knowledge Graphs: Lessons and Challenges",
    "R2005011": "Singhal (2012) — Introducing the Knowledge Graph: Things, Not Strings",
    "R2005008": "Nadeau & Sekine (2007) — A Survey of Named Entity Recognition and Classification",
    "R2005013": "Zhao et al. (2023) — A Survey of Large Language Models",
    "R2005000": "Aggarwal et al. (2024) — GEO: Generative Engine Optimization",
    "R2005006": "Google Search Central (2024) — How Google Search Works",
}

def main() -> int:
    write_started = False
    try:
        token = common.obtain_token()
        user = common.get_json(f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token))
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        common.verify_entity(
            token, "resources", PAPER,
            "Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search",
            expected_class="Paper",
        )
        common.verify_entity(
            token, "resources", MANIFEST,
            "Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition",
            expected_class="Dataset",
        )
        common.verify_entity(token, "predicates", HAS_SUBJECT, "has subject")

        for key, spec in TOPICS.items():
            common.verify_entity(
                token, "resources", spec["id"], spec["label"],
                expected_class=spec["class"],
            )

        for rid, label in WORKS.items():
            common.verify_entity(token, "resources", rid, label)

        paper_cites_before = exact_object_ids(get_all_statements(
            token, subject_id=PAPER, predicate_id=CITES
        ))
        paper_contributions_before = exact_object_ids(get_all_statements(
            token, subject_id=PAPER, predicate_id=CONTRIBUTION
        ))
        paper_subjects_before = exact_object_ids(get_all_statements(
            token, subject_id=PAPER, predicate_id=HAS_SUBJECT
        ))
        if len(paper_cites_before) != EXPECTED_PAPER_CITES:
            raise common.SafeFailure("Protected DIO Paper Cites set is not the expected 16.")
        if len(paper_contributions_before) != EXPECTED_PAPER_CONTRIBUTIONS:
            raise common.SafeFailure("Protected DIO Paper Contribution set is not the expected five.")
        if paper_subjects_before != EXPECTED_EXISTING_SUBJECTS:
            raise common.SafeFailure(
                "DIO Paper has an unexpected pre-existing subject set; "
                "manual reconciliation is required before topical enrichment."
            )

        # Confirm every source used for a topic edge is already formally cited
        # by the DIO paper. The Manifest is also explicitly cited.
        required_citations = set(WORKS) | {MANIFEST}
        missing_citations = required_citations - paper_cites_before
        if missing_citations:
            raise common.SafeFailure(
                "A topical source is not among the protected DIO Paper citations: "
                + ", ".join(sorted(missing_citations))
            )

        manifest_subjects_before = exact_object_ids(get_all_statements(
            token, subject_id=MANIFEST, predicate_id=HAS_SUBJECT
        ))
        source_subjects_before = {
            rid: exact_object_ids(get_all_statements(
                token, subject_id=rid, predicate_id=HAS_SUBJECT
            ))
            for rid in WORKS
        }

        write_started = True
        edge_results = []
        for subject_id, topic_key in EDGES:
            topic = TOPICS[topic_key]
            edge_results.append(ensure_edge(
                token,
                subject_id,
                HAS_SUBJECT,
                topic["id"],
                f"Add evidence-scoped has-subject classification: {subject_id} → {topic['label']}",
            ))

        # Read-back verification of all new/retained topic edges.
        expected_by_subject = {}
        for subject_id, topic_key in EDGES:
            expected_by_subject.setdefault(subject_id, set()).add(TOPICS[topic_key]["id"])

        verified_subject_sets = {}
        for subject_id, expected_ids in expected_by_subject.items():
            actual_ids = exact_object_ids(get_all_statements(
                token, subject_id=subject_id, predicate_id=HAS_SUBJECT
            ))
            if not expected_ids.issubset(actual_ids):
                raise common.SafeFailure(
                    f"Topical hasSubject edges failed read-back for {subject_id}."
                )
            verified_subject_sets[subject_id] = sorted(actual_ids)

        # Guardrails: preserve all existing paper subjects, citations and contributions.
        paper_cites_after = exact_object_ids(get_all_statements(
            token, subject_id=PAPER, predicate_id=CITES
        ))
        paper_contributions_after = exact_object_ids(get_all_statements(
            token, subject_id=PAPER, predicate_id=CONTRIBUTION
        ))
        paper_subjects_after = exact_object_ids(get_all_statements(
            token, subject_id=PAPER, predicate_id=HAS_SUBJECT
        ))
        if paper_cites_after != paper_cites_before:
            raise common.SafeFailure("DIO Paper Cites changed during topical enrichment.")
        if paper_contributions_after != paper_contributions_before:
            raise common.SafeFailure("DIO Paper Contributions changed during topical enrichment.")
        if not EXPECTED_EXISTING_SUBJECTS.issubset(paper_subjects_after):
            raise common.SafeFailure("An existing DIO Paper subject was lost.")
        if not manifest_subjects_before.issubset(verified_subject_sets.get(MANIFEST, manifest_subjects_before)):
            raise common.SafeFailure("An existing Manifest subject was lost.")
        for rid, before in source_subjects_before.items():
            if not before.issubset(verified_subject_sets.get(rid, before)):
                raise common.SafeFailure(f"An existing subject classification was lost for {rid}.")

        print("ORKG_DIO_SUBJECT_ENRICHMENT_RESULT: SUCCESS")
        print(json.dumps({
            "predicate": {"id": HAS_SUBJECT, "label": "has subject"},
            "new_or_reused_edges": edge_results,
            "topics": {k: v for k, v in TOPICS.items()},
            "paper_subjects_before": sorted(paper_subjects_before),
            "paper_subjects_after": sorted(paper_subjects_after),
            "paper_cites_unchanged": len(paper_cites_after),
            "paper_contributions_unchanged": len(paper_contributions_after),
            "manifest_subjects_after": sorted(verified_subject_sets.get(MANIFEST, [])),
            "source_subject_sets_after": {
                rid: sorted(verified_subject_sets.get(rid, [])) for rid in WORKS
            },
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_DIO_SUBJECT_ENRICHMENT_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(
            f"ORKG_DIO_SUBJECT_ENRICHMENT_RESULT: FAILED — unexpected {type(exc).__name__}; details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Add evidence-scoped hasSubject links for DIO/ODI semantic-infrastructure and AI branches.
