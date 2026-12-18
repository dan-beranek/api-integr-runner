#!/usr/bin/env python3
"""Build a read-only semantic-enrichment plan from the canonical DIO/ODI sources.

This planner does not authenticate to ORKG and never creates or updates data.
The Reference Vocabulary is authoritative for concept meaning and relations;
the ORKG mapping registry is authoritative for verified Resource identities.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from urllib.parse import urlparse

import orkg_publish_manifest_dataset as common
import orkg_publish_reference_model_relations as relation_mapper

REFERENCE_MODEL_COMMIT = "2affca69eddbdcdda8d9b8612f53becb042dd878"
REFERENCE_MODEL_BASE = (
    "https://raw.githubusercontent.com/dan-beranek/dio-odi-reference-model/"
    f"{REFERENCE_MODEL_COMMIT}/"
)
VOCABULARY_PATH = "vocabulary/dio-odi-skos.ttl"
MAPPING_PATH = "integrations/orkg/concept-mapping.json"
EXPECTED_VOCABULARY_VERSION = "0.2.3"
EXPECTED_MAPPING_VERSION = "0.4.6"
EXPECTED_CONCEPT_COUNT = 40
EXPECTED_ALT_LABELS = {("DIO", "DIO"), ("ODI", "ODI"), ("MVDIO", "MVDIO")}
EXPECTED_RELATION_EDGE_COUNT = 47
EXPECTED_SCOPE_NOTE_COUNT = 7
EXPECTED_HISTORY_NOTE_COUNT = 3

# Read-only evidence from the DIO-focused ORKG graph inventory generated
# on 2026-12-14. These are candidates, not current verified mappings.
GRAPH_AUDIT_EVIDENCE = {
    "generated_at": "2026-12-14T22:59:32.553634+00:00",
    "artifact_id": "16819691232",
    "run_url": "https://github.com/dan-beranek/api-integr-runner/actions/runs/49414250390",
}
SOURCE_CROSSWALK_EVIDENCE = {
    "https://doi.org/10.5281/zenodo.22257504": {
        "candidate_orkg_resource_id": "R2000463",
        "candidate_resource_type": "Paper",
        "mapping_status": "observed_version_identifier_pending_live_preflight",
        "candidate_identifier_role": "Zenodo version-specific DOI (Version 1.0.0)",
        "registry_primary_doi": "10.5281/zenodo.22257503",
        "evidence": (
            "The 2026-12-14 graph snapshot contains a P26 DOI statement "
            "with this exact identifier on R2000463. Zenodo identifies this "
            "record as Version 1.0.0; its versioning model distinguishes a "
            "version DOI from an all-versions DOI. The registry currently "
            "uses 10.5281/zenodo.22257503 as the publication DOI. Confirm "
            "the exact concept/version DOI roles in live metadata."
        ),
    },
    "https://doi.org/10.5281/zenodo.23269323": {
        "candidate_orkg_resource_id": "R2000524",
        "candidate_resource_type": "Paper",
        "mapping_status": "observed_exact_identifier_pending_live_preflight",
        "evidence": (
            "The 2026-12-14 graph snapshot contains both a P26 DOI statement "
            "and a URL statement with this exact DOI on R2000524."
        ),
    },
    "https://doi.org/10.5281/zenodo.23580733": {
        "candidate_orkg_resource_id": "R2001008",
        "candidate_resource_type": "Paper",
        "mapping_status": "bibliographic_candidate_no_identifier_link",
        "evidence": (
            "The Zenodo record has the same title as R2001008, but the "
            "2026-12-14 ORKG snapshot records an arXiv DOI on R2001008 and "
            "does not show this Zenodo DOI as an identifier."
        ),
    },
}
VOCABULARY_NAMESPACE = "https://vocab.danielberanek.cz/dio-odi/#"
ORKG_RESOURCE_BASE = "https://orkg.org/resource/"

# P24009 is an existing ORKG predicate candidate for natural-language
# definitions. The production publisher must verify its live identity first.
DEFINITION_PREDICATE = {
    "id": "P24009",
    "label": "Has definition",
    "source_property": "skos:definition",
}

ALT_LABEL_SOURCE_PROPERTY_URI = "http://www.w3.org/2004/02/skos/core#altLabel"
EXPECTED_ALT_LABEL_PREDICATE = {
    "id": "P36018",
    "label": "alternative label",
}

K6_DIMENSION_IDS = {
    "EntityDimension",
    "RepresentationDimension",
    "InterpretationDimension",
    "ReconstructionDimension",
}
UNDEFINED_RECONSTRUCTION_BRANCH_IDS = {
    "SemanticCoherenceFailure",
    "TemporalReconstructionFailure",
    "ContextualAdequacyFailure",
}
CONCEPT_HEADER_RE = re.compile(
    r"^dio-odi:(?P<local>[A-Za-z0-9_-]+)\s+a\s+skos:Concept\s*;\s*(?P<inline>.*)$"
)
VERSION_RE = re.compile(r'owl:versionInfo\s+"([^"]+)"')
URI_RE = re.compile(r"<([^>]+)>")
DOI_HOSTS = {"doi.org", "dx.doi.org"}


class PlanError(common.SafeFailure):
    """The canonical sources cannot be safely projected into an ORKG plan."""


def _decode_turtle_string(value: str) -> str:
    """Decode the Turtle escapes used by the controlled vocabulary source."""
    def replace(match: re.Match[str]) -> str:
        escape = match.group(1)
        if escape.startswith("u"):
            return chr(int(escape[1:], 16))
        if escape.startswith("U"):
            return chr(int(escape[1:], 16))
        return {
            "\\": "\\",
            '"': '"',
            "n": "\n",
            "r": "\r",
            "t": "\t",
        }[escape]

    return re.sub(r"\\(u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8}|[\\\"nrt])", replace, value)


def _literal_values(body: str, property_name: str) -> list[dict[str, str | None]]:
    pattern = re.compile(
        rf'skos:{re.escape(property_name)}\s+"((?:\\.|[^"\\])*)"(?:@(?P<lang>[A-Za-z][A-Za-z0-9-]*))?',
        re.DOTALL,
    )
    return [
        {
            "value": _decode_turtle_string(match.group(1)),
            "language": match.group("lang"),
        }
        for match in pattern.finditer(body)
    ]


def parse_vocabulary(ttl: str) -> tuple[str, list[dict]]:
    """Parse the constrained, line-oriented Turtle serialization used by DIO/ODI."""
    version_match = VERSION_RE.search(ttl)
    if not version_match:
        raise PlanError("The Reference Vocabulary has no owl:versionInfo.")
    version = version_match.group(1)

    lines = ttl.splitlines()
    starts: list[tuple[int, re.Match[str]]] = []
    for index, line in enumerate(lines):
        match = CONCEPT_HEADER_RE.match(line)
        if match:
            starts.append((index, match))

    concepts: list[dict] = []
    seen_local_ids: set[str] = set()

    for position, (start, header) in enumerate(starts):
        end = starts[position + 1][0] if position + 1 < len(starts) else len(lines)
        body = "\n".join([header.group("inline"), *lines[start + 1 : end]])
        local_id = header.group("local")
        if local_id in seen_local_ids:
            raise PlanError(f"Duplicate SKOS concept identifier {local_id!r}.")
        seen_local_ids.add(local_id)

        labels = _literal_values(body, "prefLabel")
        if len(labels) != 1 or labels[0]["language"] != "en":
            raise PlanError(
                f"Concept {local_id!r} must have exactly one English skos:prefLabel."
            )

        alt_labels = _literal_values(body, "altLabel")
        definitions = _literal_values(body, "definition")
        if len(definitions) > 1:
            raise PlanError(
                f"Concept {local_id!r} has multiple skos:definition values; review is required."
            )
        scope_notes = _literal_values(body, "scopeNote")
        history_notes = _literal_values(body, "historyNote")

        # ORKG projection is deliberately English-only. This limits language
        # proliferation without limiting the semantic profile: every SKOS
        # annotation type remains in scope, and its @en tag is retained.
        # Non-English source values require an explicit policy review rather
        # than being silently published as additional language variants.
        for property_name, values in (
            ("altLabel", alt_labels),
            ("definition", definitions),
            ("scopeNote", scope_notes),
            ("historyNote", history_notes),
        ):
            for value in values:
                if not value["language"]:
                    raise PlanError(
                        f"Every skos:{property_name} for concept {local_id!r} "
                        "must have an explicit language tag."
                    )
                if value["language"].lower() != "en":
                    raise PlanError(
                        f"ORKG projection is English-only; skos:{property_name} "
                        f"for concept {local_id!r} uses {value['language']!r}."
                    )

        source_match = re.search(r"dcterms:source\s+(.+)\.\s*$", body, re.DOTALL)
        source_uris = URI_RE.findall(source_match.group(1)) if source_match else []

        concepts.append({
            "local_id": local_id,
            "concept_uri": f"{VOCABULARY_NAMESPACE}{local_id}",
            "preferred_label": labels[0]["value"],
            "preferred_label_language": labels[0]["language"],
            "alt_labels": alt_labels,
            "definition": definitions[0] if definitions else None,
            "scope_notes": scope_notes,
            "history_notes": history_notes,
            "source_uris": source_uris,
        })

    if not concepts:
        raise PlanError("No DIO/ODI skos:Concept records were parsed.")
    return version, concepts


def _canonical_source_key(uri: str) -> str:
    parsed = urlparse(uri)
    host = (parsed.hostname or "").lower()
    if host in DOI_HOSTS:
        return f"https://doi.org/{parsed.path.lstrip('/').casefold()}"
    return uri.rstrip("/")


def _publication_doi_aliases(item: dict) -> list[tuple[str, str]]:
    """Return all DOI identifiers represented by a publication mapping."""
    values: list[tuple[str, str]] = []
    for field, role in (
        ("doi", "legacy_publication_doi"),
        ("version_doi", "current_version_doi"),
        ("concept_doi", "concept_doi"),
    ):
        doi = item.get(field)
        if isinstance(doi, str) and doi.strip():
            values.append((doi.strip(), role))
    for entry in item.get("version_history", []):
        doi = entry.get("version_doi")
        version = entry.get("version")
        if isinstance(doi, str) and doi.strip():
            values.append((doi.strip(), f"version_history:{version or 'unspecified'}"))
    # Deduplicate aliases within the same mapping while preserving their
    # strongest, most explicit role. A version-history role outranks legacy doi.
    priority = {
        "current_version_doi": 0,
        "version_history": 1,
        "concept_doi": 2,
        "legacy_publication_doi": 3,
    }
    deduplicated: dict[str, str] = {}
    for doi, role in values:
        key = _canonical_source_key(f"https://doi.org/{doi}")
        current = deduplicated.get(key)
        new_priority = next(
            (value for prefix, value in priority.items() if role == prefix or role.startswith(prefix + ":")),
            99,
        )
        current_priority = next(
            (value for prefix, value in priority.items() if current == prefix or (current and current.startswith(prefix + ":"))),
            99,
        )
        if current is None or new_priority < current_priority:
            deduplicated[key] = role
    return [
        (key, role)
        for key, role in deduplicated.items()
    ]


def _publication_index(registry: dict, *, accepted_status: str) -> dict[str, dict]:
    """Index all DOI aliases, preserving whether the registry mapping is verified or candidate."""
    index: dict[str, dict] = {}
    for item in registry.get("publication_mappings", []):
        if item.get("status") != accepted_status:
            continue
        for key, role in _publication_doi_aliases(item):
            previous = index.get(key)
            if previous:
                previous_mapping = previous["mapping"]
                same_identity = (
                    previous_mapping.get("orkg_resource_id")
                    == item.get("orkg_resource_id")
                    and previous_mapping.get("publication_key")
                    == item.get("publication_key")
                )
                if not same_identity:
                    raise PlanError(
                        f"DOI {key!r} maps to more than one {accepted_status} publication mapping."
                    )
                continue
            index[key] = {"mapping": item, "identifier_role": role}
    return index



def _taxonomy_source_keys(registry: dict) -> set[str]:
    return {
        _canonical_source_key(uri)
        for taxonomy in registry.get("taxonomy_mappings", [])
        for uri in taxonomy.get("source_artifacts", [])
    }


def _verified_alt_label_mapping(registry: dict) -> dict:
    """Load the approved operational SKOS altLabel mapping from the canonical registry."""
    mappings = registry.get("annotation_mappings")
    if not isinstance(mappings, list):
        raise PlanError("The ORKG registry has no annotation_mappings array.")
    matches = [
        item for item in mappings
        if item.get("source_property_uri") == ALT_LABEL_SOURCE_PROPERTY_URI
    ]
    if len(matches) != 1:
        raise PlanError(
            "The ORKG registry must contain exactly one mapping for skos:altLabel."
        )
    mapping = matches[0]
    predicate = {
        "id": mapping.get("orkg_predicate_id"),
        "label": mapping.get("orkg_predicate_label"),
    }
    if (
        predicate != EXPECTED_ALT_LABEL_PREDICATE
        or mapping.get("source_property_label") != "Alternative Label"
        or mapping.get("mapping_relation") != "semantic_correspondence"
        or mapping.get("formal_property_equivalence") is not False
        or mapping.get("direction") != "resource-to-literal"
        or mapping.get("object_kind") != "literal"
        or mapping.get("object_datatype") != "xsd:string"
        or mapping.get("status") != "verified"
        or not isinstance(mapping.get("verified_at"), str)
        or not mapping.get("evidence")
        or not isinstance(mapping.get("language_policy"), dict)
    ):
        raise PlanError(
            "The canonical skos:altLabel mapping is incomplete, unverified, or semantically out of scope."
        )
    return {
        "id": predicate["id"],
        "label": predicate["label"],
        "source_property": "skos:altLabel",
        "source_property_uri": ALT_LABEL_SOURCE_PROPERTY_URI,
        "mapping_relation": mapping["mapping_relation"],
        "formal_property_equivalence": False,
        "direction": mapping["direction"],
        "object_kind": mapping["object_kind"],
        "datatype": mapping["object_datatype"],
        "status": mapping["status"],
        "verified_at": mapping["verified_at"],
        "evidence_count": len(mapping["evidence"]),
        "language_policy": mapping["language_policy"],
    }


def _candidate_note_mapping(registry: dict, property_name: str) -> dict:
    """Load one exact-URI SKOS note mapping that is still awaiting ORKG import."""
    property_uri = f"http://www.w3.org/2004/02/skos/core#{property_name}"
    property_label = "scope note" if property_name == "scopeNote" else "history note"
    matches = [
        item for item in registry.get("annotation_mappings", [])
        if item.get("source_property_uri") == property_uri
    ]
    if len(matches) != 1:
        raise PlanError(
            f"The ORKG registry must contain exactly one mapping for skos:{property_name}."
        )
    mapping = matches[0]
    if (
        mapping.get("source_property_label") != property_label
        or mapping.get("orkg_predicate_uri") != property_uri
        or mapping.get("orkg_predicate_label") != property_label
        or mapping.get("mapping_relation") != "exact_uri_identity"
        or mapping.get("formal_property_equivalence") is not False
        or mapping.get("direction") != "resource-to-literal"
        or mapping.get("object_kind") != "literal"
        or mapping.get("object_datatype") != "xsd:string"
        or mapping.get("status") != "candidate"
        or "orkg_predicate_id" in mapping
        or "verified_at" in mapping
        or not mapping.get("evidence")
        or not isinstance(mapping.get("language_policy"), dict)
    ):
        raise PlanError(
            f"The skos:{property_name} mapping must remain an exact-URI candidate "
            "without an ORKG predicate ID or verification date until import and read-back."
        )
    return {
        "id": None,
        "uri": property_uri,
        "label": property_label,
        "source_property": f"skos:{property_name}",
        "source_property_uri": property_uri,
        "mapping_relation": "exact_uri_identity",
        "formal_property_equivalence": False,
        "direction": mapping["direction"],
        "object_kind": mapping["object_kind"],
        "datatype": mapping["object_datatype"],
        "status": "candidate",
        "verified": False,
        "evidence_count": len(mapping["evidence"]),
        "language_policy": mapping["language_policy"],
    }


def _source_mapping(
    uri: str,
    publications: dict[str, dict],
    taxonomy_sources: set[str],
    candidate_publications: dict[str, dict] | None = None,
) -> dict:
    key = _canonical_source_key(uri)
    verified = publications.get(key)
    if verified:
        publication = verified["mapping"]
        return {
            "source_uri": uri,
            "mapping_status": "exact_publication_mapping",
            "identifier_role": verified["identifier_role"],
            "orkg_resource_id": publication.get("orkg_resource_id"),
            "orkg_resource_uri": publication.get("orkg_resource_uri"),
            "resource_type": publication.get("resource_type"),
            "publication_key": publication.get("publication_key"),
            "verified_mapping": True,
        }

    # Candidate publication mappings remain visible but are never promoted to
    # verified source links merely because they contain an ORKG Resource ID.
    candidate_mapping = (candidate_publications or {}).get(key)
    if candidate_mapping:
        publication = candidate_mapping["mapping"]
        return {
            "source_uri": uri,
            "mapping_status": "candidate_publication_mapping",
            "identifier_role": candidate_mapping["identifier_role"],
            "candidate_orkg_resource_id": publication.get("orkg_resource_id"),
            "candidate_orkg_resource_uri": publication.get("orkg_resource_uri"),
            "resource_type": publication.get("resource_type"),
            "publication_key": publication.get("publication_key"),
            "verified_mapping": False,
            "live_preflight_required": True,
            "notes": publication.get("notes"),
            "taxonomy_provenance_registry_entry": key in taxonomy_sources,
        }

    # Do not let a taxonomy-provenance record mask a distinct Paper identity
    # already observed in the graph. The evidence remains a candidate until
    # live preflight verifies the exact current ORKG resource and identifier.
    graph_candidate = SOURCE_CROSSWALK_EVIDENCE.get(key)
    if graph_candidate:
        resource_id = graph_candidate.get("candidate_orkg_resource_id")
        return {
            "source_uri": uri,
            **graph_candidate,
            "candidate_orkg_resource_uri": (
                f"{ORKG_RESOURCE_BASE}{resource_id}" if resource_id else None
            ),
            "taxonomy_provenance_registry_entry": key in taxonomy_sources,
            "live_preflight_required": True,
            "verified_mapping": False,
            "graph_audit_evidence": GRAPH_AUDIT_EVIDENCE,
        }

    if key in taxonomy_sources:
        return {
            "source_uri": uri,
            "mapping_status": "taxonomy_provenance_registry_only",
            "orkg_resource_id": None,
            "note": (
                "The taxonomy registry records this as provenance. No exact "
                "verified publication mapping or separate graph-audit candidate is configured."
            ),
        }
    if urlparse(uri).hostname and urlparse(uri).hostname.lower() in DOI_HOSTS:
        status = "unmapped_doi"
    else:
        status = "unmapped_non_doi_source"
    return {
        "source_uri": uri,
        "mapping_status": status,
        "orkg_resource_id": None,
    }


def build_plan(
    ttl: str, registry: dict, *, validate_release_shape: bool = True
) -> dict:
    """Validate identities and derive a reviewable enrichment manifest.

    Production uses strict source-shape checks; reduced fixtures are test-only.
    """
    vocabulary_version, concepts = parse_vocabulary(ttl)

    if vocabulary_version != EXPECTED_VOCABULARY_VERSION:
        raise PlanError(
            f"Expected vocabulary {EXPECTED_VOCABULARY_VERSION}; found {vocabulary_version}."
        )
    if registry.get("registry_version") != EXPECTED_MAPPING_VERSION:
        raise PlanError(
            f"Expected ORKG mapping registry {EXPECTED_MAPPING_VERSION}; "
            f"found {registry.get('registry_version')!r}."
        )
    registry_vocabulary = (registry.get("vocabulary") or {}).get("version")
    if registry_vocabulary != vocabulary_version:
        raise PlanError(
            "The ORKG mapping registry and Reference Vocabulary versions do not match."
        )
    alt_label_mapping = _verified_alt_label_mapping(registry)
    scope_note_mapping = _candidate_note_mapping(registry, "scopeNote")
    history_note_mapping = _candidate_note_mapping(registry, "historyNote")
    if validate_release_shape and len(concepts) != EXPECTED_CONCEPT_COUNT:
        raise PlanError(
            f"Expected {EXPECTED_CONCEPT_COUNT} canonical concepts; parsed {len(concepts)}."
        )

    if validate_release_shape:
        actual_alt_labels = {
            (concept["local_id"], annotation["value"])
            for concept in concepts
            for annotation in concept["alt_labels"]
        }
        if actual_alt_labels != EXPECTED_ALT_LABELS:
            missing = sorted(EXPECTED_ALT_LABELS - actual_alt_labels)
            unexpected = sorted(actual_alt_labels - EXPECTED_ALT_LABELS)
            raise PlanError(
                "The canonical altLabel inventory changed; "
                f"missing={missing}; unexpected={unexpected}."
            )
        scope_count = sum(len(concept["scope_notes"]) for concept in concepts)
        history_count = sum(len(concept["history_notes"]) for concept in concepts)
        if scope_count != EXPECTED_SCOPE_NOTE_COUNT:
            raise PlanError(
                f"Expected {EXPECTED_SCOPE_NOTE_COUNT} canonical scope notes; found {scope_count}."
            )
        if history_count != EXPECTED_HISTORY_NOTE_COUNT:
            raise PlanError(
                f"Expected {EXPECTED_HISTORY_NOTE_COUNT} canonical history notes; found {history_count}."
            )

    mappings = registry.get("concept_mappings")
    if not isinstance(mappings, list):
        raise PlanError("The ORKG registry has no concept_mappings array.")
    mapping_by_uri: dict[str, dict] = {}
    for mapping in mappings:
        uri = mapping.get("concept_uri")
        if not isinstance(uri, str) or uri in mapping_by_uri:
            raise PlanError("The ORKG registry contains a missing or duplicate concept URI.")
        mapping_by_uri[uri] = mapping

    concept_uris = {concept["concept_uri"] for concept in concepts}
    if concept_uris != set(mapping_by_uri):
        missing = sorted(concept_uris - set(mapping_by_uri))
        extra = sorted(set(mapping_by_uri) - concept_uris)
        raise PlanError(
            "Vocabulary/ORKG registry coverage differs; "
            f"unmapped vocabulary URIs={missing}; registry-only URIs={extra}."
        )

    # Reuse the canonical relation parser/projection; this planner records the
    # full edge manifest but never publishes those edges itself.
    _, source_relation_triples = relation_mapper.parse_vocabulary_ttl(
        ttl, require_canonical_concepts=validate_release_shape
    )
    relation_projection, relation_summary = relation_mapper.project_relations(
        source_relation_triples, require_canonical_shape=False
    )
    if (
        validate_release_shape
        and relation_summary["projected_edge_count"] != EXPECTED_RELATION_EDGE_COUNT
    ):
        raise PlanError(
            f"The canonical vocabulary no longer yields the expected "
            f"{EXPECTED_RELATION_EDGE_COUNT}-edge relation projection."
        )
    relations_by_subject: dict[str, list[dict]] = {}
    for subject_id, predicate, object_id in source_relation_triples:
        relations_by_subject.setdefault(subject_id, []).append({
            "source_predicate": predicate,
            "target_local_id": object_id,
            "target_concept_uri": f"{VOCABULARY_NAMESPACE}{object_id}",
        })

    enriched: list[dict] = []
    definition_candidates: list[dict] = []
    alt_label_candidates: list[dict] = []
    scope_note_candidates: list[dict] = []
    history_note_candidates: list[dict] = []
    all_source_uris: set[str] = set()
    source_assertion_count = 0

    publications = _publication_index(registry, accepted_status="verified")
    candidate_publications = _publication_index(registry, accepted_status="candidate")
    taxonomy_sources = _taxonomy_source_keys(registry)

    for concept in concepts:
        mapping = mapping_by_uri[concept["concept_uri"]]
        label = concept["preferred_label"]
        resource_id = mapping.get("orkg_resource_id")
        resource_uri = mapping.get("orkg_resource_uri")

        if mapping.get("status") != "verified":
            raise PlanError(
                f"ORKG identity for {label!r} is not verified; no plan may be built."
            )
        if mapping.get("preferred_label") != label:
            raise PlanError(f"Label mismatch for canonical concept {concept['concept_uri']!r}.")
        if not isinstance(resource_id, str) or not resource_id.startswith("R"):
            raise PlanError(f"Invalid ORKG Resource ID for {label!r}.")
        if resource_uri != f"{ORKG_RESOURCE_BASE}{resource_id}":
            raise PlanError(f"ORKG Resource URI mismatch for {label!r}.")

        source_mappings = [
            _source_mapping(uri, publications, taxonomy_sources, candidate_publications)
            for uri in concept["source_uris"]
        ]
        all_source_uris.update(concept["source_uris"])
        source_assertion_count += len(concept["source_uris"])

        alt_label_profiles = []
        for annotation in concept["alt_labels"]:
            profile = {
                "source_property": "skos:altLabel",
                "source_property_uri": ALT_LABEL_SOURCE_PROPERTY_URI,
                "mapped_predicate": alt_label_mapping,
                "mapping_relation": "verified_semantic_correspondence",
                "formal_property_equivalence": False,
                "value": annotation["value"],
                "source_language": annotation["language"],
                "projection_language": "en",
                "datatype": "xsd:string",
                "projection_status": "eligible_english_single_language_projection",
                "mapping_status": "verified_semantic_correspondence",
                "language_policy": (
                    "DIO/ODI is maintained and projected in English only. The canonical "
                    "SKOS source retains @en; ORKG stores the lexical value as xsd:string. "
                    "The exact concept URI and canonical vocabulary remain authoritative."
                ),
            }
            alt_label_profiles.append(profile)
            alt_label_candidates.append({
                "concept_uri": concept["concept_uri"],
                "preferred_label": label,
                "orkg_resource_id": resource_id,
                **profile,
            })

        for property_name, annotations, mapping_profile, target_candidates in (
            ("scopeNote", concept["scope_notes"], scope_note_mapping, scope_note_candidates),
            ("historyNote", concept["history_notes"], history_note_mapping, history_note_candidates),
        ):
            for annotation in annotations:
                if annotation.get("language") != "en":
                    raise PlanError(
                        f"Only English skos:{property_name} values may be projected to ORKG."
                    )
                target_candidates.append({
                    "concept_uri": concept["concept_uri"],
                    "preferred_label": label,
                    "orkg_resource_id": resource_id,
                    "source_property": f"skos:{property_name}",
                    "source_property_uri": mapping_profile["source_property_uri"],
                    "candidate_predicate": mapping_profile,
                    "mapping_relation": "exact_uri_identity",
                    "mapping_status": "exact_uri_identity_candidate",
                    "formal_property_equivalence": False,
                    "value": annotation["value"],
                    "source_language": annotation["language"],
                    "projection_language": "en",
                    "datatype": "xsd:string",
                    "projection_status": "blocked_pending_ols_import_and_read_back",
                    "language_policy": (
                        "The canonical SKOS source retains @en. ORKG receives an xsd:string "
                        "Literal; the language tag is not represented in the current ORKG "
                        "Literal model. Do not write until the exact SKOS predicate URI has "
                        "been imported and read back from ORKG."
                    ),
                })

        definition = concept["definition"]
        definition_profile = None
        if definition:
            language = definition.get("language")
            if not language:
                raise PlanError(
                    f"Definition for {label!r} has no explicit language tag."
                )
            definition_profile = {
                "source_property": "skos:definition",
                "candidate_predicate": DEFINITION_PREDICATE,
                "value": definition["value"],
                "source_language": language,
                "projection_language": "en",
                "datatype": "xsd:string",
                "projection_status": "eligible_english_single_language_projection",
                "language_policy": (
                    "DIO/ODI is maintained and projected in English only. The canonical "
                    "SKOS source retains @en; ORKG stores the lexical value as xsd:string. "
                    "The exact concept URI and canonical vocabulary remain authoritative "
                    "for the source language annotation."
                ),
            }
            definition_candidates.append({
                "concept_uri": concept["concept_uri"],
                "preferred_label": label,
                "orkg_resource_id": resource_id,
                **definition_profile,
            })

        enriched.append({
            "local_id": concept["local_id"],
            "concept_uri": concept["concept_uri"],
            "preferred_label": label,
            "preferred_label_language": concept["preferred_label_language"],
            "alt_labels": concept["alt_labels"],
            "alt_label_candidates": alt_label_profiles,
            "orkg_resource_id": resource_id,
            "orkg_resource_uri": resource_uri,
            "identity_mapping_status": "verified",
            "definition": definition_profile,
            "scope_notes": concept["scope_notes"],
            "history_notes": concept["history_notes"],
            "source_uris": concept["source_uris"],
            "source_mappings": source_mappings,
            "mapping_evidence_source_artifacts": mapping.get("source_artifacts", []),
            "source_relations": relations_by_subject.get(concept["local_id"], []),
        })

    source_index = {}
    for uri in sorted(all_source_uris):
        source_index[uri] = _source_mapping(uri, publications, taxonomy_sources, candidate_publications)

    source_status_counts: dict[str, int] = {}
    for item in source_index.values():
        key = item["mapping_status"]
        source_status_counts[key] = source_status_counts.get(key, 0) + 1

    missing_definitions = [
        {
            "local_id": concept["local_id"],
            "preferred_label": concept["preferred_label"],
            "review_category": (
                "undefined_reconstruction_failure_branch"
                if concept["local_id"] in UNDEFINED_RECONSTRUCTION_BRANCH_IDS
                else "K6_dimension_requires_source_review"
                if concept["local_id"] in K6_DIMENSION_IDS
                else "historical_term_requires_source_review"
            ),
        }
        for concept in concepts
        if concept["definition"] is None
    ]

    return {
        "schema": "dio-orkg-semantic-enrichment-plan/0.1.0",
        "mode": "read_only_preview",
        "source": {
            "reference_model_repository": "https://github.com/dan-beranek/dio-odi-reference-model",
            "reference_model_commit": REFERENCE_MODEL_COMMIT,
            "vocabulary_file": VOCABULARY_PATH,
            "vocabulary_version": vocabulary_version,
            "mapping_registry_file": MAPPING_PATH,
            "mapping_registry_version": registry["registry_version"],
        },
        "predicate_candidates": {
            "definition": {
                **DEFINITION_PREDICATE,
                "candidate_status": "published_and_read_back_verified",
                "live_preflight_required": False,
                "literal_language_fidelity": "english_only_projection_to_xsd_string",
            },
            "scope_note": {
                **scope_note_mapping,
                "candidate_status": "exact_uri_not_yet_imported",
                "live_preflight_required": True,
            },
            "history_note": {
                **history_note_mapping,
                "candidate_status": "exact_uri_not_yet_imported",
                "live_preflight_required": True,
            },
        },
        "predicate_mappings": {
            "alternative_label": alt_label_mapping,
            "scope_note": scope_note_mapping,
            "history_note": history_note_mapping,
        },
        "summary": {
            "concept_count": len(enriched),
            "verified_identity_mappings": sum(
                1 for concept in enriched if concept["identity_mapping_status"] == "verified"
            ),
            "definitions_available": len(definition_candidates),
            "definitions_missing": len(missing_definitions),
            "alt_label_count": sum(len(x["alt_labels"]) for x in concepts),
            "alt_label_candidates": len(alt_label_candidates),
            "alt_label_mapping_status": "verified_semantic_correspondence",
            "verified_annotation_mappings": sum(
                1
                for item in registry.get("annotation_mappings", [])
                if item.get("status") == "verified"
            ),
            "alt_label_write_operations_planned": 0,
            "scope_note_count": sum(len(x["scope_notes"]) for x in concepts),
            "history_note_count": sum(len(x["history_notes"]) for x in concepts),
            "scope_note_mapping_status": "exact_uri_identity_candidate",
            "history_note_mapping_status": "exact_uri_identity_candidate",
            "scope_note_candidate_count": len(scope_note_candidates),
            "history_note_candidate_count": len(history_note_candidates),
            "note_predicate_imports_planned": 0,
            "note_literal_creations_planned": 0,
            "note_statement_creations_planned": 0,
            "language_tagged_lexical_annotation_count": sum(
                1
                + len(x["alt_labels"])
                + (1 if x["definition"] else 0)
                + len(x["scope_notes"])
                + len(x["history_notes"])
                for x in concepts
            ),
            "lexical_annotation_write_operations_planned": 0,
            "term_source_assertions": source_assertion_count,
            "unique_term_source_uris": len(all_source_uris),
            "source_mapping_status_counts": source_status_counts,
            "source_crosswalk_candidates": sum(1 for x in source_index.values() if x.get("live_preflight_required")),
            "definition_candidates_blocked_for_language_fidelity": 0,
            "definition_candidates_eligible_for_english_projection": len(definition_candidates),
            "source_relation_triple_count": len(source_relation_triples),
            "normalized_relation_edge_count": relation_summary["projected_edge_count"],
            "definition_write_operations_planned": 0,
            "production_writes_performed": False,
            "live_orkg_preflight_performed": False,
        },
        "definition_candidates": definition_candidates,
        "alt_label_candidates": alt_label_candidates,
        "scope_note_candidates": scope_note_candidates,
        "history_note_candidates": history_note_candidates,
        "missing_definitions": missing_definitions,
        "source_reference_index": source_index,
        "graph_audit_evidence": GRAPH_AUDIT_EVIDENCE,
        "source_crosswalk_evidence": SOURCE_CROSSWALK_EVIDENCE,
        "concepts": enriched,
        "existing_relation_projection": {
            "publisher": "scripts/orkg_publish_reference_model_relations.py",
            "source_triple_counts": relation_summary["source_triple_counts"],
            "unique_related_pairs": relation_summary["unique_related_pairs"],
            "part_whole_pairs": relation_summary["part_whole_pairs"],
            "hierarchy_pairs": relation_summary["hierarchy_pairs"],
            "expected_normalized_edges": relation_summary["projected_edge_count"],
            "status": "planned_only; existing publisher owns production projection",
            "edges": [
                {
                    **edge,
                    "subject_concept_uri": f'{VOCABULARY_NAMESPACE}{edge["subject_local_id"]}',
                    "subject_orkg_resource_id": mapping_by_uri[
                        f'{VOCABULARY_NAMESPACE}{edge["subject_local_id"]}'
                    ]["orkg_resource_id"],
                    "object_concept_uri": f'{VOCABULARY_NAMESPACE}{edge["object_local_id"]}',
                    "object_orkg_resource_id": mapping_by_uri[
                        f'{VOCABULARY_NAMESPACE}{edge["object_local_id"]}'
                    ]["orkg_resource_id"],
                }
                for edge in relation_projection
            ],
        },
        "deferred_layers": [
            {
                "source": "skos:prefLabel",
                "count": len(concepts),
                "status": (
                    "text mirrored by ORKG Resource labels; language tag is not "
                    "represented in the ORKG Literal/RDF export model; canonical "
                    "concept URI remains the authoritative language-aware lookup"
                ),
            },
            {
                "source": "skos:altLabel",
                "count": sum(len(x["alt_labels"]) for x in concepts),
                "status": (
                    "verified semantic correspondence to ORKG P36018 is recorded in the "
                    "canonical mapping registry; the three values remain unpublished until "
                    "a separate guarded publication apply is explicitly approved"
                ),
            },
            {
                "source": "skos:scopeNote",
                "count": sum(len(x["scope_notes"]) for x in concepts),
                "status": (
                    "exact SKOS URI recorded as a candidate; import original SKOS predicate "
                    "through ORKG OLS and read back exact URI before publishing note Literals"
                ),
            },
            {
                "source": "skos:historyNote",
                "count": sum(len(x["history_notes"]) for x in concepts),
                "status": (
                    "exact SKOS URI recorded as a candidate; import original SKOS predicate "
                    "through ORKG OLS and read back exact URI before publishing note Literals"
                ),
            },
            {
                "source": "dcterms:source",
                "count": source_assertion_count,
                "status": "resolve every DOI/URL to an exact ORKG publication Resource before linking",
            },
        ],
    }


def fetch_reference_sources() -> tuple[str, dict]:
    ttl_url = REFERENCE_MODEL_BASE + VOCABULARY_PATH
    mapping_url = REFERENCE_MODEL_BASE + MAPPING_PATH

    status, _, body = common.request_bytes(ttl_url, headers={"Accept": "text/turtle"})
    if status != 200:
        raise PlanError(f"Could not fetch the pinned Reference Vocabulary (HTTP {status}).")
    try:
        ttl = body.decode("utf-8")
    except UnicodeDecodeError:
        raise PlanError("The pinned Reference Vocabulary is not valid UTF-8.") from None

    status, _, body = common.request_bytes(mapping_url, headers={"Accept": "application/json"})
    if status != 200:
        raise PlanError(f"Could not fetch the pinned ORKG mapping registry (HTTP {status}).")
    registry = common.parse_json(body, "ORKG mapping registry")
    if not isinstance(registry, dict):
        raise PlanError("The ORKG mapping registry is not a JSON object.")
    return ttl, registry


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build a read-only ORKG semantic-enrichment plan from canonical DIO/ODI sources."
    )
    parser.add_argument(
        "--output",
        help="Optional JSON output path. Without it, the full plan is written to stdout.",
    )
    args = parser.parse_args()

    try:
        ttl, registry = fetch_reference_sources()
        plan = build_plan(ttl, registry)
        encoded = json.dumps(plan, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            output_dir = os.path.dirname(args.output)
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
            with open(args.output, "w", encoding="utf-8") as handle:
                handle.write(encoded)
            print(json.dumps({
                "result": "PLAN_CREATED",
                "output": args.output,
                "summary": plan["summary"],
            }, ensure_ascii=False, indent=2))
        else:
            sys.stdout.write(encoded)
        return 0
    except common.SafeFailure as exc:
        print(f"PLAN_RESULT: FAILED — {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError) as exc:
        print(
            f"PLAN_RESULT: FAILED — unexpected {type(exc).__name__}; "
            "sensitive details omitted.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
