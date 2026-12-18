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

**OR KG OLS identity behavior is now understood and verified.** ORKG's OLS import may leave native `Predicate.uri` null; its external URI is instead represented by an ORKG `SAME_AS` Statement to an `xsd:anyURI` Literal. The publisher was corrected in [PR #155](https://github.com/dan-beranek/api-integr-runner/pull/155), merged as `1c7be5157fed7ff8e94604669fd86e11a3faf892`. Focused tests passed (10 publisher tests, 22 planner tests); the broader validation suite passed 317 tests with one skip.

**Live Predicate identity read-back — run [#50219673357](https://github.com/dan-beranek/api-integr-runner/actions/runs/50219673357):**

- `P232022` exists with label `scope note`; native `Predicate.uri=null` is expected.
- Exact SKOS URI: `http://www.w3.org/2004/02/skos/core#scopeNote`.
- ORKG identity link: Statement `S6843009` → Literal `L4130731`, datatype `xsd:anyURI`.
- `modifiable=true`; no production writes were performed.

**Full authenticated read-only dry-run — run [#50219902230](https://github.com/dan-beranek/api-integr-runner/actions/runs/50219902230), artifact [#17192662788](https://github.com/dan-beranek/api-integr-runner/actions/runs/50219902230/artifacts/17192662788):**

| Item | Verified dry-run result |
|---|---:|
| Canonical note values | 10 (7 `scopeNote`, 3 `historyNote`) |
| Target Resources | 10, all identity-verified |
| `scopeNote` Predicate | Reuse `P232022`; exact external URI identity verified |
| `historyNote` Predicate | Not imported; one OLS import required |
| New note Literals | 10 |
| Reused note Literals | 0 |
| New note Statements | 10 |
| Reused note Statements | 0 |
| Production writes | **false** |

The production batch is therefore bounded to one missing external Predicate import plus ten note Literals and ten note Statements. The OLS import also creates the external-URI identity link for the new Predicate (an ORKG `SAME_AS` Statement and `xsd:anyURI` Literal); those internal OLS side effects are not counted among the ten note Literals/Statements above. The exact IDs will be known only after the write and read-back.

**Historical note:** This dry-run preceded the explicit production approval. The approved batch was subsequently applied and read-back verified in run [#50262359765](https://github.com/dan-beranek/api-integr-runner/actions/runs/50262359765); see Section B.

### B. Production completion — verified

The exact batch was explicitly approved in the conversation and applied by workflow [#50262359765](https://github.com/dan-beranek/api-integr-runner/actions/runs/50262359765). The publisher artifact reports `mode=production_apply`, `production_writes_performed=true` and `verification=VERIFIED`.

- `P232022` — `skos:scopeNote`; existing Predicate reused.
- `P232023` — `skos:historyNote`; imported through OLS and externally identified through ORKG `SAME_AS` → `xsd:anyURI`.
- 10 new `xsd:string` Literals and 10 new Statements; no Literal or Statement reuse.
- Exact note Statement IDs: `S6843068`, `S6843069`, `S6843070`, `S6843071`, `S6843072`, `S6843091`, `S6843092`, `S6843093`, `S6843094`, `S6843095`.
- OLS identity bindings: `S6843009` → `L4130731` for `scopeNote`; `S6843067` → `L4130767` for `historyNote`.

The production publisher performed direct read-back verification. No further ORKG note write is pending.
 
### C. Final ORKG graph audit — first pass verified; DIO-MF coverage extension required

The first post-publication read-only audit is [run #50262990215](https://github.com/dan-beranek/api-integr-runner/actions/runs/50262990215), artifact [#17212450302](https://github.com/dan-beranek/api-integr-runner/actions/runs/50262990215/artifacts/17212450302). It completed successfully with `truncated=false`:

| Audit measure | Result |
|---|---:|
| Seed IDs | 69 |
| Visited Resources | 98 |
| Nodes | 429 |
| ORKG Statements | 632 |
| Unique Statement IDs | 632 |

The artifact directly verifies both external SKOS Predicate URI bindings and all ten note assertions, including exact subject, Predicate, Literal and datatype. Every seed ID is present in the graph snapshot.

The DIO-MF metric graph import is independently documented by [run #49610080408](https://github.com/dan-beranek/api-integr-runner/actions/runs/49610080408), artifact [#16914531618](https://github.com/dan-beranek/api-integr-runner/actions/runs/49610080408/artifacts/16914531618). It records a pinned source commit `4ce97b93df727e95aa44f843b8d4ef18656b2e20`, 12 metric specifications, 12 method resources, 44 directed related-metric assertions and 21 method-usage links.

**Export completeness check:** 149 of the 167 distinct Statement IDs referenced by the DIO-MF import result are present in audit #50262990215. The remaining 18 are metadata Statements attached to pre-existing generic ORKG method Resources. They are outside the current default traversal because those generic method Resources are neither first-party URI nodes nor members of the automatically expanded classes.

To close this gap, the audit seed set is being extended to include:
- the `skos:historyNote` Predicate `P232023` by default;
- all 12 method Resource IDs from the verified DIO-MF import result.

A fresh audit after that seed change must confirm all 167 import-result Statement IDs are represented, retain `truncated=false`, and preserve both SKOS URI identity edges and the ten note assertions. The first audit remains valid for the note-publication read-back, but it is not yet the final complete export snapshot.

## Canonical ORKG export after the final audit

The existing 2026-12-15 package is a useful reproducible starting point. Its primary TriG dataset preserves six named graphs: ORKG assertions, ORKG provenance, identity crosswalk, registry records, DIO-MF identities and export metadata. It also supplies N-Quads, flattened Turtle/N-Triples/JSON-LD, a 40-concept CSV/JSON crosswalk, registry-record metadata, DIO-MF crosswalk, raw source snapshots, validation report, manifest and checksums. The source and delivery requirements for the new snapshot are specified in [ORKG interoperability export v2 — source and delivery contract](orkg-export-contract-v2.md).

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
