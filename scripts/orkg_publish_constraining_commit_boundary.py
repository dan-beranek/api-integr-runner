#!/usr/bin/env python3
"""Publish the arXiv v2 Paper and its coordinated architecture mapping to ORKG."""
from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

ARXIV_ID = "2610.37407"
ARXIV_API_URL = f"https://export.arxiv.org/api/query?id_list={ARXIV_ID}"
ARXIV_VERSION_URL = "https://arxiv.org/abs/2610.37407v2"
ARXIV_DOI = "10.48550/arXiv.2610.37407"
ARXIV_VERSION = "v2"
FIRST_SUBMITTED_DATE = "2026-10-27"
VERSION_DATE = "2026-11-05"
PUBLICATION_DATE = VERSION_DATE

TITLE = (
    "Constraining the Commit Boundary: A DIO/ODI-Informed Authorization "
    "Guardrail for Agentic Entity Resolution"
)
AUTHOR_ID = "R2000438"
AUTHOR_LABEL = "Daniel Beránek"
PAPER_CLASS_ID = "Paper"

RESEARCH_FIELDS = [
    ("R133", "Artificial Intelligence"),
    ("R278", "Information Science"),
    ("R141823", "Semantic Web"),
]

DOI_PREDICATE = "P26"
URL_PREDICATE = "url"
AUTHOR_PREDICATE = "wikidata:P50"
DATE_PREDICATE = "wikidata:P577"
FIELD_PREDICATE = "P30"
VERSION_PREDICATE = "SCHEMAORG:version"
HAS_SUBJECT_PREDICATE = "hasSubject"
PAPER_CONTRIBUTION_PREDICATE = "P31"
CONTRIBUTION_DESCRIPTION_PREDICATE = "P14"
CONTRIBUTION_PROBLEM_PREDICATE = "P32"
CONTRIBUTION_CLASS_ID = "Contribution"
PROBLEM_CLASS_ID = "Problem"
CONTRIBUTION_LABEL = "Commit-Boundary Authorization Guardrail"
CONTRIBUTION_PROBLEM_LABEL = (
    "Authorization of Persistent Identity-Changing Mutations in Agentic Entity Resolution"
)
CONTRIBUTION_DESCRIPTION = (
    "The paper proposes a DIO/ODI-informed authorization guardrail for Agentic Entity "
    "Resolution. It maps selected reconstruction-failure diagnostics to domain-configured "
    "identity-preserving constraints and mutation-specific required propositions. An "
    "abstract two-phase Supervisor separates evidence available for Planner reasoning "
    "from evidence eligible to authorize a protected persistent mutation: it performs "
    "pre-execution authorization and post-execution validation at the commit boundary. "
    "The paper specifies a conceptual architecture and a conditional commit guarantee; "
    "it does not report an implemented runtime system or empirical validation."
)
RELATED_TO_PREDICATE = "P15001"
NATIVE_PAPER_AUTHORS_PREDICATE = "hasAuthors"
AUTHOR_LIST_ELEMENT_PREDICATE = "hasListElement"
CITES_LABEL = "cites"
FORBIDDEN_PAPER_PREDICATES = {
    "wikidata:P144",  # based on: this paper cites, but is not derived from, prior DIO/ODI papers
    "P49028",          # is part of: the companion map is a coordinated artefact, not a component of this Paper record
}

VOCAB_NAMESPACE = "https://vocab.danielberanek.cz/dio-odi/#"
MAPPING_NAMESPACE = "https://vocab.danielberanek.cz/mappings/agentic-er-architecture/#"

MAPPING_TITLE = (
    "DIO/ODI-Informed Agentic Entity Resolution: "
    "Commit-Boundary Architecture Mapping"
)
MAPPING_URL = "https://vocab.danielberanek.cz/mappings/agentic-er-architecture/"
MAPPING_JSONLD_URL = (
    "https://vocab.danielberanek.cz/mappings/"
    "agentic-er-commit-boundary-architecture-mapping.jsonld"
)
MAPPING_TURTLE_URL = (
    "https://vocab.danielberanek.cz/mappings/"
    "agentic-er-commit-boundary-architecture-mapping.ttl"
)
MAPPING_VERSION = "0.3.1"
MAPPING_CLASS_ID = "CreativeWork"
MAPPING_DESCRIPTION = (
    "Non-normative, machine-readable architecture mapping coordinated with "
    "arXiv:2610.37407v2. The paper specifies the architecture; this mapping "
    "formalizes selected internal concepts and qualified relations. Version "
    "0.3.1 aligns public-source provenance to arXiv v2. It contains 120 local "
    "architecture nodes and 206 qualified relation assertions, reuses "
    "canonical DIO/ODI URIs, and does not modify the Reference Vocabulary."
)

# Each reference is taken from the References section of arXiv v2.
# Audited ORKG resources are reused by stable resource ID; other references
# are resolved by exact URI, never by citation-label similarity.
REFERENCES = [
    {
        "label": "Altman (1999) — Constrained Markov Decision Processes",
        "uri": "https://search.worldcat.org/title/41258998",
    },
    {
        "label": "Ayoola & Fisher (2022) — Improving entity linking between texts and knowledge bases",
        "uri": "https://www.amazon.science/blog/improving-entity-linking-between-texts-and-knowledge-bases",
        "existing_id": "R2000464",
        "resource_label": "Ayoala & Fisher (2022) — Improving \"entity linking\" between texts and knowledge bases",
        "resource_uri": "https://www.amazon.science/blog/improving-entity-linking-between-texts-and-knowledge-bases",
        "resource_classes": [],
    },
    {
        "label": "Barlaug (2023) — LEMON: Explainable Entity Matching",
        "uri": "https://doi.org/10.1109/TKDE.2022.3200644",
    },
    {
        "label": "Beránek (2026a) — The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions (Version 1.0.0)",
        "uri": "https://doi.org/10.5281/zenodo.22257504",
        "existing_id": "R2000463",
        "resource_label": "The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions",
        "resource_uri": None,
        "resource_classes": ["Paper"],
    },
    {
        "label": "Beránek (2026b) — Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition (Version 1.0.0)",
        "uri": "https://doi.org/10.5281/zenodo.21610934",
        "existing_id": "R2000442",
        "resource_label": "Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition",
        "resource_uri": None,
        "resource_classes": ["Dataset"],
    },
    {
        "label": "Beránek (2026c) — Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity (Version 1.0.0)",
        "uri": "https://doi.org/10.5281/zenodo.23226205",
        "existing_id": "R2000482",
        "resource_label": "Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity",
        "resource_uri": None,
        "resource_classes": ["Paper"],
    },
    {
        "label": "Beránek (2026d) — From Entity Resolution Anomalies to Reconstruction Failure Modes: A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)",
        "uri": "https://doi.org/10.5281/zenodo.23269323",
        "existing_id": "R2000524",
        "resource_label": "From Entity Resolution Anomalies to Reconstruction Failure Modes: A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)",
        "resource_uri": None,
        "resource_classes": ["Paper"],
    },
    {
        "label": "Beránek (2026) — DIO/ODI Reference Vocabulary and Serialization (Version 0.2.0)",
        "uri": "https://doi.org/10.5281/zenodo.23272897",
    },
    {
        "label": "Beránek (2026) — DIO/ODI Reference Model (Version 0.5.0, software release)",
        "uri": "https://doi.org/10.5281/zenodo.23643845",
    },
    {
        "label": "Brunner & Stockinger (2020) — Entity Matching with Transformer Architectures: A Step Forward in Data Integration",
        "uri": "https://doi.org/10.5441/002/edbt.2020.58",
    },
    {
        "label": "Cemri et al. (2025) — Why Do Multi-Agent LLM Systems Fail?",
        "uri": "https://neurips.cc/virtual/2025/poster/121528",
        "existing_id": "R2000472",
        "resource_label": "Cemri et al. (2025) — Why Do Multi-Agent LLM Systems Fail?",
        "resource_uri": "https://neurips.cc/virtual/2025/poster/121528",
        "resource_classes": [],
    },
    {
        "label": "Christophides et al. (2020) — An Overview of End-to-End Entity Resolution for Big Data",
        "uri": "https://doi.org/10.1145/3418896",
        "existing_id": "R2000514",
        "resource_label": "Christophides et al. (2020) — An Overview of End-to-End Entity Resolution for Big Data",
        "resource_uri": "https://doi.org/10.1145/3418896",
        "resource_classes": [],
    },
    {
        "label": "ISO/IEC (2025) — ISO/IEC 24760-1:2025: A Framework for Identity Management, Part 1: Core Concepts and Terminology",
        "uri": "https://www.iso.org/standard/24760-1",
        "existing_id": "R2000518",
        "resource_label": "ISO/IEC (2025) — ISO/IEC 24760-1:2025: Information security, cybersecurity and privacy protection — A framework for identity management — Part 1: Core concepts and terminology",
        "resource_uri": "https://www.iso.org/standard/24760-1",
        "resource_classes": [],
    },
    {
        "label": "Lee & See (2004) — Trust in Automation: Designing for Appropriate Reliance",
        "uri": "https://doi.org/10.1518/hfes.46.1.50_30392",
        "existing_id": "R2000520",
        "resource_label": "Lee & See (2004) — Trust in Automation: Designing for Appropriate Reliance",
        "resource_uri": "https://doi.org/10.1518/hfes.46.1.50_30392",
        "resource_classes": [],
    },
    {
        "label": "Li et al. (2024) — BoostER: Leveraging Large Language Models for Enhancing Entity Resolution",
        "uri": "https://doi.org/10.1145/3589335.3651245",
    },
    {
        "label": "Li et al. (2020) — Deep Entity Matching with Pre-Trained Language Models",
        "uri": "https://doi.org/10.14778/3421424.3421431",
    },
    {
        "label": "Papadakis et al. (2026) — AgenticER: The Next Frontier in Entity Resolution",
        "uri": "https://doi.org/10.48550/arXiv.2607.27435",
    },
    {
        "label": "Provatorova et al. (2021) — Robustness Evaluation of Entity Disambiguation Using Prior Probes: The Case of Entity Overshadowing",
        "uri": "https://doi.org/10.18653/v1/2021.emnlp-main.820",
        "existing_id": "R2000465",
        "resource_label": "Provatorova et al. (2021) — Robustness Evaluation of Entity Disambiguation Using Prior Probes: the Case of Entity Overshadowing",
        "resource_uri": "https://doi.org/10.18653/v1/2021.emnlp-main.820",
        "resource_classes": [],
    },
    {
        "label": "Talburt & Zhou (2015) — Entity Information Life Cycle for Big Data: Master Data Management and Information Integration",
        "uri": "https://doi.org/10.1016/C2013-0-18748-X",
        "existing_id": "R2000521",
        "resource_label": "Talburt & Zhou (2015) — Entity Information Life Cycle for Big Data",
        "resource_uri": "https://doi.org/10.1016/C2013-0-18748-X",
        "resource_classes": [],
    },
    {
        "label": "Wang et al. (2025) — Match, Compare, or Select? An Investigation of Large Language Models for Entity Matching",
        "uri": "https://aclanthology.org/2025.coling-main.8/",
        "existing_id": "R2000467",
        "resource_label": "Wang et al. (2025) — Match, Compare, or Select? An Investigation of Large Language Models for Entity Matching",
        "resource_uri": "https://aclanthology.org/2025.coling-main.8/",
        "resource_classes": [],
    },
    {
        "label": "Weick, Sutcliffe & Obstfeld (2005) — Organizing and the Process of Sensemaking",
        "uri": "https://doi.org/10.1287/orsc.1050.0133",
        "existing_id": "R2000522",
        "resource_label": "Weick, Sutcliffe & Obstfeld (2005) — Organizing and the Process of Sensemaking",
        "resource_uri": "https://doi.org/10.1287/orsc.1050.0133",
        "resource_classes": [],
    },
    {
        "label": "Weng et al. (2026) — ARGUS: Defending LLM Agents Against Context-Aware Prompt Injection",
        "uri": "https://arxiv.org/abs/2605.03378",
    },
    {
        "label": "Xian et al. (2025) — On the Vulnerability of Applying Retrieval-Augmented Generation within Knowledge-Intensive Application Domains",
        "uri": "https://proceedings.mlr.press/v267/xian25a.html",
    },
    {
        "label": "Zaporojets et al. (2022) — TempEL: Linking Dynamically Evolving and Newly Emerging Entities",
        "uri": "https://doi.org/10.52202/068431-0135",
        "existing_id": "R2000468",
        "resource_label": "Zaporojets et al. (2022) — TempEL: Linking Dynamically Evolving and Newly Emerging Entities",
        "resource_uri": "https://doi.org/10.52202/068431-0135",
        "resource_classes": [],
    },
    {
        "label": "Zeakis et al. (2023) — Pre-trained Embeddings for Entity Resolution: An Experimental Analysis",
        "uri": "https://doi.org/10.14778/3598581.3598594",
    },
    {
        "label": "ISO (2020) — ISO 17442-1:2020: Financial Services — Legal Entity Identifier — Part 1: Assignment",
        "uri": "https://www.iso.org/standard/78829.html",
    },
    {
        "label": "Global Legal Entity Identifier Foundation — The Legal Entity Identifier (LEI)",
        "uri": "https://www.gleif.org/en/organizational-identity/lei-vlei/the-legal-entity-identifier-lei",
    },
    {
        "label": "Zhu & Wang (2026) — Runtime Authorization of Self-Generated Subgoals in Long-Horizon Tool-Using AI Agents",
        "uri": "https://arxiv.org/abs/2610.04975",
    },
    {
        "label": "Zhu et al. (2026) — From Business Events to Auditable Decisions: Ontology-Governed Graph Simulation for Enterprise AI",
        "uri": "https://arxiv.org/abs/2604.08603",
    },
    {
        "label": "W3C (2017) — Shapes Constraint Language (SHACL)",
        "uri": "https://www.w3.org/TR/shacl/",
    },
    {
        "label": "W3C (2013) — PROV-O: The PROV Ontology",
        "uri": "https://www.w3.org/TR/prov-o/",
    },
    {
        "label": "Santos-Grueiro (2026) — Temporary Authority, Permanent Effects: Commit-Time Authorization for LLM Agents",
        "uri": "https://arxiv.org/abs/2607.10487",
    },
    {
        "label": "Aldinucci et al. (2026) — Hard-KLAIM: Hardening MCP-Enabled Agentic Workflows with a Locality-Aware Type-and-Effect System for Trace Safety",
        "uri": "https://doi.org/10.1016/j.jlamp.2026.101191",
    },
    {
        "label": "Zhang et al. (2026) — AGATE: Provenance-Based Runtime Defense Against Compositional Attacks on LLM Agents",
        "uri": "https://arxiv.org/abs/2609.30830",
    },
    {
        "label": "Wu et al. (2026) — From Intent to Execution Grant: An Execution-Boundary Conformance Profile for High-Risk AI Actions (EBL-Core)",
        "uri": "https://arxiv.org/abs/2609.11596",
    },
    {
        "label": "Zheng & Yang (2026) — CONTINUITY: Security-Context Contracts for Composable LLM Agent Controls",
        "uri": "https://arxiv.org/abs/2609.05269",
    },
    {
        "label": "Arasu, Ré & Suciu (2009) — Large-Scale Deduplication with Constraints Using Dedupalog",
        "uri": "https://doi.org/10.1109/ICDE.2009.43",
    },
]

# The Paper uses 18 existing DIO/ODI namespace concepts already reused by
# the companion mapping, plus Entity Omission, which is discussed in the
# paper's taxonomy section but is not a constraint-binding input in the map.
CANONICAL_SUBJECTS = [
    ("Digital Identity Optimization", "DIO"),
    ("Ontology of Digital Identity", "ODI"),
    ("Minimum Viable Digital Identity Optimization", "MVDIO"),
    ("Observation Domain", "ObservationDomain"),
    ("Identity-Preserving Constraints", "IdentityPreservingConstraints"),
    ("Referential Continuity", "ReferentialContinuity"),
    ("Reconstruction Failure Mode", "ReconstructionFailureMode"),
    ("Referential Reconstruction Failure", "ReferentialReconstructionFailure"),
    ("Semantic Coherence Failure", "SemanticCoherenceFailure"),
    ("Temporal Reconstruction Failure", "TemporalReconstructionFailure"),
    ("Contextual Adequacy Failure", "ContextualAdequacyFailure"),
    ("Entity Substitution", "EntitySubstitution"),
    ("Merge Failure", "MergeFailure"),
    ("Split Failure", "SplitFailure"),
    ("Semantic Fragmentation", "SemanticFragmentation"),
    ("Temporal Discontinuity", "TemporalDiscontinuity"),
    ("Temporal Misalignment", "TemporalMisalignment"),
    ("Contextual Displacement", "ContextualDisplacement"),
    ("Entity Omission", "EntityOmission"),
]

# These are selected local mapping concepts, not additions to the canonical
# DIO/ODI Reference Vocabulary. The remaining mapping nodes are processes,
# variables, states, assumptions, controls, outcomes, or relation assertions.
LOCAL_SUBJECTS = [
    ("Apparent verification", "ApparentVerification"),
    ("Domain-governed constraint-binding function μΩ", "ConstraintBindingFunction"),
    ("Domain-configured identity-preserving constraints V_E", "DomainConfiguredConstraints"),
    ("Required proposition set q_m", "RequiredPropositionSet"),
    ("Claim-specific evidence promotion", "ClaimSpecificPromotion"),
    ("Claim-specific authorization-eligible evidence P_auth(q_m, ω)", "AuthorizationEligibleEvidenceSet"),
    ("Protected commit boundary", "ProtectedCommitBoundary"),
]


def parse_arxiv_record(xml_body: bytes) -> dict:
    """Parse the Atom entry and extract the versioned arXiv identifier."""
    atom = "http://www.w3.org/2005/Atom"
    try:
        root = ET.fromstring(xml_body)
    except ET.ParseError:
        raise common.SafeFailure("arXiv API returned invalid Atom XML.") from None

    entry = root.find(f"{{{atom}}}entry")
    if entry is None:
        raise common.SafeFailure("arXiv API returned no record for the requested identifier.")

    def value(tag: str) -> str:
        element = entry.find(f"{{{atom}}}{tag}")
        return (element.text or "").strip() if element is not None else ""

    title = " ".join(value("title").split())
    identifier = value("id")
    published = value("published")
    updated = value("updated")

    candidates = [identifier]
    for link in entry.findall(f"{{{atom}}}link"):
        href = link.attrib.get("href", "")
        if href:
            candidates.append(href)

    version = None
    pattern = re.compile(r"/abs/2610\.37407v([0-9]+)(?:$|[?#])")
    for candidate in candidates:
        match = pattern.search(candidate)
        if match:
            version = int(match.group(1))
            break

    if not title or not published or not updated:
        raise common.SafeFailure("arXiv API metadata is missing its title or version dates.")

    return {
        "title": title,
        "identifier": identifier,
        "version": version,
        "published_date": published[:10],
        "updated_date": updated[:10],
    }


def verify_arxiv_v2() -> dict:
    status, _, body = common.request_bytes(ARXIV_API_URL)
    if status != 200:
        raise common.SafeFailure(f"arXiv API verification failed with HTTP {status}.")
    record = parse_arxiv_record(body)
    if record["title"] != TITLE:
        raise common.SafeFailure("arXiv title no longer matches the approved Paper.")
    if record["version"] != 2:
        raise common.SafeFailure(
            "The latest arXiv API record is not v2; refusing to publish a different version."
        )
    if record["published_date"] != FIRST_SUBMITTED_DATE:
        raise common.SafeFailure("arXiv first-submission date changed unexpectedly.")
    if record["updated_date"] != VERSION_DATE:
        raise common.SafeFailure("arXiv v2 date changed unexpectedly.")
    return record


def predicate_by_label(token: str, label: str) -> str:
    query = urlencode({"q": label, "exact": "true", "page": 0, "size": 100})
    result = common.get_json(
        f"{common.ORKG_BASE}/api/predicates?{query}",
        headers=common.api_headers(token),
    )
    matches = [
        item for item in common.page_content(result, "ORKG predicate lookup")
        if item.get("label", "").casefold() == label.casefold()
    ]
    if len(matches) != 1:
        raise common.SafeFailure(
            f"Expected exactly one ORKG predicate named {label!r}; found {len(matches)}."
        )
    return matches[0]["id"]


def verify_reference_resource(token: str, reference: dict) -> dict:
    """Verify an existing bibliography resource against its recorded ORKG identity."""
    resource_id = reference.get("existing_id")
    if not resource_id:
        raise common.SafeFailure("An ORKG reference verification requires an existing resource ID.")

    entity = common.get_json(
        f"{common.ORKG_BASE}/api/resources/{resource_id}",
        headers=common.api_headers(token),
    )
    expected_label = reference.get("resource_label", reference["label"])
    expected_uri = reference.get("resource_uri", reference["uri"])
    expected_classes = reference.get("resource_classes")

    if (
        entity.get("id") != resource_id
        or entity.get("label") != expected_label
        or entity.get("uri") != expected_uri
    ):
        raise common.SafeFailure(
            f"ORKG bibliography resource {resource_id} differs from its audited ID, label, or URI."
        )
    if expected_classes is not None and set(entity.get("classes") or []) != set(expected_classes):
        raise common.SafeFailure(
            f"ORKG bibliography resource {resource_id} differs from its audited class set."
        )
    return entity


def resolve_reference_by_uri(token: str, reference: dict) -> dict | None:
    """Resolve a bibliography item by exact URI, preserving the existing ORKG label."""
    matches = common.find_resources_by_uri(token, reference["uri"])
    if len(matches) > 1:
        raise common.SafeFailure(
            f"Multiple ORKG bibliography resources carry URI {reference['uri']!r}; "
            "manual identity resolution is required."
        )
    if not matches:
        return None

    entity = matches[0]
    resource_id = entity.get("id")
    if not isinstance(resource_id, str) or not resource_id.startswith("R"):
        raise common.SafeFailure(
            f"ORKG resource for bibliography URI {reference['uri']!r} has no valid ID."
        )
    if entity.get("uri") != reference["uri"]:
        raise common.SafeFailure(
            f"ORKG resource {resource_id} did not retain the exact bibliography URI."
        )

    if entity.get("label") != reference["label"]:
        print(
            "EXISTING_URI_REFERENCE_LABEL_VARIANCE: "
            f"{resource_id} — retaining ORKG label {entity.get('label')!r}; "
            f"source citation label is {reference['label']!r}."
        )
    return entity


def ensure_reference_resource(token: str, reference: dict) -> tuple[str, bool]:
    """Reuse an audited ID or exact-URI resource; create only when no URI match exists."""
    if reference.get("existing_id"):
        entity = verify_reference_resource(token, reference)
        return entity["id"], False

    existing = resolve_reference_by_uri(token, reference)
    if existing is not None:
        return existing["id"], False

    resource_id = common.post_entity(
        token,
        "resources",
        {"label": reference["label"], "uri": reference["uri"]},
        "R",
        "ORKG bibliography reference creation",
    )
    entity = common.get_json(
        f"{common.ORKG_BASE}/api/resources/{resource_id}",
        headers=common.api_headers(token),
    )
    if (
        entity.get("id") != resource_id
        or entity.get("label") != reference["label"]
        or entity.get("uri") != reference["uri"]
    ):
        raise common.SafeFailure(
            f"New bibliography resource {resource_id} failed URI/label read-back."
        )
    return resource_id, True


def preflight_reference(token: str, reference: dict) -> str | None:
    if reference.get("existing_id"):
        entity = verify_reference_resource(token, reference)
        return entity["id"]
    existing = resolve_reference_by_uri(token, reference)
    return existing["id"] if existing else None


def preflight_mapping_resource(token: str) -> str | None:
    matches = common.find_resources_by_uri(token, MAPPING_URL)
    if len(matches) > 1:
        raise common.SafeFailure("Multiple ORKG resources use the mapping landing-page URI.")
    if not matches:
        return None
    item = matches[0]
    if item.get("label") != MAPPING_TITLE:
        raise common.SafeFailure("The mapping URI is already assigned to a different ORKG label.")
    if MAPPING_CLASS_ID not in (item.get("classes") or []):
        raise common.SafeFailure("The existing mapping resource is not typed as CreativeWork.")
    return item["id"]


def ensure_mapping_resource(token: str) -> tuple[str, bool]:
    existing_id = preflight_mapping_resource(token)
    if existing_id:
        return existing_id, False

    resource_id = common.post_entity(
        token,
        "resources",
        common.resource_payload(MAPPING_TITLE, MAPPING_CLASS_ID, MAPPING_URL),
        "R",
        "ORKG coordinated architecture mapping creation",
    )
    entity = common.get_json(
        f"{common.ORKG_BASE}/api/resources/{resource_id}",
        headers=common.api_headers(token),
    )
    if (
        entity.get("id") != resource_id
        or entity.get("label") != MAPPING_TITLE
        or entity.get("uri") != MAPPING_URL
        or MAPPING_CLASS_ID not in (entity.get("classes") or [])
    ):
        raise common.SafeFailure("New mapping CreativeWork failed identity read-back.")
    return resource_id, True


def subject_uri(label: str, local_id: str, namespace: str) -> str:
    return f"{namespace}{local_id}"


def preflight_subject(token: str, item: tuple[str, str], namespace: str) -> str | None:
    label, local_id = item
    existing = common.resolve_uri_resource(
        token,
        label,
        subject_uri(label, local_id, namespace),
        expected_class=common.CONCEPT_CLASS_ID,
    )
    return existing["id"] if existing else None


def ensure_subject(token: str, item: tuple[str, str], namespace: str) -> tuple[str, bool]:
    label, local_id = item
    return common.ensure_uri_resource(
        token,
        label,
        subject_uri(label, local_id, namespace),
    )


def inspect_existing_native_author_list(token: str, list_id: str) -> None:
    """Verify the native Paper authors list before resuming a partial publication."""
    if not isinstance(list_id, str) or not list_id.startswith("R"):
        raise common.SafeFailure("Existing Paper native authors edge has no valid list resource ID.")

    entity = common.get_json(
        f"{common.ORKG_BASE}/api/resources/{list_id}",
        headers=common.api_headers(token),
    )
    if entity.get("id") != list_id or "List" not in (entity.get("classes") or []):
        raise common.SafeFailure(
            "Existing Paper native authors target is not the expected ORKG List resource."
        )

    rows = common.get_statements(token, subject_id=list_id)
    triples = [
        (
            (row.get("subject") or {}).get("id"),
            (row.get("predicate") or {}).get("id"),
            (row.get("object") or {}).get("id"),
        )
        for row in rows
    ]
    if len(triples) != len(set(triples)):
        raise common.SafeFailure("Existing Paper native authors list contains duplicate statements.")

    author_ids = []
    for row in rows:
        predicate_id = (row.get("predicate") or {}).get("id")
        if predicate_id != AUTHOR_LIST_ELEMENT_PREDICATE:
            raise common.SafeFailure(
                f"Existing Paper native authors list contains an unapproved predicate {predicate_id!r}."
            )
        object_id = (row.get("object") or {}).get("id")
        if not isinstance(object_id, str):
            raise common.SafeFailure("Existing Paper native authors list contains an invalid author target.")
        author_ids.append(object_id)

    if author_ids != [AUTHOR_ID]:
        raise common.SafeFailure(
            "Existing Paper native authors list does not contain exactly the configured author."
        )


def inspect_existing_paper_graph(
    token: str,
    paper_id: str,
    cites_predicate: str,
    existing_reference_ids: set[str],
    existing_subject_ids: set[str],
    mapping_id: str | None,
    contribution_id: str | None = None,
) -> None:
    """Fail closed on unexpected existing edges while allowing resumable partial writes."""
    rows = common.get_statements(token, subject_id=paper_id)
    triples = [
        (
            (row.get("subject") or {}).get("id"),
            (row.get("predicate") or {}).get("id"),
            (row.get("object") or {}).get("id"),
        )
        for row in rows
    ]
    if len(triples) != len(set(triples)):
        raise common.SafeFailure("Existing Paper graph contains duplicate statements.")

    native_author_list_ids = []
    allowed = {
        DOI_PREDICATE: {ARXIV_DOI},
        URL_PREDICATE: {ARXIV_VERSION_URL},
        VERSION_PREDICATE: {ARXIV_VERSION},
        DATE_PREDICATE: {PUBLICATION_DATE},
        AUTHOR_PREDICATE: {AUTHOR_ID},
        FIELD_PREDICATE: {field_id for field_id, _ in RESEARCH_FIELDS},
        cites_predicate: existing_reference_ids,
        HAS_SUBJECT_PREDICATE: existing_subject_ids,
        PAPER_CONTRIBUTION_PREDICATE: {contribution_id} if contribution_id else set(),
        RELATED_TO_PREDICATE: {mapping_id} if mapping_id else set(),
    }
    for row in rows:
        predicate_id = (row.get("predicate") or {}).get("id")
        object_data = row.get("object") or {}
        object_id = object_data.get("id")
        object_label = object_data.get("label")
        if predicate_id == NATIVE_PAPER_AUTHORS_PREDICATE:
            if not isinstance(object_id, str):
                raise common.SafeFailure("Existing Paper native authors edge has an invalid list target.")
            native_author_list_ids.append(object_id)
            continue
        if predicate_id in FORBIDDEN_PAPER_PREDICATES:
            raise common.SafeFailure(
                "Existing Paper has an unexpected based-on or is-part-of edge; manual review is required."
            )
        if predicate_id not in allowed:
            raise common.SafeFailure(
                f"Existing Paper contains an unapproved predicate {predicate_id!r}."
            )
        expected = allowed[predicate_id]
        if predicate_id in {
            DOI_PREDICATE, URL_PREDICATE, VERSION_PREDICATE, DATE_PREDICATE
        }:
            if object_label not in expected:
                raise common.SafeFailure(
                    f"Existing Paper has an unexpected literal for predicate {predicate_id!r}."
                )
        elif object_id not in expected:
            raise common.SafeFailure(
                f"Existing Paper has an unexpected resource target for predicate {predicate_id!r}."
            )

    if len(native_author_list_ids) > 1:
        raise common.SafeFailure("Existing Paper has multiple native authors lists; manual reconciliation is required.")
    if native_author_list_ids:
        inspect_existing_native_author_list(token, native_author_list_ids[0])


def inspect_existing_mapping_graph(token: str, mapping_id: str) -> None:
    rows = common.get_statements(token, subject_id=mapping_id)
    triples = [
        (
            (row.get("subject") or {}).get("id"),
            (row.get("predicate") or {}).get("id"),
            (row.get("object") or {}).get("id"),
        )
        for row in rows
    ]
    if len(triples) != len(set(triples)):
        raise common.SafeFailure("Existing mapping graph contains duplicate statements.")
    allowed = {
        URL_PREDICATE: {MAPPING_URL, MAPPING_JSONLD_URL, MAPPING_TURTLE_URL},
        VERSION_PREDICATE: {MAPPING_VERSION},
        "SCHEMAORG:description": {MAPPING_DESCRIPTION},
    }
    for row in rows:
        predicate_id = (row.get("predicate") or {}).get("id")
        object_label = ((row.get("object") or {}).get("label"))
        if predicate_id not in allowed or object_label not in allowed[predicate_id]:
            raise common.SafeFailure(
                f"Existing mapping resource contains an unapproved statement for {predicate_id!r}."
            )


def preflight_problem_resource(token: str) -> str | None:
    """Resolve the one approved research-problem resource without label guessing."""
    matches = common.find_resources_by_exact_label(
        token, CONTRIBUTION_PROBLEM_LABEL
    )
    if len(matches) > 1:
        raise common.SafeFailure(
            "Multiple exact ORKG research-problem resources already exist."
        )
    if not matches:
        return None
    resource_id = matches[0].get("id")
    if not isinstance(resource_id, str):
        raise common.SafeFailure("Existing research-problem resource has no valid ID.")
    common.verify_entity(
        token,
        "resources",
        resource_id,
        CONTRIBUTION_PROBLEM_LABEL,
        expected_class=PROBLEM_CLASS_ID,
    )
    return resource_id


def ensure_problem_resource(token: str) -> tuple[str, bool]:
    existing_id = preflight_problem_resource(token)
    if existing_id:
        return existing_id, False
    resource_id, created = common.ensure_resource(
        token,
        CONTRIBUTION_PROBLEM_LABEL,
        PROBLEM_CLASS_ID,
        "research problem",
    )
    common.verify_entity(
        token,
        "resources",
        resource_id,
        CONTRIBUTION_PROBLEM_LABEL,
        expected_class=PROBLEM_CLASS_ID,
    )
    return resource_id, created


def preflight_contribution_resource(token: str) -> str | None:
    """Resolve the named native Contribution resource, failing on ambiguity."""
    matches = common.find_resources_by_exact_label(token, CONTRIBUTION_LABEL)
    if len(matches) > 1:
        raise common.SafeFailure(
            "Multiple exact ORKG Contribution resources already exist."
        )
    if not matches:
        return None
    resource_id = matches[0].get("id")
    if not isinstance(resource_id, str):
        raise common.SafeFailure("Existing Contribution resource has no valid ID.")
    common.verify_entity(
        token,
        "resources",
        resource_id,
        CONTRIBUTION_LABEL,
        expected_class=CONTRIBUTION_CLASS_ID,
    )
    return resource_id


def ensure_contribution_resource(token: str) -> tuple[str, bool]:
    existing_id = preflight_contribution_resource(token)
    if existing_id:
        return existing_id, False
    resource_id, created = common.ensure_resource(
        token,
        CONTRIBUTION_LABEL,
        CONTRIBUTION_CLASS_ID,
        "Contribution",
    )
    common.verify_entity(
        token,
        "resources",
        resource_id,
        CONTRIBUTION_LABEL,
        expected_class=CONTRIBUTION_CLASS_ID,
    )
    return resource_id, created


def inspect_existing_contribution_graph(
    token: str,
    contribution_id: str,
    problem_id: str | None,
) -> None:
    """Allow only the approved summary and research-problem edges on resume."""
    rows = common.get_statements(token, subject_id=contribution_id)
    triples = [
        (
            (row.get("subject") or {}).get("id"),
            (row.get("predicate") or {}).get("id"),
            (row.get("object") or {}).get("id"),
        )
        for row in rows
    ]
    if len(triples) != len(set(triples)):
        raise common.SafeFailure(
            "Existing native Contribution graph contains duplicate statements."
        )
    allowed = {
        CONTRIBUTION_DESCRIPTION_PREDICATE: {CONTRIBUTION_DESCRIPTION},
        CONTRIBUTION_PROBLEM_PREDICATE: {problem_id} if problem_id else set(),
    }
    for row in rows:
        predicate_id = (row.get("predicate") or {}).get("id")
        object_data = row.get("object") or {}
        if predicate_id not in allowed:
            raise common.SafeFailure(
                f"Existing native Contribution contains an unapproved predicate {predicate_id!r}."
            )
        if predicate_id == CONTRIBUTION_DESCRIPTION_PREDICATE:
            if object_data.get("label") not in allowed[predicate_id]:
                raise common.SafeFailure(
                    "Existing native Contribution has an unexpected description."
                )
        elif object_data.get("id") not in allowed[predicate_id]:
            raise common.SafeFailure(
                "Existing native Contribution points to an unexpected research problem."
            )


def verify_native_paper_contribution(
    token: str,
    paper_id: str,
    contribution_id: str,
) -> dict:
    """Verify that ORKG's Paper API exposes the native Contribution relationship."""
    paper = common.get_json(
        f"{common.ORKG_BASE}/api/papers/{paper_id}",
        headers=common.api_headers(token),
    )
    contributions = paper.get("contributions")
    if not isinstance(contributions, list):
        raise common.SafeFailure(
            "ORKG Paper API did not return a native contributions collection."
        )
    matches = [
        item for item in contributions
        if isinstance(item, dict) and item.get("id") == contribution_id
    ]
    if len(contributions) != 1 or len(matches) != 1:
        raise common.SafeFailure(
            "ORKG Paper API does not expose exactly the approved native Contribution."
        )
    if matches[0].get("label") != CONTRIBUTION_LABEL:
        raise common.SafeFailure(
            "ORKG Paper API returned an unexpected native Contribution label."
        )
    return paper


def ensure_literal_statement(
    token: str,
    subject_id: str,
    predicate_id: str,
    value: str,
    datatype: str,
    statements: list[tuple[str, str, str, str]],
) -> None:
    literal_id, _ = common.ensure_literal(token, value, datatype)
    statement_id, _ = common.ensure_statement(
        token, subject_id, predicate_id, literal_id
    )
    statements.append((statement_id, subject_id, predicate_id, literal_id))


def ensure_paper_version_literal_statement(
    token: str,
    subject_id: str,
    statements: list[tuple[str, str, str, str]],
) -> None:
    """Reuse a verified equivalent ORKG literal when the exact v2 value is duplicated."""
    matches = common.find_literals_by_exact_label(
        token, ARXIV_VERSION, "xsd:string"
    )
    if len(matches) <= 1:
        literal_id, _ = common.ensure_literal(
            token, ARXIV_VERSION, "xsd:string"
        )
    else:
        verified_literals = []
        for item in matches:
            literal_id = item.get("id")
            if not isinstance(literal_id, str) or not literal_id.startswith("L"):
                raise common.SafeFailure(
                    "An exact v2 ORKG literal has no valid literal ID."
                )
            literal = common.get_json(
                f"{common.ORKG_BASE}/api/literals/{literal_id}",
                headers=common.api_headers(token),
            )
            if (
                literal.get("id") != literal_id
                or literal.get("label") != ARXIV_VERSION
                or literal.get("datatype") != "xsd:string"
            ):
                raise common.SafeFailure(
                    f"Existing ORKG literal {literal_id} failed exact v2 value verification."
                )
            verified_literals.append(literal)

        # ORKG stores literal nodes by ID, but identical lexical forms with the
        # same datatype have the same RDF literal value. Reuse the earliest
        # verified node deterministically; do not create another duplicate.
        selected = min(
            verified_literals,
            key=lambda item: (
                item.get("created_at") or "",
                item["id"],
            ),
        )
        literal_id = selected["id"]
        print(
            "EQUIVALENT_LITERAL_REUSE: "
            f"{len(verified_literals)} exact 'v2' xsd:string literals verified; "
            f"reusing {literal_id} (created_at={selected.get('created_at') or 'not supplied'})."
        )

    statement_id, _ = common.ensure_statement(
        token, subject_id, VERSION_PREDICATE, literal_id
    )
    statements.append((statement_id, subject_id, VERSION_PREDICATE, literal_id))


def exact_objects(rows: list[dict], predicate_id: str) -> set[str]:
    return {
        (row.get("object") or {}).get("id")
        for row in rows
        if (row.get("predicate") or {}).get("id") == predicate_id
    }


def exact_literal_values(rows: list[dict], predicate_id: str) -> set[str]:
    return {
        (row.get("object") or {}).get("label")
        for row in rows
        if (row.get("predicate") or {}).get("id") == predicate_id
    }


def main() -> int:
    write_started = False
    paper_id = None
    mapping_id = None

    try:
        print("ORKG Publish Constraining the Commit Boundary — arXiv v2")
        arxiv = verify_arxiv_v2()

        token = common.obtain_token()
        user = common.get_json(
            f"{common.ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        for endpoint, entity_id, label in [
            ("classes", PAPER_CLASS_ID, "Paper"),
            ("classes", MAPPING_CLASS_ID, "CreativeWork"),
            ("classes", CONTRIBUTION_CLASS_ID, "Contribution"),
            ("classes", PROBLEM_CLASS_ID, "Problem"),
            ("classes", "List", "List"),
            ("classes", common.CONCEPT_CLASS_ID, "concept"),
            ("resources", AUTHOR_ID, AUTHOR_LABEL),
            *[
                ("resources", field_id, field_label)
                for field_id, field_label in RESEARCH_FIELDS
            ],
        ]:
            expected_class = (
                "Author" if entity_id == AUTHOR_ID
                else "ResearchField" if endpoint == "resources"
                else None
            )
            common.verify_entity(
                token,
                endpoint,
                entity_id,
                label,
                expected_class=expected_class,
            )

        for predicate_id, label in [
            (DOI_PREDICATE, "doi"),
            (URL_PREDICATE, "url"),
            (AUTHOR_PREDICATE, "author"),
            (DATE_PREDICATE, "publication date"),
            (FIELD_PREDICATE, "research field"),
            (VERSION_PREDICATE, "version"),
            ("SCHEMAORG:description", "description"),
            (HAS_SUBJECT_PREDICATE, "has subject"),
            (PAPER_CONTRIBUTION_PREDICATE, "contribution"),
            (CONTRIBUTION_DESCRIPTION_PREDICATE, "description"),
            (CONTRIBUTION_PROBLEM_PREDICATE, "research problem"),
            (RELATED_TO_PREDICATE, "related to"),
            (NATIVE_PAPER_AUTHORS_PREDICATE, "authors"),
            (AUTHOR_LIST_ELEMENT_PREDICATE, "has list element"),
        ]:
            common.verify_entity(token, "predicates", predicate_id, label)
        cites_predicate = predicate_by_label(token, CITES_LABEL)

        existing_papers = common.find_resources_by_exact_label(token, TITLE)
        if len(existing_papers) > 1:
            raise common.SafeFailure("Multiple exact-title ORKG Paper resources already exist.")
        if existing_papers:
            paper = common.verify_entity(
                token, "resources", existing_papers[0]["id"], TITLE,
                expected_class=PAPER_CLASS_ID,
            )
            expected_paper_ids = {paper["id"]}
        else:
            expected_paper_ids = set()

        doi_literals = common.find_literals_by_exact_label(
            token, ARXIV_DOI, "xsd:string"
        )
        if len(doi_literals) > 1:
            raise common.SafeFailure("Multiple exact arXiv DOI literals already exist.")
        if doi_literals:
            linked = common.get_statements(
                token,
                predicate_id=DOI_PREDICATE,
                object_id=doi_literals[0]["id"],
            )
            foreign = {
                (row.get("subject") or {}).get("id")
                for row in linked
            } - expected_paper_ids
            if foreign:
                raise common.SafeFailure(
                    "The arXiv DOI is already assigned to another ORKG resource."
                )

        existing_reference_ids = set()
        for reference in REFERENCES:
            resource_id = preflight_reference(token, reference)
            if resource_id:
                existing_reference_ids.add(resource_id)

        existing_subject_ids = set()
        for item in CANONICAL_SUBJECTS:
            resource_id = preflight_subject(token, item, VOCAB_NAMESPACE)
            if resource_id:
                existing_subject_ids.add(resource_id)
        for item in LOCAL_SUBJECTS:
            resource_id = preflight_subject(token, item, MAPPING_NAMESPACE)
            if resource_id:
                existing_subject_ids.add(resource_id)

        mapping_id = preflight_mapping_resource(token)
        if mapping_id:
            inspect_existing_mapping_graph(token, mapping_id)

        problem_id = preflight_problem_resource(token)
        contribution_id = preflight_contribution_resource(token)
        if contribution_id:
            inspect_existing_contribution_graph(token, contribution_id, problem_id)

        if existing_papers:
            inspect_existing_paper_graph(
                token,
                existing_papers[0]["id"],
                cites_predicate,
                existing_reference_ids,
                existing_subject_ids,
                mapping_id,
                contribution_id,
            )

        write_started = True

        paper_id, paper_created = common.ensure_resource(
            token, TITLE, PAPER_CLASS_ID, "Paper"
        )
        paper = common.get_json(
            f"{common.ORKG_BASE}/api/resources/{paper_id}",
            headers=common.api_headers(token),
        )
        if (
            paper.get("id") != paper_id
            or paper.get("label") != TITLE
            or PAPER_CLASS_ID not in (paper.get("classes") or [])
        ):
            raise common.SafeFailure("Paper resource failed identity read-back.")

        native_author_metadata = common.update_paper_authors(
            token, paper_id, TITLE
        )

        # Native Paper contributions are separate resources linked by P31.
        # The existing 73 Paper-level statements remain in place and are not
        # copied into or replaced by this Contribution node.
        problem_id, problem_created = ensure_problem_resource(token)
        contribution_id, contribution_created = ensure_contribution_resource(token)

        mapping_id, mapping_created = ensure_mapping_resource(token)

        reference_nodes = []
        reference_ids = set()
        for reference in REFERENCES:
            resource_id, created = ensure_reference_resource(token, reference)
            entity = common.get_json(
                f"{common.ORKG_BASE}/api/resources/{resource_id}",
                headers=common.api_headers(token),
            )
            reference_ids.add(resource_id)
            reference_nodes.append({
                "id": resource_id,
                "label": entity.get("label"),
                "citation_label": reference["label"],
                "uri": reference["uri"],
                "resource_uri": entity.get("uri"),
                "classes": entity.get("classes") or [],
                "created_in_this_run": created,
            })

        subject_nodes = []
        subject_ids = set()
        for item in CANONICAL_SUBJECTS:
            resource_id, created = ensure_subject(token, item, VOCAB_NAMESPACE)
            subject_ids.add(resource_id)
            subject_nodes.append({
                "id": resource_id,
                "label": item[0],
                "uri": subject_uri(item[0], item[1], VOCAB_NAMESPACE),
                "namespace": "DIO/ODI canonical vocabulary",
                "created_in_this_run": created,
            })
        for item in LOCAL_SUBJECTS:
            resource_id, created = ensure_subject(token, item, MAPPING_NAMESPACE)
            subject_ids.add(resource_id)
            subject_nodes.append({
                "id": resource_id,
                "label": item[0],
                "uri": subject_uri(item[0], item[1], MAPPING_NAMESPACE),
                "namespace": "Agentic ER mapping local namespace",
                "created_in_this_run": created,
            })

        paper_statements: list[tuple[str, str, str, str]] = []
        ensure_literal_statement(
            token, paper_id, DOI_PREDICATE, ARXIV_DOI, "xsd:string",
            paper_statements,
        )
        ensure_literal_statement(
            token, paper_id, URL_PREDICATE, ARXIV_VERSION_URL, "xsd:anyURI",
            paper_statements,
        )
        ensure_paper_version_literal_statement(
            token, paper_id, paper_statements
        )
        ensure_literal_statement(
            token, paper_id, DATE_PREDICATE, PUBLICATION_DATE, "xsd:date",
            paper_statements,
        )

        statement_id, _ = common.ensure_statement(
            token, paper_id, AUTHOR_PREDICATE, AUTHOR_ID
        )
        paper_statements.append((statement_id, paper_id, AUTHOR_PREDICATE, AUTHOR_ID))

        for field_id, _ in RESEARCH_FIELDS:
            statement_id, _ = common.ensure_statement(
                token, paper_id, FIELD_PREDICATE, field_id
            )
            paper_statements.append(
                (statement_id, paper_id, FIELD_PREDICATE, field_id)
            )

        citation_edges = []
        for node in reference_nodes:
            statement_id, _ = common.ensure_statement(
                token, paper_id, cites_predicate, node["id"]
            )
            paper_statements.append(
                (statement_id, paper_id, cites_predicate, node["id"])
            )
            citation_edges.append({
                "target_id": node["id"],
                "label": node["label"],
                "citation_label": node["citation_label"],
                "uri": node["uri"],
                "resource_uri": node["resource_uri"],
                "classes": node["classes"],
                "predicate": "cites",
            })

        for node in subject_nodes:
            statement_id, _ = common.ensure_statement(
                token, paper_id, HAS_SUBJECT_PREDICATE, node["id"]
            )
            paper_statements.append(
                (statement_id, paper_id, HAS_SUBJECT_PREDICATE, node["id"])
            )

        related_statement, _ = common.ensure_statement(
            token, paper_id, RELATED_TO_PREDICATE, mapping_id
        )
        paper_statements.append(
            (related_statement, paper_id, RELATED_TO_PREDICATE, mapping_id)
        )

        contribution_edge, _ = common.ensure_statement(
            token, paper_id, PAPER_CONTRIBUTION_PREDICATE, contribution_id
        )
        paper_statements.append(
            (contribution_edge, paper_id, PAPER_CONTRIBUTION_PREDICATE, contribution_id)
        )

        contribution_statements: list[tuple[str, str, str, str]] = []
        ensure_literal_statement(
            token,
            contribution_id,
            CONTRIBUTION_DESCRIPTION_PREDICATE,
            CONTRIBUTION_DESCRIPTION,
            "xsd:string",
            contribution_statements,
        )
        problem_edge, _ = common.ensure_statement(
            token,
            contribution_id,
            CONTRIBUTION_PROBLEM_PREDICATE,
            problem_id,
        )
        contribution_statements.append(
            (problem_edge, contribution_id, CONTRIBUTION_PROBLEM_PREDICATE, problem_id)
        )

        mapping_statements: list[tuple[str, str, str, str]] = []
        for mapping_url in [
            MAPPING_URL, MAPPING_JSONLD_URL, MAPPING_TURTLE_URL
        ]:
            ensure_literal_statement(
                token, mapping_id, URL_PREDICATE, mapping_url, "xsd:anyURI",
                mapping_statements,
            )
        ensure_literal_statement(
            token, mapping_id, VERSION_PREDICATE, MAPPING_VERSION, "xsd:string",
            mapping_statements,
        )
        ensure_literal_statement(
            token, mapping_id, "SCHEMAORG:description", MAPPING_DESCRIPTION,
            "xsd:string", mapping_statements,
        )

        for statement_id, subject_id, predicate_id, object_id in (
            paper_statements + contribution_statements + mapping_statements
        ):
            common.verify_statement(
                token, statement_id, subject_id, predicate_id, object_id
            )

        final_paper_rows = common.get_statements(token, subject_id=paper_id)
        final_contribution_rows = common.get_statements(
            token, subject_id=contribution_id
        )
        final_mapping_rows = common.get_statements(token, subject_id=mapping_id)

        if exact_literal_values(final_paper_rows, DOI_PREDICATE) != {ARXIV_DOI}:
            raise common.SafeFailure("Final Paper DOI metadata does not match arXiv.")
        if exact_literal_values(final_paper_rows, URL_PREDICATE) != {ARXIV_VERSION_URL}:
            raise common.SafeFailure("Final Paper URL does not point exclusively to arXiv v2.")
        if exact_literal_values(final_paper_rows, VERSION_PREDICATE) != {ARXIV_VERSION}:
            raise common.SafeFailure("Final Paper version metadata is not exactly v2.")
        if exact_literal_values(final_paper_rows, DATE_PREDICATE) != {PUBLICATION_DATE}:
            raise common.SafeFailure("Final Paper publication/version date did not verify.")
        if exact_objects(final_paper_rows, AUTHOR_PREDICATE) != {AUTHOR_ID}:
            raise common.SafeFailure("Final Paper author edge did not verify.")
        if exact_objects(final_paper_rows, FIELD_PREDICATE) != {
            field_id for field_id, _ in RESEARCH_FIELDS
        }:
            raise common.SafeFailure("Final Paper research-field graph differs from the approved set.")
        if exact_objects(final_paper_rows, cites_predicate) != reference_ids:
            raise common.SafeFailure("Final Paper citation graph does not contain exactly the 37 v2 references.")
        if exact_objects(final_paper_rows, HAS_SUBJECT_PREDICATE) != subject_ids:
            raise common.SafeFailure("Final Paper has-subject graph differs from the approved concept set.")
        if exact_objects(final_paper_rows, RELATED_TO_PREDICATE) != {mapping_id}:
            raise common.SafeFailure("Paper is not linked to exactly the coordinated mapping resource.")
        if exact_objects(final_paper_rows, PAPER_CONTRIBUTION_PREDICATE) != {contribution_id}:
            raise common.SafeFailure("Paper is not linked to exactly the approved native Contribution.")
        contribution_predicates = {
            (row.get("predicate") or {}).get("id") for row in final_contribution_rows
        }
        if contribution_predicates != {
            CONTRIBUTION_DESCRIPTION_PREDICATE, CONTRIBUTION_PROBLEM_PREDICATE
        }:
            raise common.SafeFailure("Native Contribution has an unexpected predicate set.")
        if exact_literal_values(
            final_contribution_rows, CONTRIBUTION_DESCRIPTION_PREDICATE
        ) != {CONTRIBUTION_DESCRIPTION}:
            raise common.SafeFailure("Native Contribution description did not verify.")
        if exact_objects(
            final_contribution_rows, CONTRIBUTION_PROBLEM_PREDICATE
        ) != {problem_id}:
            raise common.SafeFailure("Native Contribution research-problem edge did not verify.")
        paper_api = verify_native_paper_contribution(
            token, paper_id, contribution_id
        )
        if exact_objects(final_paper_rows, "wikidata:P144") or exact_objects(final_paper_rows, "P49028"):
            raise common.SafeFailure("Final Paper contains a forbidden based-on or is-part-of relation.")

        if exact_literal_values(final_mapping_rows, URL_PREDICATE) != {
            MAPPING_URL, MAPPING_JSONLD_URL, MAPPING_TURTLE_URL
        }:
            raise common.SafeFailure("Final mapping URL set did not verify.")
        if exact_literal_values(final_mapping_rows, VERSION_PREDICATE) != {MAPPING_VERSION}:
            raise common.SafeFailure("Final mapping version is not exactly 0.3.1.")
        if exact_literal_values(final_mapping_rows, "SCHEMAORG:description") != {
            MAPPING_DESCRIPTION
        }:
            raise common.SafeFailure("Final mapping description did not verify.")

        print("PUBLICATION_RESULT: SUCCESS")
        print(json.dumps({
            "paper_id": paper_id,
            "paper_url": f"{common.ORKG_BASE}/resource/{paper_id}",
            "title": TITLE,
            "doi": ARXIV_DOI,
            "arxiv_version": ARXIV_VERSION,
            "arxiv_version_url": ARXIV_VERSION_URL,
            "first_submitted_date": FIRST_SUBMITTED_DATE,
            "version_date": VERSION_DATE,
            "publication_date_recorded": PUBLICATION_DATE,
            "author_id": AUTHOR_ID,
            "native_author_metadata": native_author_metadata,
            "research_fields": [label for _, label in RESEARCH_FIELDS],
            "citation_count": len(citation_edges),
            "citations": citation_edges,
            "canonical_dio_odi_subject_count": len(CANONICAL_SUBJECTS),
            "local_mapping_subject_count": len(LOCAL_SUBJECTS),
            "subject_count": len(subject_nodes),
            "subjects": subject_nodes,
            "native_contribution": {
                "id": contribution_id,
                "label": CONTRIBUTION_LABEL,
                "problem_id": problem_id,
                "problem_label": CONTRIBUTION_PROBLEM_LABEL,
                "description": CONTRIBUTION_DESCRIPTION,
                "resource_created": contribution_created,
                "problem_resource_created": problem_created,
                "statement_count": len(final_contribution_rows),
                "paper_api_contribution_count": len(paper_api.get("contributions") or []),
            },
            "mapping_resource_id": mapping_id,
            "mapping_url": MAPPING_URL,
            "mapping_version": MAPPING_VERSION,
            "mapping_resource_created": mapping_created,
            "paper_resource_created": paper_created,
            "paper_statement_count": len(final_paper_rows),
            "mapping_statement_count": len(final_mapping_rows),
            "forbidden_derivation_edges": 0,
            "verification": "VERIFIED",
            "arxiv_api_record": arxiv,
        }, ensure_ascii=False, indent=2))
        return 0

    except common.SafeFailure as exc:
        print(f"PUBLICATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(
                "IMPORTANT: ORKG writes may have been attempted. "
                f"Paper ID: {paper_id or 'unknown'}; mapping ID: {mapping_id or 'unknown'}. "
                "Inspect both resources before retrying.",
                file=sys.stderr,
            )
        return 1
    except Exception as exc:
        print(
            f"PUBLICATION_RESULT: FAILED — unexpected {type(exc).__name__}; "
            "sensitive details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print(
                "IMPORTANT: ORKG writes may have been attempted. "
                f"Paper ID: {paper_id or 'unknown'}; mapping ID: {mapping_id or 'unknown'}. "
                "Inspect both resources before retrying.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
