# ORKG interoperability export v2 — source and delivery contract

**Status:** prepared specification; export generation is blocked until the ORKG annotation batch is written and read-back verified.  
**Ordering:** ORKG completion → final graph audit → versioned export → target-specific integrations.  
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

## 3. ORKG completion and audit prerequisites

The current read-only dry-run is [workflow run #50219902230](https://github.com/dan-beranek/api-integr-runner/actions/runs/50219902230); its dry-run artifact is [#17192662788](https://github.com/dan-beranek/api-integr-runner/actions/runs/50219902230/artifacts/17192662788). It confirms:

| Item | Result |
|---|---:|
| Canonical note values | 10 (7 `scopeNote`, 3 `historyNote`) |
| Target ORKG Resources | 10, all identity-verified |
| `scopeNote` Predicate | Reuse `P232022`; URI identity verified through `S6843009` → `L4130731` |
| `historyNote` Predicate | Not yet imported; one OLS import required |
| Note Literal creations | 10 |
| Note Statement creations | 10 |
| Literal / Statement reuses | 0 / 0 |
| Production writes in dry-run | **false** |

The OLS import operation also establishes the imported Predicate's external-URI identity through an ORKG `SAME_AS` Statement to an `xsd:anyURI` Literal. The dry-run's `predicate_imports_planned=1` does not count those internal OLS identity objects as separate note Literals/Statements. The production plan therefore includes: one external Predicate import, its ORKG-managed URI identity binding, ten note Literals and ten note Statements. The exact final IDs are not known until the write and read-back occur.

**No write has been authorized by this dry-run.** The current artifact is preparation evidence only. A fresh dry-run is mandatory immediately before any approved production batch. The user must explicitly approve that exact batch; the approval must not be inferred from this document or a successful CI run.

The graph audit now includes `P232022` among its default seeds so the ORKG-managed external URI identity Statement is retained in the final snapshot. Its manual-dispatch input `additional_seed_ids` accepts up to twenty additional ORKG Resource/Predicate IDs. Once the history-note Predicate ID is known, it must be passed there as an additional seed, alongside any other new Predicate whose identity edge must appear in the export.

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
