# DIO/ODI ORKG completion and downstream interoperability roadmap

**Sequence:** finish the ORKG graph first; export and downstream ingestion follow only after complete production read-back verification.

**Status date:** 2026-12-18.

## Governing order

1. Complete the canonical DIO/ODI annotations in ORKG.
2. Run a fresh bounded, read-only audit of the final ORKG subgraph and verify every target Statement, Literal, Predicate identity and Resource mapping.
3. Build a new versioned RDF export from that final audited graph and the current canonical DIO/ODI sources.
4. Validate the export independently and publish/host the immutable package.
5. Prepare and execute downstream integrations individually, after checking each target's actual admission criteria and ingestion interface.

The 2026-12-15 export package version 1.0.0 is a historical baseline, not the final handoff package. Its manifest records vocabulary 0.2.2 and mapping registry 0.4.2, while the current canonical sources have moved on. Do not edit that old snapshot in place or treat it as current. Build a new versioned snapshot after the ORKG write is complete.

## Work that can proceed without production approval

### A. Finish the SKOS scope/history publication code path

**Live inspection result — 2026-12-18, workflow run [#50219673357](https://github.com/dan-beranek/api-integr-runner/actions/runs/50219673357):**

- Predicate `P232022` exists with label `scope note`; its native `Predicate.uri` is null, which is expected for ORKG's OLS import representation.
- Exact external URI identity is verified through Statement `S6843009` and Literal `L4130731`: `http://www.w3.org/2004/02/skos/core#scopeNote` with datatype `xsd:anyURI`.
- Predicate is marked `modifiable: true`.
- The inspection was read-only; `production_writes_performed=false`.

This confirms that `P232022` does not need a URI-field repair. The remaining uncertainty is whether the entire ten-note publication plan reuses this Predicate and whether the history-note Predicate already exists. The push-triggered dry-run job is being added to answer that without production writes.

- Correct ORKG OLS Predicate identity verification to follow the backend's native representation: an ORKG `SAME_AS` Statement to an `xsd:anyURI` Literal may be the authoritative external-URI link even when `Predicate.uri` is null.
- Extend read-only inspection to show Predicate metadata and all external URI links.
- Add unit tests for the exact `SAME_AS` graph pattern, datatype verification, ID/label checks, duplicate/missing links, and the no-write inspection mode.
- Automatically run a read-only inspection of the already encountered `P232022` after the code change reaches `main`. This inspection must not combine with apply or approval inputs.
- Run the publisher in authenticated dry-run mode after the correction. Expected scope remains exactly two SKOS properties and ten canonical note values; the dry-run artifact must reveal whether the existing scope-note Predicate is reusable and whether history-note still needs importing. Do not assume the number of Predicate imports before that result is read.
- Review exact target Resources and any pre-existing Literal/Statement matches. The publisher must stop on conflicting or ambiguous graph state and must never retry a possibly successful write blindly.

### B. Production completion gate

The production operation is separate from the code change and is not authorized by a successful CI run, a dry-run, or a request to continue planning.

Before any production apply, the actual read-only artifact must confirm:

- the two exact SKOS URI bindings and Predicate IDs;
- the ten reviewed target Resources;
- the ten canonical note values and their property assignments;
- the number of missing Literal and Statement records;
- absence of conflicting or duplicate graph assertions.

Only then request explicit approval for that precise batch. The eventual apply must preserve existing IDs, create only the verified missing entities, perform no automatic retries, and finish with direct read-back verification of every written or reused target. If a write is interrupted, inspect the graph before resuming.

### C. Final ORKG graph audit

After the approved note batch is complete:

- run the bounded ORKG DIO/ODI graph audit from `.github/workflows/orkg-dio-graph-audit.yml`;
- require `truncated=false`;
- compare source Resource IDs, Predicate IDs, Statement IDs and Literal IDs against the canonical mappings and publication result;
- verify all 40 canonical concept identities, their current definitions and alternative labels, the 47 normalized relation edges, the 7 scope notes and 3 history notes;
- retain source Statement identity even when RDF graph set semantics collapse duplicate direct triples;
- retain diagnostic findings as explicit audit entries; do not silently delete or normalize ORKG duplicates.

No downstream import is started while this gate remains open.

## Canonical ORKG export after the final audit

The existing 2026-12-15 package is a useful reproducible starting point. Its primary TriG dataset preserves six named graphs: ORKG assertions, ORKG provenance, identity crosswalk, registry records, DIO-MF identities and export metadata. It also supplies N-Quads, flattened Turtle/N-Triples/JSON-LD, a 40-concept CSV/JSON crosswalk, registry-record metadata, DIO-MF crosswalk, raw source snapshots, validation report, manifest and checksums.

The new export should preserve that useful shape while making it source-driven and current:

### Authoritative inputs

- fresh, non-truncated ORKG audit result produced only after the final production read-back;
- canonical SKOS Turtle at the exact current Reference Model commit;
- canonical concept-to-ORKG mapping registry at its exact current commit/version;
- current external registry metadata and whole-vocabulary record list;
- DIO-MF canonical source commit and verified ORKG import result;
- the final SKOS scope/history Predicate IDs, Statements and Literal IDs from ORKG.

Every input is pinned by commit, version, run ID and/or content hash. No inferred ID or stale mapping may enter the package.

### Required deliverables

- primary TriG named-graph dataset and equivalent N-Quads;
- convenience Turtle, N-Triples and JSON-LD serializations (explicitly marked as flattened union views if graph context is lost);
- machine-readable identity crosswalk in CSV and JSON;
- DIO-MF crosswalk and registry/catalogue record inventory;
- exact source input snapshots and generator source;
- README explaining identity semantics, graph layout, scope and limitations;
- export manifest with source versions, run IDs, generation time and SHA-256 hashes;
- validation report covering parse/round-trip, counts, graph separation, URI bindings, statement provenance and absence of traversal truncation.

The ORKG `SAME_AS` predicate-to-URI Literal binding must be preserved as an ORKG assertion and explained as ORKG external identifier metadata. Do not retype it as OWL identity or property equivalence. Continue to separate canonical DIO/ODI SKOS concepts from the DIO-MF application vocabulary. Preserve the two previously observed ABI status Statement IDs if they remain present; do not destructively deduplicate.

### Export validation gate

The package is ready only when:

- all RDF serializations parse back successfully;
- the TriG dataset contains the expected named graphs;
- all source Statement IDs have a provenance representation and raw payload;
- the direct assertion graph and reified provenance counts reconcile;
- the 40 concept crosswalk rows resolve to their exact current ORKG identities;
- all note predicates resolve through exact external URI identity, including OLS `SAME_AS` bindings where applicable;
- the 12 metric specifications, 12 methods, and their verified edge counts match the pinned DIO-MF source;
- all checksums match and the audit is non-truncated.

## Downstream targets — only after the ORKG/export gates

### 1. TIB Knowledge Loom

**Fit:** curated research statements and their supporting evidence, not a bulk copy of the ORKG concept graph.

Knowledge Loom is designed around structured, analysis-ready scientific knowledge and evidence. A suitable DIO/ODI contribution would be a small set of explicitly scoped statements, each tied to primary literature, data, code or a reproducible analysis. Where the record describes an analysis, assess the dtreg JSON-LD schemas for method/software/runtime, input data and result/output structures.

Preparation that can happen in advance:

- shortlist candidate DIO/ODI claims from already published work;
- create a claim-to-source/evidence matrix with exact citations and evidence locations;
- distinguish theoretical definitions, methodological proposals, empirical findings and interpretations;
- identify any real reusable data/code/analysis packages that support each claim;
- draft dtreg-compatible record candidates only for claims with adequate provenance.

Do not invent empirical evidence, datasets, code, software execution details, or results. A concept definition by itself is not an analysis record. Actual submission remains a separate decision and may require review of the target's current record schema and curator guidance.

Official background: [TIB Knowledge Loom](https://www.tib.eu/en/), and its launch description at [TIB / IDW](https://idw-online.de/).

### 2. KGI4NFDI Knowledge Graph Registry

**Fit:** a registry record about a whole knowledge graph, not individual DIO/ODI concepts.

The current KGI Registry Data contribution template asks for whole-graph metadata such as title, alternative labels, description, creators/publishers/contributors, contact points, licenses, software, subject areas, funding organisations, website, SPARQL endpoint, ontologies and data dumps. The documented workflow starts with the repository's contribution issue; metadata is checked and then ingested into its registry triplestore.

Before preparing a submission, resolve two blockers:

- **Eligibility:** the registry describes knowledge graphs used or maintained within an NFDI consortium. No consortium affiliation is assumed here.
- **Object and access route:** decide whether the submission would describe a separately published DIO/ODI KG, a vocabulary service, or another clearly delimited graph. An ORKG subgraph export alone does not establish that DIO/ODI operates its own SPARQL endpoint.

Preparation:

- map only verified facts into the current YAML contribution template;
- identify unknown/conditional fields explicitly rather than filling them with guesses;
- decide which canonical endpoint and public data dump the record would describe;
- check the latest eligibility and submission guidance before filing an issue.

Official references: [KGI Registry Data repository](https://github.com/KGI4NFDI/kgi4nfdi_registry_data) and [contribution workflow](https://github.com/KGI4NFDI/kgi4nfdi_registry_data/issues/new?template=data-contribution.md).

### 3. RESODATE / NFDI4ING Data Search Index

**Fit:** findability of a published data package through a supported metadata harvesting route, not direct insertion of a graph into the search index.

The NFDI4ING Data Search Index is documented as a search layer over RESODATE. Its documented harvesting options include DSpace, CKAN, OAI-PMH and sitemaps; its public search API is for discovery. The preferred preparation is therefore to publish the final, versioned export as a citable/openly accessible dataset or repository record, with a durable landing page and downloadable distributions.

Preparation:

- identify the best repository record for the final export package;
- expose a stable landing page, direct dump/download URLs and descriptive machine-readable metadata;
- make the landing page discoverable through a sitemap, or use a repository source/harvester explicitly supported by RESODATE;
- ask NFDI4ING to confirm that the selected repository/source is actually harvested and what metadata profile is mapped;
- test whether TriG/N-Quads are retained as file distributions even if the search index only indexes their descriptive metadata.

Do not assume the search index accepts arbitrary RDF bulk uploads or that any public URL is automatically harvested.

Official reference: [NFDI4ING Data Search Index](https://nfdi4ing.de/).

## Strict sequencing / release policy

- ORKG code corrections, tests, dry-run planning and read-only audits can be prepared without production approval.
- The ORKG note batch itself remains blocked until explicit approval for the exact action.
- The fresh export is blocked until ORKG writes and direct read-back have succeeded.
- Knowledge Loom, KGI4NFDI and RESODATE submissions are blocked until the fresh export is validated and each target's fit and entry route are confirmed.
- External submissions are separate operations. Approval for ORKG does not authorize them.
