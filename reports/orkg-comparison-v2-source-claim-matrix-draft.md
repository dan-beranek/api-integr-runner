# ORKG Comparison v2 — Source-to-Claim Matrix

**Status:** editorial working draft on branch `orkg-comparison-v2-source-claim-matrix`  
**Scope:** planning only. No ORKG resources, Contributions, Comparison contents, DOI metadata, or publications were changed.

## 1. Release objective

Prepare a materially expanded v2 of the published ORKG Comparison:

- Current Comparison: [R2004571](https://orkg.org/resource/R2004571)
- Current published version: [R2005107](https://orkg.org/resource/R2005107)
- Current version DOI: [10.48366/R2005107](https://doi.org/10.48366/R2005107)

The v2 should retain the original discovery objective—being relevant to searches such as **SEO vs GEO vs AIO**—while improving source coverage, analytical granularity, and claim-level provenance. It must not be a cosmetic retitling.

**Working title:** *SEO vs. GEO vs. AIO: Where DIO Fits*

**Working meta description:**  
Compare SEO, GEO, AEO, AIO and DIO by optimization targets, visibility pathways, entity resolution, reconstruction and measurement. Explore their overlaps and differences through a multi-source conceptual comparison.

The title is intentionally search-oriented. It does not imply that all listed concepts are mutually exclusive or belong to one taxonomy level.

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
| *DIO/ODI Reference Model*, v0.9.0 | [10.5281/zenodo.24085589](https://doi.org/10.5281/zenodo.24085589) | Canonical machine-readable concept layer, scope notes, provenance and semantic relations | Formalized reference layer; not a completed OWL ontology or empirical validation |
| *DIO Measurement Framework / Methodology* | Concept DOI [10.5281/zenodo.25141903](https://doi.org/10.5281/zenodo.25141903); v0.1.0 DOI [10.5281/zenodo.25141904](https://doi.org/10.5281/zenodo.25141904); v0.1.1 DOI [10.5281/zenodo.25264409](https://doi.org/10.5281/zenodo.25264409) | Measurement configuration, candidate/operationalization-required/experimental status, metric maturity, construct validity and repeatability | Methodological proposal; candidate metrics must not be presented as validated measures |
| *Constraining the Commit Boundary: A DIO/ODI-Informed Authorization Guardrail for Agentic Entity Resolution* | [10.5281/zenodo.23580733](https://doi.org/10.5281/zenodo.23580733) | Optional application case for identity-preserving constraints, evidence eligibility and persistent identity-changing actions | Agentic ER application; supporting context rather than a core SEO/GEO/AIO profile |

**Version-identifier note:** the Crisis of Entity Resolution record has an earlier v1.0.0 record at [10.5281/zenodo.22257504](https://doi.org/10.5281/zenodo.22257504), whose Zenodo page reports a newer version. References in the current corpus identify v1.1.0 with DOI 10.5281/zenodo.22416026. The source-to-claim matrix should cite the exact version used, not mix the version DOI with the earlier record.

### B. Independent external literature and technical references

These sources can ground or challenge claims about approaches outside the DIO/ODI corpus.

| Source | Identifier | Intended role | Limitation |
|---|---|---|---|
| Aggarwal et al. (2024), *GEO: Generative Engine Optimization* | [10.48550/arXiv.2311.09735](https://doi.org/10.48550/arXiv.2311.09735) | Foundational GEO definition, generative-engine visibility and experimental optimization techniques | Preprint; distinguish its experimental setting from general claims about all current answer systems |
| Moslemi et al. (2026), *Heterogeneity in entity matching: A survey and experimental analysis* | [10.1016/j.datak.2026.102575](https://doi.org/10.1016/j.datak.2026.102575) | Independent entity-matching taxonomy and evidence about heterogeneous matching conditions | Supports entity-matching context, not DIO as a whole |
| Noy et al. (2019), *Industry-scale knowledge graphs: Lessons and challenges* | [10.1145/3329781.3332266](https://doi.org/10.1145/3329781.3332266) | Knowledge-graph representation, integration and operational context | Background on knowledge graphs, not direct evidence for DIO outcomes |

Further independent sources are required before finalizing the SEO, AEO, GEO and measurement profiles. In particular:
- source a defensible account of conventional SEO beyond the authorial comparison paper;
- source AEO independently and avoid assuming that AEO is identical to GEO;
- check the latest peer-reviewed and preprint GEO measurement literature;
- distinguish research findings from practitioner recommendations and platform documentation.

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
| Reconstruction-failure coverage and diagnosis | Which failure modes can the approach identify or address, and at which stage? Avoid implying that a diagnostic taxonomy proves prevalence or causation. | Reconstruction Failure Modes; Crisis of Entity Resolution; Reference Model; RAG mapping as a derived application |
| Measurement validity and evidence maturity | Are constructs operationally defined? Are measures candidate, operationalization-required, experimental or operational? Are observations repeatable and comparable across prompts, runs, platforms and time? | DIO Measurement Methodology; independent GEO/AEO measurement studies; original DIO Conceptual Framework |

The fifth dimension is deliberately distinct from **Measurability**: measurability records whether and how an approach is measured; measurement validity/evidence maturity examines whether the metric operationalizes the intended construct and whether the resulting evidence is sufficiently robust.

The five new dimensions are provisional. Merge or rename any dimension that cannot be distinguished reliably in the final source-to-claim review.

## 5. Initial source-to-claim map

| Claim family | Primary DIO/ODI sources | Independent corroboration / counterpoint | Secondary material |
|---|---|---|---|
| DIO and ODI definitions; identity as distributed representation | Manifest; DIO Conceptual Framework; MVDIO; Reference Model | Knowledge-graph and entity-identity literature | Mapping website may help locate related terms |
| SEO/AIO/DIO source-scoped contrast | DIO Conceptual Framework, Chapter 2 | Independent SEO, AEO and GEO references still to be selected | Beyond Buzzwords may suggest further categories |
| GEO optimization techniques and output visibility | — | Aggarwal et al. (2024) plus newer independent studies to be reviewed | Mapping website may identify adjacent terms |
| AEO scope and distinction from GEO | — | Independent AEO references still to be selected | Flipbooks may inspire comparison structure only |
| Entity resolution and cross-source identity integrity | Crisis of Entity Resolution; MVDIO | Moslemi et al. (2026); entity-linking and matching literature | Mapping website |
| Reconstruction failure taxonomy | Reconstruction Failure Modes; Reference Model | Independent entity-resolution/RAG literature for context | Engineering Interpretation may be examined only as an interpretation case |
| Measurement design and maturity | DIO Measurement Methodology; DIO Conceptual Framework | Independent GEO/AEO reproducibility and measurement literature still to be selected | Mapping website |
| Agentic identity-changing actions | Commit-Boundary Guardrail; Reference Model | Agentic ER, authorization and data-integrity literature | Not a core SEO/GEO/AIO profile |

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
5. Create a new version of Comparison R2004571 only after the table is complete, read-back verified, and editorially approved. Preserve v1 and its DOI unchanged.

The ORKG Academy confirms that a Comparison can combine Contributions from multiple already-recorded Papers and that published Comparisons are persistent; revisions require a newer version. See:
- https://academy.orkg.org/courses/comparison-course.html
- https://orkg.readthedocs.io/en/latest/client/comparisons.html

## 8. Required work before v2 publication

- [ ] Verify the exact current version DOI and page locators for every DIO/ODI source.
- [ ] Inspect the full text of the primary DIO/ODI papers, not only abstracts or repository summaries.
- [ ] Verify the full contents and bibliographic identity of the two SlideShare secondary materials; retain their secondary status.
- [ ] Select independent SEO, AEO and GEO sources, prioritizing primary research, peer-reviewed literature and authoritative technical documentation.
- [ ] Review independent GEO/AEO measurement and reproducibility studies, distinguishing publication date from the dates of experiments/data collection.
- [ ] Finalize the term hierarchy and the comparison columns.
- [ ] Complete the 15-dimension source-to-claim matrix with section/page-level locators.
- [ ] Validate that every proposed comparison cell is supported and that each source is represented accurately.
- [ ] Record the exact v1-to-v2 change log.
- [ ] Run ORKG preflight, integrity and read-back checks before any publication action.

## 9. Editorial conclusion

The rationale for v2 is the combination of:

1. a broader, explicitly layered DIO/ODI primary publication corpus;
2. a finer-grained comparison model;
3. independent literature for SEO, GEO, AEO and adjacent technical fields;
4. claim-level source traceability;
5. a clearer position for DIO within a wider taxonomy of digital optimization practices.

The two Flipbook.so examples are design inspiration only. They are not references, evidence, or inputs to the claim matrix.
