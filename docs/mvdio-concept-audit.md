# MVDIO full-paper concept audit

**Source:** Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity, Zenodo DOI [10.5281/zenodo.23226205](https://doi.org/10.5281/zenodo.23226205), v1.0.0.

**Reference authority:** DIO/ODI Reference Vocabulary v0.2.2, canonical SKOS file `vocabulary/dio-odi-skos.ttl`, plus `docs/terminology.md` and `docs/source-map.md`. This audit reuses the vocabulary's stable namespace:
`https://vocab.danielberanek.cz/dio-odi/#`.

## 1. Publication-level assertions

The MVDIO Paper is a distinct scholarly resource, not a replacement for the Manifest or the DIO/ODI Reference Vocabulary.

- Canonical DOI: `10.5281/zenodo.23226205` (Concept DOI and v1.0.0).
- Secondary manifestations: SSRN `10.2139/ssrn.7582778`; ResearchGate `10.13140/RG.2.2.10967.43682`; Figshare `10.6084/m9.figshare.34231965`.
- Zenodo publication date: `2026-10-08`.
- Author: Daniel Beránek, existing ORKG Author `R2000438`.
- Zenodo explicitly records MVDIO as derived from the canonical Manifest Dataset `10.5281/zenodo.21610934`.
- MVDIO's References section contains exactly 12 entries. Only those entries receive `cites` edges. The Manifest Dataset is both a cited reference and the explicit `based on` target; these are distinct semantics.
- MVDIO does not cite the later Taxonomic Note (DOI `10.5281/zenodo.23269323`) or the Crisis paper merely because they are conceptually related. The Taxonomic Note post-dates MVDIO.

## 2. Existing vocabulary concepts to reuse

Every concept below already has a stable URI in the canonical Reference Vocabulary. ORKG publication must reuse the URI, not create a second identity from a bare label.

### 2.1 Discipline, analytical model and field

| Label | Canonical concept URI | MVDIO role |
|---|---|---|
| Digital Identity Optimization | `#DIO` | Applied discipline |
| Minimum Viable Digital Identity Optimization | `#MVDIO` | Coarse-grained analytical model |
| Semantic Field | `#SemanticField` | Shared configuration of mutually conditioned dimensions; not a physical field or substance |
| K6 Semantic Connectome | `#K6` | Finer-grained candidate model within one Semantic Field |

### 2.2 Minimal analytical and observation model

| Label | Canonical concept URI | Boundary / role |
|---|---|---|
| Referential Continuity | `#ReferentialContinuity` | Same referent can persist through change |
| Distributed Digital Representational State | `#DistributedRepresentationalState` | Distributed observable representations of an entity |
| Observer | `#Observer` | Human or machine observer and its processing mechanism |
| Observation Domain | `#ObservationDomain` | Bounded set of observational situations |
| Reconstruction Mechanism | `#ReconstructionMechanism` | Mechanism through which representational changes alter reconstruction |
| DIO Problem | `#DIOProblem` | Inadequacy relative to a legitimate objective in a defined domain |
| DIO Intervention | `#DIOIntervention` | Intentional change to representational state or relations |

### 2.3 Identity-preserving conditions and variation

| Label | Canonical concept URI | Boundary / role |
|---|---|---|
| Identity-Preserving Constraints | `#IdentityPreservingConstraints` | Current collective, domain-configured set |
| Identity-Preserving Constraint | `#IdentityPreservingConstraint` | Separate historical singular concept; do not merge or assert equivalence |
| Essential Vector | `#EssentialVector` | Minimal relevant core of identity-preserving constraints; not metaphysical essence or necessarily a numerical vector |
| Identity-Preserving Variation | `#IdentityPreservingVariation` | Legitimate contextual variation preserving referential continuity and compatibility |

The singular and collective constraint concepts have separate URIs. The vocabulary explicitly records that no semantic relation between them is asserted; do not add one in ORKG.

### 2.4 K6 dimensions

The K6 resource has six analytically distinguishable dimensions:

| Dimension | Canonical concept URI |
|---|---|
| Entity | `#EntityDimension` |
| Representation | `#RepresentationDimension` |
| Interpretation | `#InterpretationDimension` |
| Trust | `#TrustDimension` |
| Relationship | `#RelationshipDimension` |
| Reconstruction | `#ReconstructionDimension` |

The vocabulary expresses these as parts of K6. They are not a sequential pipeline. Trust and Relationship are distinct but mutually related dimensions. K6 is a candidate finer-grained decomposition, not a proven complete ontology. Time is not a seventh dimension; it indexes change across the six dimensions.

### 2.5 Failure, anomaly and robustness concepts

The MVDIO source and the current vocabulary distinguish these concepts:

- **MVDIO-source failure concepts:** Merge Failure (`#MergeFailure`), Split Failure (`#SplitFailure`), Semantic Fragmentation (`#SemanticFragmentation`), Temporal Discontinuity (`#TemporalDiscontinuity`), Temporal Misalignment (`#TemporalMisalignment`), Contextual Displacement (`#ContextualDisplacement`).
- **Historical grouping label:** Entity Resolution Anomaly (`#EntityResolutionAnomaly`). It is retained for historical traceability, not as the current parent category of the former anomaly concepts. Do not encode it as a `has subcategory` parent of Identity Collapse, Semantic Fragmentation, Temporal Discontinuity and Semantic Vulnerability.
- **Phenomenon-level concept:** Identity Collapse (`#IdentityCollapse`). It is not a parent or synonym of any individual failure mode. No causal, constitutive, exhaustive or necessary relationship is asserted.
- **Robustness/risk property:** Semantic Vulnerability (`#SemanticVulnerability`), not a realized failure mode.
- **Related mechanism/concept:** Reconstruction Capture (`#ReconstructionCapture`), where a small subset of representations has disproportionate influence over reconstruction. Its exact relation to Semantic Vulnerability remains deliberately under-specified.
- **Semantic Robustness** (`#SemanticRobustness`) is present in the current vocabulary with the Taxonomic Note as its source. Before asserting that MVDIO itself introduces or defines it, verify the exact occurrence and role in the MVDIO primary text. Do not infer source attribution from a later keyword profile alone.

The later Taxonomic Note adds the formal four-branch Reconstruction Failure Modes hierarchy and the Entity Substitution / Entity Omission concepts. Its canonical vocabulary labels are singular: Reconstruction Failure Mode, Referential Reconstruction Failure, Semantic Coherence Failure, Temporal Reconstruction Failure and Contextual Adequacy Failure. Those later taxonomic resources must not be retroactively represented as MVDIO's own hierarchy or bibliography.

## 3. MVDIO dynamics: concepts versus analytical vocabulary

The paper discusses history/memory, statefulness, inertia, path dependence and reflexivity as aspects of diachronic dynamics. These expressions are not currently separate concept resources in the v0.2.2 SKOS inventory. They should remain documented analytical terms in the MVDIO audit, not be minted as new ORKG concept resources or stable vocabulary URIs without a separate vocabulary-governance decision.

The same applies to contextual adequacy, mutual compatibility, multi-objective optimization, the absence of a universal scalar objective/global optimum, falsifiability and limits of formalization: they are important claims or analytical conditions, but the paper's mention alone does not make each a separately modeled concept.

## 4. Terminology exclusions

The exact phrases **Semantic Connector** and **Latent Semantic Space** do not occur in the MVDIO primary text and are not concepts in the current Reference Vocabulary. The MVDIO terms are **Semantic Connectome (K6)** and **Semantic Field**. Do not create the former labels or substitute them for the latter.

## 5. Relationship policy for the ORKG graph

1. Reuse concept resources by canonical URI, not label-only matching. The canonical namespace is `https://vocab.danielberanek.cz/dio-odi/#`.
2. Link the MVDIO Paper to concepts it substantively discusses using an ORKG predicate whose exact semantics are verified before writes (for example, the existing `addresses` relation where appropriate). Do not use a generic relation to imply definition, authorship, causation or taxonomic membership.
3. The Reference Vocabulary asserts K6 `dcterms:hasPart` to its six dimensions, with reciprocal `dcterms:isPartOf` statements. ORKG exposes two exact `has part` predicates (`P17`, `P5085`); `P17` describes a CreativeWork-to-CreativeWork relation, while `P5085` has no description. Because neither is an unambiguous fit for a concept-to-concept model relation, do not assert a K6-to-dimension edge in ORKG. The canonical Vocabulary URI mappings and the SKOS part-whole relations preserve the model without weakening predicate semantics.
4. Preserve explicit relatedness separately from hierarchy. In particular, Trust ↔ Relationship are distinct but coupled; Semantic Vulnerability is outside the failure hierarchy; Reconstruction Capture is related but not formally subsumed by Semantic Vulnerability.
5. Keep MVDIO's bibliographic `cites` edges strictly to its 12 References entries. Keep the explicit `based on` edge to Manifest as a separate relation.
6. Keep the later Taxonomic Note's hierarchy in its own publisher/workflow. Do not turn the historical Entity Resolution Anomaly grouping into a current parent hierarchy. Reuse the same concept URIs for shared concepts; do not create duplicate concept nodes or retroactive citations.
7. Preflight every predicate by exact label and expected direction; abort on missing or ambiguous matches. Verify every written statement by production read-back.
8. Preserve provenance at concept level. Where the vocabulary identifies a concept as originating in the Manifest, Crisis, MVDIO or Taxonomic Note, do not overwrite that source history with the current paper's mention.

## 6. Implementation consequences

- The earlier MVDIO publisher draft used the Manifest hub URL for Identity Collapse. The current Draft PR implementation corrects this and maps the 30 MVDIO concepts to their canonical Vocabulary URIs. The workflow has not been run.
- The Taxonomic Note publisher currently creates label-only concept resources. It must be revised to reuse the same canonical concept URIs before it is eligible for production.
- The MVDIO and Taxonomic Note publishers now share a URI-aware concept-resolution helper. Their concept URI maps must remain synchronized with the canonical SKOS IDs and the cross-repository mapping registry.
- No production workflow is to be run until the complete model, predicate mapping, tests and read-back expectations have been reviewed.
