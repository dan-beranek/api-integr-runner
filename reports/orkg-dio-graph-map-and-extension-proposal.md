# ORKG DIO/ODI graph map and proposed extension

**Status:** analysis artifact only; no ORKG writes performed.  
**Audit snapshot:** 2026-12-14, extractor schema 0.2.0.  
**Source inventory:** 286 nodes, 431 statements, 78 visited resource IDs, 67 seeds; not truncated.  
**Source artifact:** workflow run https://github.com/dan-beranek/api-integr-runner/actions/runs/49414250390

## 1. Scope and evidence

This proposal combines the read-only ORKG inventory with the current source-of-truth files in:

- `dan-beranek/dio-odi-reference-model/integrations/orkg/concept-mapping.json` (registry 0.4.0, reviewed 2026-12-13);
- `dan-beranek/dio-odi-reference-model/vocabulary/dio-odi-skos.ttl` (Reference Vocabulary 0.2.2);
- `dan-beranek/dio-measurement-framework/data/framework.json`;
- `dan-beranek/dio-measurement-framework/data/metrics.json` and `data/metrics/*.json`;
- `dan-beranek/dio-measurement-framework/data/methods.json`.

The inventory retains original ORKG resource and statement IDs, literals, timestamps and creator metadata. This document proposes changes; it does not create, edit or delete ORKG records.

## 2. Current graph map

### Core and manifesto

- DIO hub concept: `R2000441`.
- Canonical SKOS DIO concept: `R2000483`.
- Canonical SKOS ODI concept: `R2001034`.
- Manifest canonical multilingual dataset: `R2000442`.
- DIO conceptual-framework paper and contribution: `R2000437` → `R2000440`.
- DIO's related-work spine is connected to the hub by explicit `related to` statements.

The distinction between `R2000441` and `R2000483` is intentional in the current data: the former is the project-level DIO resource, the latter is the mapped vocabulary concept. They should not be merged merely because their labels are similar.

### MVDIO and Semantic Connectome

- MVDIO paper: `R2000482`; its contribution/problem resources include `R2001066` and `R2001067`.
- Semantic Field: `R2000485`.
- K6 Semantic Connectome: `R2000486`.
- Six dimension resources: Entity `R2000487`, Representation `R2000488`, Interpretation `R2000489`, Trust `R2000490`, Relationship `R2000491`, Reconstruction `R2000492`.
- Existing `has part` statements connect `R2000486` to those six dimensions.

**Terminology correction:** the established project rule is to use “Semantic Connectome” as the general concept name and retain “K6” only for the complete six-vertex graph/geometric representation. Keep the stable canonical URI `#K6` and the existing ORKG resource ID `R2000486`; do not mint a replacement resource. The current SKOS preferred label (“K6 Semantic Connectome”) and ORKG label are stale relative to that decision and should be updated to “Semantic Connectome” when the vocabulary/registry change is prepared. Preserve “K6” as a historical/technical designation where the full graph representation is explicitly meant.

### Entity Resolution Crisis and Reconstruction Failure Modes

- Crisis paper: `R2000463`; anomaly concept: `R2000525`.
- Taxonomy paper: `R2000524`; root concept: `R2000526`.
- Four top-level branches: Referential `R2000527`, Semantic Coherence `R2000528`, Temporal `R2000529`, Contextual Adequacy `R2000530`.
- Leaf concepts include Entity Substitution `R2000531`, Entity Omission `R2000532`, Merge Failure `R2000504`, Split Failure `R2000505`, Semantic Fragmentation `R2000506`, Temporal Discontinuity `R2000507`, Temporal Misalignment `R2000508`, Contextual Displacement `R2000509`.
- Identity Collapse `R2000510`, Semantic Vulnerability `R2000511`, Semantic Robustness `R2000533`, and Reconstruction Capture `R2000512` remain related/adjacent concepts, not additional children of the failure taxonomy.
- The ORKG `has subcategory` hierarchy is present through the four branches and their leaves. No missing hierarchy edge was identified in this audit snapshot.

### Agentic ER and commit-boundary branch

- Paper: `R2001008`.
- Architecture mapping: `R2001010` (CreativeWork).
- Authorization problem: `R2001045`.
- Guardrail contribution: `R2001046`.
- Related vocabulary concepts are represented in the existing commit-boundary statements.
- The source mapping is a much richer independent artifact (120 local architecture concepts and 206 qualified relation assertions in mapping v0.3.1). ORKG currently represents the mapping at artifact level, not as the full internal 120-node/206-edge architecture graph. Treat a full import as a separate scoped project, not as an automatic consequence of this audit.

### Reference Model, vocabulary and MCP

- Reference Model concept DOI resource: `R2001013`.
- Historical software release: `R2001014` (v0.5.0).
- Vocabulary ConceptScheme: `R2001050`; versioned vocabulary records include `R2001051`–`R2001053`.
- Reference Model software releases include `R2001054` (v0.8.0) and `R2001055` (v0.9.0).
- MCP concept DOI: `R2001062`; releases `R2001063`, `R2001064`, `R2001065` (v0.1.1, 0.1.5, 0.1.6).
- This layer is present, but its version history is not fully represented in the concept-mapping registry's publication list.

### DIO Measurement Framework

- Paper: `R2003153`.
- Contribution: `R2003155`.
- Methodology v0.1.0 resource: `R2003156`.
- The paper already carries DOI identifiers for Zenodo, Figshare and ResearchGate, plus the method landing page and full-text URL.
- The paper is related to the wider DIO corpus and based on Reference Model v0.9.0.
- The current ORKG graph does **not** yet expose the twelve metric specifications, their statuses, their layer coverage, their methods, or their cross-metric relations as separate graph resources.

## 3. Registry reconciliation

The current ORKG concept-mapping registry contains 37 mappings, while the current SKOS vocabulary contains 40 concepts. Three concepts are present in ORKG but absent from the mapping registry:

| Canonical concept | Existing ORKG resource | Action |
|---|---:|---|
| Ontology of Digital Identity (`#ODI`) | `R2001034` | Add verified mapping entry after confirming its URI and definition against current SKOS. |
| Entity Resolution Anomaly (`#EntityResolutionAnomaly`) | `R2000525` | Add verified mapping entry. |
| Semantic Robustness (`#SemanticRobustness`) | `R2000533` | Add verified mapping entry. |

This is a registry completeness issue, not a request to create duplicate ORKG resources.

The publication-mapping list contains five records. The inventory additionally contains the Reconstruction Failure Modes paper, commit-boundary paper and architecture mapping, Reference Model releases, vocabulary releases, and MCP concept/release records. The registry should distinguish **concept mappings**, **publication mappings**, and **software/artifact mappings** rather than treating every ORKG resource as a publication.

## 4. Proposed DIO-MF graph expansion

The current DIO-MF source catalogue contains twelve metric specifications. They are not canonical SKOS vocabulary concepts; they are versioned methodological specifications. Model them as metric/specification resources under DIO-MF, not as new top-level DIO/ODI vocabulary concepts.

| ID | Metric specification | Current source status |
|---|---|---|
| SCI | Semantic Coherence Index | candidate |
| DE | Disambiguation Entropy | candidate |
| GAS | Graph Authority Score | operationalization_required |
| IC | Invariance Coefficient | operationalization_required |
| LCD | Local Cluster Density | operationalization_required |
| PPR | Personalized PageRank Reachability | candidate |
| NMC | Neighborhood Message Coherence | candidate |
| ERQ | Entity Retrieval Quality | candidate |
| CLC | Cross-Layer Consistency | operationalization_required |
| ABI | Attention Binding Indicator | experimental |
| NME | Neighborhood Message Entropy | candidate |
| LCov | Layer Coverage | operationalization_required |

Proposed structural model:

1. Link `R2003156` to the twelve metric-specification resources using a dedicated relation whose semantics are explicitly “has metric specification”. The live lookup found no matching existing predicate; `P17` is `has part` and is not an exact semantic match.
2. Preserve each metric's stable catalogue ID, canonical source JSON path, name, status, definition, inputs/outputs and maturity limitations as structured metadata or source-linked description.
3. Represent each metric's layer coverage (structural, narrative, relational) as explicit qualified relations only if ORKG can preserve the relation type and provenance without flattening the semantics.
4. Represent `related_metrics` as pairwise cross-metric relations, retaining the source metric IDs and directionality/reciprocity as given in the catalogue. Do not interpret these as causal relations.
5. Link metric specifications to method resources with a dedicated `uses method` predicate. The read-only audit found existing `P37523` (`Has method`) but its definition is explicitly contribution-to-method; it is not valid for a Metric Specification → Method edge. Do not overload `related to`.
6. Add the CMPA protocol as a distinct methodological component under DIO-MF. It is an analytical layer, not a thirteenth metric and not a composite score.
7. Add the three identity layers and the two research orientations as controlled resources or typed values only if they materially improve queryability; do not inflate the graph with every prose section or commitment.

**Resource-class decision:** the live lookup found generic `Metric` classes (`C14024` and `Metric`) but no `Metric Specification` or `Measurement Metric` class. These generic classes do not express the distinction between a metric as a concept and a versioned DIO-MF metric specification. A dedicated class remains the semantically clean option; do not treat the generic classes as a drop-in substitute.

## 5. ORKG schema assessment (documentation review)

The public ORKG documentation confirms that the graph model supports user-defined classes and predicates, resource typing, and template-defined structures. A template can define a target class, the contribution-to-instance property, typed properties, cardinalities and nested resource-valued properties. This supports a dedicated Metric Specification model in principle.

However, the documentation also labels the Python template functionality experimental; strict-template checks and input validation are listed as incomplete. Therefore a template should not be treated as the only validation layer for a production import.

**Recommended modeling path:**

1. Use a dedicated ORKG class for `Metric Specification` (with an external URI pointing to a stable DIO-MF identifier namespace, if appropriate), rather than reusing `Software`, `Paper` or `Contribution`.
2. Define a reusable template for the metric specification fields, but keep the canonical JSON catalogue as the validation/source-of-truth layer.
3. Represent each metric as an ORKG resource typed with that class; link it from `R2003156` using a dedicated, semantically clear predicate (e.g. `has metric specification`) rather than assuming generic `P17` is suitable.
4. Use a distinct predicate for `uses method`; method resources may be shared across multiple metrics. Reuse the existing ORKG class `Method` (ID `Method`) for method resources instead of creating a parallel `DIO-MF Method` class. Do not reuse `P37523` (`Has method`, 92 observed statements) or `P1005` (`method`): both are contribution-scoped. `P174441` (`uses_research_method`) has only four observed literal-object uses and no description, so it is not sufficient evidence for typed method-resource linkage. A dedicated `uses method` predicate remains the preferred model.
5. Keep layer coverage and cross-metric relations explicit. Do not encode metric-to-metric association as causality.
6. Live ORKG lookup has now been completed for the principal class and predicate candidates. The exact results and their modeling implications are recorded below. No ORKG writes were performed.

**Predicate decision (updated after live usage review):** `P17` = `has part`, not a metric-specification predicate. No exact `has metric specification` predicate exists. For metric-to-method edges, `P37523` (`Has method`) is explicitly contribution-to-method and has 92 observed statements; `P1005` (`method`) is also described as the methodological approach underlying a contribution. Neither is appropriate for Metric Specification → Method. `P174441` (`uses_research_method`) has only four observed uses, all with literal objects, and no description. Therefore retain a dedicated `uses method` predicate proposal, subject to schema approval. Existing generic class `Method` (ID `Method`) is suitable for method resources and should be reused rather than creating a parallel class.

**Operational caution:** ORKG templates are documented as experimental, with some validation features incomplete. Canonical JSON validation must therefore remain authoritative for generated/imported metric records.

Documentation reviewed:
- ORKG classes: https://orkg.readthedocs.io/en/latest/client/classes.html
- ORKG predicates: https://orkg.readthedocs.io/en/latest/client/predicates.html
- ORKG templates: https://orkg.readthedocs.io/en/latest/client/templates.html
- ORKG Academy template model: https://academy.orkg.org/courses/template-course.html

## 5. Priority order

1. **Registry reconciliation:** add the three missing concept-mapping entries without creating ORKG duplicates.
2. **DIO-MF specification layer:** model twelve metric specifications, CMPA, source paths and cross-metric relations.
3. **Artifact lineage:** reconcile publication/software mappings for the taxonomy, commit-boundary, Reference Model, vocabulary and MCP branches.
4. **Agentic architecture expansion:** assess whether the 120-node/206-relation mapping merits a full ORKG projection or should remain a linked external artifact.
5. **Graph export:** preserve all resource IDs, statement IDs, predicate IDs, literals, provenance, source URIs and version lineage for downstream graph transfer.

## 6. Explicit non-actions

- No ORKG writes, relabels, merges, deletions or duplicate resource creation.
- No conversion of candidate metric definitions into claims of validated or operational metrics.
- No inference that related-to links imply causality, equivalence or taxonomic hierarchy.
- No automatic import of cited papers or their unrelated contribution graphs.
- No change to canonical vocabulary based solely on a local ORKG label.

## 7. Source pointers

- Audit run: https://github.com/dan-beranek/api-integr-runner/actions/runs/49414250390
- Reference vocabulary: https://github.com/dan-beranek/dio-odi-reference-model/blob/main/vocabulary/dio-odi-skos.ttl
- ORKG mapping registry: https://github.com/dan-beranek/dio-odi-reference-model/blob/main/integrations/orkg/concept-mapping.json
- DIO-MF framework source: https://github.com/dan-beranek/dio-measurement-framework/blob/main/data/framework.json
- DIO-MF metric catalogue: https://github.com/dan-beranek/dio-measurement-framework/blob/main/data/metrics.json
- DIO-MF methods catalogue: https://github.com/dan-beranek/dio-measurement-framework/blob/main/data/methods.json


## 6. Live ORKG schema lookup (read-only)

**Execution:** workflow run https://github.com/dan-beranek/api-integr-runner/actions/runs/49420705472  
**Mode:** unauthenticated public API GET requests only; no ORKG resources, classes or predicates were created or changed.

### Classes

| Lookup result | ORKG ID | Assessment |
|---|---:|---|
| Metric | `C14024` | Generic class; no description or external URI in the returned record. |
| Metric | `Metric` | Second generic class with the same label; no description or external URI. |
| Metric | `C121048` | Has a Wikidata URI and a generic definition; do not use as the DIO-MF canonical class. |
| Evaluation metric | `C20129` | Domain is evaluation metrics, not general metric specifications. |
| Research Methods | `C14003` | Existing class with NCIT URI; possible method-resource type, subject to range/usage review. |

No results were returned for exact proposed class labels **Metric Specification** or **Measurement Metric**. The broader Metric search returned multiple domain-specific classes, but no existing class with the precise DIO-MF specification semantics. Read-only class-resource lookups for the candidate class IDs did not return instance lists in this probe; this is not evidence that the classes are unused, because the endpoint may return a different representation or apply visibility filters.

### Predicates

| ORKG ID | Label | Assessment |
|---|---|---|
| `P17` | has part | Structural part relation; not an exact “has metric specification” predicate. |
| `P174441` | uses_research_method | Candidate for a metric-specification-to-method link; API description is empty. |
| `P35217` | Has evaluation metrics | Specifically links a contribution to evaluation metrics used to assess it; not an exact fit for the DIO-MF specification relation. |
| `P44012` | Has measurement method | Describes a method, not a metric specification. |
| `P4009` | has value specification | Value-specification semantics; not an exact fit. |
| `P43004` | has SCOR Metrics | Domain-specific SCOR relation; not reusable for DIO-MF. |

No existing predicate matching **has metric specification** was found. The search also returned generic method predicates (`P33025`, `P190003`, `P37523`, `P4056`), but their labels/descriptions are broad or domain-specific and do not justify selecting one without inspecting actual usage.

### Updated modeling recommendation

1. Retain the proposed dedicated **Metric Specification** class; generic `Metric` classes do not capture the required distinction.
2. Retain a dedicated **has metric specification** predicate unless a deeper usage review identifies an exact reusable property.
3. Treat `P174441` as the leading existing candidate for **uses method**, not as approved. Check its actual statement usage and expected object class before adopting it.
4. Keep `C14003` (Research Methods) as a candidate method type only; do not assume that every DIO-MF method maps cleanly to that external class.
5. Keep the canonical DIO-MF JSON as the source of truth and retain the no-write boundary until the proposed schema is reviewed.



## 7. Resource duplicate check and import plan

**Read-only lookup:** workflow run https://github.com/dan-beranek/api-integr-runner/actions/runs/49422526618  
**Detailed candidate-record lookup:** workflow run https://github.com/dan-beranek/api-integr-runner/actions/runs/49422703814

The resource-label search found no exact matches for the twelve DIO-MF metric names. Two fuzzy hits were unrelated papers: `R192229` for “Local Cluster Density” and three thin-film papers for “Layer Coverage”. They are explicitly excluded from reuse.

The method catalogue contains twelve methods. Existing ORKG resources were found for several exact or related method labels:
- Cosine Similarity: `R182151` (class `Method`), plus untyped duplicates.
- Shannon Entropy: `R325619` (class `Method`).
- Eigenvector Centrality: `R691945` and `R691943` (class `Method`, broader labels).
- Personalized PageRank: `R205032` (untyped); `R582005` is a broader combined method.
- Clustering: `R285709` (class `Method`).
- Sensitivity Analysis: `R371149` and `R583892` (both class `Method`).
- Euclidean Distance: `R155190` (untyped).

The live resource records returned labels, classes and creation timestamps, but no descriptions. Therefore these are **reuse candidates, not approved mappings**. The import plan leaves their final IDs unresolved pending statement-context and semantic review. No method is automatically reused solely because its label matches.

The machine-readable import plan is `reports/orkg-dio-mf-import-plan.json`. It is generated from the DIO-MF v0.1.0 metric and method catalogues and currently specifies:
- 12 metric specification resource candidates;
- 12 method resources, with potential existing ORKG matches recorded;
- 12 methodology-to-metric edges;
- 21 metric-to-method edges;
- 44 directed catalogue-declared cross-metric relation assertions;
- one separate CMPA analytical-layer component.

The plan contains no assigned ORKG IDs for new resources and no approved class/predicate IDs. It explicitly excludes causal interpretations, duplicate metric concepts, and CMPA as a thirteenth metric. No ORKG writes were performed.


## 8. Final method schema preflight (read-only)

**Workflow:** https://github.com/dan-beranek/api-integr-runner/actions/runs/49424028897  
**Mode:** public ORKG API GET only; no ORKG writes.

- Existing class `Method` (ID `Method`) is present and already used by context-reviewed method resources. Reuse this class for new method resources; do not create a parallel `DIO-MF Method` class.
- `P37523` (`Has method`) has 92 observed statements. Its definition explicitly relates a contribution to the method building blocks used in that contribution. This is not a valid domain for a metric-specification-to-method edge.
- `P1005` (`method`) is described as the methodological approach underlying a contribution; also contribution-scoped.
- `P174441` (`uses_research_method`) has four observed statements, all with literal objects, and no description. This does not establish suitability for typed method resources.
- Keep a dedicated `uses method` predicate as the proposed relation from each Metric Specification to its Method resource. It remains uncreated pending schema approval.

The 12 metric specifications remain typed with the proposed dedicated `Metric Specification` class. The 12 methodology-to-metric links remain on the proposed dedicated `has metric specification` predicate. No ORKG writes have been performed.


## 9. Canonical URI preflight for DIO-MF resources

The DIO-MF repository release `v0.1.0` resolves to commit `03f20fe5c7134b239a028db68aa83cc9f251b4b9`. Each metric has its own canonical JSON source file, so the import plan now uses a unique immutable GitHub permalink to that release commit as the metric specification URI. This avoids mutable `main` links and identifies the versioned specification source.

The twelve methods remain in the aggregate `data/methods.json` catalogue, but each now has a stable, dereferenceable identifier. DIO-MF PR [#48](https://github.com/dan-beranek/dio-measurement-framework/pull/48) was merged and its GitHub Pages deployment completed successfully. Each method section exposes a deterministic anchor derived from its stable catalogue ID, and the same URI is published as a JSON-LD `DefinedTerm` identifier in both English and Czech views. The canonical URI pattern is `https://method.danielberanek.cz/methods/#method-{method-id}`.

The machine-readable import plan now contains all twelve individual method URIs, and the non-writing preview validates their uniqueness and correspondence to source method IDs. Four existing ORKG method resources remain reuse candidates pending final semantic approval; canonical identifiers do not by themselves authorize reuse or publication.

Detailed decision: `reports/orkg-dio-mf-uri-strategy.md`.
