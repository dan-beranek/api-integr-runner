# ORKG interoperability export v2 — source and delivery contract

**Status:** implemented; export v2.0.0 generated and validated by workflow [#50267468133](https://github.com/dan-beranek/api-integr-runner/actions/runs/50267468133), artifact [#17213159389](https://github.com/dan-beranek/api-integr-runner/actions/runs/50267468133/artifacts/17213159389).  
**Ordering:** ORKG completion → final graph audit → versioned export (complete) → target-specific integrations (not yet submitted).  
**Reference date:** 2026-12-18.

## 1. Why the 2026-12-15 package is a baseline, not a release candidate

The previous package `orkg-dio-odi-interop-export-2026-12-15.zip` established a useful, reproducible shape:

- a primary TriG dataset plus N-Quads;
- flattened Turtle, N-Triples and JSON-LD convenience views;
- six named graphs: ORKG assertions, ORKG provenance, identity crosswalk, registry records, DIO-MF identities and export metadata;
- 40-concept CSV/JSON crosswalk, registry-record metadata and DIO-MF crosswalk;
- original graph-audit and DIO-MF import inputs, a generator, validation report, manifest and checksums.

Its snapshot reported 376 nodes, 583 ORKG Statements, 96 visited Resource IDs and a non-truncated audit. It preserved every source Statement ID and raw payload even when RDF graph set semantics collapsed duplicate triples.

It is nevertheless historical. The previous generator contains hard-coded concept tuples and metadata. In particular, it embeds the old label `K6 Semantic Connectome`, vocabulary v0.2.2, mapping registry v0.4.2 and External Reception registry v0.1.24. It must not be re-used unchanged or silently rewritten in place.

## 2. Authoritative inputs for v2

The builder must consume snapshots, not copy constants from an earlier export.

| Input | Authoritative source | Required pin / validation |
|---|---|---|
| ORKG subgraph | Fresh output of `orkg-dio-graph-audit.yml` after the approved note batch | Run ID, `generated_at`, `truncated=false`, graph and summary SHA-256 |
| ORKG note publication | Successful write-and-read-back artifact from `orkg-dio-odi-skos-notes.yml` | Exact Predicate, Literal and Statement IDs; `verification=VERIFIED` |
| DIO/ODI vocabulary | `vocabulary/dio-odi-skos.ttl` in `dan-beranek/dio-odi-reference-model` | Exact repository commit, parsed SKOS scheme version and file hash |
| ORKG mapping registry | `integrations/orkg/concept-mapping.json` in the same Reference Model commit | Exact registry version; all 40 mappings must be verified, unique and backed by exact IDs |
| Whole-vocabulary registry records | `metadata/external-reception.json`, filtered to `category=registry-interoperability` | Exact registry version and generation date; preserve each record's own provenance and review status |
| DIO-MF identities | Successful DIO-MF ORKG import result plus the DIO-MF source snapshot it names | Use the source commit inside the verified import result, not a later mutable `main` ref |
| Export builder and schemas | Versioned source in `api-integr-runner` | Commit SHA, package version and dependency versions |

The current Reference Model source has vocabulary **0.2.3** and ORKG mapping registry **0.4.6** at commit `2affca69eddbdcdda8d9b8612f53becb042dd878`. The current External Reception registry is **0.1.26**, schema **0.1.1**, generated 2026-12-16. These are preparation-time observations; the final export must re-read and pin the exact versions it actually consumes.

The five whole-vocabulary registry/interoperability records currently reside in the External Reception registry under `registry-interoperability`: BioRegistry, Semantic Farm, BARTOC, FAIRsharing and TIB Terminology Service. The exporter must derive these records from the current registry JSON, not use the historical five-record hard-coded list. Their record URLs identify external registry entries about the ConceptScheme; they are not alternate concept identifiers and must not be linked to each individual SKOS concept.

## 3. ORKG production completion, final audit and export result

### 3.1 Production annotation batch — complete

The explicit user approval covered one OLS import of `skos:historyNote` plus ten note assertions (seven `scopeNote`, three `historyNote`). The production workflow [#50262359765](https://github.com/dan-beranek/api-integr-runner/actions/runs/50262359765), artifact [#17210154651](https://github.com/dan-beranek/api-integr-runner/actions/runs/50262359765/artifacts/17210154651), reports `mode=production_apply`, `production_writes_performed=true` and `verification=VERIFIED`.

- `P232022` — `skos:scopeNote`; exact URI identity via Statement `S6843009` → Literal `L4130731`.
- `P232023` — `skos:historyNote`; exact URI identity via Statement `S6843067` → Literal `L4130767`.
- 10 new `xsd:string` Literals and 10 new Statements; no note Literal or Statement reuse.
- Note Statement IDs: `S6843068`, `S6843069`, `S6843070`, `S6843071`, `S6843072`, `S6843091`, `S6843092`, `S6843093`, `S6843094`, `S6843095`.
- Note approval reference: `chat-approval-2026-12-18-skos-notes-01`.

### 3.2 Final graph audit — complete and non-truncated

The initial final-note audit [#50262990215](https://github.com/dan-beranek/api-integr-runner/actions/runs/50262990215) covered all ten notes but did not yet include every DIO-MF source Statement. That traversal gap was resolved by [PR #158](https://github.com/dan-beranek/api-integr-runner/pull/158), merged as `bc8781eeb58465a9533806ab1ecc91d8248b56af`. The updated default seed set includes `P232023` and all twelve DIO-MF method Resource IDs.

Final read-only audit: [run #50264378650](https://github.com/dan-beranek/api-integr-runner/actions/runs/50264378650), artifact [#17211697772](https://github.com/dan-beranek/api-integr-runner/actions/runs/50264378650/artifacts/17211697772).

| Final audit measure | Verified result |
|---|---:|
| Seed IDs | 81 |
| Visited Resources | 104 |
| Nodes | 456 |
| ORKG Statements | 662 |
| Raw Statement snapshots | 662 |
| DIO-MF import Statement references present | 167 / 167 |
| DIO-MF method Resources present | 12 / 12 |
| `truncated` | `false` |

Both SKOS Predicate URI identity bindings and all ten note assertions appear in this snapshot. Each of the 167 DIO-MF Statement references resolves to a source Statement present in the audit.

The verified DIO-MF import is [run #49615405181](https://github.com/dan-beranek/api-integr-runner/actions/runs/49615405181), artifact [#16915669096](https://github.com/dan-beranek/api-integr-runner/actions/runs/49615405181/artifacts/16915669096). It pins source commit `4ce97b93df727e95aa44f843b8d4ef18656b2e20`, catalogue versions metrics `1.0.0`, methods `1.0.0`, application vocabulary `0.1.0`; it verifies 12 metrics, 12 methods, 44 related-metric assertions, 21 method-use links and 167 distinct Statement references.

### 3.3 Export v2.0.0 — generated and verified

The source-pinned package was built by [workflow #50267468133](https://github.com/dan-beranek/api-integr-runner/actions/runs/50267468133), artifact [#17213159389](https://github.com/dan-beranek/api-integr-runner/actions/runs/50267468133/artifacts/17213159389). The builder and validation workflow are merged into `main`; source pins are recorded in `manifest.json`.

| Package measure | Result |
|---|---:|
| ORKG nodes / source Statements | 456 / 662 |
| Direct ORKG assertion triples | 661 (one duplicate direct triple; both source Statement IDs retained) |
| Provenance Statement records / raw Statement payloads | 662 / 662 |
| Canonical DIO/ODI concept mappings | 40 |
| SKOS notes | 7 `scopeNote` + 3 `historyNote` |
| Whole-vocabulary registry records | 5 |
| DIO-MF metrics / methods | 12 / 12 |
| DIO-MF verified source Statement references | 167 |
| Named RDF graphs | 6 |
| Named-graph dataset quads | 11,142 |
| Internal SHA-256 entries | 46; all verified |

All six named graphs and five RDF serializations (TriG, N-Quads, flattened Turtle, N-Triples and JSON-LD) were generated. Dataset-preserving and flattened round-trip validation passed. The two CSV crosswalks contain 40 DIO/ODI rows and 24 DIO-MF rows; the DIO-MF CSV uses the union of metric and method fields.

Package SHA-256:

`353639fe402022a5f7bda12135e0d3bd6d6c0a3cb0a3bdaefaf767510fb2b31c`

The GitHub Actions artifact currently has 90-day retention. It is an execution artifact, not a durable public release. Public repository/DOI publication or downstream registry ingestion remains a separate decision and is not performed by this build.
 
## 4. RDF dataset structure

The six-graph layout from v1 remains the preferred default because it distinguishes source assertions from identity mappings, provenance and descriptive metadata without fragmenting the package into too many graph contexts.

| Named graph | Contents | Semantic rule |
|---|---|---|
| `orkg-assertions` | Direct source assertions represented by ORKG Statements | Preserve ORKG entity identifiers and datatypes; use the ORKG predicate namespace |
| `orkg-provenance` | Reified source Statements, source IDs, timestamps, contributor identifiers and raw ORKG JSON snapshots | One stable provenance node per source Statement ID |
| `identity-crosswalk` | Canonical SKOS ConceptScheme and verified DIO/ODI-to-ORKG crosswalk | Canonical vocabulary URI remains primary; use only verified mapping registry rows |
| `registry-records` | Whole-vocabulary external registry/catalogue observations | Link records to the ConceptScheme, not to all 40 concepts |
| `dio-mf-identities` | DIO-MF vocabulary, metric/method crosswalks and versioned source identities | Keep the DIO-MF application vocabulary separate from DIO/ODI SKOS |
| `export-metadata` | Dataset-level description, input provenance, versions, counts and generation data | Pin every input by commit, run, version or hash |

### ORKG external URI links

For OLS-imported Predicates, the backend may leave native `Predicate.uri` null. The canonical external identifier is then represented as an ORKG Statement with:

- subject: the Predicate entity;
- predicate: ORKG `SAME_AS`;
- object: a Literal containing the exact external URI, datatype `xsd:anyURI`.

Export this as that ORKG assertion, with its actual Statement and Literal IDs in provenance. **Do not translate this relation into `owl:sameAs`, `owl:equivalentProperty` or a claim that two properties have formally equivalent semantics.** It is an ORKG external-identifier binding.

### Identity and version discipline

- Keep the canonical concept URI (for example `.../dio-odi/#K6`) stable even when its preferred label changes.
- Use current SKOS labels and definitions directly from the pinned Turtle file. The preferred label for local URI `#K6` is **Semantic Connectome**; do not generate `K6 Semantic Connectome` as a preferred label or alternative label.
- Preserve SKOS `scopeNote` and `historyNote` as distinct properties and distinct ORKG edges.
- Do not infer formal equivalence from an exact identifier mapping unless the relevant model explicitly justifies that axiom.
- Preserve all source Statement IDs and raw payloads, including duplicate assertions. Do not delete duplicates or collapse provenance just because the RDF assertion graph is set-based.
- Retain the distinction between the work-level Reference Model DOI and the vocabulary ConceptScheme URI; do not assign the parent Model DOI as a vocabulary-specific DOI.

## 5. Required v2 package contents

1. **Canonical:** `orkg-dio-odi-interop.trig` (named graphs preserved), equivalent `orkg-dio-odi-interop.nq`.
2. **Convenience:** flattened `.ttl`, `.nt` and `.jsonld` union views, clearly labelled as losing named-graph boundaries.
3. **Crosswalks:** `identity-crosswalk.csv` and `.json`, DIO-MF crosswalk, plus whole-vocabulary registry-record inventory.
4. **Per-graph exports:** one Turtle file per named graph.
5. **Reproducibility:** exact source inputs, generator source, dependency lock/versions and README.
6. **Integrity:** export manifest, SHA-256 checksums and a machine-readable validation report.

The manifest must record at least: export version and generation date; ORKG audit run ID and audit timestamp; note publication run ID; Reference Model commit and SKOS version; mapping registry version; External Reception registry version; DIO-MF source commit and verified import run; counts of nodes, Statements, named-graph triples, concepts, note values, registry records, metrics and methods; and SHA-256 for every included file.

## 6. Mandatory export validation

Fail the build rather than emit a partial or misleading package when any of the following is false:

- the final ORKG graph audit is non-truncated;
- all 40 canonical SKOS concepts have exactly one verified ORKG Resource mapping;
- all note predicates resolve by exact external URI identity, including OLS `SAME_AS` bindings;
- all ten note assertions have the expected subject, Predicate, Literal, language/datatype projection and read-back status;
- all original ORKG Statement IDs are unique in the source snapshot and each has exactly one provenance representation;
- raw Statement JSON and distinct source node snapshots are retained;
- the DIO-MF verified import result matches the pinned source commit and expected metric/method counts;
- every RDF serialization parses back; TriG/N-Quads retain the same dataset graph boundaries;
- named-graph triple counts, direct assertion counts and provenance Statement counts reconcile, with duplicates called out rather than silently removed;
- all generated checksums validate.

**v2.0.0 outcome:** all listed gates passed in build #50267468133. Its machine-readable `validation-report.json` records a non-truncated 456-node / 662-Statement audit, 40 verified mappings, exact URI bindings for both SKOS note Predicates, ten read-back-verified note edges, all 167 DIO-MF source Statement references, six named graphs and successful serialization round-trips. The 46 package checksum entries were independently recomputed with no missing or mismatched files.

## 7. Target-specific delivery profiles

### TIB Knowledge Loom — curated claims plus evidence

**Do not submit the whole ORKG graph as a bulk import.** Use a separate selection layer of small, explicitly scoped research statements with traceable evidence.

Preparation:
- derive candidate statements from the canonical publications and validated definitions, but classify definitions, theoretical claims, methodological design, empirical results and interpretations separately;
- attach a primary-source DOI/URL and an exact evidence locator (page, section, table, figure, dataset or code version);
- distinguish evidence quoted or reported by the source from our editorial interpretation;
- attach data/software/method/runtime fields only where the source actually supplies those artefacts;
- keep a claim-level provenance trail and do not infer experimental execution from a proposed method;
- inspect the exact Knowledge Loom Data Type Registry (DTR) schema before generating final JSON-LD.

The `dtreg` tooling documents a schema-first workflow: load an ePIC datatype or ORKG template, inspect available fields, instantiate only supported values and serialize to JSON-LD. It is not a generic promise that an arbitrary JSON-LD document can be posted. See the [dtreg project](https://gitlab.com/TIBHannover/lki/knowledge-loom/dtreg-r) and [package documentation](https://cran.r-project.org/web/packages/dtreg/readme/README.html).

**Current blocker:** no target DTR template / identifier has been confirmed for the exact DIO/ODI claim type. The internal evidence matrix can be prepared, but final Knowledge Loom records must wait for that schema and the primary-source evidence review.

### KGI4NFDI — whole-knowledge-graph registry record

KGI collects metadata about knowledge graphs used and/or maintained within an NFDI consortium. Its contribution flow starts with a GitHub template issue; the metadata is checked and then ingested into the registry. The current [repository](https://github.com/KGI4NFDI/kgi4nfdi_registry_data) contains the YAML template and example fields for title, alternative labels, description, creators, publishers, contributors, contact points, licenses, software, subject areas, funding organisations, website, SPARQL endpoint, ontologies and data dumps.

Preparation:
- select one clearly delimited graph/service as the record's subject; do not use the ORKG subgraph and vocabulary service interchangeably;
- draft values only from verified metadata and carry unknowns as unresolved fields until evidence exists;
- preserve exact field names and controlled identifiers from the latest contribution template;
- identify a real SPARQL endpoint and a public data dump/landing page before proposing these fields;
- confirm the eligibility condition: the graph must be used or maintained within an NFDI consortium.

**Current blocker:** no NFDI consortium use/maintenance relationship has been established in the available project facts. The TIB Terminology Service's NFDIxCS collection assignment is not, by itself, proof that the graph is used or maintained by an NFDI consortium. Do not file a contribution issue until eligibility and the graph/endpoint boundary are confirmed.

Official guidance: [KGI Registry contribution page](https://kgi.services.base4nfdi.de/contribute/) and [KGI4NFDI project page](https://base4nfdi.geo.tu-dresden.de/projects/kgi4nfdi).

### RESODATE / NFDI4ING Data Search Index — harvest a citable package

The Data Search Index is a search interface over metadata harvested from distributed repositories; its current documentation lists DSpace, CKAN, OAI-PMH and sitemaps as harvesting options. It is not documented as an endpoint for arbitrary RDF graph writes.

Preparation:
- publish the final export as a versioned, citable dataset in a repository with durable landing page and download URLs;
- expose a metadata-rich landing page, ideally with Schema.org `Dataset` / DCAT-style JSON-LD, including creator, licence, version, date, subject, identifiers and downloadable distributions;
- add the landing page to the site's XML sitemap, or use a repository source known to be supported by RESODATE;
- keep TriG and N-Quads as downloadable files; don't assume the search index will parse and index graph triples;
- ask NFDI4ING to confirm the repository/URL is harvested and how the metadata is mapped before claiming index inclusion.

Official documentation: [NFDI4ING Data Search Index](https://nfdi4ing.de/data-search-index/); service URL: https://data.nfdi4ing.de.

## 8. Execution gates

| Phase | Can be prepared without production approval? | Actual write / submission? |
|---|---:|---|
| ORKG note publisher correction, tests and read-only dry-run | Yes | No |
| ORKG note Predicate import and ten note assertions | No | Requires explicit approval for exact batch |
| Final ORKG graph audit and crosswalk validation | Yes, after production result exists | Read-only |
| New RDF export build and validation | Yes, after final audit artifact exists | Produces a local/repository package; no external import |
| Knowledge Loom claim/evidence matrix | Yes | Final DTR records only after schema and evidence review |
| KGI YAML preparation | Yes | Submission only after eligibility and endpoint confirmation |
| RESODATE landing-page and repository metadata preparation | Yes | Harvest request/confirmation only after dataset is published |

External registry ingestion is a separate action from ORKG publication. Approval of the ORKG note batch will not authorize any downstream submission.
