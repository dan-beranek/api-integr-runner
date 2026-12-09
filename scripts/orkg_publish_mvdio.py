#!/usr/bin/env python3
"""Publish MVDIO and its verified ORKG reference/concept graph."""
from __future__ import annotations
import json, sys
from urllib.parse import urlencode
import orkg_publish_manifest_dataset as common

ZENODO_RECORD_URL = "https://zenodo.org/api/records/23226205"
TITLE = "Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity"
CONCEPT_DOI = "10.5281/zenodo.23226205"
SSRN_DOI = "10.2139/ssrn.7582778"
RESEARCHGATE_DOI = "10.13140/RG.2.2.10967.43682"
FIGSHARE_DOI = "10.6084/m9.figshare.34231965"
PUBLICATION_DATE = "2026-10-08"
AUTHOR_ID, AUTHOR_LABEL = "R2000438", "Daniel Beránek"
MANIFEST_ID = "R2000442"
MANIFEST_TITLE = "Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition"
CRISIS_ID = "R2000463"
CRISIS_TITLE = "The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions"
PAPER_CLASS_ID = "Paper"
RESEARCH_FIELDS = [("R278", "Information Science"), ("R141823", "Semantic Web")]
DOI_PREDICATE, URL_PREDICATE = "P26", "url"
AUTHOR_PREDICATE, DATE_PREDICATE = "wikidata:P50", "wikidata:P577"
FIELD_PREDICATE, BASED_ON_PREDICATE = "P30", "wikidata:P144"
IDENTITY_COLLAPSE = "Identity Collapse"
VOCAB_NAMESPACE = "https://vocab.danielberanek.cz/dio-odi/#"

# Concepts substantively addressed by MVDIO and already defined in Reference Vocabulary v0.2.2.
# Vocabulary URI, not label, is the concept identity.
MVDIO_CONCEPTS = [
    ("Digital Identity Optimization", "DIO"),
    ("Minimum Viable Digital Identity Optimization", "MVDIO"),
    ("Semantic Field", "SemanticField"),
    ("K6 Semantic Connectome", "K6"),
    ("Entity", "EntityDimension"),
    ("Representation", "RepresentationDimension"),
    ("Interpretation", "InterpretationDimension"),
    ("Trust", "TrustDimension"),
    ("Relationship", "RelationshipDimension"),
    ("Reconstruction", "ReconstructionDimension"),
    ("Referential Continuity", "ReferentialContinuity"),
    ("Distributed Digital Representational State", "DistributedRepresentationalState"),
    ("Observer", "Observer"),
    ("Observation Domain", "ObservationDomain"),
    ("Reconstruction Mechanism", "ReconstructionMechanism"),
    ("DIO Problem", "DIOProblem"),
    ("DIO Intervention", "DIOIntervention"),
    ("Identity-Preserving Constraint", "IdentityPreservingConstraint"),
    ("Identity-Preserving Constraints", "IdentityPreservingConstraints"),
    ("Essential Vector", "EssentialVector"),
    ("Identity-Preserving Variation", "IdentityPreservingVariation"),
    ("Merge Failure", "MergeFailure"),
    ("Split Failure", "SplitFailure"),
    ("Semantic Fragmentation", "SemanticFragmentation"),
    ("Temporal Discontinuity", "TemporalDiscontinuity"),
    ("Temporal Misalignment", "TemporalMisalignment"),
    ("Contextual Displacement", "ContextualDisplacement"),
    ("Identity Collapse", "IdentityCollapse"),
    ("Semantic Vulnerability", "SemanticVulnerability"),
    ("Reconstruction Capture", "ReconstructionCapture"),
]
CONCEPT_URIS = {label: VOCAB_NAMESPACE + local_id for label, local_id in MVDIO_CONCEPTS}

# Exactly the twelve entries in the published References section.
REFERENCES = [
    {"label": MANIFEST_TITLE, "uri": "https://doi.org/10.5281/zenodo.21610934", "existing_id": MANIFEST_ID},
    {"label": "Beránek (2026) — Manifesto of Digital Identity Optimization (DIO) and the Ontology of Digital Identity (ODI)", "uri": "https://danielberanek.cz/manifesto-of-digital-identity-optimization-dio-and-ontology-of-digital-identity-odi/"},
    {"label": "Christophides et al. (2020) — An Overview of End-to-End Entity Resolution for Big Data", "uri": "https://doi.org/10.1145/3418896"},
    {"label": "Gioia, Schultz & Corley (2000) — Organizational Identity, Image, and Adaptive Instability", "uri": "https://doi.org/10.5465/amr.2000.2791603"},
    {"label": "Google Search Central (2026) — Creating Helpful, Reliable, People-First Content", "uri": "https://developers.google.com/search/docs/fundamentals/creating-helpful-content"},
    {"label": "Haggerty & Ericson (2000) — The Surveillant Assemblage", "uri": "https://doi.org/10.1080/00071310020015280"},
    {"label": "ISO/IEC (2025) — ISO/IEC 24760-1:2025: Information security, cybersecurity and privacy protection — A framework for identity management — Part 1: Core concepts and terminology", "uri": "https://www.iso.org/standard/24760-1"},
    {"label": "Labrecque, Markos & Milne (2011) — Online Personal Branding: Processes, Challenges, and Implications", "uri": "https://doi.org/10.1016/j.intmar.2010.09.002"},
    {"label": "Lee & See (2004) — Trust in Automation: Designing for Appropriate Reliance", "uri": "https://doi.org/10.1518/hfes.46.1.50_30392"},
    {"label": "Talburt & Zhou (2015) — Entity Information Life Cycle for Big Data", "uri": "https://doi.org/10.1016/C2013-0-18748-X"},
    {"label": "Weick, Sutcliffe & Obstfeld (2005) — Organizing and the Process of Sensemaking", "uri": "https://doi.org/10.1287/orsc.1050.0133"},
    {"label": "Whetten & Mackey (2002) — A Social Actor Conception of Organizational Identity and Its Implications for the Study of Organizational Reputation", "uri": "https://doi.org/10.1177/0007650302238775"},
]

def get(url, headers=None):
    status, _, body = common.request_bytes(url, headers=headers)
    if status != 200:
        raise common.SafeFailure(f"GET failed with HTTP {status} for {url.split('?')[0]}.")
    return common.parse_json(body, "Remote API")

def predicate_by_label(token, label):
    q = urlencode({"q": label, "exact": "true", "page": 0, "size": 100})
    result = get(f"{common.ORKG_BASE}/api/predicates?{q}", common.api_headers(token))
    matches = [x for x in common.page_content(result, "ORKG predicate lookup") if x.get("label", "").casefold() == label.casefold()]
    if len(matches) != 1:
        raise common.SafeFailure(f"Expected exactly one ORKG predicate named {label!r}; found {len(matches)}.")
    return matches[0]["id"]

def verify_zenodo():
    record = get(ZENODO_RECORD_URL, {"Accept": "application/json"})
    md = record.get("metadata") or {}
    if md.get("title") != TITLE:
        raise common.SafeFailure("Zenodo title did not match the approved MVDIO record.")
    if record.get("doi") != CONCEPT_DOI:
        raise common.SafeFailure("Zenodo DOI changed; refusing stale publication.")
    if md.get("publication_date") != PUBLICATION_DATE:
        raise common.SafeFailure("Zenodo publication date changed.")
    if (md.get("resource_type") or {}).get("type") != "publication":
        raise common.SafeFailure("Zenodo record is no longer typed as a publication.")
    if not any(common.creator_matches_author(c) for c in (md.get("creators") or []) if isinstance(c, dict)):
        raise common.SafeFailure("Expected author was not found in Zenodo creator metadata.")
    related = md.get("related_identifiers") or []
    expected = {
        ("10.5281/zenodo.21610934", "isderivedfrom"),
        ("10.2139/ssrn.7582778", "isidenticalto"),
        ("10.13140/RG.2.2.10967.43682", "isidenticalto"),
        ("10.6084/m9.figshare.34231965", "isidenticalto"),
    }
    normalize_relation = lambda value: "".join(ch for ch in str(value).casefold() if ch.isalnum())
    observed = {(x.get("identifier"), normalize_relation(x.get("relation"))) for x in related if isinstance(x, dict)}
    if not expected.issubset(observed):
        raise common.SafeFailure("Zenodo related-identifier metadata no longer matches the approved Manifest derivation and three identical copies.")
    return record

def ensure_uri_resource(token, ref):
    if ref.get("existing_id"):
        entity = common.verify_entity(token, "resources", ref["existing_id"], ref["label"])
        if entity.get("uri") not in (None, ref["uri"]):
            raise common.SafeFailure(f"Existing corpus resource URI mismatch for {ref['label']!r}.")
        return ref["existing_id"], False
    matches = common.find_resources_by_exact_label(token, ref["label"])
    if len(matches) > 1:
        raise common.SafeFailure(f"Multiple exact ORKG resources match reference {ref['label']!r}.")
    if matches:
        item = matches[0]
        if item.get("uri") != ref["uri"]:
            raise common.SafeFailure(f"Existing reference resource URI mismatch for {ref['label']!r}.")
        return item["id"], False
    rid = common.post_entity(token, "resources", {"label": ref["label"], "uri": ref["uri"]}, "R", "ORKG reference resource creation")
    entity = common.get_json(f"{common.ORKG_BASE}/api/resources/{rid}", headers=common.api_headers(token))
    if entity.get("id") != rid or entity.get("label") != ref["label"] or entity.get("uri") != ref["uri"]:
        raise common.SafeFailure(f"New reference resource {rid} failed identity read-back.")
    return rid, True

def preflight_reference(token, ref):
    if ref.get("existing_id"):
        entity = common.verify_entity(token, "resources", ref["existing_id"], ref["label"])
        if entity.get("uri") not in (None, ref["uri"]):
            raise common.SafeFailure(f"Existing corpus resource URI mismatch for {ref['label']!r}.")
        return
    matches = common.find_resources_by_exact_label(token, ref["label"])
    if len(matches) > 1 or (matches and matches[0].get("uri") != ref["uri"]):
        raise common.SafeFailure(f"Ambiguous or conflicting reference identity: {ref['label']!r}.")

def main():
    write_started, paper_id = False, None
    try:
        print("ORKG MVDIO publication — PRODUCTION")
        verify_zenodo()
        token = common.obtain_token()
        user = common.get_json(f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token))
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")
        common.verify_entity(token, "classes", PAPER_CLASS_ID, "Paper")
        common.verify_entity(token, "classes", common.CONCEPT_CLASS_ID, "concept")
        common.verify_entity(token, "resources", AUTHOR_ID, AUTHOR_LABEL, expected_class="Author")
        common.verify_entity(token, "resources", MANIFEST_ID, MANIFEST_TITLE, expected_class="Dataset")
        common.verify_entity(token, "resources", CRISIS_ID, CRISIS_TITLE, expected_class="Paper")
        for fid, label in RESEARCH_FIELDS:
            common.verify_entity(token, "resources", fid, label, expected_class="ResearchField")
        for pid, label in [(DOI_PREDICATE, "doi"), (URL_PREDICATE, "url"), (AUTHOR_PREDICATE, "author"), (DATE_PREDICATE, "publication date"), (FIELD_PREDICATE, "research field"), (BASED_ON_PREDICATE, "based on")]:
            common.verify_entity(token, "predicates", pid, label)
        cites_id = predicate_by_label(token, "cites")
        addresses_id = predicate_by_label(token, "addresses")
        doi_values = [CONCEPT_DOI, SSRN_DOI, RESEARCHGATE_DOI, FIGSHARE_DOI]
        existing = common.find_resources_by_exact_label(token, TITLE)
        if len(existing) > 1 or (existing and PAPER_CLASS_ID not in (existing[0].get("classes") or [])):
            raise common.SafeFailure("Ambiguous existing MVDIO Paper resource.")
        expected_subjects = {x.get("id") for x in existing}
        for doi in doi_values:
            linked = common.find_literals_by_exact_label(token, doi, "xsd:string")
            if len(linked) > 1:
                raise common.SafeFailure(f"Multiple exact DOI literals already exist for {doi}.")
            if linked:
                edges = common.get_statements(token, predicate_id=DOI_PREDICATE, object_id=linked[0]["id"])
                foreign = {(e.get("subject") or {}).get("id") for e in edges} - expected_subjects
                if foreign:
                    raise common.SafeFailure(f"DOI {doi} is already linked to another ORKG resource.")
        for ref in REFERENCES:
            preflight_reference(token, ref)
        concept_matches = {}
        for label, canonical_uri in CONCEPT_URIS.items():
            matches = common.find_resources_by_exact_label(token, label)
            if len(matches) > 1:
                raise common.SafeFailure(f"Multiple exact ORKG concept resources exist for {label!r}.")
            if matches and (
                matches[0].get("uri") != canonical_uri
                or common.CONCEPT_CLASS_ID not in (matches[0].get("classes") or [])
            ):
                raise common.SafeFailure(
                    f"Existing ORKG resource for {label!r} does not match its canonical "
                    "Vocabulary URI and ORKG concept class; manual identity resolution is required."
                )
            concept_matches[label] = matches[0] if matches else None
        write_started = True
        paper_id, paper_created = common.ensure_resource(token, TITLE, PAPER_CLASS_ID, "Paper")
        paper = common.get_json(f"{common.ORKG_BASE}/api/resources/{paper_id}", headers=common.api_headers(token))
        if paper.get("id") != paper_id or paper.get("label") != TITLE or PAPER_CLASS_ID not in (paper.get("classes") or []):
            raise common.SafeFailure("MVDIO Paper failed read-back verification.")
        concept_ids, concept_created = {}, []
        for label, canonical_uri in CONCEPT_URIS.items():
            concept_id, made = common.ensure_uri_resource(token, label, canonical_uri)
            concept_ids[label] = concept_id
            if made:
                concept_created.append(label)
        statements = []
        for pred, value, dtype in [(DOI_PREDICATE, CONCEPT_DOI, "xsd:string"), (URL_PREDICATE, f"https://doi.org/{CONCEPT_DOI}", "xsd:anyURI"), (DATE_PREDICATE, PUBLICATION_DATE, "xsd:date")]:
            lid, _ = common.ensure_literal(token, value, dtype)
            sid, _ = common.ensure_statement(token, paper_id, pred, lid)
            statements.append((sid, paper_id, pred, lid))
        for doi in [SSRN_DOI, RESEARCHGATE_DOI, FIGSHARE_DOI]:
            lid, _ = common.ensure_literal(token, doi, "xsd:string")
            sid, _ = common.ensure_statement(token, paper_id, DOI_PREDICATE, lid)
            statements.append((sid, paper_id, DOI_PREDICATE, lid))
        for pred, oid in [(AUTHOR_PREDICATE, AUTHOR_ID), *[(FIELD_PREDICATE, fid) for fid, _ in RESEARCH_FIELDS], (BASED_ON_PREDICATE, MANIFEST_ID)]:
            sid, _ = common.ensure_statement(token, paper_id, pred, oid)
            statements.append((sid, paper_id, pred, oid))
        citation_nodes = []
        for ref in REFERENCES:
            rid, made = ensure_uri_resource(token, ref)
            sid, _ = common.ensure_statement(token, paper_id, cites_id, rid)
            statements.append((sid, paper_id, cites_id, rid))
            citation_nodes.append({"id": rid, "label": ref["label"], "uri": ref["uri"], "created_in_this_run": made})
        # MVDIO addresses its full set of substantively analyzed vocabulary concepts.
        for label, concept_id in concept_ids.items():
            sid, _ = common.ensure_statement(token, paper_id, addresses_id, concept_id)
            statements.append((sid, paper_id, addresses_id, concept_id))
        # Crisis shares Identity Collapse as a phenomenon-level concept.
        identity_collapse_id = concept_ids[IDENTITY_COLLAPSE]
        sid, _ = common.ensure_statement(token, CRISIS_ID, addresses_id, identity_collapse_id)
        statements.append((sid, CRISIS_ID, addresses_id, identity_collapse_id))
        for sid, subject, pred, obj in statements:
            common.verify_statement(token, sid, subject, pred, obj)
        print("PUBLICATION_RESULT: SUCCESS")
        print(json.dumps({"paper_id": paper_id, "paper_url": f"{common.ORKG_BASE}/resource/{paper_id}", "title": TITLE, "concept_doi": CONCEPT_DOI, "additional_identifiers": [SSRN_DOI, RESEARCHGATE_DOI, FIGSHARE_DOI], "author_id": AUTHOR_ID, "research_fields": [x[1] for x in RESEARCH_FIELDS], "based_on": MANIFEST_ID, "cites_predicate": cites_id, "reference_count": len(citation_nodes), "concepts": {"count": len(concept_ids), "resource_ids": concept_ids, "created_in_this_run": concept_created}, "identity_collapse": {"resource_id": identity_collapse_id, "predicate": "addresses", "linked_papers": [paper_id, CRISIS_ID]}, "verified_statement_count": len(statements), "paper_created_in_this_run": paper_created, "verification": "VERIFIED"}, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"PUBLICATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(f"IMPORTANT: Writes may have been attempted; MVDIO resource ID: {paper_id or 'unknown'}. Check ORKG before retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"PUBLICATION_RESULT: FAILED — unexpected {type(exc).__name__}; sensitive details omitted.", file=sys.stderr)
        if write_started:
            print(f"IMPORTANT: Writes may have been attempted; MVDIO resource ID: {paper_id or 'unknown'}. Check ORKG before retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
