#!/usr/bin/env python3
"""Publish the historical anomaly concept and Reconstruction Failure Mode taxonomy."""
from __future__ import annotations
import json, sys
from urllib.parse import urlencode
import orkg_publish_manifest_dataset as common

ZENODO_RECORD_URL = "https://zenodo.org/api/records/23269323"
NOTE_TITLE = "From Entity Resolution Anomalies to Reconstruction Failure Modes: A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)"
NOTE_DOI = "10.5281/zenodo.23269323"
SSRN_DOI = "10.2139/ssrn.7590979"
RESEARCHGATE_DOI = "10.13140/RG.2.2.12094.65603"
FIGSHARE_DOI = "10.6084/m9.figshare.34327851"
AUTHOR_ID, AUTHOR_LABEL = "R2000438", "Daniel Beránek"
PAPER_CLASS_ID = "Paper"
RESEARCH_FIELDS = [("R278", "Information Science"), ("R141823", "Semantic Web")]
DOI_PREDICATE, URL_PREDICATE = "P26", "url"
AUTHOR_PREDICATE, FIELD_PREDICATE = "wikidata:P50", "P30"
MVDIO_TITLE = "Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity"
CRISIS_ID = "R2000463"
CRISIS_TITLE = "The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions"
VOCAB_NAMESPACE = "https://vocab.danielberanek.cz/dio-odi/#"
HISTORICAL_ANOMALY = "Entity Resolution Anomaly"
TAXONOMY = "Reconstruction Failure Mode"

# The taxonomy is deliberately non-exclusive and multi-level. Semantic Vulnerability
# and Semantic Robustness are related robustness properties, not failure-mode nodes.
BRANCHES = {
    "Referential Reconstruction Failure": [
        "Entity Substitution", "Merge Failure", "Split Failure", "Entity Omission"
    ],
    "Semantic Coherence Failure": ["Semantic Fragmentation"],
    "Temporal Reconstruction Failure": [
        "Temporal Discontinuity", "Temporal Misalignment"
    ],
    "Contextual Adequacy Failure": ["Contextual Displacement"],
}
ROBUSTNESS_CONCEPTS = ["Semantic Vulnerability", "Semantic Robustness"]
CONCEPT_LOCAL_IDS = {
    "Entity Resolution Anomaly": "EntityResolutionAnomaly",
    "Reconstruction Failure Mode": "ReconstructionFailureMode",
    "Referential Reconstruction Failure": "ReferentialReconstructionFailure",
    "Semantic Coherence Failure": "SemanticCoherenceFailure",
    "Temporal Reconstruction Failure": "TemporalReconstructionFailure",
    "Contextual Adequacy Failure": "ContextualAdequacyFailure",
    "Entity Substitution": "EntitySubstitution",
    "Merge Failure": "MergeFailure",
    "Split Failure": "SplitFailure",
    "Entity Omission": "EntityOmission",
    "Semantic Fragmentation": "SemanticFragmentation",
    "Temporal Discontinuity": "TemporalDiscontinuity",
    "Temporal Misalignment": "TemporalMisalignment",
    "Contextual Displacement": "ContextualDisplacement",
    "Identity Collapse": "IdentityCollapse",
    "Semantic Vulnerability": "SemanticVulnerability",
    "Semantic Robustness": "SemanticRobustness",
}
CONCEPT_URIS = {
    label: f"{VOCAB_NAMESPACE}{local_id}"
    for label, local_id in CONCEPT_LOCAL_IDS.items()
}
IDENTIFIERS = [NOTE_DOI, SSRN_DOI, RESEARCHGATE_DOI, FIGSHARE_DOI]

def get(url, headers=None):
    status, _, body = common.request_bytes(url, headers=headers)
    if status != 200:
        raise common.SafeFailure(f"GET failed with HTTP {status} for {url.split('?')[0]}.")
    return common.parse_json(body, "Remote API")

def predicate_by_label(token, label, *, allow_missing=False):
    q = urlencode({"q": label, "exact": "true", "page": 0, "size": 100})
    result = get(f"{common.ORKG_BASE}/api/predicates?{q}", common.api_headers(token))
    matches = [x for x in common.page_content(result, "ORKG predicate lookup")
               if x.get("label", "").casefold() == label.casefold()]
    if len(matches) > 1 or (not matches and not allow_missing):
        raise common.SafeFailure(
            f"Expected exactly one ORKG predicate named {label!r}; found {len(matches)}."
        )
    return matches[0]["id"] if matches else None


def create_predicate(token, label):
    """Create a custom ORKG predicate and verify its identity by read-back."""
    print(f"CREATE_PREDICATE: {label}")
    predicate_id = common.post_entity(
        token,
        "predicates",
        {"label": label},
        "P",
        f"Create ORKG predicate {label!r}",
    )
    common.verify_entity(token, "predicates", predicate_id, label)
    return predicate_id

def verify_zenodo():
    record = get(ZENODO_RECORD_URL, {"Accept": "application/json"})
    md = record.get("metadata") or {}
    if md.get("title") != NOTE_TITLE or record.get("doi") != NOTE_DOI:
        raise common.SafeFailure("Zenodo Taxonomic Note identity changed; refusing stale publication.")
    if not any(common.creator_matches_author(c) for c in (md.get("creators") or []) if isinstance(c, dict)):
        raise common.SafeFailure("Expected Taxonomic Note author was not found in Zenodo metadata.")
    return record

def exact_resource(token, label):
    matches = common.find_resources_by_exact_label(token, label)
    if len(matches) > 1:
        raise common.SafeFailure(f"Multiple exact ORKG resources exist for {label!r}.")
    return matches[0] if matches else None

def ensure_concept(token, label):
    if label not in CONCEPT_URIS:
        raise common.SafeFailure(f"No canonical Reference Vocabulary URI is configured for {label!r}.")
    return common.ensure_uri_resource(token, label, CONCEPT_URIS[label])

def preflight_concept(token, label):
    return common.resolve_uri_resource(token, label, CONCEPT_URIS[label])

def ensure_paper(token, title):
    existing = exact_resource(token, title)
    if existing:
        if PAPER_CLASS_ID not in (existing.get("classes") or []):
            raise common.SafeFailure(f"Existing resource {title!r} is not typed as Paper.")
        return existing["id"], False
    rid, made = common.ensure_resource(token, title, PAPER_CLASS_ID, "Paper")
    entity = common.get_json(f"{common.ORKG_BASE}/api/resources/{rid}", headers=common.api_headers(token))
    if entity.get("id") != rid or entity.get("label") != title or PAPER_CLASS_ID not in (entity.get("classes") or []):
        raise common.SafeFailure(f"Paper {title!r} failed identity read-back.")
    return rid, made

def main():
    write_started, note_id = False, None
    predicate_creation_started, predicate_created = False, False
    subcategory_id = None
    try:
        print("ORKG Reconstruction Failure Mode taxonomy — PRODUCTION")
        verify_zenodo()
        token = common.obtain_token()
        user = common.get_json(f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token))
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")
        common.verify_entity(token, "classes", PAPER_CLASS_ID, "Paper")
        common.verify_entity(token, "classes", common.CONCEPT_CLASS_ID, "concept")
        common.verify_entity(token, "resources", AUTHOR_ID, AUTHOR_LABEL, expected_class="Author")
        common.verify_entity(token, "resources", CRISIS_ID, CRISIS_TITLE, expected_class="Paper")
        for fid, label in RESEARCH_FIELDS:
            common.verify_entity(token, "resources", fid, label, expected_class="ResearchField")
        for pid, label in [(DOI_PREDICATE, "doi"), (URL_PREDICATE, "url"),
                           (AUTHOR_PREDICATE, "author"), (FIELD_PREDICATE, "research field")]:
            common.verify_entity(token, "predicates", pid, label)
        addresses_id = predicate_by_label(token, "addresses")
        # A custom, explicitly directional predicate is required for parent -> child
        # taxonomy edges. Do not silently substitute ambiguous "Sub-category" labels.
        subcategory_id = predicate_by_label(
            token, "has subcategory", allow_missing=True
        )
        labels = [HISTORICAL_ANOMALY, TAXONOMY, *BRANCHES.keys(),
                  *(leaf for leaves in BRANCHES.values() for leaf in leaves),
                  "Identity Collapse", *ROBUSTNESS_CONCEPTS]
        for label in labels:
            preflight_concept(token, label)
        note_matches = common.find_resources_by_exact_label(token, NOTE_TITLE)
        if len(note_matches) > 1 or (note_matches and PAPER_CLASS_ID not in (note_matches[0].get("classes") or [])):
            raise common.SafeFailure("Ambiguous existing Taxonomic Note Paper resource.")
        expected_note_ids = {x.get("id") for x in note_matches}
        for doi in IDENTIFIERS:
            linked = common.find_literals_by_exact_label(token, doi, "xsd:string")
            if len(linked) > 1:
                raise common.SafeFailure(f"Multiple exact DOI literals already exist for {doi}.")
            if linked:
                edges = common.get_statements(token, predicate_id=DOI_PREDICATE, object_id=linked[0]["id"])
                foreign = {(e.get("subject") or {}).get("id") for e in edges} - expected_note_ids
                if foreign:
                    raise common.SafeFailure(f"DOI {doi} is already linked to another ORKG resource.")

        if subcategory_id is None:
            # Predicate creation is the first production write when the exact
            # directional predicate is absent. POST is never automatically retried.
            write_started = True
            predicate_creation_started = True
            subcategory_id = create_predicate(token, "has subcategory")
            predicate_created = True
            predicate_creation_started = False

        write_started = True
        note_id, note_created = ensure_paper(token, NOTE_TITLE)
        concepts = {}
        created = []
        labels = [HISTORICAL_ANOMALY, TAXONOMY, *BRANCHES.keys(),
                  *(leaf for leaves in BRANCHES.values() for leaf in leaves),
                  "Identity Collapse", *ROBUSTNESS_CONCEPTS]
        for label in labels:
            rid, made = ensure_concept(token, label)
            concepts[label] = rid
            if made:
                created.append(label)

        statements = []
        for doi in IDENTIFIERS:
            lid, _ = common.ensure_literal(token, doi, "xsd:string")
            sid, _ = common.ensure_statement(token, note_id, DOI_PREDICATE, lid)
            statements.append((sid, note_id, DOI_PREDICATE, lid))
        url_lid, _ = common.ensure_literal(token, f"https://doi.org/{NOTE_DOI}", "xsd:anyURI")
        sid, _ = common.ensure_statement(token, note_id, URL_PREDICATE, url_lid)
        statements.append((sid, note_id, URL_PREDICATE, url_lid))
        sid, _ = common.ensure_statement(token, note_id, AUTHOR_PREDICATE, AUTHOR_ID)
        statements.append((sid, note_id, AUTHOR_PREDICATE, AUTHOR_ID))
        for fid, _ in RESEARCH_FIELDS:
            sid, _ = common.ensure_statement(token, note_id, FIELD_PREDICATE, fid)
            statements.append((sid, note_id, FIELD_PREDICATE, fid))

        # Historical Entity Resolution Anomaly is retained as a distinct concept,
        # not used as a parent category. Crisis and the Taxonomic Note address it.
        for subject in [CRISIS_ID, note_id]:
            sid, _ = common.ensure_statement(token, subject, addresses_id, concepts[HISTORICAL_ANOMALY])
            statements.append((sid, subject, addresses_id, concepts[HISTORICAL_ANOMALY]))

        # Identity Collapse remains a phenomenon-level concept outside the failure hierarchy.
        for subject in [CRISIS_ID, note_id]:
            sid, _ = common.ensure_statement(token, subject, addresses_id, concepts["Identity Collapse"])
            statements.append((sid, subject, addresses_id, concepts["Identity Collapse"]))

        # The Taxonomic Note explicitly addresses the later formal taxonomy.
        sid, _ = common.ensure_statement(token, note_id, addresses_id, concepts[TAXONOMY])
        statements.append((sid, note_id, addresses_id, concepts[TAXONOMY]))

        # Robustness properties are addressed, but are not descendants of the failure taxonomy.

        # Parent -> child direction follows the ORKG predicate label "has subcategory".
        for parent, children in [(TAXONOMY, list(BRANCHES.keys())), *BRANCHES.items()]:
            for child in children:
                sid, _ = common.ensure_statement(token, concepts[parent], subcategory_id, concepts[child])
                statements.append((sid, concepts[parent], subcategory_id, concepts[child]))

        # These are robustness properties, not members of the failure-mode hierarchy.
        for label in ROBUSTNESS_CONCEPTS:
            sid, _ = common.ensure_statement(token, note_id, addresses_id, concepts[label])
            statements.append((sid, note_id, addresses_id, concepts[label]))

        for sid, subject, pred, obj in statements:
            common.verify_statement(token, sid, subject, pred, obj)

        print("PUBLICATION_RESULT: SUCCESS")
        print(json.dumps({
            "taxonomic_note_id": note_id,
            "taxonomic_note_url": f"{common.ORKG_BASE}/resource/{note_id}",
            "created_concepts": created,
            "historical_entity_resolution_anomaly": {
                "resource_id": concepts[HISTORICAL_ANOMALY],
                "addressed_by": [CRISIS_ID, note_id],
                "used_as_taxonomic_parent": False
            },
            "identity_collapse": {
                "resource_id": concepts["Identity Collapse"],
                "addressed_by": [CRISIS_ID, note_id],
                "outside_failure_hierarchy": True
            },
            "taxonomy": {
                "resource_id": concepts[TAXONOMY],
                "predicate": "has subcategory",
                "predicate_id": subcategory_id,
                "predicate_created_in_this_run": predicate_created,
                "branches": {branch: {"resource_id": concepts[branch], "leaves": [
                    {"label": leaf, "resource_id": concepts[leaf]} for leaf in leaves
                ]} for branch, leaves in BRANCHES.items()}
            },
            "robustness_properties_outside_taxonomy": {
                label: concepts[label] for label in ROBUSTNESS_CONCEPTS
            },
            "mvdio_citations_to_later_note": 0,
            "verified_statement_count": len(statements),
            "paper_created_in_this_run": note_created,
            "verification": "VERIFIED"
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"PUBLICATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            warning = (
                f"IMPORTANT: Writes may have been attempted; Taxonomic Note resource ID: "
                f"{note_id or 'unknown'}."
            )
            if predicate_creation_started:
                warning += (
                    " Creation of the ORKG predicate 'has subcategory' may have succeeded; "
                    "check ORKG predicates before retry."
                )
            elif predicate_created:
                warning += f" ORKG predicate 'has subcategory' was created as {subcategory_id}."
            warning += " Check ORKG before retry."
            print(warning, file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"PUBLICATION_RESULT: FAILED — unexpected {type(exc).__name__}; sensitive details omitted.", file=sys.stderr)
        if write_started:
            warning = (
                f"IMPORTANT: Writes may have been attempted; Taxonomic Note resource ID: "
                f"{note_id or 'unknown'}."
            )
            if predicate_creation_started:
                warning += (
                    " Creation of the ORKG predicate 'has subcategory' may have succeeded; "
                    "check ORKG predicates before retry."
                )
            elif predicate_created:
                warning += f" ORKG predicate 'has subcategory' was created as {subcategory_id}."
            warning += " Check ORKG before retry."
            print(warning, file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
