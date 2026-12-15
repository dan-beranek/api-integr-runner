# DIO-MF ORKG schema and template proposal

**Status:** design proposal for review; no ORKG schema or data writes performed.  
**Source version:** DIO-MF v0.1.0; metric catalogue schema 1.0.0; method catalogue schema 1.0.0.  
**Parent ORKG resource:** DIO-MF methodology v0.1.0, `R2003156`.

## 1. Modeling boundary

The ORKG projection should distinguish three things:

1. A **Metric Specification**: a versioned methodological definition, not an observed score and not a universal metric concept.
2. A **Method**: a reusable computational or analytical procedure that may be used by several metric specifications.
3. A **Metric Observation**: a future empirical observation produced by applying a metric specification under a declared context. Observations are outside this first import and must not be conflated with the twelve specifications.

The twelve DIO-MF catalogue entries are not new top-level DIO/ODI SKOS concepts. They are twelve specification resources attached to `R2003156`. CMPA remains a separate analytical layer, not a thirteenth metric and not a composite score.

## 2. Proposed class: Metric Specification

**Proposed label:** `Metric Specification`  
**Proposed definition:** A versioned, source-identifiable specification of a metric used within a measurement methodology. It describes the phenomenon addressed, intended inputs and outputs, calculation or operationalization, interpretation boundaries, maturity/status, associated methods, and provenance. It does not represent a particular metric result or empirical observation.  
**Proposed external namespace:** `https://method.danielberanek.cz/dio-mf/`. The five term definitions are prepared in [DIO-MF RDF vocabulary PR #49](https://github.com/dan-beranek/dio-measurement-framework/pull/49), but remain unpublished pending review and deployment. The exact class URI is `https://method.danielberanek.cz/dio-mf/#MetricSpecification`.  
**Initial instances:** 12 metric specifications from DIO-MF v0.1.0.  
**Status:** new class required; no ORKG class ID assigned. The canonical term URI is `https://method.danielberanek.cz/dio-mf/#MetricSpecification`, pending merge, deployment, and dereferencing verification of DIO-MF vocabulary PR #49.

The generic ORKG `Metric` classes found in the live lookup do not express the distinction between a general metric concept and a versioned specification. The existing `Evaluation metric` class is also not a fit: these entries are not merely metrics used to evaluate a contribution.

## 3. Metric Specification field mapping

The source of truth remains the per-metric JSON files in DIO-MF v0.1.0. The proposed template should expose queryable fields without flattening away their source structure.

| Source JSON field | Proposed template field | ORKG value shape | Notes |
|---|---|---|---|
| `id` | Metric identifier | Literal / string | Stable catalogue ID, e.g. `SCI`; required and unique within DIO-MF. |
| `name` | Name / label | Resource label | Human-readable title. |
| `slug` | Catalogue slug | Literal / string | Stable source key; preserve separately from display label. |
| `status` | Specification status | Literal / controlled string | Preserve exact source values: candidate, operationalization_required, experimental. Do not normalize these into empirical validation claims. |
| `area` | Measurement area | Literal / string | Source-defined grouping. |
| `summary` | Description | Literal / string | Concise specification summary. |
| `phenomenon` | Target phenomenon | Literal / string | What the metric is intended to describe. |
| `research_questions[]` | Research question | Repeated literal | One value per source question. |
| `equation.type` | Equation status | Literal / string | Preserve candidate, conceptual, or source-declared value. |
| `equation.latex` | Equation (LaTeX) | Literal / string | Nullable; do not fabricate formulas where source has none. |
| `equation.plain` | Equation description | Literal / string | Human-readable explanation. |
| `equation.legend[]` | Equation symbol / definition | Repeated structured value or preserved source JSON | Keep symbol and description paired; avoid separate unpaired lists. |
| `equation.notes[]` | Equation note | Repeated literal | Preserve caveats and assumptions. |
| `inputs[]` | Required input | Repeated literal | One value per declared input. |
| `calculation[]` | Calculation step | Repeated literal | Preserve source order. |
| `outputs[]` | Expected output | Repeated literal | Do not reduce configuration-level outputs to the aggregate. |
| `interpretation.may_indicate` | Interpretation boundary: may indicate | Literal / string | Positive interpretive scope. |
| `interpretation.must_not_establish` | Interpretation boundary: must not establish | Literal / string | Explicit non-claims; retain as a separate field. |
| `context` | Context and limitations | Literal / string | Source-authored context. |
| `layers[]` | Identity layer coverage | Repeated literal initially | Values are structural, narrative, relational. Do not mint layer resources without a separate controlled-vocabulary decision. |
| `methods[]` | Uses method | Resource relation | Link to Method resources using the proposed `uses method` predicate, not a literal ID list alone. |
| `related_metrics[]` | Related metric | Resource relation | Preserve direction and source-declared semantics; non-causal. |
| `cross_metric_questions[]` | Cross-metric research question | Repeated literal | Keep distinct from asserted metric-to-metric relations. |
| `open_questions[]` | Open operationalization question | Repeated literal | Preserve unresolved design issues. |
| Source permalink | Canonical source URI | URI | Immutable GitHub permalink to the metric's v0.1.0 JSON file. |

### Required versus optional

- Required for every specification: identifier, name, status, summary, phenomenon, source URI, and source version.
- Optional when absent in source: LaTeX equation, equation legend, and any source field whose value is explicitly null or empty.
- Repeated values should preserve order when the source order is meaningful.
- Preserve the original JSON file as the authoritative source; the ORKG template is a queryable projection, not a replacement for the source record.

## 4. Method resources and mapping

**Class:** reuse existing ORKG `Method` (ID `Method`); do not create a parallel DIO-MF-specific class.

| Source JSON field | Proposed Method field | Notes |
|---|---|---|
| `id` | Method identifier | Stable ID; use the published canonical method URI. |
| `name` | Name / label | Human-readable method name. |
| `category` | Method category | Literal string; do not imply an ORKG class hierarchy. |
| `description` | Description | Source-authored definition. |
| `formula` | Formula | Nullable literal; not every method has a formula. |
| `considerations[]` | Method limitation / consideration | Repeated literal, source order preserved. |
| `used_by[]` | Inverse source reference | Derivable from metric-to-method edges; do not duplicate as a second authoritative relation if the graph edge exists. |
| Canonical method URI | Resource URI | `https://method.danielberanek.cz/methods/#method-{method-id}`; published in English/Czech page JSON-LD. |

Four existing resources remain candidates for semantic reuse, not approved mappings: Cosine Similarity `R182151`, Shannon Entropy `R325619`, Clustering `R285709`, and Sensitivity Analysis `R371149`. The remaining methods require a final duplicate check before any new resource is created. A canonical URI does not by itself prove that an existing ORKG resource is semantically equivalent.

## 5. Predicate proposals and domain/range

No new predicate IDs are assigned. The labels below are proposals for schema review.

| Proposed predicate | Subject / domain | Object / range | Intended semantics |
|---|---|---|---|
| `has metric specification` | DIO-MF methodology resource; initial subject `R2003156` | `Metric Specification` | Connects a methodology version to the specifications that form its metric catalogue. Not a generic `has part` assertion. |
| `uses method` | `Metric Specification` | Existing ORKG class `Method` | States that the metric specification uses a method as part of its declared procedure. Method resources may be reused by multiple metrics. |
| `related metric` (provisional label) | `Metric Specification` | `Metric Specification` | Represents a catalogue-declared cross-metric relation. Direction is preserved; relation is non-causal and does not imply equivalence, dependency, or a hierarchy. |

### Why not reuse existing predicates

- `P17` (`has part`) is structurally broad and does not identify a metric-specification relation.
- `P37523` (`Has method`) is contribution-scoped in its observed definition and use; it is not appropriate for Metric Specification → Method.
- `P1005` (`method`) is also contribution-scoped.
- `P174441` (`uses_research_method`) has only four observed statements, all with literal objects; it does not demonstrate typed Method-resource linkage.
- `P35217` is specifically about evaluation metrics used to assess a contribution.

The proposed predicates should be created only after the definitions, domain/range, inverse behavior (if any), and expected statement usage are reviewed. No predicate should be assigned an ID in the plan before ORKG confirms creation.

## 6. Cross-metric relations and CMPA

The 44 source-declared `related_metrics` assertions should be projected as directed, non-causal edges between Metric Specification resources. Retain the source metric ID, target metric ID, source catalogue version, and source path for each edge. Do not reinterpret a source-declared relation as causal influence, empirical correlation, or a dependency unless the source explicitly states that semantics.

CMPA is a separate analytical layer that studies recurring patterns across metric configurations and outputs. It is not a metric resource, a composite score, or a reason to collapse the underlying observations.

## 7. Import sequence and unresolved review points

1. Confirm the external URI namespace and the definition of the proposed `Metric Specification` class.
2. Review and, if approved, create the class.
3. Review and, if approved, create `has metric specification`, `uses method`, and the cross-metric predicate with explicit definitions and domain/range.
4. Review the template field mapping, including repeated values, nullable equation fields, and the paired symbol/legend structure.
5. Approve or reject the four existing Method-resource reuse candidates; perform deduplication for the remaining methods.
6. Generate a final import preview with resolved schema IDs only after creation has been confirmed.
7. Only then prepare a separately authorized ORKG write plan.

**Current state:** the machine-readable import plan remains `proposed_not_written_to_orkg`. The preview is dry-run only. No classes, predicates, templates, resources, or statements have been created or modified in ORKG.


## 8. ORKG template model constraints from current API documentation

The current ORKG REST API documentation (v0.104.1) describes templates as resources that aggregate resources, literals, and predicates into a reusable data structure. A template has a target class and ordered properties. Each property has a predicate path, cardinality, and either a literal datatype or a resource class. The graph-model documentation expresses these using SHACL-style `sh:targetClass`, `sh:property`, `sh:path`, `sh:minCount`, `sh:maxCount`, `sh:datatype`, `sh:class`, and `sh:closed`.

Practical consequences for this proposal:

- Each template property needs a predicate path. The custom predicates proposed above must exist before a corresponding property can be added.
- Literal properties can specify a datatype; resource-valued properties can specify a range class. This supports a typed `uses method` resource property once its predicate and the Method class are resolved.
- Repeated source arrays can be represented with multi-valued property cardinalities. Their source order and pairwise grouping still need explicit handling.
- The equation legend is a list of symbol/description pairs. It must not be split into two unrelated repeated properties. For the first projection, preserve the paired structure in the canonical JSON source and expose the formula/plain description separately; a nested resource/template can be considered later if query use justifies the extra schema.
- The API exposes a template listing endpoint (`GET /api/templates`) with label, visibility, target-class and other filters, and a template detail endpoint (`GET /api/templates/{id}`). The read-only workflow is being extended to search existing templates before any new template is proposed.
- A closed template prevents adding properties after closure. Keep any newly created DIO-MF template open until its property mapping is reviewed and tested.

The ORKG Python client documentation still labels template support experimental and lists strict-template checks and input validation as incomplete. Therefore template constraints must not replace validation against the canonical DIO-MF JSON schema and the non-writing import planner.

Documentation:
- REST API template endpoints: https://tibhannover.gitlab.io/orkg/orkg-backend/api-doc/index.html
- Template graph model: https://tibhannover.gitlab.io/orkg/orkg-backend/reference/models/graph/template-model.html
- ORKG Python client template limitations: https://orkg.readthedocs.io/en/latest/client/templates.html



## 9. Live ORKG template discovery (read-only)

**Workflow:** https://github.com/dan-beranek/api-integr-runner/actions/runs/49427756395  
**Mode:** public ORKG template API `GET` requests only; no template, class, predicate, resource, or statement was created or changed.

Searches covered `metric`, `metric specification`, `measurement`, `method`, and `measurement method`. The search returned no template labelled `Metric Specification`. The broader results included several templates with overlapping vocabulary, but their target classes and property structures do not match the DIO-MF specification model.

| Template | ORKG ID | Target class | State | Assessment |
|---|---|---|---|---|
| Metrics | `R188042` | `C14024` Metric | Closed | Only four Boolean flags for whether recall, precision, accuracy, and F-score are reported. Not a metric specification template. |
| Ontology metric | `R194267` | `C31017` | Closed | Counts ontology classes, data/object properties, axioms, rules, individuals, and terms. Domain-specific. |
| Evaluation metric | `R147048` | `C20129` Evaluation metric | Open | Numeric recall, precision, F-measure and a Quantity Value relation. Models evaluation results, not methodological specifications. |
| Measurement Template | `R586537` | `Measurement` | Closed | Requires year of measurement and a measurement value resource. Models observations, not metric definitions. |
| Method | `R1957092` | `Method` | Open | Three optional resource properties: method type, analysis technique, evaluation approach. Closest generic Method-template candidate, but it does not capture DIO-MF method ID, canonical URI, description, formula, category, or considerations. |
| Method | `R662591`, `R662618` | `C81018`, `C81019` | Open | URI-valued close-match/exact-match properties only; not a DIO-MF method specification template. |
| Measurement method | `R159533`, `R255271` | `C22009`, `C43000` | Closed / open | Domain-specific measurement-process templates; not suitable for DIO-MF method resources. |

### Template decision

- Do not reuse `R188042`, `R194267`, `R147048`, or `R586537` for Metric Specification resources.
- No existing Metric Specification template was found. A new DIO-MF template targeting the proposed Metric Specification class remains the clean option after class and predicate review.
- `R1957092` confirms that an open template targeting the existing `Method` class exists, but its three properties do not cover the DIO-MF method catalogue. Do not edit or extend that shared template as an implicit side effect. A separate DIO-MF Method template can be considered after reviewing predicate reuse and ownership.
- Template discovery does not change the existing schema decision: reuse the existing ORKG `Method` class, propose a dedicated `Metric Specification` class, and keep the custom predicates unresolved pending approval.

The lookup is recorded as a discovery snapshot, not as a claim that ORKG contains no future or unlisted template variants. It queried the public listed-template endpoint with label filters and inspected the returned template details.


## 10. Live method-resource context review (2026-12-15)

The read-only lookup [workflow 49435970047](https://github.com/dan-beranek/api-integr-runner/actions/runs/49435970047) completed successfully. It confirmed the four proposed reuse candidates are all typed with the generic ORKG `Method` class and have inbound method-use statements:

- Cosine Similarity `R182151`: seven inbound statements; no conflicting scope observed in the sampled context.
- Shannon Entropy `R325619`: one inbound contribution-to-method statement; exact label and class match.
- Clustering `R285709`: one inbound analysis-to-method statement; generic clustering method.
- Sensitivity Analysis `R371149`: two inbound analysis-to-method statements. Alternative `R583892` had no sampled inbound or outbound statements; prefer `R371149`.

**Recommendation:** retain these four existing resources as the preferred reuse candidates. This is a semantic recommendation, not authorization to update ORKG. Full evidence and decision boundaries are recorded in [method reuse review](orkg-dio-mf-method-reuse-review.md).

**Important URI finding:** all four selected ORKG resource records currently have `uri: null`. Their DIO-MF method page URIs are published, but not yet attached to the ORKG records. If reuse is approved, assigning the matching canonical URI to each existing resource is a separate ORKG write and must be included explicitly in the eventual write plan. Preserve the existing ORKG IDs and all current statements.

## 11. Method-template decision

The existing open template `R1957092` targets the generic `Method` class but contains only three optional resource-valued properties (method type, analysis technique, evaluation approach). It does not cover the DIO-MF method catalogue's stable identifier, canonical URI, definition, formula, or considerations. Do not edit this shared template.

For the first DIO-MF projection, **do not create a second method template yet**. Use the existing `Method` class, the published method URI as the resource URI, the resource label as the method name, and the explicit metric-to-method relation. Keep the full method definition, formula, category, and considerations authoritative in the DIO-MF v0.1.0 catalogue and link to that canonical page. A dedicated DIO-MF Method template can be considered later if ORKG-native querying of those descriptive fields proves necessary and suitable predicates are identified.

This reduces schema proliferation and avoids duplicating the method catalogue inside ORKG while still making each method individually identifiable and connected to its metric specifications.


## 12. Final read-only duplicate sweep (2026-12-15)

**Workflow:** https://github.com/dan-beranek/api-integr-runner/actions/runs/49482226323  
**Result:** success; all query and artifact-upload steps completed. The lookup queried the live public ORKG resource search for each of the twelve metric labels and all method labels/variants in the import plan. It made no ORKG writes.

### Metric specifications

No exact-label Metric Specification resource was found for any of the twelve catalogue entries. The only near-label results were unrelated records:

- Local Cluster Density: R192229, a paper on density-based clustering, not a metric specification.
- Layer Coverage: three unrelated thin-film papers.

This supports retaining all twelve as proposed new Metric Specification resources, conditional on approval and creation of the class/template. It does not imply that similarly named methods or papers are absent from ORKG.

### Methods requiring conservative handling

The sweep found the following existing records or candidate signals beyond the four context-reviewed reuse candidates:

| DIO-MF method | ORKG search result | Current interpretation |
|---|---|---|
| Euclidean Distance | R155190 (untyped “Euclidean Distance (ED)”); R1585509 is typed as Evaluation metric | R155190 remains an untyped duplicate candidate; R1585509 is not a Method. Do not auto-reuse. |
| Eigenvector Centrality | R691945 (Method); R691943 (broader centrality-method grouping); R568004 (untyped) | Semantic overlap exists. Keep all as review candidates; do not create or reuse until the record-level scope is checked. |
| Personalized PageRank | R205032 (untyped); R582005 (broader method including theme-weighted PPR and neural phrase embeddings) | R205032 is a possible exact-method candidate; R582005 is broader. Neither is approved for reuse. |
| Graph Neural Network Message Passing | No method resource found in the returned exact/related search results | New-resource candidate after approval. |
| Graph Density | No suitable method resource found; returned records were unrelated graphon/density items | New-resource candidate after approval. |
| HNSW Nearest-Neighbor Search | No resource found in the returned exact/related search results | New-resource candidate after approval. |
| Statistical Association | Returned results were a journal and an unrelated statistical-association statement | New-resource candidate after approval. |
| Attention-Weight Extraction | No resource found in the returned exact/related search results | New-resource candidate after approval. |

The already reviewed reuse candidates remain: Cosine Similarity R182151, Shannon Entropy R325619, Clustering R285709, and Sensitivity Analysis R371149. Their reuse and the separate assignment of their currently-null ORKG uri fields still require explicit approval.

### Duplicate-sweep decision

- Do not create any method resource while an exact or plausible existing candidate remains unresolved.
- The eight non-reuse methods are not all equally clear: Euclidean Distance, Eigenvector Centrality, and Personalized PageRank need a final record-level review before any create/reuse decision.
- The remaining five methods have no suitable resource in the returned search results and can be marked as proposed new resources, but only after schema approval.
- Search absence is evidence from this query set, not proof of global non-existence.
- The import plan remains a dry-run proposal. No ORKG class, predicate, template, resource, URI, or statement has been created or changed.


## 13. Minimal Metric Specification template proposal (2026-12-15)

The first template should be deliberately small. Its purpose is to make the twelve specifications independently identifiable and queryable in ORKG, not to mirror the complete DIO-MF JSON schema or turn ORKG into a second source of truth.

### Resource-level identity

| Data | ORKG representation | Cardinality / rule |
|---|---|---|
| Human-readable metric name | Resource label | Exactly one; preserve the published catalogue name. |
| Canonical specification source | Resource `uri` | Exactly one; immutable v0.1.0 Git permalink to the individual metric JSON file. |
| Metric identifier | Template literal property | Exactly one; preserve the stable source ID (SCI, DE, GAS, etc.). |
| Specification class | Resource class | Exactly one: the proposed `Metric Specification` class. |

The source URI already identifies the versioned source file; a separate template property for the release version is therefore not required in the initial template. The parent methodology resource `R2003156` identifies the DIO-MF v0.1.0 context.

### Template properties

| Property | Value shape | Cardinality | Decision |
|---|---|---:|---|
| Metric identifier | String literal | 1 | Required; exact catalogue ID. |
| Specification status | String literal | 1 | Required; preserve exact source status, without recoding maturity or validation. |
| Summary | String literal | 1 | Required; source-authored summary, not an inferred abstract. |
| Target phenomenon | String literal | 0..1 | Include only if present and non-empty in source. |
| Identity layer coverage | Repeated string literal | 0..* | Preserve source values (`structural`, `narrative`, `relational`); do not mint layer resources in this phase. |
| Uses method | Resource, RDF range `schema:DefinedTerm` (mapped to ORKG's existing `Method` class) | 0..* | Typed relation to the existing generic Method class. |
| Related metric | Resource, range `Metric Specification` | 0..* | Directed source-catalogue relation; explicitly non-causal. |

The methodology-to-specification edge (`has metric specification`) is a relation from `R2003156` to each specification and belongs in the graph; it need not be duplicated as an instance property inside each specification template.

### Keep in the canonical JSON, not in the first template

Do not copy the full technical record into ORKG in the first iteration. Keep equations and paired symbol legends, input/output details, calculation steps, research questions, interpretation boundaries, context, limitations, open questions, and detailed notes in the canonical DIO-MF JSON source. The immutable URI makes that full record discoverable without creating a large set of one-off predicates or losing nested structure by flattening it into unrelated literal lists.

This is an intentional projection boundary: ORKG carries identity, status, concise description, layer coverage, and the graph relations needed for discovery; the DIO-MF repository remains authoritative for the complete specification and validation.

### Predicate resolution gate

No predicate IDs are assigned in this proposal. Before finalizing the template, the expanded read-only lookup must establish whether ORKG already has suitable generic predicates for identifier, status, description/summary, phenomenon, and layer coverage. Reuse an existing predicate only where its definition and observed value shape match the intended semantics. Otherwise propose a small custom set with explicit definitions and domain/range. Never reuse a predicate solely because its label looks similar.

**No ORKG writes have been performed.** The proposed template remains open (not closed) until the field mapping and source-to-template validation have been tested against all twelve metric JSON records.


## 14. Expanded predicate discovery (read-only, 2026-12-15)

**Workflow:** https://github.com/dan-beranek/api-integr-runner/actions/runs/49528461819  
**Result:** success; 114 ORKG lookup queries completed. No writes. A second detail-and-usage probe for selected predicate IDs is running separately.

The expanded label search supports a smaller reuse/custom split:

| Template field / relation | Search result | Provisional decision |
|---|---|---|
| Metric identifier | `P37134` `Identifier` has a general identifier definition; `has identifier` returned no exact predicate. | Prefer `P37134` as a reuse candidate, subject to detail/usage validation for a string-literal identifier. |
| Summary | Predicate ID `description` is defined as a human-readable explanation; `SCHEMAORG:description` has equivalent general semantics. `P14` is explicitly contribution-scoped. | Prefer generic `description` if the detailed record and observed literal usage validate; do not use `P14`. |
| Specification status | Generic `P18052` / `P18072` labels exist without definitions. `P188110` is creative-work lifecycle status; `P49049` is software development status. | None is semantically precise for DIO-MF maturity/operationalization states. Propose a custom `has specification status` predicate. |
| Target phenomenon | No `phenomenon`, `has phenomenon`, or `target phenomenon` predicate was returned. | Omit from the first template; retain in canonical JSON. |
| Identity layer coverage | No `layer` or `has layer` predicate was returned. | Keep in source JSON for now; add a custom layer-coverage predicate only if ORKG-native layer queries are required for the initial graph. |
| Method relation | `P174441` and broad `has method` candidates returned, but prior statement review showed `P174441` objects are literals and `P37523` is contribution-scoped. | Keep custom `uses method` with RDF range `schema:DefinedTerm`, mapped to ORKG's existing `Method` class. |
| Related metric | No exact relation found in the prior schema lookup. | Keep custom `related metric`, range `Metric Specification`, explicitly non-causal. |
| Methodology-to-metric relation | No exact `has metric specification` predicate found. | Keep custom `has metric specification`, from `R2003156` to `Metric Specification`. |

### Updated minimal template boundary

The initial template should expose only: identifier, summary, specification status, typed method links, and directed related-metric links. The resource URI carries the immutable source permalink. Layer coverage and target phenomenon remain in the canonical JSON for this first projection; this avoids introducing extra predicates before there is a concrete ORKG query requirement. Equations, inputs/outputs, calculation, research questions, interpretation boundaries, limitations, and open questions also remain source-only.

This reduces the initial schema work to the proposed Metric Specification class plus three custom predicates (`has metric specification`, `uses method`, `related metric`) and one custom status predicate. Reuse of `P37134` and generic `description` remains conditional on the pending predicate detail/usage check. No predicate IDs or class IDs are assigned by this proposal.


## 15. Predicate detail and observed-value validation (read-only, 2026-12-15)

**Workflow:** https://github.com/dan-beranek/api-integr-runner/actions/runs/49528869012  
**Result:** success; detail lookups and 20-statement usage samples were returned for both candidates.

| Candidate | Definition | Sample object values | Decision |
|---|---|---|---|
| `P37134` — Identifier | Generic identifier for any kind of Thing. | 19/20 literals (`xsd:string`); one resource object. | Semantically and structurally suitable for the DIO-MF metric identifier string. Reuse candidate accepted for the proposed mapping. |
| `description` — description | Human-readable explanation of what something is or does. | 20/20 literals (`xsd:string`). | Suitable for the source-authored metric summary. Reuse candidate accepted for the proposed mapping. |
| `SCHEMAORG:description` — description | Human-readable description of an item. | 17/20 literals; 3/20 resource-valued in the returned sample. | Do not use; prefer `description` because its sampled value shape is consistently literal and its definition is direct. |

The usage endpoints returned a sample of 20 statements, not a complete count of all uses. The conclusion is therefore a compatibility decision based on predicate definition and observed value shape, not a claim that every ORKG usage follows the sample.

### Final minimal property mapping

- Metric identifier → `P37134` (string literal).
- Summary → `description` (string literal).
- Specification status → custom `has specification status` (string literal; preserve source enum exactly).
- Method link → custom `uses method` (resource; RDF range `schema:DefinedTerm`, mapped to ORKG's existing `Method` class).
- Related metric → custom `related metric` (resource, range `Metric Specification`; non-causal).
- Methodology → metric specification → custom `has metric specification` (resource, range `Metric Specification`).

No existing status or relation predicate passed the semantic and value-shape gate. No IDs are assigned to proposed custom predicates. The class and custom predicates remain proposals requiring explicit review before any ORKG write.

## 16. Metric source URI correction and full source-to-plan validation (2026-12-15)

The previous source URI strategy was incorrect: commit `03f20fe5c7134b239a028db68aa83cc9f251b4b9` is the DIO-MF v0.1.0 release commit, but its Git tree contains no `data/` directory. The JSON-first publishing architecture and the twelve individual metric files were introduced in its child commit `558f8d76614641589ae791d9dda5a83b2ce8ed5b`.

The corrected commit tree was queried recursively and contains exactly the twelve expected files under `data/metrics/`. All twelve source files were fetched individually from that commit. A field-level comparison against the ORKG import plan returned **zero mismatches** for metric ID, name, status, summary, layers, method IDs, and related metric IDs.

Correct source permalink pattern:

`https://github.com/dan-beranek/dio-measurement-framework/blob/558f8d76614641589ae791d9dda5a83b2ce8ed5b/data/metrics/{slug}.json`

This is a commit-pinned JSON source snapshot, not a claim that the JSON files were part of the earlier v0.1.0 release. The source catalogue's `schema_version: 1.0.0` is a data-schema version, not a framework release version. The import plan and URI strategy have both been corrected.

## 17. Final template mapping status

- Metric identifier: reuse `P37134` (`Identifier`), `xsd:string`.
- Summary: reuse `description`, `xsd:string`.
- Specification status: proposed custom `has specification status`, `xsd:string`.
- Uses method: proposed custom `uses method`, resource; RDF range `schema:DefinedTerm`, mapped to ORKG's existing `Method` class.
- Related metric: proposed custom `related metric`, resource range `Metric Specification`, non-causal.
- Methodology-to-specification: proposed custom `has metric specification`, resource range `Metric Specification`.
- Target phenomenon and layer coverage remain in canonical JSON for the first projection; they are not silently dropped from the authoritative source.

The two reused predicates passed definition and sampled-value-shape review. The custom class and custom predicates remain uncreated pending approval. The template is still a proposal, not a published ORKG template.

## 18. Additional method duplicate review

A new read-only lookup now includes record-level details and inbound/outbound statements for the remaining Euclidean Distance candidates (`R1585509`, `PWC_EUCLIDEAN_DISTANCE_C20041`, `PWC_EUCLIDEAN_DISTANCE_ED_C14024`, `R155190`, `R789616`) and the Eigenvector Centrality alternative (`R568004`). It also inspects the relevant ORKG classes. The review will distinguish a method from an evaluation metric, a GIS-specific operation, a paper-derived method record, and a broader algorithmic combination. No create/reuse decision is made from label similarity alone.

**No ORKG writes have been performed.**
## 19. Record-level method duplicate decisions and relation domains (2026-12-15)

The detailed read-only pass completed with the following dispositions:

- **Eigenvector Centrality:** reuse candidate `R691945` (class `Method`, label “Eigenvector centrality measurements”). Its lack of sampled statements is not itself a semantic conflict. `R691943` is a broader combined centrality record; `R568004` is untyped and appears as a keyword object.
- **Personalized PageRank:** reuse candidate `R205032` (exact label; one inbound contribution-to-method assertion via `P43159`). It is currently untyped, so reuse requires adding the existing generic `Method` class and assigning the canonical DIO-MF URI as separate authorized changes. `R582005` is a combined PageRank-plus-neural-embeddings method and is not equivalent.
- **Euclidean Distance:** no suitable existing Method resource. `R155190` describes a GIS raster-distance operation; `R1585509` is an Evaluation metric; the two `PWC_EUCLIDEAN_DISTANCE...` records are quantity-kind resources used through `hasQuantityKind`; `R789616` is Euclidean Minimum Distance for remote-sensing classification. The DIO-MF definition is the general vector-space distance. Propose a distinct Method resource after approval.

Together with the four earlier candidates, the current plan has six method reuse candidates and six proposed new method resources. All six reused resources need a separate canonical URI assignment; `R205032` additionally needs the generic `Method` class assignment. No assignment has been made.

### Proposed custom predicate domains and ranges

| Predicate | Domain | Range | Semantics |
|---|---|---|---|
| `has metric specification` | Specific existing parent resource `R2003156` | `Metric Specification` | Links the DIO-MF methodology resource to each of its metric specifications. |
| `has specification status` | `Metric Specification` | `xsd:string` | Preserves the exact source status value; does not assert empirical validation. |
| `uses method` | `Metric Specification` | `Method` | Links a metric specification to a method used by it; not a contribution-to-method relation. |
| `related metric` | `Metric Specification` | `Metric Specification` | Directed source-catalogue relation; non-causal. Reciprocal source assertions remain distinct. |

These are proposed semantics, not ORKG predicate IDs. The `Metric Specification` class and all four custom predicates remain uncreated pending explicit approval. The two reused predicates `P37134` and `description` remain the validated choices for identifier and summary.

**No ORKG writes have been performed.**
## 20. ORKG API creation contract: external term URIs are a prerequisite (2026-12-15)

The current ORKG REST API documentation (version 0.104.1) documents class creation with `id` (optional), `label`, `uri` (optional), and `extraction_method` (optional); the create request does not expose a `description` field. Predicate creation similarly supports `label`, optional `id`, optional `uri`, and optional `extraction_method`, but not a description field. The response models expose descriptions, but that does not make description an accepted create field. See [class creation](https://tibhannover.gitlab.io/orkg/orkg-backend/api-doc/index.html#classes) and [predicate creation](https://tibhannover.gitlab.io/orkg/orkg-backend/api-doc/index.html#predicates).

Therefore the four custom predicates and the custom `Metric Specification` class must not be created as bare labels if their semantics are to remain machine-identifiable. Each should receive a stable external URI whose dereferenceable definition carries the semantics. The selected namespace is `https://method.danielberanek.cz/dio-mf/`. Its terms are prepared in PR #49 but remain unpublished until that PR is reviewed, merged, deployed, and verified; do not send these URIs to ORKG before that gate passes.

### New pre-write gate

1. Decide and publish the DIO-MF schema namespace and RDF definitions for `Metric Specification`, `has metric specification`, `has specification status`, `uses method`, and `related metric`.
2. Verify that every term URI resolves to the intended RDF term and that labels, definitions, domains, ranges, and non-causal semantics are explicit.
3. Only then include those external URIs in the ORKG class/predicate create payloads.
4. Treat the template as a separate experimental API operation; its validation support is incomplete and its API may change.

The current REST API documentation explicitly warns that the API is still in development and may change without notice. The ORKG template feature is also documented as experimental. This strengthens the case for a dry-run payload and schema validation stage before any writes.

**No external term namespace has been published for this proposal, and no ORKG writes have been performed.**

## 10. DIO-MF RDF term publication dependency

The DIO-MF application vocabulary is prepared in [PR #49](https://github.com/dan-beranek/dio-measurement-framework/pull/49), using the namespace `https://method.danielberanek.cz/dio-mf/`. Its proposed term URIs are:

| ORKG term | External RDF URI |
|---|---|
| Metric Specification | `https://method.danielberanek.cz/dio-mf/#MetricSpecification` |
| has metric specification | `https://method.danielberanek.cz/dio-mf/#hasMetricSpecification` |
| has specification status | `https://method.danielberanek.cz/dio-mf/#hasSpecificationStatus` |
| uses method | `https://method.danielberanek.cz/dio-mf/#usesMethod` |
| related metric | `https://method.danielberanek.cz/dio-mf/#relatedMetric` |

The vocabulary PR is still a draft. These URIs are therefore **proposed, not yet published or verified**. No ORKG class or predicate creation is authorized by this proposal. Before any write, merge and deploy the vocabulary, verify the HTTPS endpoint and all term descriptions, then confirm that ORKG preserves the supplied external URI on the created class and predicates.

The RDF range of `usesMethod` is `schema:DefinedTerm`. In ORKG, method targets are represented using the existing generic `Method` class, while each resource receives its corresponding stable DIO-MF method URI. This keeps the RDF vocabulary aligned with the published method catalogue without introducing a second method class.


## 13. Latest live schema lookup (2026-12-15)

**Workflow:** https://github.com/dan-beranek/api-integr-runner/actions/runs/49533487799  
**Artifact:** `orkg-schema-read-only-lookup` (artifact ID `16876381476`)  
**Mode:** public ORKG GET requests only; no ORKG writes.

The completed lookup queried the live class, predicate, and template registries. It confirms:

- No class labelled `Metric Specification` or `Measurement Metric` was returned.
- The broad `Metric` class search returned 25 classes. The generic `C14024` and `Metric` classes have no external URI or definition; `C121048` is explicitly linked to Wikidata; `C20129` is an Evaluation metric. None is a suitable substitute for the versioned specification class.
- The generic `Method` class exists (ID `Method`), so no parallel DIO-MF Method class is needed.
- No exact `has metric specification` predicate was found. The exact `uses method` search returned only `P174441` (`uses_research_method`) and `P41035` (`uses Recommendation Method`); neither matches the intended typed Metric Specification → Method relation. The broader predicate searches likewise did not identify exact equivalents for the proposed status and related-metric semantics.
- No `Metric Specification` template was found. The broad metric-template search returned 22 candidates; the measurement search returned 23; the method search returned 40. Existing candidates remain domain-specific or structurally unsuitable, as documented in the earlier template review.

**Decision:** retain the proposed dedicated `Metric Specification` class and four custom predicates, while reusing the existing generic `Method` class. Do not reuse the generic Metric or Evaluation metric classes, and do not repurpose an existing template. This is a read-only discovery result, not authorization to create schema terms or data.

The search is bounded by the public API's returned label-filtered results; it does not prove that no differently labelled or private/unlisted schema exists.
