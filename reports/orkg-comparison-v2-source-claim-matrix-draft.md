# ORKG Comparison v2 — Source-to-Claim Matrix

**Status:** published v2; editorial source-to-claim register retained as a versioned working document. All 75 comparison-cell locators were verified against source text.  
**Scope:** source evidence and claim-level provenance for the published Comparison v2. The public Comparison v2 snapshot is `R2005150`, DOI `10.48366/R2005150`; its mutable lineage head is `R2004571`. The published v1 snapshot `R2005107`, DOI `10.48366/R2005107`, remains unchanged. The separate DIO-MF source Paper `R2003153` retains its reconciled DOI identifiers.

## 1. Release objective

Prepare a materially expanded v2 of the published ORKG Comparison:

- Current Comparison: [R2004571](https://orkg.org/resource/R2004571)
- Current published version: [R2005150](https://orkg.org/resource/R2005150)
- Current version DOI: [10.48366/R2005150](https://doi.org/10.48366/R2005150)
- Previous published v1 snapshot: [R2005107](https://orkg.org/resource/R2005107), DOI [10.48366/R2005107](https://doi.org/10.48366/R2005107).

The v2 should retain the original discovery objective—being relevant to searches such as **SEO vs GEO vs AIO**—while improving source coverage, analytical granularity, and claim-level provenance. It must not be a cosmetic retitling.

**Published title:** *SEO vs. GEO vs. AIO: Where DIO Fits*

**Suggested search snippet (short description):**  
A multi-source comparison of SEO, GEO, AEO, AIO and DIO across visibility, entity resolution, reconstruction and measurement.

The ORKG publish workflow exposes a Comparison title/subject and a long description. It does not expose a separately verified `meta_title` or `meta_description` field. Therefore treat the short text as an editorial snippet candidate, not as a guaranteed independently configurable SEO field. Keep the source citation out of the public-facing title; retain it in the long description, profile provenance and references.

The title is intentionally search-oriented. It does not imply that all listed concepts are mutually exclusive or belong to one taxonomy level.

## 1.1 Published ORKG metadata

**Comparison title / H1:**  
`SEO vs. GEO vs. AIO: Where DIO Fits`

**Suggested search snippet (short description):**  
`A multi-source comparison of SEO, GEO, AEO, AIO and DIO across visibility, entity resolution, reconstruction and measurement.`

**Published long description (ORKG Comparison description):**

> This multi-source Comparison examines SEO, Generative Engine Optimization (GEO), Answer Engine Optimization (AEO), AI Optimization (AIO), and Digital Identity Optimization (DIO) across fifteen analytical dimensions. It retains the ten dimensions of the earlier Comparison and adds visibility pathways, entity resolution and reference integrity, temporal/relational/contextual continuity, reconstruction-failure diagnosis, and measurement approach/evidence maturity.
>
> The comparison draws on the original Beránek (2026) conceptual characterization, subsequent DIO/ODI publications and research artifacts, and independent literature on SEO, GEO, AEO, entity matching and AI-search measurement. AIO is retained as a source-scoped term used in Beránek (2026), Chapter 2; it is not presented as a universally standardized category. GEO and AEO are separately described, with AEO explicitly expanded as Answer Engine Optimization. Other uses of the acronym AEO exist and are not treated as equivalent.
>
> The comparison's profiles are not asserted to be mutually exclusive or taxonomically equivalent. The table describes the scope and documented properties of selected approaches; it does not rank them or estimate comparative effectiveness. DIO's proposed object is an entity's distributed digital identity and representation, not the entity itself.
>
> Cell-level evidence is identified as primary-source statement (P), cross-source synthesis (S), interpretation (I), or independent external evidence (E). AI-assisted secondary interpretations (A) may inform the discussion but are not treated as independent support. All claims remain bounded by the cited source, study design, version and observation context.
>
> The Comparison is a structured conceptual synthesis, not a systematic literature review, empirical benchmark or validation of DIO. Its measurement dimension compares the methodological orientation of each approach—what phenomenon or construct it seeks to observe, what its unit of analysis is, and what kind of evidence it relies on. It does not set individual metric catalogues against one another. The DIO Measurement Methodology is a draft that articulates an entity-centred, configuration-oriented way of observing distributed identity representations, their provenance, relations and cross-layer coherence; it does not prescribe a validated composite DIO score.

The published long description records the five-profile and 15-dimension rationale, the source-scoped AIO* convention, evidence boundaries, and the non-composite status of DIO measurement. The v1 description was not copied wholesale.

**Versioning and DOI outcome:** the existing lineage rooted at `R2004571` now contains two published snapshots. The v1 snapshot `R2005107` retains DOI `10.48366/R2005107`; the v2 snapshot is `R2005150`, DOI `10.48366/R2005150`. ORKG returned the new snapshot Location and DOI during the one-shot publish request with `assign_doi=true`; both were verified by direct GET. The v1 snapshot and DOI were re-read after publication and remained unchanged.

## 2. Source roles: do not flatten the evidence hierarchy

### A. Primary DIO/ODI publication corpus

These are the central authorial sources for DIO/ODI concepts. They are primary sources for what the DIO/ODI framework proposes, but they are not independent external validation of those proposals.

| Source | Persistent identifier | Intended role in v2 | Evidence boundary |
|---|---|---|---|
| *Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition* | [10.5281/zenodo.21610934](https://doi.org/10.5281/zenodo.21610934) | Foundational terminology, DIO/ODI distinction, initial conceptual commitments | Foundational authorial source; not an empirical effectiveness study |
| *Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search*, v1.1.0 | [10.5281/zenodo.23305929](https://doi.org/10.5281/zenodo.23305929) | Preserve and extend the source-scoped SEO/AIO/DIO profiles and original ten dimensions | The original comparison source; retain its locators and distinguish paraphrase from interpretation |
| *The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions*, v1.1.0 | [10.5281/zenodo.22416026](https://doi.org/10.5281/zenodo.22416026) | Entity-resolution problem framing; Identity Collapse, Semantic Fragmentation, Temporal Discontinuity and Semantic Vulnerability; cross-source and RAG context | Conceptual synthesis and testable integrity hypothesis, not a validated DIO solution |
| *Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity* | [10.5281/zenodo.23226205](https://doi.org/10.5281/zenodo.23226205) | Minimal distinctions between reconstruction mechanism, optimizable identity problem and deliberate intervention; referential continuity and identity-preserving constraints | Conceptual reduction; separates conditions that should not be conflated |
| *From Entity Resolution Anomalies to Reconstruction Failure Modes: A Taxonomic Note Following Minimum Viable DIO* | [10.5281/zenodo.23269323](https://doi.org/10.5281/zenodo.23269323) | Failure taxonomy and diagnostic coverage | Taxonomic proposal; failure categories are not prevalence statistics |
| *DIO/ODI Reference Model*, v0.9.0 | Concept DOI [10.5281/zenodo.23272897](https://doi.org/10.5281/zenodo.23272897); v0.9.0 version DOI [10.5281/zenodo.24085589](https://doi.org/10.5281/zenodo.24085589) | Canonical machine-readable concept layer, scope notes, provenance and semantic relations | Formalized reference layer; not a completed OWL ontology or empirical validation. Cite the Concept DOI for the continuing work and the version DOI when referring specifically to v0.9.0. |
| *DIO Measurement Methodology*, v0.1.0 and v0.1.1 | Concept DOI [10.5281/zenodo.25141903](https://doi.org/10.5281/zenodo.25141903); v0.1.0 Version DOI [10.5281/zenodo.25141904](https://doi.org/10.5281/zenodo.25141904); v0.1.1 Version DOI [10.5281/zenodo.25264409](https://doi.org/10.5281/zenodo.25264409) | Entity-centred, configuration-oriented observation of distributed identity representations, provenance, relations and cross-layer coherence; non-composite measurement logic | Zenodo API verification confirms v0.1.0 and v0.1.1 are version records linked by Concept DOI 10.5281/zenodo.25141903. The repository's publication registry still identifies v0.1.0 as its released scholarly snapshot, while Zenodo independently confirms the v0.1.1 deposit. Both are methodological drafts; do not claim a validated or fully operational measurement protocol. |
| *Constraining the Commit Boundary: A DIO/ODI-Informed Authorization Guardrail for Agentic Entity Resolution*, current arXiv v2 | Concept DOI [10.48550/arXiv.2610.37407](https://doi.org/10.48550/arXiv.2610.37407); earlier Zenodo v1 archive [10.5281/zenodo.23580733](https://doi.org/10.5281/zenodo.23580733) | Optional application case for identity-preserving constraints, evidence eligibility and persistent identity-changing actions | Agentic ER application; supporting context rather than a core SEO/GEO/AIO profile. Use arXiv v2 for current claims; retain Zenodo v1 only for archived version lineage. |

**Version-identifier note:** the Crisis of Entity Resolution record has an earlier v1.0.0 record at [10.5281/zenodo.22257504](https://doi.org/10.5281/zenodo.22257504) and a current v1.1.0 record at [10.5281/zenodo.22416026](https://doi.org/10.5281/zenodo.22416026). The current Reference Model `docs/source-map.md` clarifies that v1.1.0 adds four supplementary conceptual visualizations while the primary PDF remains unchanged from v1.0.0; its source map therefore retains the v1.0 DOI for claims developed from the original text. For cell-level citations, use the DOI/version of the actual file and evidence locator: v1.0.0 for unchanged primary text/page locators, or v1.1.0 when the supplementary visualizations or current record are relevant. Do not mix the two silently.

### B. Independent external literature and technical references

These sources can ground or challenge claims about approaches outside the DIO/ODI corpus.

| Source | Identifier | Intended role | Limitation |
|---|---|---|---|
| Aggarwal et al. (2024), *GEO: Generative Engine Optimization* | [10.48550/arXiv.2311.09735](https://doi.org/10.48550/arXiv.2311.09735) | Foundational GEO definition, generative-engine visibility and experimental optimization techniques | Preprint; distinguish its experimental setting from general claims about all current answer systems |
| Moslemi et al. (2026), *Heterogeneity in entity matching: A survey and experimental analysis* | [10.1016/j.datak.2026.102575](https://doi.org/10.1016/j.datak.2026.102575) | Independent entity-matching taxonomy and evidence about heterogeneous matching conditions | Supports entity-matching context, not DIO as a whole |
| Noy et al. (2019), *Industry-scale knowledge graphs: Lessons and challenges* | [10.1145/3329781.3332266](https://doi.org/10.1145/3329781.3332266) | Knowledge-graph representation, integration and operational context | Background on knowledge graphs, not direct evidence for DIO outcomes |

The following independent sources have now been identified as the initial comparison corpus. Their publication type and evidential limits are retained rather than flattened into one evidence class:

| Source | Identifier / publication | Evidence role | Use and limitation |
|---|---|---|---|
| Veglis & Giomelakis (2020), *Search Engine Optimization* | [10.3390/fi12010006](https://doi.org/10.3390/fi12010006) | Academic overview of conventional SEO and its broad activity groups: keyword research/selection, indexing, on-page and off-page optimization | Published as an editorial; useful for a compact baseline, not a systematic effectiveness review |
| Alcaraz-Martínez (2024), *Identification of Positioning Factors in Academic SEO (ASEO) through a Scoping Review* | [10.1344/bid2024.53.02](https://doi.org/10.1344/bid2024.53.02) | Scoping review of 23 publications; organizes 40 factors by direct/indirect effect, pre-/post-publication timing, and actors | Academic SEO is a bounded subdomain; do not generalize every factor to commercial web SEO |
| Aggarwal et al. (2024), *GEO: Generative Engine Optimization* | KDD 2024, [10.1145/3637528.3671900](https://doi.org/10.1145/3637528.3671900) | Foundational GEO formulation, black-box optimization, GEO-bench and experimental evaluation | Its reported gains are conditional on the study design and retrieved/context-available setting; do not extrapolate directly to organic discoverability or durable business outcomes |
| Zurmühlen & Weber (6 Nov 2026), *Positioning SEO in the Research Field of AI in Web Search* | *Future Internet* 18(11), 610, [10.3390/fi18110610](https://doi.org/10.3390/fi18110610) | Peer-reviewed bibliometric analysis of 2,273 Scopus, Web of Science and IEEE Xplore publications (2015–2025); maps SEO in AI-mediated search research and explicitly notes unsettled GEO/AEO terminology | Strong current field map, but the search was conducted on 8 Dec 2025. All records had to match an AI-related search block, while SEO was only one of several alternatives; the authors warn this contributes to the low SEO-specific share and can distort the apparent research gap. Their GEO/AEO distinction is an operational convention, not a universal standard. |
| Zhang, He & Yao (Apr 2026), *From Citation Selection to Citation Absorption* | arXiv:2604.25707 | Separates source selection/citation from the actual contribution of a cited page to the generated answer; dataset with 602 controlled prompts across ChatGPT, Google AI Overview/Gemini and Perplexity | Preprint and descriptive analysis; use to motivate separate outcome constructs, not universal platform rankings |
| Schulte, Bleeker & Kaufmann (8 Apr 2026), *Don't Measure Once* | arXiv:2604.07585 | Empirical argument for repeated measurements across runs, prompts and time | Preprint; directly relevant to measurement reliability and the stochastic nature of AI-search visibility |
| Watanabe & Nakayashiki (3 Jun 2026), *Disentangling Answer Engine Optimization from Platform Growth* | [arXiv:2606.04362](https://arxiv.org/abs/2606.04362) | Longitudinal field study with treated and untreated page groups on one domain; estimates effects after a bundle of AEO interventions | Single-domain, non-randomized study. Estimated treated/control level shift 1.82× (95% CI 1.31–2.54; HAC p=0.001), but placebo-in-time test p=0.16 and authors call the effect suggestive, not conclusive. Treatment also changed corpus size and combined multiple interventions; it does not isolate a universal AEO tactic. |
| Martinez (15 Jul 2026), *Optimizing Visibility in Generative Engines: A Critical Survey of GEO (2023–2026)* | arXiv:2607.14035 | Critical survey of 45 studies; formalizes GEO as a multistage, partially observable pipeline and separates discoverability, citation, absorption and economic outcomes | Preprint; unusually valuable for evidence grading and identifying limits of existing causal claims |
| Vishwakarma, Kumar & Jamidar (SIGIR ’26), *What Gets Cited: Competitive GEO in AI Answer Engines* | [10.1145/3805712.3808445](https://doi.org/10.1145/3805712.3808445); earlier arXiv preprint [10.48550/arXiv.2605.25517](https://doi.org/10.48550/arXiv.2605.25517) | Controlled competitive retrieval/RAG study across six LLMs and 252,000 trials; tests factors associated with first-citation selection | One scholarly work with conference and preprint identifiers. Controlled two-candidate testbed is not the whole open-web retrieval environment |
| Moslemi et al. (2026), *Heterogeneity in Entity Matching: A Survey and Experimental Analysis* | *Data & Knowledge Engineering* 164, 102575, [10.1016/j.datak.2026.102575](https://doi.org/10.1016/j.datak.2026.102575) | Independent entity-matching taxonomy and experimental context for heterogeneous matching | Supports the entity-resolution problem domain, not DIO as a whole |
| Li et al. (2023), *Entity Alignment for Temporal Knowledge Graphs via Adaptive Graph Networks* | *Knowledge-Based Systems* 274, 110631, [10.1016/j.knosys.2023.110631](https://doi.org/10.1016/j.knosys.2023.110631) | Independent technical support for temporal entity alignment and the limits of static matching assumptions | Technical KG-alignment context; not a direct study of organization/brand identity |

**Priority additions, subject to full-text review:** the seven most important independent sources for the Comparison are Zurmühlen & Weber (2026), Aggarwal et al. (2024), Martinez (2026), Schulte et al. (2026), Watanabe & Nakayashiki (2026), Zhang et al. (2026), and Moslemi et al. (2026). The SEO baseline should also cite Veglis & Giomelakis and Alcaraz-Martínez.

The RAG taxonomy source should be cited as Leung et al. (2026), EACL, DOI 10.18653/v1/2026.eacl-long.147. Its earlier arXiv preprint DOI 10.48550/arXiv.2510.13975 is a prior manifestation of the same work, not a separate study.

The exact AEO acronym must always be expanded in prose. In this literature AEO commonly means *Answer Engine Optimization*, but other 2026 material uses the same acronym for *Agentic Engine Optimization*. Do not use the acronym alone as an ontology label or imply that the two expansions are identical.



### DIO-MF: methodological scope and current maturity

DIO-MF is relevant to the Comparison as a description of the measurement philosophy behind DIO, not as a catalogue of indicators to be compared one by one with SEO, GEO or AEO metrics. Its central methodological move is to treat an entity's distributed identity representations as inspectable configurations: their structure, narrative and relations; the provenance of their elements; and the coherence of those representations across sources and observation contexts. The object is not a universal visibility score, nor the entity in isolation, but the conditions under which its distributed identity is reconstructed. The methodology supports both research and hypothesis-driven optimization orientations, while treating an observed gap as a question to investigate rather than an automatic prescription for intervention.

The repository's released scholarly snapshot is v0.1.0 (`methodological_draft`); Zenodo independently confirms v0.1.1 as a later deposited version under DOI 10.5281/zenodo.25264409, linked to Concept DOI 10.5281/zenodo.25141903. Version 0.1.0 has Version DOI 10.5281/zenodo.25141904. The repository publication registry and the Zenodo v0.1.1 deposit are not yet fully aligned; this is a version-provenance caveat, not a reason to compare specific DIO metrics against external indicators.



**ORKG title reconciliation:** the existing graph inventory identifies the methodology's Paper anchor as `R2003153`, historically labelled “DIO Measurement Framework”. The current canonical repository uses “DIO Measurement Methodology”. The read-only ORKG inventory must compare the exact ORKG ID, DOI set and title before any new Paper is created. A title mismatch alone is not grounds to create a duplicate or relabel the existing record.

Source files: [README.md](https://github.com/dan-beranek/dio-measurement-framework/blob/main/README.md), [framework.json](https://github.com/dan-beranek/dio-measurement-framework/blob/main/data/framework.json) and [CHANGELOG.md](https://github.com/dan-beranek/dio-measurement-framework/blob/main/CHANGELOG.md).

Three methodological commitments are especially relevant to the Comparison:
1. **Non-composite:** observations are not collapsed into a universal score, rank or maturity index.
2. **Configuration-oriented:** the analytical object includes the state and arrangement of distributed representations, their provenance and their relationships; an aggregate value alone does not capture the object of study.
3. **Cross-configuration analysis:** CMPA examines patterns and relationships across measurement configurations. It is an analytical layer, not a standalone metric or composite index.

The methodology distinguishes structural, narrative and relational identity-representation layers and two orientations (research and optimization). Optimization is hypothesis-driven: an observed gap does not automatically prescribe an intervention or prove that adding a representation element will improve an outcome. The current methodology is still a draft, so these commitments describe its proposed design rather than a validated, fully operational protocol.

**Metadata/version-alignment discrepancy:** Zenodo API verification identifies 10.5281/zenodo.25264409 as the v0.1.1 Version DOI, with Concept DOI 10.5281/zenodo.25141903. Version 0.1.0 remains 10.5281/zenodo.25141904. The repository contains the complete manuscript source `publications/DIO-MF-Preprint-Draft-0.1.1-Revision-1.md` and Czech counterpart, plus `data/publication-candidate-v0.1.1.json`; however that candidate metadata still says `ready_for_review`, `release_candidate`, archive `not_deposited`, and has no DOI or published_at value. The canonical `data/publication.json` still marks v0.1.0 as released and published. Zenodo API independently confirms that v0.1.1 has nevertheless been deposited under Version DOI 10.5281/zenodo.25264409, with Concept DOI 10.5281/zenodo.25141903. This is a material mismatch between the live Zenodo record and the repository's publication registry/candidate status. Cite the Zenodo versions accurately, but do not claim the repository website has published a v0.1.1 full-text route until the release registry and route are reconciled.



### DIO/ODI semantic and taxonomy guardrails

The current Reference Model's [source map](https://github.com/dan-beranek/dio-odi-reference-model/blob/main/docs/source-map.md), [terminology](https://github.com/dan-beranek/dio-odi-reference-model/blob/main/docs/terminology.md) and [SKOS vocabulary](https://github.com/dan-beranek/dio-odi-reference-model/blob/main/vocabulary/dio-odi-skos.ttl) establish several boundaries that v2 must preserve:

- **DIO / ODI:** DIO is the applied discipline; ODI is the theoretical meta-layer. DIO concerns the conditions under which an entity's digital identity is reconstructed from distributed representations. The entity itself is not the optimization target.
- **MVDIO:** separate (1) a reconstruction mechanism, (2) an optimizable identity problem within a defined observation domain, and (3) deliberate DIO intervention. Do not collapse these into one generic "optimization process".
- **Semantic Connectome:** use this as the current preferred name. The stable vocabulary URI retains the fragment `#K6`, but “K6 Semantic Connectome” is historical wording, not the current preferred label. Its dimensions are not a linear pipeline.
- **Reconstruction Failure Modes:** the current hierarchy is non-exclusive and multi-level: one root, four branches, eight leaf failures (1→4→8). Referential Reconstruction Failures contain Entity Substitution, Merge Failure, Split Failure and Entity Omission; Semantic Coherence Failures contain Semantic Fragmentation; Temporal Reconstruction Failures contain Temporal Discontinuity and Temporal Misalignment; Contextual Adequacy Failures contain Contextual Displacement.
- **Identity Collapse:** retain it as a phenomenon-level concept established in the Crisis paper. Do not make it the parent, sum, cause or necessary consequence of the current failure taxonomy.
- **Semantic Vulnerability:** treat it as a robustness/risk property, not a realized Reconstruction Failure Mode. Its conceptual counterpart is Semantic Robustness.
- **Identity-Preserving Constraints:** use the current plural collective term. The singular concept persists as a historical vocabulary entry; do not silently merge the old singular URI and current plural URI.

These rules make the new "Reconstruction-failure coverage and diagnosis" dimension more precise: compare what a given approach or source explicitly detects or addresses, not what the DIO taxonomy contains in the abstract. An absent discussion in an SEO/GEO/AEO source means **not specified in that source**, not proof that the approach cannot address the issue.

**Semantic Field and vocabulary version:** Semantic Field is a model label for a shared configuration of mutually conditioned analytical dimensions, not a physical field or ontological substance. Also, the live Reference Vocabulary version has a metadata discrepancy: the public overview and `docs/terminology.md` advertise v0.2.2, while the current `vocabulary/dio-odi-skos.ttl` declares `owl:versionInfo "0.2.3"`. Preserve the exact source URL and repository commit used for v2; do not state a vocabulary version as settled until the public metadata and Turtle declaration are reconciled.


### C. Secondary author-curated or AI-assisted materials

| Material | Intended role | Use restriction |
|---|---|---|
| [Mapping Digital Optimizations in AI-Mediated Environments](https://dan-beranek.github.io/mapping-digital-optimizations-in-ai-mediated-environments/) and its [repository](https://github.com/dan-beranek/mapping-digital-optimizations-in-ai-mediated-environments) | Taxonomy discovery, relationship mapping, scope of adjacent terms such as SEO, AEO, GEO, LLMO, AIO and Entity SEO | The repository describes the map as a curated, revised visual presentation derived from an AI-assisted Qwen draft and explicitly distinguishes it from the primary DIO/ODI corpus. Use it as a secondary map; trace substantive claims to primary or independent sources. |
| *Beyond Buzzwords: Digital Identity Optimization as the Foundational Framework for GEO, AIO, Brand SEO, and SEvO* (SlideShare) | Discover potentially relevant adjacent categories and comparison angles | Treat as AI-assisted/secondary interpretive material, not independent evidence or a substitute for source papers |
| *Engineering Interpretation: A Unified Theory of Digital Visibility through Digital Identity Optimization* (SlideShare) | Identify theoretical questions and possible interpretation gaps for review | Treat as AI-generated/AI-assisted secondary interpretation. Do not treat its claims as canonical definitions without checking the primary DIO/ODI corpus. |

### D. Comparison-design inspiration only — not research sources

The following two flipbooks are supplied as inspiration for the design and logic of comparative presentation:

- https://flipbook.so/f/uMcq59ssPqm2lQVaychb
- https://flipbook.so/f/y4QbUL0ouKCJwqwApdMx

Use them only to consider comparison structure, granularity, category grouping, table hierarchy, explanatory sequencing and visual presentation. Do **not** cite them as evidence, add their contents to the scholarly bibliography, or derive factual claims from them.

## 3. Taxonomic guardrails

The Comparison should make the level and scope of each term explicit:

- **SEO**: established search optimization practice focused substantially on discoverability and ranking of documents/pages.
- **GEO**: generative-engine optimization; describe its documented target and mechanisms according to the cited literature.
- **AEO**: answer-engine optimization; maintain a separate definition where the literature supports one. Do not collapse it into GEO.
- **AIO**: a broad and inconsistently used term. The original Comparison uses it as a comparison-specific umbrella for GEO and AEO as distinct related terms. Retain that as an explicit editorial convention only where useful; do not present it as a universally standardized taxonomy.
- **DIO**: the author-proposed discipline concerned with the conditions under which an entity's distributed digital identity is correctly identified, interpreted and reconstructed. Its object is the entity's digital identity/representation, not the entity itself.
- **Entity SEO, LLMO, Brand SEO, SEvO and other adjacent labels**: include in a wider terminology map when supported, but do not add them as peer comparison columns merely because they appear in a secondary presentation.

Generational labels (first/second/third generation) may be retained only as authorial/editorial positioning. They must not be represented as historical periods, maturity levels, an established industry consensus, or evidence that one approach supersedes another.

**Recommended table logic:** preserve the SEO-vs-GEO-vs-AIO search framing, but explicitly show that the categories are not necessarily mutually exclusive or at the same taxonomic level. The final choice of columns must be made after the independent AEO/GEO literature review. A possible architecture is to compare SEO, GEO and AEO as operational approaches, show AIO as a broader umbrella/label with source-specific scope, and position DIO as a cross-cutting identity layer. This is a design proposal, not a locked schema.

## 4. Proposed analytical dimensions

The original ten dimensions remain in v2 to preserve continuity with v1:

1. Primary optimization object
2. Visibility locus
3. Optimization objective
4. Approach
5. Boundedness
6. Transparency
7. Measurability
8. Intervention scope
9. Correction of the failure described
10. Skill requirements

Five proposed additions provide the material expansion. The definitions below are intentionally non-overlapping with the original dimensions:

| Proposed new dimension | Operational question | Principal source support |
|---|---|---|
| Visibility pathway / mechanism | By what process does an intervention lead to discovery, crawling/indexing, retrieval, generation, citation, recommendation or identity reconstruction? Distinguish the pathway from the location where visibility manifests. | DIO Conceptual Framework; independent GEO/AEO literature; Crisis of Entity Resolution |
| Entity resolution and reference integrity | How does the approach identify, disambiguate, link and preserve the identity of the entity across sources and representations? | Crisis of Entity Resolution; MVDIO; independent entity-matching literature; Reference Model |
| Temporal, relational and contextual continuity | How does the approach account for entity change, relationships, context shifts and continuity across different systems and observation times? | MVDIO; Crisis of Entity Resolution; Reconstruction Failure Modes; Reference Model |
| Reconstruction-failure coverage and diagnosis | Which failure modes can the approach identify or address, and at which stage? Avoid implying that a diagnostic taxonomy proves prevalence or causation. | Reconstruction Failure Modes; Crisis of Entity Resolution; Reference Model; Leung et al. (EACL 2026), §§3–4, Fig. 1 and Limitations as an adjacent pipeline-level taxonomy |
| Measurement approach and evidence maturity | What phenomenon or construct does an approach seek to observe? What is its unit of analysis and underlying measurement logic? Does it use performance monitoring, black-box experiments, field interventions, descriptive tracking or entity/configuration-oriented analysis? How mature and reproducible is the supporting evidence? | DIO Measurement Methodology; independent GEO/AEO measurement studies; original DIO Conceptual Framework |

The fifth dimension is deliberately distinct from **Measurability**. Measurability records the observable outcomes and traces used by an approach. Measurement approach and evidence maturity instead compare the underlying methodological logic: what each approach treats as the object of observation, what it seeks to capture, how observations are produced and interpreted, and how mature the supporting evidence is. The comparison should characterize those methodological orientations at a conceptual level, not rank or juxtapose individual metric catalogues.

The five new dimensions are provisional. Merge or rename any dimension that cannot be distinguished reliably in the final source-to-claim review.

## 5. Initial source-to-claim map

| Claim family | Primary DIO/ODI sources | Independent corroboration / counterpoint | Secondary material |
|---|---|---|---|
| DIO and ODI definitions; identity as distributed representation | Manifest; DIO Conceptual Framework; MVDIO; Reference Model | Knowledge-graph and entity-identity literature | Mapping website may help locate related terms |
| SEO/AIO/DIO source-scoped contrast | DIO Conceptual Framework v1.1.0, Chapter 2, §§2.1–2.2.6, printed pp. 4–7 (directly verified against the exact Zenodo PDF; checksum matched) | Veglis & Giomelakis (2020), §1; Alcaraz-Martínez (2024), abstract and scoping-review results | Beyond Buzzwords may suggest further categories |
| GEO optimization techniques and output visibility | — | Aggarwal et al. (2024), §§1–3, Figs. 1–3, Table 1; Martinez (2026), §§3–5 and §7 | Mapping website may identify adjacent terms |
| AEO scope and distinction from GEO | — | Watanabe & Nakayashiki (2026), §1, §4, §§6–7; Martinez (2026), §8.5 | Flipbooks may inspire comparison structure only |
| Entity resolution and cross-source identity integrity | Crisis of Entity Resolution; MVDIO | Moslemi et al. (2026), §1, §§2.1–2.2, Fig. 1; Li et al. (2023), abstract for temporal entity alignment | Mapping website |
| Reconstruction failure taxonomy | Reconstruction Failure Modes; Reference Model | Leung et al. (EACL 2026), §§3–4, Fig. 1 and Limitations | Engineering Interpretation may be examined only as an interpretation case |
| Measurement approach and evidence maturity | DIO Measurement Methodology; DIO Conceptual Framework | Schulte et al. (2026), §§2–5 and §7; Martinez (2026), §§6 and 11; Watanabe & Nakayashiki (2026), §§4, 6–7 | Mapping website |
| Agentic identity-changing actions | Commit-Boundary Guardrail; Reference Model | Agentic ER, authorization and data-integrity literature | Not a core SEO/GEO/AIO profile |


### 5.1 Verified source locators for the first comparison pass

The locators below were checked against the accessible full text or source record. The 75-cell matrix now contains a source-locator record for every cell; this register summarizes core source families and preserves the exact page/section evidence for the original ten dimensions separately in the machine-readable cell data.

| Source | Confirmed locator(s) | Claim families supported | Evidence boundary |
|---|---|---|---|
| Beránek (2026), *DIO Conceptual Framework*, v1.1.0 | Exact Zenodo v1.1.0 PDF, DOI 10.5281/zenodo.23305929: Chapter 2, §§2.1–2.2.6, printed pp. 4–7. Exact file in the user's private HAND-OFF repository was extracted page-by-page; MD5 129d7412a340c2bc14a1ad2959f2f738 matches the Zenodo file checksum. | Original SEO/AIO/DIO profiles and ten inherited dimensions; six complexity dimensions; separate §2.3 complexity summary | All ten inherited profile dimensions have direct section/page locators verified against the exact v1.1.0 PDF. File metadata: 19 physical pages; SHA-256 30fa6be35226892357a10d89ea716c38c11812b70119285f5d8665b3d8374381. Private page-by-page extraction: [workspace-notes/HAND-OFF/DIO-Conceptual-Framework-v1.1.0-page-audit.md](https://github.com/dan-beranek/workspace-notes/blob/main/HAND-OFF/DIO-Conceptual-Framework-v1.1.0-page-audit.md). Authorial conceptual source, not independent evaluation of DIO or SEO/AIO effectiveness. |

| Beránek (2026), *Crisis of Entity Resolution*, v1.0.0 primary text / v1.1.0 current archive | Zenodo abstract; for concept lineage, current Reference Model `docs/source-map.md` rows for Identity Collapse, Semantic Fragmentation, Temporal Discontinuity and Semantic Vulnerability | Broad problem framing across identity collapse, semantic fragmentation, temporal discontinuity and semantic vulnerability | Page-level claims from the full PDF remain to be checked. The source is conceptual synthesis, not empirical validation of DIO. Use v1.0.0 DOI 10.5281/zenodo.22257504 for the original primary text; v1.1.0 10.5281/zenodo.22416026 adds supplementary visualizations. |
| Beránek (2026), *Minimum Viable DIO* | Full-text PDF v1.0.0, DOI 10.5281/zenodo.23226205: §2.1, p. 4; §3.1, p. 5; §§4–4.1, pp. 6–7; §5.1, p. 8; §7, pp. 9–10 | Referential Continuity and Identity-Preserving Constraints; observer-dependent reconstruction mechanism; distinction among mechanism, DIO problem and intervention; observation domain; temporal and contextual reconstruction failures | Full-text PDF pages were directly inspected. This is an authorial conceptual reduction, not independent validation. Use its specific version DOI, and do not conflate the earlier MVDIO taxonomy with the later Taxonomic Note's revised hierarchy. |
| Beránek (2026), *Reconstruction Failure Modes: A Taxonomic Note* | Full-text PDF, DOI 10.5281/zenodo.23269323: §1, p. 2; §§2–5, pp. 3–5; §§6–8, pp. 6–7 | Full non-exclusive multi-level 1-root/4-branch/8-leaf hierarchy; Identity Collapse as phenomenon-level and outside the branches; Semantic Vulnerability as robustness-related property outside the realized failure hierarchy | Full-text PDF pages were directly inspected. This is a proposed diagnostic taxonomy, not evidence of prevalence, causal probabilities or validated detection performance. |
| Beránek (2026), *DIO/ODI Reference Model* v0.9.0 and live Reference Vocabulary | Archived `docs/source-map.md`; `docs/terminology.md` v0.2.2; live `vocabulary/dio-odi-skos.ttl`, which declares `owl:versionInfo 0.2.3` | Current concept definitions and provenance; MVDIO distinctions; non-exclusive 1→4→8 Reconstruction Failure Mode hierarchy; explicit separation of Identity Collapse and Semantic Vulnerability from the failure hierarchy | The live SKOS concept `dio-odi:K6` has `skos:prefLabel "Semantic Connectome"` and a history note that “K6 Semantic Connectome” is historical wording, not an alternative label. The older `docs/terminology.md` v0.2.2 and `docs/source-map.md` use legacy wording; v2 should use **Semantic Connectome**. The archived v0.9.0 package contains vocabulary v0.2.2; live vocabulary v0.2.3 is newer and is not part of that immutable archive. Machine-readable reference layer, not a completed OWL ontology or empirical validation. |
| Moslemi et al. (2026), *Heterogeneity in entity matching* | §1; §§2.1–2.2 and Fig. 1; §§3.1–3.14; §5 for experimental evaluation | Independent taxonomy of representation and semantic heterogeneity in entity matching; matching approaches reviewed against heterogeneous data conditions | Supports the technical problem domain, not DIO as a solution. The experiments primarily emphasize semantic heterogeneity and explicitly acknowledge remaining gaps in representation heterogeneity. |
| Li et al. (2023), *Entity alignment for temporal knowledge graphs via adaptive graph networks* | Abstract | Temporal entity alignment across knowledge graphs; static alignment assumptions can be inadequate when facts/entities change over time | Technical KG-alignment context only; not a direct study of organization or brand identity reconstruction. |
| Noy et al. (2019), *Industry-scale knowledge graphs: Lessons and challenges* | Abstract | Enterprise knowledge graphs as structured objects and relations used in search, answering, social graphs and product knowledge | Practitioner/industry synthesis from five companies; background on operational KGs, not evidence that DIO outcomes improve. |
| Leung et al. (2026), *Classifying and Addressing the Diversity of Errors in Retrieval-Augmented Generation Systems* | §3, p. 3186 and Fig. 1; §4, pp. 3187–3189 (stage grouping and E1–E16 error types); §5, pp. 3190–3193 (RAGEC); “Limitations”, p. 3194 | Independent pipeline-level RAG error taxonomy: chunking, retrieval, reranking and generation; dataset and auto-evaluation | Different analytical level from DIO Reconstruction Failure Modes. Error types can co-occur; the taxonomy is not exhaustive and excludes errors caused by adversarial inputs or corpus faults. RAGEC's stage/error classification is imperfect (57.8% stage agreement and 40.3% error-type accuracy in the reported evaluation). Do not treat its categories as synonyms or a direct mapping of DIO failure modes. |
| Veglis & Giomelakis (2020), *Search Engine Optimization* | §1, “Introduction”; §2, “Contributions” | Conventional SEO scope and four broad activity groups: keyword research/selection, indexing, on-page and off-page optimization | Two-page editorial introducing a special issue. It is a compact descriptive baseline, not a systematic review or evidence of comparative effectiveness. |
| Alcaraz-Martínez (2024), *Identification of Positioning Factors in Academic SEO (ASEO) through a Scoping Review* | Abstract and review summary: SALSA-based scoping review of 23 publications; synthesis of 40 factors grouped by direct/indirect effect, pre-/post-publication timing, and involved actors | Scope of academic SEO and the need to bound the SEO profile by subdomain | Academic SEO is not equivalent to all commercial/site SEO. Use as a bounded subdomain, not as the complete SEO evidence base. |
| Aggarwal et al. (2024), *GEO: Generative Engine Optimization* | §1 and Fig. 2 (generative-engine workflow); §§2.1–2.2; §2.2.1 and Figs. 2–3 (formulation and visibility/impression); §2.2.2 and Table 1 (content interventions and evaluation); §§3–5 (experimental setup, results and limitations) | GEO's creator-centric black-box optimization, retrieval-and-generation context, source citation/prominence, intervention logic and experimental evidence | The foundational experiment evaluates visibility when sources are already available in its retrieval/context setup. Its reported gains must not be restated as end-to-end organic discoverability, durable traffic or general engine-wide effectiveness. |
| Schulte, Bleeker & Kaufmann (2026), *Don't Measure Once* | §2 (literature); §3 (methods and datasets); §§4–5 (temporal and simultaneous rerun results); §7 (conclusion); Appendices J–K (run-count and observation-window convergence) | GEO measurement as repeated, probabilistic observation rather than one-off point estimates; source/brand variability across runs and time | Empirical study of four AI search engines and four Swiss-German campaign verticals. Its suggested run/window thresholds are study-specific, not universal constants. |
| Watanabe & Nakayashiki (2026), *Disentangling Answer Engine Optimization from Platform Growth* | §1 (AEO definition and research question); §4 (bundled AEO treatment); §6 (results and robustness, including §§6.5–6.7); §7 (threats to validity) | AEO as applied page/corpus intervention evaluated through first-party logs and a same-domain untreated control; measurement of referral impact and SEO safeguards | Single-domain natural experiment, ChatGPT-dominant, bundled treatment. Placebo-in-time p=0.16; the authors describe the effect as suggestive, not conclusive. It is not a general AEO standard. |
| Martinez (2026), *Optimizing Visibility in Generative Engines: A Critical Survey* | §§3.1–3.3 (multistage pipeline and estimand); §4 (scope of foundational GEO results); §§6.1–6.4 (measurement and reliability); §§8.4–8.5 (recognition/discovery and traffic evidence); §11 (reproducible protocol); Appendix A (evidence hierarchy); Table 8 (core-study matrix) | Conceptual separation of discoverability, citation, prominence, absorption and downstream outcomes; evidence maturity and reproducibility protocol | Critical scoping review of 45 studies to 14 July 2026, not a systematic meta-analysis. It concludes the reviewed causal evidence is strongest after retrieval and weak for stable cross-platform organic discoverability or downstream effects. |
| Beránek (2026), *DIO Measurement Methodology* (DIO-MF), v0.1.1 | Full-text PDF v0.1.1, Version DOI 10.5281/zenodo.25264409: Abstract, p. 1; §1, pp. 3–4; §§2.1–2.4, pp. 4–5; §§3.1–3.3, p. 6; §4, p. 7 | Entity-centred and configuration-oriented object of observation; three representation layers; distinction between metric value, metric configuration and execution configuration; non-composite multi-metric design; twelve metric specifications at different maturity levels | Full-text PDF pages were directly inspected. The manuscript states that none of the initial twelve metrics is classified as operational or validated for a declared scope. This is a methodological draft, not a validated measurement protocol. The repository publication registry and Zenodo v0.1.1 deposit still have a documented release-metadata mismatch. |

**Important distinction for dimension 15:** the comparison will describe the *methodological orientation* of each approach—its object of observation, unit of analysis, evidence-generation logic and maturity. It will not compare the individual metric catalogues or turn the different approaches' indicators into a common score. DIO-MF is included because it articulates the proposed observation logic of DIO, not because its metric names should be placed beside SEO/GEO/AEO metrics.


## 6. Evidence and cell-provenance protocol

Each substantive comparison cell should carry a traceable source locator and an evidence class. Proposed codes:

- **P — Primary-source statement:** close paraphrase of an identified source, with section/page locator.
- **S — Cross-source synthesis:** claim assembled from more than one cited source; list all supporting locators.
- **I — Interpretation:** authorial analytical inference; state that it is interpretation, not a source quotation or empirical result.
- **E — External evidence:** independent literature or technical evidence; identify the source and study context.
- **A — AI-assisted secondary interpretation:** may be discussed as an object of analysis, but must not be counted as independent evidence for the underlying claim.

The source type and authorial relationship must remain visible. Multiple publications by the same author provide greater conceptual coverage and traceable development, but they do not constitute independent replications of the framework.

Do not:
- present self-authored conceptual claims as independent validation;
- turn candidate DIO-MF metrics into validated measures;
- infer effectiveness or superiority from conceptual descriptions;
- infer prevalence from a failure taxonomy;
- infer causation from a mapping or non-deterministic relationship;
- treat AIO/GEO/AEO as universally standardized synonyms;
- convert the proposed dimensions into a numerical composite score without a separate validated measurement design.

## 7. ORKG implementation architecture

ORKG supports comparisons built from Contributions originating in multiple Papers. This means v2 can draw on a wider Paper corpus rather than being restricted to the original DIO Conceptual Framework. However, the Comparison should still expose a small set of coherent approach profiles; it should not become a list of unrelated DIO publications.

Recommended sequence:

1. Inventory the relevant ORKG Paper records and their existing Contributions; reuse exact existing records where possible.
2. Create only the missing source-scoped Contributions needed to populate the revised comparison.
3. Decide whether the table columns represent approaches (SEO/GEO/AEO/DIO, with AIO explicitly scoped) or source-specific profiles. Prefer approach profiles if cell-level citations can preserve the full evidence trail.
4. Keep publication metadata and the claim-level source inventory synchronized.
5. Create a new version of Comparison R2004571 only after the table is complete, read-back verified, and editorially approved. Publish v2 with DOI assignment enabled; preserve v1 and DOI 10.48366/R2005107 unchanged.

The ORKG Academy confirms that a Comparison can combine Contributions from multiple already-recorded Papers and that published Comparisons are persistent; revisions require a newer version. See:
- https://academy.orkg.org/courses/comparison-course.html
- https://orkg.readthedocs.io/en/latest/client/comparisons.html

## 8. Release checklist and remaining research items

The publication-critical tasks are complete:

- [ ] Verify the exact current version DOI and page locators for every DIO/ODI source. *(The comparison-cell locators and identifiers were verified; a corpus-wide source-by-source bibliography audit remains a separate research task.)*
- [ ] Inspect the full text of the primary DIO/ODI papers, not only abstracts or repository summaries. *(The DIO Conceptual Framework v1.1.0 PDF and the sources used in the 75 cells were inspected; this broader corpus audit is not a publication blocker.)*
- [ ] Verify the full contents and bibliographic identity of the two SlideShare secondary materials; retain their secondary status. *(They are not used as independent evidence in the published Comparison.)*
- [x] Complete full-text review of the selected independent SEO, AEO and GEO sources used for the published cells, retaining only sources that support a defined comparison claim.
- [x] Review independent GEO/AEO measurement and reproducibility studies and preserve distinctions between publication dates and experiment/data-collection periods in the evidence notes.
- [x] Finalize the term hierarchy and the five comparison profiles, including the source-scoped AIO* convention.
- [x] Complete all 75 cells in the 15-dimension source-to-claim matrix with source locators or an explicit NS/interpretation status.
- [x] Validate the 75-cell matrix and its source-locator records; the validator reports no empty cells or locator gaps.
- [x] Record the v1-to-v2 change: 3 to 5 profile Contributions, 10 to 15 dimensions, 30 to 75 cells, with the original v1 snapshot retained.
- [x] Run ORKG preflight, integrity and read-back checks; publish v2 with a new DOI and verify the new published-version ID and DOI.

The remaining unchecked items are broader bibliography/secondary-material review tasks. They do not block the published v2 and require no further public ORKG changes.

## 9. Editorial conclusion

The rationale for v2 is the combination of:

1. a broader, explicitly layered DIO/ODI primary publication corpus;
2. a finer-grained comparison model;
3. independent literature for SEO, GEO, AEO and adjacent technical fields;
4. claim-level source traceability;
5. a clearer position for DIO within a wider taxonomy of digital optimization practices.

The two Flipbook.so examples are design inspiration only. They are not references, evidence, or inputs to the claim matrix.


## 10. Verified independent literature: how it changes the model

The independent sources add four distinctions that should materially shape v2:

1. **SEO remains a useful baseline, but the AI-search research field is broader than SEO practice.** Zurmühlen & Weber analyse 2,273 publications from 2015–2025 and find several overlapping technical clusters, while practice-oriented SEO terminology remains relatively sparse in the mapped research field. The article distinguishes document-ranking SEO from generative-search visibility but explicitly says terminology remains unsettled.
2. **GEO is not just “SEO but for an LLM”.** The 2024 KDD paper studies optimizing source visibility in generative responses. Later research differentiates being discovered or selected as a citation from the degree to which that source is actually absorbed into the answer. Citation counts and answer-level contribution are different dependent variables.
3. **AEO traffic measurements need counterfactual controls.** Watanabe & Nakayashiki compare treated and untreated page groups within one domain. The observed traffic lift after interventions is suggestive, but their placebo-in-time test (p = 0.16) means their own evidence does not justify a definitive causal conclusion. This is precisely the kind of qualification the Comparison should preserve.
4. **Visibility measurement is a distribution, not a single observation.** Schulte et al. argue that answers vary across runs, prompts and time. Martinez's 45-study critical survey proposes distinct stages and outcome dimensions, and concludes that the existing evidence does not yet demonstrate stable, longitudinal, cross-platform causal effects on organic discoverability or downstream behaviour.

Sources: [Zurmühlen & Weber (2026)](https://doi.org/10.3390/fi18110610); [Aggarwal et al. (2024)](https://doi.org/10.1145/3637528.3671900); [Zhang et al. (2026)](https://arxiv.org/abs/2604.25707); [Schulte et al. (2026)](https://arxiv.org/abs/2604.07585); [Watanabe & Nakayashiki (2026)](https://arxiv.org/abs/2606.04362); [Martinez (2026)](https://arxiv.org/abs/2607.14035).



### Evidence-specific interpretation notes (for claim construction)

**Zurmühlen & Weber (2026): bibliometric map, not a definitive taxonomy.** The article was published on 6 November 2026, but the underlying literature search was conducted on **8 December 2025**. Its corpus includes 2,273 publications dated 2015–2025. The search string required an AI-related term for every record, while SEO appeared as one option within a wider search/retrieval block; the authors explicitly acknowledge that this can bias the observed SEO-specific share and contributes to the limited presence of GEO terms. The article is valuable for mapping the adjacent research field and highlighting terminology instability, but its results should not be translated into “there is no SEO/GEO/AEO research” or treated as a definitive category ontology.

**Watanabe & Nakayashiki (2026): distinguish association, estimated treatment effect and causal certainty.** The study uses first-party GA4 and server-log data for hundreds of thousands of pages on one domain. Its AEO intervention bundle includes URL canonicalization, demand mining from AI-bot 404 logs and new-page creation, question-form title and standalone-answer rewrites, and an SEO-protection rule. The treated/control interrupted-time-series model estimates a 1.82× level shift (95% CI 1.31–2.54; HAC p=0.001). However, the conservative placebo-in-time permutation test gives p=0.16, and the authors explicitly characterize the result as suggestive, not conclusive, because the pre-period is short and noisy. Because the bundle changes both pages and corpus size, the study does not identify the marginal effect of any individual tactic. It is a useful methodological example for using on-domain controls and separating platform growth from interventions—not a universal AEO benchmark.

**Martinez (2026): visibility is multi-stage and partially observable.** The critical survey of 45 studies treats GEO as a pipeline that includes search activation, crawling/indexing, retrieval, reranking/context allocation, citation, prominence, absorption, fidelity and user behaviour. It distinguishes discoverability, citation, absorption and economic outcomes. The survey states that evidence of durable cross-platform causal effects on organic discoverability or downstream behaviour remains narrow. This supports separating v2's pathway and measurement dimensions; it does not mean every stage is measurable or fully observable in every commercial system.

**Implication for the Comparison:** the new table should not use one undifferentiated “AI visibility” value. At minimum, keep source discovery, citation, answer-level use/absorption, referral, and downstream outcome analytically separate. A positive value at one stage does not logically entail a positive value at the next.

## 11. Proposed comparison architecture

### 11.1 Candidate approach profiles

**Working decision: retain five visible comparison profiles, but label AIO as a source-scoped umbrella profile rather than a peer category.** This preserves the original SEO/AIO/DIO comparison and the search-oriented GEO/AIO framing while adding separately evidenced GEO and AEO profiles.

| Visible ORKG profile | Principal source / Contribution anchor | Role in the comparison |
|---|---|---|
| SEO | Veglis & Giomelakis (2020), with Alcaraz-Martínez (2024) and Zurmühlen & Weber (2026) as supporting literature | Conventional search optimization baseline |
| GEO | Aggarwal et al. (2024), with later critical and measurement studies | Generative-engine visibility and answer-source selection / use |
| Answer Engine Optimization (AEO) | Zurmühlen & Weber (2026), supported by Watanabe & Nakayashiki (2026) | Optimization for answer-engine / AI-enhanced search visibility under an explicitly stated authorial definition |
| AIO* | Existing Beránek (2026), Chapter 2 profile | Source-specific use of “AI Optimization”; preserve original comparison lineage but do not claim a standardized field-wide definition |
| DIO | MVDIO plus the DIO Conceptual Framework, Crisis, Reconstruction Failure Modes, Reference Model and DIO-MF | Identity-level framework concerned with distributed digital representations, referential integrity and reconstruction |

The asterisk on **AIO*** should be explained in the header/description: “AIO is retained as a source-scoped term used in Beránek (2026), Chapter 2. In this Comparison it is an editorial umbrella for related AI-mediated visibility practices, not a universally standardized or mutually exclusive category. GEO and AEO are separately described to preserve their distinct operational emphases.”

Why five profiles: collapsing AIO completely would erase the original conceptual comparison and its source-specific terminology. Keeping it as an ordinary peer without qualification would falsely imply taxonomic equivalence. The explicit scope note preserves search relevance and intellectual lineage without making that equivalence claim.

**Implementation model:** ORKG Comparison columns are Contributions, and ORKG Comparisons can condense material from many papers. The practical design should therefore use one source-scoped Contribution per visible profile as the comparison column, while the cell text and Comparison reference list point to additional supporting papers. Supporting papers should not each become separate columns unless they genuinely offer a distinct approach/profile to compare. The source Paper for each profile is its primary anchor, not an assertion that it is the only evidence used. See the [ORKG Comparison Course](https://academy.orkg.org/courses/comparison-course.html) and [Comparison API documentation](https://orkg.readthedocs.io/en/latest/client/comparisons.html).



This produces five profiles at deliberately different taxonomic levels. That asymmetry must be visible in the Comparison description and in a terminology map. It is not a claim that SEO, GEO, AEO, AIO and DIO are mutually exclusive or equivalent classes. The table compares their documented scopes and analytical properties, not their universal rank or effectiveness.

**Important design alternative:** if the five-column table becomes too redundant, the final Comparison may use four operational profiles (SEO, GEO, AEO, DIO) and present AIO as an umbrella/terminological layer in the title, description and graph. That option is cleaner taxonomically but makes AIO less directly comparable. Choose after building test Contributions and inspecting the resulting ORKG table.

### 11.2 AIO and AEO term-control rules

- AIO means *AI Optimization* in the original Beránek Chapter 2 comparison. Treat that usage as source-specific.
- AIO is not a stable global standard. Do not assume one universal definition across marketing, search, generative systems and AI Overview optimization.
- GEO means *Generative Engine Optimization* in the selected KDD/GEO literature.
- AEO in the main profile means *Answer Engine Optimization*. The acronym collision is demonstrable: Watanabe & Nakayashiki use AEO for *Answer Engine Optimization*, while a separate 2026 SSRN working paper uses AEO for *Agentic Engine Optimization*. See [Watanabe & Nakayashiki](https://arxiv.org/abs/2606.04362) and [Bliey & Chatwin](https://ssrn.com/abstract=7108218). The latter is cited here only as evidence of terminological ambiguity, not as a definitional or empirical authority. Full expansion is mandatory.
- The 2026 bibliometric source uses GEO as an umbrella for generative/conversational search and AEO for visibility optimization in AI-enhanced search engines. This is a documented authorial convention in that review, not a universal taxonomic rule.
- The terms Entity SEO, LLMO, Brand SEO and SEvO remain in the broader taxonomy map unless independent, comparable sources justify making them full profiles.

### 11.3 Five provisional additional dimensions

The five new dimensions are retained provisionally, now with an explicit evidential basis:

| Dimension | What it measures | Main independent evidence | Main DIO/ODI evidence |
|---|---|---|---|
| Visibility pathway / mechanism | Distinguishes crawling/indexing, retrieval, selection, reranking, citation, absorption, referral and identity reconstruction | Aggarwal et al.; Zhang et al.; Martinez | DIO Conceptual Framework; MVDIO |
| Entity resolution and reference integrity | Whether the approach identifies, distinguishes and preserves referential identity across heterogeneous sources | Moslemi et al. | Crisis of Entity Resolution; MVDIO; Reference Model |
| Temporal, relational and contextual continuity | Whether identity attributes and relationships remain coherent across change, time and observation contexts | Li et al.; temporal KG literature | Crisis of Entity Resolution; Reconstruction Failure Modes; Reference Model |
| Reconstruction-failure coverage and diagnosis | Which failure modes an approach can detect, explain or mitigate, without inferring prevalence or causation | Leung et al. (2026), EACL §3, p. 3186; §4, pp. 3187–3189; “Limitations”, p. 3194: adjacent pipeline-stage taxonomy | Reconstruction Failure Modes; Crisis of Entity Resolution; RAG application mapping. Do not equate pipeline-stage RAG errors with identity-reconstruction failures. |
| Measurement approach and evidence maturity | Underlying object of observation, methodological orientation, evidence design, reproducibility and maturity | Schulte et al.; Martinez; Watanabe & Nakayashiki; Zhang et al. | DIO Measurement Methodology; original DIO Conceptual Framework |

The fifth dimension is distinct from original **Measurability**: that row describes which outcomes and observable traces an approach measures. The new row characterizes its underlying measurement methodology—what it seeks to observe, how it constructs observations and interprets evidence, and how developed or reproducible that approach is. It is not a metric-by-metric comparison.

### 11.4 Proposed evidence semantics for individual cells

Keep the existing P/I convention where it remains useful, but expand it to avoid flattening evidence classes:

- **P — Primary-source statement:** close paraphrase from a named primary publication, with page/section locator.
- **S — Synthesis:** a multi-source statement; all relevant locators are listed.
- **I — Interpretation:** authorial analytical inference, explicitly marked as interpretation.
- **E — External research evidence:** an independent empirical, review or technical source; study type and boundary remain explicit.
- **A — AI-assisted secondary interpretation:** used only as an object of analysis, never treated as independent evidence for the original DIO claims.

For every quantitative statement, record the study setting, date of data collection, sample and design, publication date, and whether the result is descriptive, associational or causal. If the study itself reports a caveat (e.g. non-significant placebo test), preserve it.

## 12. New source-to-claim matrix

| Claim / analytical question | Core sources | Independent evidence | Qualification required |
|---|---|---|---|
| SEO optimizes web-page/document visibility through indexing, on-page and off-page activities | DIO Conceptual Framework, Chapter 2 | Veglis & Giomelakis (2020); Alcaraz-Martínez (2024); Zurmühlen & Weber (2026) | Academic SEO is not identical to commercial SEO; distinguish definition from lists of ranking factors |
| GEO targets visibility in generative-engine responses | — | Aggarwal et al. (2024); Zurmühlen & Weber (2026) | GEO terminology and operational boundaries remain unsettled |
| GEO source selection is not the same as answer-level use | — | Zhang et al. (2026); Martinez (2026) | A citation alone does not establish meaningful absorption, fidelity or influence |
| AEO can be measured through traffic/referrals, but raw growth may be confounded | — | Watanabe & Nakayashiki (2026) | One-domain study; effect suggestive, not conclusive; not a universal AEO benchmark |
| AI-search visibility varies by run, prompt and time | — | Schulte et al. (2026); Martinez (2026) | Requires repeated designs and explicit measurement configurations |
| AIO is a broad/variable label and needs source-specific scoping | DIO Conceptual Framework, Chapter 2 | Zurmühlen & Weber (2026) | Do not present one authorial use as a universal standard |
| DIO's primary object is the entity's distributed digital identity, not the entity itself | Manifest; DIO Conceptual Framework; MVDIO | Entity-matching and KG literature for problem context | Authorial conceptual claim, not external confirmation of DIO effectiveness |
| Identity resolution across heterogeneous sources, time and contexts is a real technical problem | Crisis of Entity Resolution; MVDIO | Moslemi et al. (2026); Li et al. (2023) | Problem-domain evidence does not prove DIO is the solution |
| Reconstruction failures can be classified across referential, semantic, temporal and contextual dimensions | Reconstruction Failure Modes; Reference Model | Leung et al. (2026), EACL §4, pp. 3187–3189 | DIO reconstruction failures and pipeline-stage RAG errors are different analytical levels; neither taxonomy establishes the other's coverage, prevalence or causal probability |
| Measurement approaches express different methodological orientations | DIO Measurement Methodology; DIO Conceptual Framework | Schulte et al.; Martinez; Watanabe & Nakayashiki; Zhang et al. | Describe the object of observation, unit of analysis and evidence-generation logic at a conceptual level. Do not compare individual metric catalogues or imply that the indicators across approaches form a common scale. DIO-MF is a methodological draft, not a validated protocol or composite score. |

## 13. Implementation safeguards

- Reuse the published Comparison's existing SEO/AIO/DIO Contributions where they exactly match and remain semantically correct; do not rewrite v1.
- Create new GEO and Answer Engine Optimization Contributions as source-scoped profiles with explicit citation locators and study boundaries.
- Decide whether the AIO umbrella remains a separate profile or moves to a taxonomy/annotation layer after testing the five-column layout.
- Do not use either Flipbook.so item as a cited source, claim input or bibliography entry.
- Do not use SlideShare Qwen-generated decks as independent evidence. Their value is to surface hypotheses or possible comparison categories for verification against primary sources.
- Map each of the fifteen dimensions to at least one specific source locator before creating ORKG Contributions.
- Keep the Comparison descriptive and source-attributed; it is not a systematic review unless an explicit search strategy, inclusion criteria, screening and quality appraisal are added.
- Do not assign new effectiveness scores or rank approaches.
- Describe DIO-MF as a methodological draft, not as a validated or fully operational measurement protocol.
- Preserve its non-composite principle: the methodology does not aggregate observations into a universal DIO score or maturity index.
- Treat Cross-Metric Pattern Analysis (CMPA) as a distinct cross-configuration analytical layer, not as an overall score or a substitute for interpreting the underlying observations.
- Cite DOI 10.5281/zenodo.25264409 as the Zenodo v0.1.1 Version DOI (verified against the Zenodo record API), while documenting that the GitHub methodology repository still identifies v0.1.0 as its current scholarly framework version. Do not infer repository release alignment from the Zenodo record alone.
- Do not equate every generic RAG error with a DIO Reconstruction Failure Mode. Retrieval failure, hallucination, factual error, provenance/source-quality failure and referential identity failure are distinct categories; the DIO×RAG mapping is a derived, non-normative projection, not evidence that these concepts are synonyms or causally equivalent.

## 14. Published Comparison v2 — execution record

The public graph update is complete. The Comparison's current working lineage head is [`R2004571`](https://orkg.org/resource/R2004571), and the newly published snapshot is [`R2005150`](https://orkg.org/resource/R2005150), DOI [`10.48366/R2005150`](https://doi.org/10.48366/R2005150).

The published v2 contains five profile Contributions (SEO `R2005145`, GEO `R2005146`, AEO `R2005147`, AIO* `R2005148`, DIO `R2005149`), 15 analytical dimensions and 75 non-empty cells. The source Paper corpus contains 13 works with 16 DOI/version identifiers. The published v1 snapshot `R2005107` and DOI `10.48366/R2005107` were preserved as the prior version in the same Comparison lineage.

The execution record, including the read-back results for every batch, is maintained in [`data/orkg-comparison-v2-execution-results.json`](https://github.com/dan-beranek/api-integr-runner/blob/main/data/orkg-comparison-v2-execution-results.json). The final publish workflow is [run 50913598284](https://github.com/dan-beranek/api-integr-runner/actions/runs/50913598284).

