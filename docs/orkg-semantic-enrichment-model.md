# ORKG semantic-enrichment model for DIO/ODI

**Status:** implementation specification, read-only planning stage  
**Planner:** `scripts/orkg_plan_dio_odi_semantic_enrichment.py`  
**Canonical vocabulary:** DIO/ODI Reference Vocabulary 0.2.2  
**ORKG mapping registry:** 0.4.2

## 1. Purpose

ORKG is intended to provide a detailed, machine-readable research-graph representation of DIO/ODI. It must not become a second, independently maintained definition of the DIO/ODI vocabulary.

This model establishes a reusable projection pipeline from the canonical Reference Vocabulary and its reviewed ORKG identity registry. It applies to every DIO/ODI concept, whether the corresponding ORKG resource already exists or is being created in a later, separately reviewed operation.

The planner is deliberately read-only. It produces a deterministic JSON plan and reports unresolved semantic or identity questions. It does not authenticate to ORKG and cannot create, update, or delete ORKG resources, literals, predicates, or statements.

## 2. Authority boundaries

| Layer | Authority | What it controls |
|---|---|---|
| DIO/ODI Reference Vocabulary | Canonical SKOS source | Concept identity, URI, preferred label, definition, scope/history notes, vocabulary relations and their direction |
| ORKG mapping registry | Reviewed integration record | Mapping from canonical concept URI to exact ORKG resource ID and URI; mapping status and evidence |
| ORKG | Research graph | ORKG resources, predicates, statements, papers, authors, contributions, problems, research fields and publication relations |
| Semantic-enrichment planner | Derived, read-only layer | Reproducible projection plan, completeness checks, source resolution status and unresolved review items |

A preferred-label match is not an identity match. An ORKG Resource is accepted only when its canonical URI, expected label, concept class and mapping-registry status agree.

Concepts, papers, contributions, datasets, software, methods, metric specifications and application-mapping terms remain distinct resource categories. DIO-MF and Agentic Entity Resolution extension terms must not be silently merged into the 40-concept Core Vocabulary.

## 3. Concept enrichment profile

Every concept should be considered against the following fields. A field may be absent in the canonical source; absence is recorded rather than filled by inference.

| Semantic element | Canonical source | ORKG handling | Policy |
|---|---|---|---|
| Identity | Concept URI / SKOS subject | Existing verified ORKG Resource | Required identity anchor; never resolve by label alone |
| Preferred label | `skos:prefLabel` | ORKG Resource label | Preserve exact canonical English text and its `@en` tag in the plan; Resource label mirrors text for display/identity checks but is not a language-tagged RDF literal |
| Alternative labels | `skos:altLabel` | No predicate approved yet | Preserve English text and its `@en` tag in the plan; do not invent a synonym/alias predicate |
| Definition | `skos:definition` | Candidate: `P24009 Has definition` | Keep blocked until the literal language tag can be preserved end to end |
| Scope | `skos:scopeNote` | No predicate approved yet | Preserve English text and its `@en` tag in the plan; do not confuse with definition |
| Editorial history | `skos:historyNote` | No predicate approved yet | Preserve separately with its `@en` tag; do not publish as a concept definition |
| Hierarchy | `skos:broader` / `skos:narrower` | `P231048 has subcategory` | Existing publisher owns this projection |
| Part–whole | `dcterms:hasPart` / `dcterms:isPartOf` | `P17 has part` | Existing publisher owns this projection |
| Relatedness | `skos:related` | `P15001 related to` | Existing publisher owns this projection; do not infer equivalence |
| Source provenance | `dcterms:source` | Candidate link to exact ORKG publication Resource | Requires one-to-one source identity resolution and predicate-direction review |
| Mapping evidence | Registry `source_artifacts` | Maintained in mapping registry | Evidence for the mapping itself; not automatically the concept's full source list |

The current relationship publisher in `scripts/orkg_publish_reference_model_relations.py` projects 47 normalized edges from the canonical vocabulary: 29 relatedness pairs, 6 part–whole pairs and 12 hierarchy pairs. The enrichment planner does not duplicate those statements.

## 4. Language-tag fidelity across lexical annotations

The pinned Reference Vocabulary 0.2.2 contains 40 concept preferred labels, 4 alternative labels, 32 definitions, 7 scope notes and 2 history notes. Every one of these 85 lexical values is explicitly tagged `@en`; the Concept Scheme also declares English with `dcterms:language`.

**Projection language policy: English only.** ORKG enrichment will not create parallel Czech, German or other language variants. This is a language-scope decision, not a reduction in semantic coverage: all 40 concepts and every available annotation category remain in scope. The planner requires an explicit language tag and rejects any lexical annotation whose tag is not `en` (case-insensitive). It preserves the source `@en` tag in the review profile. A future non-English addition to the canonical vocabulary therefore triggers review rather than silently expanding the ORKG projection.

The concept's preferred-label text is mirrored in the ORKG Resource label for display and identity validation. That Resource label is not itself an RDF language-tagged literal. Its language-aware meaning remains recoverable through the exact canonical concept URI and the authoritative Reference Vocabulary, but the ORKG label field alone is not a lossless SKOS `prefLabel` representation.

The backend inspection now covers the complete relevant path:

1. The REST `CreateLiteralRequest` accepts `label`, `datatype` and `extraction_method`; it has no language-tag field.
2. The graph-domain `Literal` stores `label` and `datatype`, but no separate language value. The Neo4j persistence adapter maps the same fields.
3. The RDF exporter serializes a literal as a quoted lexical value followed by `^^<datatype-IRI>`. Its serializer has no language-tag branch and cannot emit the `@en` form from the stored Literal object.
4. The RDF importer receives an RDF4J `Literal`, but creates the ORKG literal from `literal.label` and `literal.datatype` only. It does not copy RDF4J's separate language value.
5. The same importer checks for an existing statement by subject, predicate and `objectLabel`. The Neo4j statement query compares only the object's `label` property; it does not include datatype or language in that lookup. Identical lexical text with different language tags can therefore be treated as an already imported value.
6. The backend does define `xsd:language` as a datatype and validates values such as `en` and `de-CH`. That datatype describes a literal whose own value is the language tag; it does not attach a language tag to a separate definition string.

This is therefore not just a limitation of the REST request shape: the current domain model, persistence mapping, RDF importer and RDF exporter do not preserve the language component needed for a lossless language-tagged literal. The import path can discard that component and may collapse same-text values across languages during duplicate detection. An ordinary `xsd:string` projection discards `@en`. Setting the datatype to `rdf:langString` alone also cannot preserve the tag, because the model has nowhere to store it and the exporter only emits the datatype suffix.

Implementation references (pinned backend revision `07187d2ced98707002bb8240681fc2d0b5e08408`):

- [REST LiteralController](https://github.com/TIBHannover/orkg-backend/blob/07187d2ced98707002bb8240681fc2d0b5e08408/graph/graph-adapter-input-rest-spring-mvc/src/main/kotlin/org/orkg/graph/adapter/input/rest/LiteralController.kt)
- [Graph-domain Literal](https://github.com/TIBHannover/orkg-backend/blob/07187d2ced98707002bb8240681fc2d0b5e08408/graph/graph-core-model/src/main/kotlin/org/orkg/graph/domain/Literal.kt)
- [Neo4j Literal mapping](https://github.com/TIBHannover/orkg-backend/blob/07187d2ced98707002bb8240681fc2d0b5e08408/graph/graph-adapter-output-spring-data-neo4j/src/main/kotlin/org/orkg/graph/adapter/output/neo4j/internal/Neo4jLiteral.kt)
- [XSD datatype definitions, including `xsd:language`](https://github.com/TIBHannover/orkg-backend/blob/07187d2ced98707002bb8240681fc2d0b5e08408/graph/graph-core-model/src/main/kotlin/org/orkg/graph/domain/Constants.kt)
- [RDF triple importer](https://github.com/TIBHannover/orkg-backend/blob/07187d2ced98707002bb8240681fc2d0b5e08408/data-import/data-import-core-services/src/main/kotlin/org/orkg/dataimport/domain/rdf/RdfTripleProcessor.kt)
- [Statement lookup by object label](https://github.com/TIBHannover/orkg-backend/blob/07187d2ced98707002bb8240681fc2d0b5e08408/graph/graph-adapter-output-spring-data-neo4j/src/main/kotlin/org/orkg/graph/adapter/output/neo4j/SpringDataNeo4jStatementAdapter.kt)
- [RDF/N-Triples exporter](https://github.com/TIBHannover/orkg-backend/blob/07187d2ced98707002bb8240681fc2d0b5e08408/data-export/data-export-core/src/main/kotlin/org/orkg/export/domain/RDFService.kt)
- [W3C RDF 1.1 Concepts — Literals](https://www.w3.org/TR/rdf11-concepts/#section-Graph-Literal)

Accordingly:

- `P24009 Has definition` is a predicate candidate, not an authorization to write. All 32 definition candidates remain marked `blocked_pending_language_tag_fidelity`.
- Do not flatten language-tagged definitions, alternative labels, scope notes or history notes into untagged `xsd:string` literals.
- Do not claim that `rdf:langString` alone preserves a language-tagged literal.
- Alternative labels, scope notes and history notes remain preserved in the plan; no ORKG predicates have been approved for them.
- No lexical-annotation write operation is planned. Revisit projection only after a supported representation has been verified end to end, including API write, read-back and RDF export.

Relevant implementation references:
- ORKG backend Literal REST controller: https://github.com/TIBHannover/orkg-backend/blob/07187d2ced98707002bb8240681fc2d0b5e08408/graph/graph-adapter-input-rest-spring-mvc/src/main/kotlin/org/orkg/graph/adapter/input/rest/LiteralController.kt
- W3C RDF 1.1 Concepts: https://www.w3.org/TR/rdf11-concepts/#section-Graph-Literal

## 5. Notes are not definitions

The vocabulary currently contains 7 `skos:scopeNote` values and 2 `skos:historyNote` values. The planner preserves them independently.

A scope note constrains interpretation or use. A history note records editorial or historical information. Neither should be merged into `P24009 Has definition` or the general ORKG `description` field without an explicit semantics decision.

The Contribution predicate `P14` is already used for a contribution summary and must not be repurposed for concept-level definitions. Predicate `P7037 Description` has a distinct explanatory/comment role and is not assumed to be interchangeable with a SKOS definition.

## 6. Source provenance resolution

The current vocabulary contains 59 `dcterms:source` assertions across six distinct source URIs. The read-only live preflight completed on 2026-12-17 and checked all relevant Paper and Dataset resources, their identifiers and their current statements. It confirms the following crosswalk:

| Source URI / DOI | Live ORKG evidence | Mapping treatment |
|---|---|---|
| https://doi.org/10.5281/zenodo.21610934 | Dataset `R2000442` is available and matches the Manifest resource mapping | Verified publication mapping |
| https://doi.org/10.5281/zenodo.23226205 | Paper `R2000482` is available; its Paper metadata lists this exact DOI | Verified publication mapping |
| https://doi.org/10.5281/zenodo.22257503 | Paper `R2000463` lists this as an identifier alongside version DOIs `22257504` and `22416026` | All-versions / concept DOI for the Crisis paper |
| https://doi.org/10.5281/zenodo.22257504 | Paper `R2000463` lists this DOI; Zenodo identifies record 22257504 as Version 1.0.0 | Version DOI for v1.0.0 |
| https://doi.org/10.5281/zenodo.22416026 | Paper `R2000463` lists this DOI; the Reference Model archive cites it as Crisis paper v1.1.0 | Version DOI for v1.1.0 and current mapped version |
| https://doi.org/10.5281/zenodo.23269323 | Paper `R2000524` lists this exact DOI; the title matches the Reconstruction Failures Taxonomic Note | Verified publication mapping **and**, separately, taxonomy provenance |
| https://doi.org/10.5281/zenodo.23580733 | Zenodo record title matches Paper `R2001008`; the ORKG Paper currently lists only arXiv DOI `10.48550/arXiv.2610.37407` | Candidate only; no common identity identifier is established |
| https://danielberanek.cz/manifesto-of-digital-identity-optimization-dio-and-ontology-of-digital-identity-odi/ | Canonical Manifest page URL appears as a vocabulary source; no ORKG Paper mapping is established | Preserve as a web source; do not infer a Paper identity |

### Version DOI normalization

The live Paper metadata for `R2000463` contains all three Zenodo identifiers: `10.5281/zenodo.22257503`, `10.5281/zenodo.22257504` and `10.5281/zenodo.22416026`. Zenodo record 22257504 is explicitly Version 1.0.0. The DIO/ODI Reference Model archive record 23643845 cites the Crisis paper as Version 1.1.0 with DOI 22416026. The registry therefore models:

- `concept_doi`: `10.5281/zenodo.22257503` (work across versions);
- `version_doi` and legacy `doi`: `10.5281/zenodo.22416026` (mapped version 1.1.0);
- `version_history`: v1.0.0 / `22257504` and v1.1.0 / `22416026`.

The exact v1.1.0 assignment is supported by the archived Reference Model citation and the live ORKG identifier list. It remains distinct from the version-specific DOI of v1.0.0. <Cite refs={["turn130878search0","turn130878search2"]} />

### Taxonomic Note as publication and taxonomy provenance

The live Paper metadata for `R2000524` confirms its exact title and lists `10.5281/zenodo.23269323` as a Paper identifier, alongside SSRN, ResearchGate and Figshare identifiers. The same DOI remains in `taxonomy_mappings.source_artifacts` as the source artifact for the Reconstruction Failures taxonomy. These are independent semantic roles:

1. the DOI identifies the Taxonomic Note Paper;
2. the same Paper is provenance for the taxonomy mapping.

The registry now records both relationships separately; a taxonomy provenance entry is not a substitute for a publication mapping.

### Constraining the Commit Boundary candidate

Zenodo record `10.5281/zenodo.23580733` has the same title as ORKG Paper `R2001008`. However, the Zenodo record lists SSRN, ResearchGate and Figshare in its `Is identical to` relations, while it lists arXiv DOI `10.48550/arXiv.2610.37407` as a cited work. The live ORKG Paper `R2001008` currently lists only that arXiv DOI. Thus the matching title and citation do not establish that the Zenodo record is another manifestation of the ORKG Paper. The registry records it only as a candidate, without `verified_at`; no source edge should be written until the work/version relationship is independently established. <Cite refs={["turn130878search1"]} />

The live preflight report is available from [workflow run 50153172225](https://github.com/dan-beranek/api-integr-runner/actions/runs/50153172225), artifact `orkg-dio-odi-live-preflight`. It confirmed all five existing publication resources were available and all exact identifier evidence described above. The preflight was read-only. The expanded live report also contains `legacy_P0_migration_audit`, with per-Paper counts and candidate statement IDs; it supersedes the earlier MVDIO-only inventory once its new run completes.

Mapping-registry `source_artifacts` remain evidence for a mapping or taxonomy. They do not automatically replace or exhaust a concept's `dcterms:source` assertions. A Paper used as a source may also be provenance for a taxonomy; those are separate relationships and need separate graph semantics.

## 7. Legacy P0 subject-link correction candidates

The expanded live preflight audited all Paper resources in scope and found **32** outgoing statements using ORKG predicate P0 – addresses. The current ORKG definition of P0 is a physical address, not a scholarly subject relation. All 32 statements point to canonical DIO/ODI concept resources and are candidates for an in-place conversion to hasSubject, subject to source-content review.

| Source Paper | Resource ID | Statement IDs | Concept targets | Count |
|---|---|---|---|---:|
| Minimum Viable Digital Identity Optimization (DIO) | R2000482 | S6838536–S6838565 | R2000483–R2000512 (30 concepts) | 30 |
| The Crisis of Entity Resolution in Heterogeneous AI Environments | R2000463 | S6838566, S6838575 | R2000510 Identity Collapse; R2000525 Entity Resolution Anomaly | 2 |
| **Total** | **2 Papers** |  |  | **32** |

### Source-content assessment

**MVDIO (R2000482):** the original MVDIO publisher explicitly defines the 30-concept collection as the set of concepts substantively addressed by the paper and creates a Paper-to-concept statement for each one using a predicate found by the label addresses. This is direct evidence of intended subject coverage, while the selected ORKG predicate ID P0 is semantically wrong. The Zenodo description also discusses the K6 dimensions and the named failure concepts including merge/split failure, semantic fragmentation, temporal discontinuity/misalignment, contextual displacement and reconstruction capture. <Cite refs={["turn820710search0","turn820710search5"]} />

**Crisis Paper (R2000463):** the two existing links target Identity Collapse and Entity Resolution Anomaly. The published description explicitly identifies Identity Collapse as one of the four anomalies; the broader Entity Resolution Anomaly term is the historical grouping introduced in this paper and recorded as such in the current Reference Vocabulary. Both targets are therefore appropriate subject concepts, but must be represented by hasSubject, not by a physical-address predicate. <Cite refs={["turn820710search1","turn820710search2"]} />

### Proposed correction

The proposed replacement is the existing ORKG predicate hasSubject (ID hasSubject, label has subject). Its current live identity has been checked. The preflight emits a **review-only migration plan** proposing an in-place predicate update for each existing statement, preserving its statement ID, subject Paper and object concept. It does not create replacement statements, delete anything, or perform a production write.

The earlier six-edge MVDIO subset recorded in the initial graph audit was incomplete. The live outgoing-statement scan establishes 30 current P0 links on MVDIO and two further links on the Crisis Paper. The expanded live report now records all 32 statements and separates the candidates by Paper in legacy_P0_migration_audit.plans_by_paper. It also scans all outgoing statements for both Papers and confirms **zero existing parallel hasSubject statements** for the 32 target pairs; all 32 are clear candidates for an in-place update, subject to explicit production approval.

The prior Taxonomic Note repair is a procedural precedent: its five P0 addresses statements were converted in place to hasSubject, with statement IDs and target Resources preserved. It does not authorize an automatic migration of these 32 separate edges. The correction remains pending explicit production approval. The read-only live preflight cited as the evidence anchor for the migration manifest is [run 50181933605](https://github.com/dan-beranek/api-integr-runner/actions/runs/50181933605), artifact 17176000735. It rechecked the live identities, all 47 normalized relation edges, the per-Paper outgoing statement collections and duplicate `hasSubject` pairs. A subsequent branch validation also completed successfully in [run 50182119891](https://github.com/dan-beranek/api-integr-runner/actions/runs/50182119891), artifact 17175625529. No production ORKG write has been performed.

## 8. Missing definitions are review items, not publication errors

The current 40-concept vocabulary has 32 definitions and 8 terms without `skos:definition`:

| Term | Review treatment |
|---|---|
| Entity | K6 dimension; consult the canonical Manifest and source context |
| Representation | K6 dimension; consult the canonical Manifest and source context |
| Interpretation | K6 dimension; consult the canonical Manifest and source context |
| Reconstruction | K6 dimension; consult the canonical Manifest and source context |
| Semantic Coherence Failure | Intermediate analytical category; leave undefined until its child concept(s) and source basis are complete |
| Temporal Reconstruction Failure | Intermediate analytical category; leave undefined until its child concept(s) and source basis are complete |
| Contextual Adequacy Failure | Intermediate analytical category; leave undefined until its child concept(s) and source basis are complete |
| Entity Resolution Anomaly | Historical grouping; review source history and retain its non-canonical-parent status |

The existing definition of Referential Reconstruction Failure and definitions of the eight failure-mode leaves are retained from SKOS. No new definition is generated by the planner.

## 9. Safety and change-control requirements

A future production publisher must follow these stages:

1. **Read-only plan:** load pinned canonical files, validate version agreement and exact URI mappings, preserve every semantic field and source reference.
2. **Live preflight:** verify ORKG account, resources, classes, predicates, current statements and exact current values before any write.
3. **Conflict detection:** stop if a resource label, canonical URI, predicate identity, source mapping, language representation or existing statement is ambiguous or has drifted.
4. **Idempotent publication:** create only missing statements/literals; do not retry an uncertain POST automatically; never silently overwrite existing content.
5. **Read-back verification:** fetch every created or reused object and compare all material fields.
6. **Export validation:** check that the resulting ORKG graph can be represented in the intended RDF/JSON-LD/SKOS crosswalk without loss of identity, language, direction or provenance.

The production writer will be a separate module from this planner. A successful plan is not a production-write approval and does not change ORKG.

## 10. Current implementation boundary

The planner is pinned to Reference Model commit `0400d3f728b4e8dda1e9f5a60a85b0509f067f15`, vocabulary 0.2.2 and mapping registry 0.4.2. A later source version must not be silently consumed. When the canonical source is updated, the pin and expected versions must be reviewed together.

The first pilot is the complete 40-concept Core Vocabulary. Once the profile is validated, the same data model can be applied to a newly proposed concept before it receives an ORKG publication mapping. No new concept should be published without a canonical semantic identity and provenance review.
