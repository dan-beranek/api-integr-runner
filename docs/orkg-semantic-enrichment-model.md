# ORKG semantic-enrichment model for DIO/ODI

**Status:** implementation specification, read-only planning stage  
**Planner:** \`scripts/orkg_plan_dio_odi_semantic_enrichment.py\`  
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
| Preferred label | \`skos:prefLabel\` | Resource label | Preserve exact canonical label; detect mismatch |
| Definition | \`skos:definition\` | Candidate: \`P24009 Has definition\` | Do not write until literal language semantics are preserved |
| Scope | \`skos:scopeNote\` | No predicate approved yet | Preserve exact text in the plan; do not confuse with definition |
| Editorial history | \`skos:historyNote\` | No predicate approved yet | Preserve separately; do not publish as a concept definition |
| Hierarchy | \`skos:broader\` / \`skos:narrower\` | \`P231048 has subcategory\` | Existing publisher owns this projection |
| Part–whole | \`dcterms:hasPart\` / \`dcterms:isPartOf\` | \`P17 has part\` | Existing publisher owns this projection |
| Relatedness | \`skos:related\` | \`P15001 related to\` | Existing publisher owns this projection; do not infer equivalence |
| Source provenance | \`dcterms:source\` | Candidate link to exact ORKG publication Resource | Requires one-to-one source identity resolution and predicate-direction review |
| Mapping evidence | Registry \`source_artifacts\` | Maintained in mapping registry | Evidence for the mapping itself; not automatically the concept's full source list |

The current relationship publisher in \`scripts/orkg_publish_reference_model_relations.py\` projects 47 normalized edges from the canonical vocabulary: 29 relatedness pairs, 6 part–whole pairs and 12 hierarchy pairs. The enrichment planner does not duplicate those statements.

## 4. Definition language fidelity is a write blocker

The current vocabulary encodes definitions as English language-tagged Turtle literals, for example \`"definition text"@en\`.

The inspected ORKG backend's Literal model and REST request/representation expose a literal label and datatype, but no language-tag field. An ordinary \`xsd:string\` literal would lose the \`@en\` language tag. A literal typed \`rdf:langString\` without carrying its language tag would also fail to preserve the original RDF literal.

Accordingly:

- \`P24009 Has definition\` is a predicate candidate, not an authorization to write.
- All definition candidates remain marked \`blocked_pending_language_tag_fidelity\`.
- Do not flatten language-tagged SKOS definitions into untagged \`xsd:string\` literals.
- Do not claim that \`rdf:langString\` alone preserves a language-tagged literal.
- Revisit definition publication only after a supported representation has been verified end to end, including API write, read-back and export.

Relevant implementation references:
- ORKG backend Literal REST controller: https://github.com/TIBHannover/orkg-backend/blob/07187d2ced98707002bb8240681fc2d0b5e08408/graph/graph-adapter-input-rest-spring-mvc/src/main/kotlin/org/orkg/graph/adapter/input/rest/LiteralController.kt
- W3C RDF 1.1 Concepts: https://www.w3.org/TR/rdf11-concepts/#section-Graph-Literal

## 5. Notes are not definitions

The vocabulary currently contains 7 \`skos:scopeNote\` values and 2 \`skos:historyNote\` values. The planner preserves them independently.

A scope note constrains interpretation or use. A history note records editorial or historical information. Neither should be merged into \`P24009 Has definition\` or the general ORKG \`description\` field without an explicit semantics decision.

The Contribution predicate \`P14\` is already used for a contribution summary and must not be repurposed for concept-level definitions. Predicate \`P7037 Description\` has a distinct explanatory/comment role and is not assumed to be interchangeable with a SKOS definition.

## 6. Source provenance resolution

The current vocabulary contains 59 \`dcterms:source\` assertions across six distinct source URIs. The current mapping registry is not the only evidence source: a read-only ORKG graph snapshot generated on 2026-12-14 also contains useful identifier statements. These observations are added to the planner as **unverified crosswalk candidates**, not promoted to verified publication mappings.

| Source URI / DOI | Evidence as currently available | Handling |
|---|---|---|
| https://doi.org/10.5281/zenodo.21610934 | Exact publication mapping: Dataset \`R2000442\` | Exact identity is already in the registry; verify current resource and predicate before publishing a source edge |
| https://doi.org/10.5281/zenodo.23226205 | Exact publication mapping: Paper \`R2000482\` | Exact identity is already in the registry; verify current resource and predicate before publishing a source edge |
| https://doi.org/10.5281/zenodo.22257504 | Snapshot records this exact DOI in `P26` on Paper `R2000463`; Zenodo record 22257504 is Version 1.0.0, while the registry uses 22257503 | Candidate version-specific DOI for `R2000463`; confirm version / all-versions roles live before extending the registry |
| https://doi.org/10.5281/zenodo.23269323 | Snapshot records this exact DOI in both \`P26\` and \`url\` statements on Paper \`R2000524\`; registry also lists it as the Reconstruction Failures taxonomy's provenance artifact | Candidate \`R2000524\`; preserve its taxonomy-provenance role while adding a separate publication mapping only after live preflight |
| https://doi.org/10.5281/zenodo.23580733 | Zenodo record title matches Paper \`R2001008\`; snapshot shows an arXiv DOI on \`R2001008\`, not this Zenodo DOI | Bibliographic candidate only; no identifier link is established; do not create a mapping or statement until live evidence confirms it |
| https://danielberanek.cz/manifesto-of-digital-identity-optimization-dio-and-ontology-of-digital-identity-odi/ | Canonical Manifest page URL appears as a vocabulary source; no exact publication mapping in the current registry or inspected snapshot | Unresolved web source; no inferred ORKG Paper |

The underlying evidence is the [ORKG graph-audit workflow run](https://github.com/dan-beranek/api-integr-runner/actions/runs/49414250390), artifact \`orkg-dio-graph-audit\` (\`16819691232\`), generated \`2026-12-14T22:59:32Z\`. The artifact is a bounded DIO-focused inventory, not a live query and not a complete traversal of every broad \`related to\` or citation edge. Therefore, its observations are useful discovery evidence but cannot independently establish today's publication mapping status.

The DOI relationship is more specific than a simple mismatch. The mapping registry identifies \`10.5281/zenodo.22257503\` as the publication DOI for Paper \`R2000463\`, while the graph snapshot also contains \`10.5281/zenodo.22257504\` on that resource. Zenodo documents separate DOIs for a specific version and for all versions; the \`22257504\` record is explicitly Version 1.0.0. It is therefore a strong candidate for the version-specific DOI, while \`22257503\` is likely the all-versions DOI. The exact role assignment must still be confirmed in the live Zenodo version metadata and ORKG statements before the registry is changed. See [Zenodo DOI versioning](https://support.zenodo.org/help/en-gb/1/97).

Likewise, \`10.5281/zenodo.23269323\` has two independent roles that must not be conflated: it is recorded as provenance for the Reconstruction Failures taxonomy, and the graph snapshot also associates it with the source Paper \`R2000524\`. The taxonomy provenance entry is not a substitute for the publication-resource mapping.

The source-resolution step must eventually verify:
1. exact DOI/URL identity and current publisher metadata;
2. exact ORKG resource ID, resource class and identifying metadata;
3. whether the identifier is primary, alternate, version-specific or a repository manifestation;
4. predicate meaning, direction and range;
5. read-back of each resulting statement.

Mapping-registry \`source_artifacts\` are evidence used to validate an identity mapping. They do not automatically replace or exhaust a concept's \`dcterms:source\` assertions. A Paper used as a source may also be a taxonomy's provenance artifact; those are separate relationships and need separate graph semantics.

## 7. Missing definitions are review items, not publication errors

The current 40-concept vocabulary has 32 definitions and 8 terms without \`skos:definition\`:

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

## 8. Safety and change-control requirements

A future production publisher must follow these stages:

1. **Read-only plan:** load pinned canonical files, validate version agreement and exact URI mappings, preserve every semantic field and source reference.
2. **Live preflight:** verify ORKG account, resources, classes, predicates, current statements and exact current values before any write.
3. **Conflict detection:** stop if a resource label, canonical URI, predicate identity, source mapping, language representation or existing statement is ambiguous or has drifted.
4. **Idempotent publication:** create only missing statements/literals; do not retry an uncertain POST automatically; never silently overwrite existing content.
5. **Read-back verification:** fetch every created or reused object and compare all material fields.
6. **Export validation:** check that the resulting ORKG graph can be represented in the intended RDF/JSON-LD/SKOS crosswalk without loss of identity, language, direction or provenance.

The production writer will be a separate module from this planner. A successful plan is not a production-write approval and does not change ORKG.

## 9. Current implementation boundary

The planner is pinned to Reference Model commit \`0400d3f728b4e8dda1e9f5a60a85b0509f067f15\`, vocabulary 0.2.2 and mapping registry 0.4.2. A later source version must not be silently consumed. When the canonical source is updated, the pin and expected versions must be reviewed together.

The first pilot is the complete 40-concept Core Vocabulary. Once the profile is validated, the same data model can be applied to a newly proposed concept before it receives an ORKG publication mapping. No new concept should be published without a canonical semantic identity and provenance review.
