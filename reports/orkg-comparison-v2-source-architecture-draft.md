# ORKG Comparison v2 — Source and Contribution Architecture

**Status:** implementation and publication complete; v2 snapshot `R2005150` is published with DOI `10.48366/R2005150`  
**Comparison lineage:** mutable head `R2004571`; published v1 snapshot `R2005107`, DOI `10.48366/R2005107`  
**Purpose:** specify the minimum graph objects needed for a traceable five-profile, 15-dimension v2 without mutating v1.

## 1. Versioning boundary

- Keep Comparison head `R2004571` as the working object.
- Preserve published v1 `R2005107` and DOI `10.48366/R2005107` unchanged.
- V2 was created by updating the mutable head only after the source Papers, profile Contributions, 15 predicates and 75 cells passed read-only release checks.
- The head was published through `POST /api/comparisons/R2004571/publish` with `assign_doi=true`; ORKG created snapshot `R2005150`.
- The response returned published-version ID `R2005150` and DOI `10.48366/R2005150`; both passed direct GET verification.
- The pre-write audit established the baseline head shape: 10 dimensions, 3 profile sources and 30 populated cells. Batch D then changed only mutable head `R2004571`; published v1 snapshot `R2005107` remained unchanged and was verified before and after the update.

## 2. Five comparison columns: executed profile anchors

The published Comparison's `sources` contain exactly five v2-specific Contributions, in the order shown below. None of the three existing v1 Contributions was edited or reused in a way that changes its published meaning.

| Order | Profile | Canonical concept node | Source Paper | Published Contribution | Evidence qualification |
|---:|---|---|---|---|
| 1 | SEO | `R2004566` — Search Engine Optimization (SEO) | Existing Paper `R2000437`, DIO Conceptual Framework | Contribution `R2005145`. Retains the original source-scoped SEO characterization and qualifies it with independent SEO literature. | Veglis & Giomelakis is a two-page editorial baseline; Alcaraz-Martínez covers academic SEO only; Zurmühlen & Weber is a bounded bibliometric map. Do not treat any single source as a universal SEO definition. |
| 2 | GEO | `R2004579` — Generative Engine Optimization (GEO) | Paper `R2005120` — Aggarwal et al. (KDD 2024) | Contribution `R2005146`, anchored in the foundational GEO study. The KDD DOI and arXiv preprint DOI are registered on one Paper. | GEO-bench and foundational experiments are conditional on their source/context setup; use later work to separate retrieval, citation, absorption and downstream outcomes. |
| 3 | Answer Engine Optimization (AEO) | `R2004580` — Answer Engine Optimization (AEO) | Paper `R2005129` — Watanabe & Nakayashiki (2026) | Contribution `R2005147`, anchored in the field study and explicitly scoped to its operational definition and study design. | Single-domain natural experiment, bundled intervention, ChatGPT-dominant and suggestive—not conclusive—treatment evidence. Do not turn it into a universal AEO standard. |
| 4 | AIO* | `R2004567` — AI Optimization (AIO) | Existing Paper `R2000437`, DIO Conceptual Framework | Contribution `R2005148`. Preserves AIO as a source-scoped term used in Chapter 2 and an editorial umbrella for related AI-mediated visibility practices, not a standardized peer category or synonym for GEO/AEO. | This is an authorial terminology profile, not an independent definition of a universally accepted AIO field. |
| 5 | DIO | `R2000483` — Digital Identity Optimization | Existing Paper `R2000437`, DIO Conceptual Framework | Contribution `R2005149`. Extends the conceptual baseline with MVDIO, Crisis, Reconstruction Failure Modes, Reference Model and DIO-MF as cited supporting sources. | Authorial sources define what DIO proposes; they do not independently validate DIO effectiveness. DIO-MF contributes the methodological orientation only, not a metric-by-metric comparison. |

The five published Contributions use the same 15 dimensions. Their descriptions and cell literals identify where a profile is source-scoped, where a cell is a synthesis, and where a property is not specified in the selected evidence.

The detailed, machine-readable metadata manifest is maintained at `data/orkg-comparison-v2-source-paper-payloads-draft.json` (13 Paper payloads, 16 DOI identifiers). It separates the ORKG API payload from metadata provenance and source-evidence qualifications. Validation is local-only and performs no ORKG calls or writes.

### 2.1 Read-only profile-concept preflight

All five profile concepts already exist and are typed as ORKG Concept (`C139003`); no new concept nodes are required:

| Profile | Existing concept resource |
|---|---|
| SEO | [R2004566](https://orkg.org/resource/R2004566) |
| GEO | [R2004579](https://orkg.org/resource/R2004579) |
| AEO | [R2004580](https://orkg.org/resource/R2004580) |
| AIO* | [R2004567](https://orkg.org/resource/R2004567) |
| DIO | [R2000483](https://orkg.org/resource/R2000483), URI `https://vocab.danielberanek.cz/dio-odi/#DIO` |

Read-only preflight: [#50895137973](https://github.com/dan-beranek/api-integr-runner/actions/runs/50895137973). All five exact-label lookups resolved to one Concept resource each; no writes were performed.

## 3. External supporting Papers to register

The latest read-only inventory found no ORKG Paper by DOI or exact title for the following 13 independent works (16 identifier records). They are supporting literature; they are **not** 13 additional comparison columns.

| # | Scholarly work | Primary identifier for ORKG | Additional identifier / note | Main role |
|---:|---|---|---|---|
| 1 | Veglis & Giomelakis (2020), *Search Engine Optimization* | `10.3390/fi12010006` | *Future Internet*, 12(1), 6; editorial | Conventional SEO baseline |
| 2 | Alcaraz-Martínez (2024), *Identification of Positioning Factors in Academic SEO (ASEO) through a Scoping Review* | `10.1344/bid2024.53.02` | *BiD*, 53; SALSA scoping review | Academic SEO subdomain and factor scope |
| 3 | Aggarwal et al. (2024), *GEO: Generative Engine Optimization* | `10.1145/3637528.3671900` | Also `10.48550/arXiv.2311.09735`; one work, one Paper | Foundational GEO framework and experiments |
| 4 | Zurmühlen & Weber (2026), *Positioning SEO in the Research Field of AI in Web Search* | `10.3390/fi18110610` | *Future Internet*, 18(11), 610 | Research-field map and terminology caveat |
| 5 | Zhang, He & Yao (2026), *From Citation Selection to Citation Absorption* | `10.48550/arXiv.2604.25707` | Authors on arXiv v2: Zhang Kai, He Xinyue, Yao Jingang | Citation versus answer-level absorption |
| 6 | Schulte, Bleeker & Kaufmann (2026), *Don't Measure Once* | `10.48550/arXiv.2604.07585` | Authors: Julius Schulte, Malte Bleeker, Philipp Kaufmann | Repeated measurements, run and time variability |
| 7 | Watanabe & Nakayashiki (2026), *Disentangling Answer Engine Optimization from Platform Growth* | `10.48550/arXiv.2606.04362` | Authors: Keisuke Watanabe, Kazuki Nakayashiki | AEO field study and measurement design |
| 8 | Martinez (2026), *Optimizing Visibility in Generative Engines: A Critical Survey of GEO (2023–2026)* | `10.48550/arXiv.2607.14035` | Author: Olivier Martinez | Multistage visibility model and evidence limits |
| 9 | Vishwakarma, Kumar & Jamidar (2026), *What Gets Cited: Competitive GEO in AI Answer Engines* | `10.1145/3805712.3808445` | Earlier preprint DOI `10.48550/arXiv.2605.25517`; one Paper with both identifiers | Competitive citation-selection testbed |
| 10 | Moslemi, Mousavi, Behkamal & Milani (2026), *Heterogeneity in Entity Matching: A Survey and Experimental Analysis* | `10.1016/j.datak.2026.102575` | *Data & Knowledge Engineering*, 164, 102575 | Entity-matching problem domain and heterogeneity |
| 11 | Li et al. (2023), *Entity Alignment for Temporal Knowledge Graphs via Adaptive Graph Networks* | `10.1016/j.knosys.2023.110631` | *Knowledge-Based Systems*, 274, 110631 | Temporal entity alignment context |
| 12 | Noy et al. (2019), *Industry-Scale Knowledge Graphs: Lessons and Challenges* | `10.1145/3329781.3332266` | *Queue*, 17(2), 48–75 | Enterprise knowledge-graph integration context |
| 13 | Leung et al. (2026), *Classifying and Addressing the Diversity of Errors in Retrieval-Augmented Generation Systems* | `10.18653/v1/2026.eacl-long.147` | Earlier preprint `10.48550/arXiv.2510.13975`; one work, one Paper | RAG pipeline-stage taxonomy, not an identity-failure taxonomy |

### Paper creation rules

1. One ORKG Paper per scholarly work; never create a second Paper for an arXiv version when the conference/journal version is another manifestation of the same work.
2. Keep multiple DOI identifiers on the same Paper when the inventory confirms version/publication lineage (Aggarwal; Vishwakarma; Leung).
3. Use the published venue DOI as the primary identifier where available; retain the earlier preprint DOI as an additional identifier.
4. Before each POST, GET-check every candidate DOI and exact title again. If a matching Paper has appeared, reuse it and reconcile identifiers rather than creating a duplicate.
5. Populate authors, venue, dates, publication information, research fields and DOI identifiers from the authoritative publisher/venue record or arXiv metadata. Do not infer missing author or issue metadata from an aggregator.
6. Include only works actually cited by the final cells or the Comparison description. If an item does not support a final claim, drop it from both the Paper-create plan and reference list.

## 4. Existing DIO/ODI sources and artifacts to reuse

No new DIO/ODI Paper or resource should be created for this comparison.

| Existing ORKG object | Intended role in v2 |
|---|---|
| Paper `R2000437` — DIO Conceptual Framework | SEO, AIO* and DIO Contribution anchors; original Chapter 2 source |
| Paper `R2000463` — Crisis of Entity Resolution | Identity reconstruction problem, Identity Collapse and temporal/semantic issues |
| Paper `R2000482` — Minimum Viable DIO | Referential continuity, reconstruction mechanism/problem/intervention distinctions, identity-preserving constraints |
| Paper `R2000524` — Reconstruction Failure Modes Taxonomic Note | Current non-exclusive 1→4→8 failure taxonomy |
| Paper `R2003153` — DIO Measurement Methodology | DIO's general measurement orientation for dimension 15; Concept DOI plus v0.1.0 and v0.1.1 Version DOIs are now registered |
| Dataset `R2000442` — Manifest | Foundational DIO/ODI terminology and provenance |
| Resource `R2001013` — DIO/ODI Reference Model Concept | Canonical machine-readable vocabulary and semantic relations |
| Resource `R2001055` — Reference Model v0.9.0 | Versioned machine-readable reference artifact |

The Agentic Commit-Boundary Paper `R2001008` remains optional application context, not a core SEO/GEO/AEO/AIO/DIO profile.

## 5. Comparison reference strategy

- The Comparison `references` list should contain DOI URLs for the independent works actually used, plus the relevant DIO/ODI source DOIs and canonical Reference Vocabulary URI.
- Each comparison cell must retain a short author–year citation, exact section/page/figure/table locator where available, and evidence status (P/E/S/I/NS).
- The five Contribution descriptions should explain their source boundaries. The cell values carry the multi-source claim-level evidence; the Comparison reference list carries the complete bibliography.
- The `sources` array remains exactly the five profile Contributions. Supporting Papers must not silently become extra table columns.
- DIO/ODI source citations must distinguish primary authorial statements from independent technical context; no authorial source is to be presented as external validation.

### 6.1 Read-only predicate preflight

At the pre-write inspection, the mutable Comparison head exposed ten existing dimension predicates (IDs listed in §6). The expanded read-only search found no exact label matches and no semantically equivalent candidates for four of the five proposed additions.

The only review candidate was ORKG predicate `P197089 — failure mode`, returned for the generic search term “failure mode” against dimension 14. It is not equivalent to `Reconstruction-failure coverage and diagnosis`: the latter is a comparison dimension about the extent and diagnostic capability of each approach, not simply a binary or categorical failure-mode property. Do not reuse P197089 as the table dimension without an explicit semantic argument.

The preflight query for “mechanism” and “pathway” also returned generic unrelated predicates (e.g. biological/attention mechanisms and biochemical pathways); these are false positives, not equivalent concepts. The queries for entity resolution/reference integrity, temporal/relational/contextual continuity, and measurement approach/evidence maturity returned no relevant predicate candidates.

**Executed decision:** five comparison-specific predicates were created and read back as `P234005`–`P234009`. The generic predicate `P197089 — failure mode` and the other partially similar candidates were rejected as non-equivalent. The final fixed-predicate check uses canonical IDs `P14` and `P15001`; `P14` has homonymous labels in ORKG, so global label uniqueness is not assumed.

The pre-write predicate preflight was read-only. The subsequent controlled execution created the five approved predicates `P234005`–`P234009`; the full read-back is recorded in the execution result manifest.

### 6.1.1 Predicate semantics and value boundaries

The five candidate Property definitions and draft request bodies are recorded in `data/orkg-comparison-v2-predicate-definitions-draft.json`. These definitions are intentionally comparison-scoped and use literal-string values. They clarify several distinctions that must survive into the graph:

- Visibility pathway / mechanism (11) describes the route or process that leads to an outcome; P233015 describes where visibility manifests.
- Entity resolution and reference integrity (12) addresses identity assignment and referential preservation; citation or retrieval alone is not evidence of entity resolution.
- Temporal, relational and contextual continuity (13) distinguishes identity/state continuity from ordinary temporal variability in visibility measurements.
- Reconstruction-failure coverage and diagnosis (14) describes the coverage and diagnostic scope of an approach. P197089 (`failure mode`) is not equivalent and remains rejected.
- Measurement approach and evidence maturity (15) describes object of observation, unit of analysis, evidence-generation design and maturity; P233018 describes measurability/observable traces.

The executed Property requests used the ORKG-supported basic payload fields `label` and `extraction_method: MANUAL`. The richer semantic definitions and value guidance remain in the versioned project manifest because the predicate creation endpoint accepts only the basic property metadata used here. Every created predicate passed an exact-ID read-back.

## 6. Predicate and contents plan

The 10 v1 dimensions reuse the selected predicate IDs already verified in the head:

`P233014`, `P233015`, `P228003`, `P33`, `P233016`, `P233017`, `P233018`, `P233019`, `P233020`, `P233021`.

The five v2 additions passed final exact-label and semantic-candidate checks before creation. Their verified IDs are:

1. Visibility pathway / mechanism — `P234005`
2. Entity resolution and reference integrity — `P234006`
3. Temporal, relational and contextual continuity — `P234007`
4. Reconstruction-failure coverage and diagnosis — `P234008`
5. Measurement approach and evidence maturity — `P234009`

The IDs and labels are stored in the execution result manifest and were used in the published 15-path table.

The final table shape must be exactly 15 selected paths × 5 profile sources = 75 cells. Every cell must have either a supported statement with a source locator/evidence class, or an explicit NS/interpretation status; blank cells are not acceptable.

### 6.2 Draft Contribution contents and validation

The source values for the five v2-specific profile Contributions are stored in `data/orkg-comparison-v2-contribution-contents-draft.json`. It contains 75 non-empty cell entries across five profiles and 15 dimensions and the five verified Concept IDs. The first ten dimensions use the original predicate IDs; the five additional dimensions map to the created IDs `P234005`–`P234009`.

The source-content register remains an evidence/design artifact rather than the runtime write queue. It contains five profiles × 15 dimensions = 75 populated cells, no empty values and no missing source-locator records. **All 75 cell locators are verified against full text.** At execution, the deterministic builder resolved all five predicates, the GEO/AEO Paper anchors and the fixed predicate IDs, then generated five complete Contribution payloads.

- **15 GEO cells:** full-text locators from Aggarwal et al., Martinez, Schulte et al. and Zhang et al. (`VERIFIED_FULL_TEXT_LOCATORS`).
- **15 AEO cells:** full-text locators from Watanabe & Nakayashiki (`VERIFIED_FULL_TEXT_PAGES`).
- **5 new SEO cells:** full-text locators from Veglis & Giomelakis, Alcaraz-Martínez and Zurmühlen & Weber (`VERIFIED_FULL_TEXT_LOCATORS`).
- **5 new AIO* cells:** full-text evidence from selected GEO/AEO literature; explicitly a source-scoped editorial synthesis, not a canonical AIO process model (`VERIFIED_FULL_TEXT_LOCATORS`).
- **5 new DIO cells:** full-text locators from MVDIO, the Reconstruction Failure Modes Taxonomic Note and DIO-MF v0.1.1 (`VERIFIED_FULL_TEXT_PAGES`).
- **30 inherited SEO/AIO*/DIO cells:** the ten original dimensions in each of these profiles have now been checked against the exact DIO Conceptual Framework v1.1.0 PDF (`VERIFIED_FULL_TEXT_PAGES`). The confirmed locators are: §§2.1–2.2.1, printed pp. 4–5 for primary object; §2.1, printed pp. 4–5 for visibility locus and objective; §§2.1, 2.2.4 and 2.2.6, printed pp. 4–7 for approach; §2.2.1 p. 5 for object boundedness; §2.2.2 p. 5 for transparency; §2.2.3 p. 6 for measurability; §2.2.4 p. 6 for intervention scope; §2.2.5 pp. 6–7 for correction/reversibility; and §2.2.6 p. 7 for skill requirements.

**Exact source identity is confirmed:** the PDF stored in the user's private `workspace-notes` hand-off folder is 101,233 bytes and 19 physical pages. Its SHA-256 is `30fa6be35226892357a10d89ea716c38c11812b70119285f5d8665b3d8374381`; its MD5 is `129d7412a340c2bc14a1ad2959f2f738`, matching the Zenodo v1.1.0 file checksum for record 23305929. The complete page-labelled extraction is preserved privately at [`workspace-notes/HAND-OFF/DIO-Conceptual-Framework-v1.1.0-page-audit.md`](https://github.com/dan-beranek/workspace-notes/blob/main/HAND-OFF/DIO-Conceptual-Framework-v1.1.0-page-audit.md). The evidence-register check confirms: 5 profiles; 15 dimensions each; 75 populated cells; 0 empty values; 0 missing locator records; 75 full-text verified cells; 0 provisional inherited locators. The public ORKG writes and their read-back are recorded separately in the execution result manifest.

The GEO profile Contribution `R2005146` is anchored to Paper `R2005120` (Aggarwal et al., KDD 2024); the AEO profile Contribution `R2005147` is anchored to Paper `R2005129` (Watanabe & Nakayashiki, 2026). SEO, AIO* and DIO Contributions reuse the existing DIO Conceptual Framework Paper `R2000437`.

### 6.3 Offline Contribution payload plan

The deterministic builder is `scripts/orkg_comparison_v2_build_contribution_payloads.py`; its draft output is `data/orkg-comparison-v2-contribution-payloads-draft.json`. The workflow [#50902564014](https://github.com/dan-beranek/api-integr-runner/actions/runs/50902564014) successfully built and rechecked the output without network access or ORKG writes.

The plan contains **exactly five profile Contributions**, not one Contribution per source Paper:

- SEO, AIO* and DIO use the existing DIO Conceptual Framework Paper `R2000437` as their profile anchor.
- GEO uses Paper `R2005120` for `geo_foundational_kdd_2024` (Aggarwal et al., KDD 2024).
- AEO uses Paper `R2005129` for `aeo_field_study` (Watanabe & Nakayashiki, 2026).

Each profile plan contains 16 literal records (one description plus 15 dimension values) and 17 planned statements (description, link to the canonical concept, and 15 dimension values). That yields 75 dimension-value statements across the five Contributions. The 13 external scholarly Papers in the source manifest (16 DOI/version identifiers, with same-work versions kept together) are bibliographic sources and evidence anchors; non-profile supporting Papers do **not** receive their own Contributions or Comparison columns.

Historical note on the initial draft state: all five request bodies were withheld (`payload: null`; `PAYLOADS_READY=false`) until predicate and anchor IDs were resolved. That state was cleared during execution. The final run created and verified all five profile Contributions: SEO `R2005145`, GEO `R2005146`, AEO `R2005147`, AIO* `R2005148` and DIO `R2005149`. Each has 17 statements and 16 literals; all 75 dimension values were read back.

The existing Contribution-content validator was updated to require verified full-text source-locator records and passed in workflow [#50902636073](https://github.com/dan-beranek/api-integr-runner/actions/runs/50902636073). This validates draft structure only; it does not authorize or perform public graph writes.

## 7. Public write boundary

The detailed sequence, prerequisites, stop conditions and read-back checks are recorded in the [controlled execution plan](https://github.com/dan-beranek/api-integr-runner/blob/main/reports/orkg-comparison-v2-controlled-execution-plan.md).

The approved execution was completed in controlled batches A–E. Thirteen source Papers (16 DOI/version identifiers), five new predicates and five profile Contributions were created and read back. Mutable head `R2004571` now holds the five-profile, 15-dimension Comparison; it was published as snapshot `R2005150` with DOI `10.48366/R2005150`.

**Final published state:** [Comparison v2 snapshot `R2005150`](https://orkg.org/resource/R2005150) · [DOI `10.48366/R2005150`](https://doi.org/10.48366/R2005150).

The lineage contains two published snapshots: v2 `R2005150` and v1 `R2005107`. The v1 DOI `10.48366/R2005107` and all 30 of its original cells were re-verified unchanged after the v2 publication. The final v2 snapshot has 15 dimensions, 75 populated cells and no empty values. The machine-readable execution record is `data/orkg-comparison-v2-execution-results.json`; the completed batch sequence and workflow links are recorded in `reports/orkg-comparison-v2-controlled-execution-plan.md`.
