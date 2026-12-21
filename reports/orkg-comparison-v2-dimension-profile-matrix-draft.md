# ORKG Comparison v2 — Dimension × Profile Matrix (working draft)

**Status:** editorial working matrix; not approved for ORKG import  
**Related work:** [Source-to-Claim Matrix](./orkg-comparison-v2-source-claim-matrix-draft.md)  
**Profiles:** SEO · GEO · Answer Engine Optimization (AEO) · source-scoped AIO* · DIO  
**Dimensions:** 10 carried forward from v1 + 5 proposed additions

> This matrix is a research/design instrument. It is not a set of validated scores, rankings, or universal definitions. “Not specified” means only that the selected source set does not establish the point; it must not be interpreted as evidence that an approach cannot address it.

## 1. Evidence notation and profile anchors

- **P** — statement or close paraphrase from a primary source with locator.
- **E** — independent external literature or technical evidence; scope and study design remain explicit.
- **S** — synthesis across more than one cited source.
- **I** — analytical interpretation; not represented as a source statement.
- **NS** — not specified in the selected sources; not a claim of incapability.
- **A** — AI-assisted secondary interpretation; excluded from evidential support.

Profile anchors:

| Key | Profile | Primary comparison anchor |
|---|---|---|
| SEO | Search Engine Optimization | Beránek (2026), Chapter 2, §§2.1–2.2.6; supported by Veglis & Giomelakis (2020), Alcaraz-Martínez (2024), Zurmühlen & Weber (2026) |
| GEO | Generative Engine Optimization | Aggarwal et al. (KDD 2024); supported by Martinez (2026), Schulte et al. (2026), Zhang et al. (2026), SIGIR 2026 study |
| AEO | Answer Engine Optimization | Watanabe & Nakayashiki (2026); scoped against Zurmühlen & Weber (2026) |
| AIO* | AI Optimization, as used in Beránek (2026), Chapter 2 | Existing v1 source-scoped AIO Contribution; it is not a globally standardized category |
| DIO | Digital Identity Optimization | Beránek DIO Conceptual Framework; Manifest; MVDIO; Crisis of Entity Resolution; Reconstruction Failure Modes; Reference Model; DIO Measurement Methodology |

**AIO* scope note:** AIO is retained as a visible source-scoped profile for continuity and query relevance. In this Comparison it is an editorial umbrella term for related AI-mediated visibility practices. It is not asserted to be a universally standardized or taxonomically equivalent peer of GEO, AEO or DIO. The AEO profile means *Answer Engine Optimization*, not *Agentic Engine Optimization*.

## 2. Original ten dimensions

| Dimension | SEO | GEO | AEO | AIO* | DIO |
|---|---|---|---|---|---|
| **1. Primary optimization object** | **[P/E]** Web documents/pages and their URLs; content and technical properties contribute to discoverability and ranking. | **[E]** Source content made available to a generative retrieval pipeline; the relevant unit may be a page, passage or context item, depending on the system and study. | **[E]** A corpus of web pages/content prepared for answer-engine discovery and referral. The field study operationalizes interventions at page/corpus level; not a universal AEO definition. | **[P]** Information, especially content chunks; passages, snippets and embeddings are discussed as content and machine representations (Beránek, §2.1–2.2.1). | **[P]** An entity’s distributed digital identity/representational state—not the entity itself. This includes representations distributed across sources and contexts. |
| **2. Visibility locus** | **[P/E]** Search indexes and ranked search-result pages; ranking position is distinguished from the underlying document. | **[E]** Generative answers: source selection, citation, prominence, factual absorption and answer-level contribution are distinct locations/outcomes. | **[E]** Answer-engine responses and their outbound referrals; citations and clicks must not be conflated. | **[P]** Passages surfaced in retrieval-and-generation pipelines and references/citations in generated responses. Retrieval into a pipeline is not equivalent to visible citation. | **[P/S]** Entity representations across human interpretation, pre-AI technical structures and AI-mediated reconstruction. |
| **3. Optimization objective** | **[P/E]** Improve document discoverability and ranking for relevant queries. | **[E]** Increase source presence, likelihood of citation or influence on generated answers; reported effects depend on the experimental context. | **[E]** Increase visibility and useful referral from answer engines while distinguishing intervention effects from general platform growth. | **[P]** Increase the likelihood that a source is cited, quoted or referenced in AI-generated responses, as characterized in the original Chapter 2. | **[P]** Improve the conditions under which an entity’s distributed identity is correctly, consistently and appropriately reconstructed by relevant observers. |
| **4. Approach / intervention logic** | **[P/E]** Keyword research, crawlability/indexing, on-page quality and off-page/link signals; the mix varies by SEO subdomain. | **[E]** Content and source interventions tested in GEO studies include citations, statistics and authoritative phrasing; later reviews warn that generic tactics transfer poorly and can impair retrieval. | **[E]** One field study tested a bundle: URL canonicalization, demand mining from AI-bot 404 logs/new pages, question-form titles, standalone answer summaries and an SEO-protection rule. It does not isolate each tactic. | **[P]** Content authority, factual accuracy, source trustworthiness, structured data and alignment with retrieval patterns are discussed in Beránek’s source-scoped profile. | **[P/S]** Entity resolution, structured data, knowledge-graph schemas and coherence/alignment among representations. The intervention must be tied to a defined DIO problem and observation domain. |
| **5. Boundedness of target** | **[P/I]** The principal target is a set of publisher-controlled pages/site infrastructure, but off-page links and external ranking systems create dependencies beyond the site. | **[E/I]** The visible outcome depends on external, changing retrieval and generation contexts; source selection and answer composition are not fully publisher-controlled. | **[E/I]** Page-level interventions can be bounded within one site, while answer-engine behaviour and platform referral remain externally controlled. The cited field study is one domain, one dominant engine. | **[P]** The source describes a less sharply bounded information target assembled across pages, domains and formats. | **[P]** The identity target is distributed across surfaces and systems, with incomplete control by the entity or its representative. |
| **6. Transparency of system behaviour** | **[P]** General ranking logic is relatively understood, but detailed ranking factors and weights remain opaque in the original source. | **[E]** Commercial generative retrieval/ranking pipelines are partially observable; retrieval, reranking, context allocation and generation may not be exposed. | **[E]** Answer-engine source selection and referrals can be observed through some outputs/logs, but internal selection logic is not directly exposed by the cited field study. | **[P/I]** The original profile describes citation criteria as less transparent and variable; AIO itself has no single stable technical definition. | **[P]** Multiple external systems contribute to reconstruction; the source states there is no single DIO algorithm. |
| **7. Measurability** | **[P/E]** Search Console, rank tracking and testing are named in the original source; these are different measurement constructs, not interchangeable indicators. | **[E]** Citation rates, prominence, retrieval inclusion and answer-level use can be measured under defined prompts and repeated runs; no single metric captures all outcomes. | **[E]** First-party analytics and server logs can measure referrals; an on-domain control helps separate intervention from platform growth. Citation and click-through remain distinct outcomes. | **[P]** The original profile describes measurement as limited and fragmented and mentions citation tracking and partial AI Overview reporting. | **[P/S]** Measurement is proxy-based and multi-layered. Examples in the original source include entity coverage, mentions, sentiment and recommendation frequency; they do not form a validated universal identity score. |
| **8. Intervention scope** | **[P]** Primarily the website and its technical infrastructure, with off-site link outreach. | **[E/I]** Content/source material available to the retrieval pipeline and the contexts in which it may be retrieved, ranked, cited or used. Complete control is not implied. | **[E]** The cited field study acts on a defined site corpus and page templates; its SEO guard limits changes to pages already earning organic traffic. This is a case, not a canonical scope definition. | **[P]** Owned and off-site content and authority signals; signals may be influenced without being controlled by the practitioner. | **[P/S]** Multiple identity surfaces, including structured data, profiles, media, review sites and databases. This does not imply complete coverage or control of every surface. |
| **9. Correction of the failure described** | **[P]** The original source discusses ranking drops and penalties and proposes recovery over weeks to months; it provides no comparative recovery data. | **[E/NS]** GEO studies measure visibility/citation/absorption outcomes, but a general, validated procedure for correcting identity substitution or cross-source identity failure is not established by the selected GEO sources. | **[E/NS]** The selected AEO field study measures referral and SEO-safety outcomes; it does not define a general protocol for correcting entity-identity reconstruction failures. | **[P/NS]** The original AIO profile discusses citation and answer visibility; a standardized method for correcting referential identity errors is not established there. | **[P/S]** The corpus discusses identity conflation and misattribution and the need for cross-platform correction. It does not establish a universal correction time or measured recovery probability. |
| **10. Skill requirements** | **[P]** Technical optimization, content strategy and link acquisition are described as coherent areas of specialization. | **[E/I]** Requires understanding of generative retrieval/answer systems, content/source interventions and experimental measurement; the skill set is evolving rather than standardized. | **[E/I]** The selected field study requires content engineering plus first-party analytics/log analysis and counterfactual measurement; this is study-specific, not a canonical occupational profile. | **[P]** The original profile names AI behaviour, E-E-A-T and structured data as relevant skill areas. | **[P]** The source identifies human-facing interpretation, pre-AI technical representation and AI-mediated reconstruction; related practice draws on entity resolution, structured data and knowledge graphs. |

## 3. Five proposed new dimensions

| New dimension | SEO | GEO | AEO | AIO* | DIO |
|---|---|---|---|---|---|
| **11. Visibility pathway / mechanism** | **[E/S]** Crawling → indexing → query matching/ranking → result display/click. Keep discoverability and ranking separate from downstream outcomes. | **[E]** A multistage, partially observable pipeline: search activation, crawling/indexing, retrieval, reranking/context allocation, citation, prominence, absorption, fidelity and user behaviour. | **[E]** Answer-engine discovery/answer presentation → possible source link/referral. The available field study focuses on referral outcomes and uses page-level interventions; it does not expose a universal internal pipeline. | **[P/I]** The original source discusses information retrieved and cited in answer-generation pipelines. Treat it as source-specific umbrella wording, not a separately validated process model. | **[P/S]** Distributed representations → observation/retrieval → interpretation and identity reconstruction. This is a conceptual mechanism, not a claim that all observers follow one identical linear pipeline. |
| **12. Entity resolution and reference integrity** | **[I/NS]** Entity-based and semantic SEO exist, but the selected conventional SEO sources do not establish cross-system referential continuity as the defining object of SEO. | **[E/NS]** GEO sources may retrieve and cite sources, but the selected literature does not establish a general framework for preserving an entity’s referential identity across heterogeneous records. | **[E/NS]** The selected AEO study concerns page optimization and referral measurement; entity disambiguation and identity continuity are not its evaluated constructs. | **[P/NS]** The original AIO profile emphasizes content chunks and citation; it does not specify a formal entity-resolution model. | **[P/S]** Central DIO concern: distinguish the entity from its representations and preserve legitimate reference across sources, languages, contexts and time; MVDIO introduces Referential Continuity and Identity-Preserving Constraints. |
| **13. Temporal, relational and contextual continuity** | **[I/NS]** Page freshness and link changes can be relevant, but the selected baseline does not provide a general model of identity continuity through entity change. | **[E/NS]** Freshness/context may affect retrieval and answer composition; that is not equivalent to preserving the identity of a changing entity across representations. | **[E/NS]** The field study includes page/URL changes and SEO protection but does not operationalize referential continuity or relational state over time. | **[P/NS]** The original AIO profile addresses content and retrieval patterns; temporal identity continuity is not specified as a separate construct. | **[P/S]** MVDIO, Crisis and the Reference Model address referential continuity, temporality, relationship and contextual adequacy. Keep Semantic Connectome dimensions non-sequential; the model is not a linear pipeline. |
| **14. Reconstruction-failure coverage and diagnosis** | **[P/NS]** The original SEO profile addresses ranking drops and penalties. It does not map those to the DIO reconstruction-failure taxonomy. | **[E/NS]** GEO research distinguishes retrieval, citation, absorption and fidelity errors, but these must not be equated automatically with DIO Reconstruction Failure Modes. | **[E/NS]** The selected AEO study reports referral/traffic and SEO-safety outcomes; it does not diagnose the DIO reconstruction-failure taxonomy. | **[P/NS]** The original AIO profile discusses visibility and citation; it does not define a failure taxonomy for referential, semantic, temporal and contextual reconstruction. | **[P]** The DIO/ODI corpus proposes a non-exclusive 1→4→8 taxonomy: Referential (4 leaves), Semantic Coherence (1), Temporal (2), Contextual Adequacy (1). Identity Collapse is phenomenon-level; Semantic Vulnerability is a robustness/risk property, not a realized failure leaf. |
| **15. Measurement validity and evidence maturity** | **[E/I]** Conventional SEO has mature operational indicators for ranking/traffic, but those indicators do not in themselves measure referential identity or answer-level absorption. | **[E]** Measurement needs repeated prompts/runs/time, controls and separate outcomes for retrieval, citation, prominence, absorption, fidelity and behaviour. Current causal evidence remains context-bound. | **[E]** AEO field evidence illustrates the value of first-party data and on-domain controls, but the 1.82× estimate is suggestive rather than conclusive (placebo p=0.16); single-domain and bundle limitations remain. | **[P/I]** The original source describes fragmented measurement; its AIO umbrella does not itself specify validated constructs or a reproducible metric protocol. | **[P]** DIO Measurement Methodology v0.1.0 (Version DOI 10.5281/zenodo.25141904) and v0.1.1 (Version DOI 10.5281/zenodo.25264409) share Concept DOI 10.5281/zenodo.25141903. The current GitHub repository's framework metadata still labels its snapshot v0.1.0 / methodological_draft; v0.1.1 is confirmed by Zenodo but repository-release alignment remains to be reconciled. The current 12-metric catalogue has 6 candidate, 5 operationalization-required, 1 experimental, 0 operational. It is multi-metric and non-composite; CMPA is a separate analytical layer, not a metric or score. |

## 4. Critical reading notes

### 4.1 Do not conflate visibility stages

The GEO survey's visibility vector separates discoverability/retrieval, context exposure, citation, prominence, absorption, fidelity and behavioural/economic outcome. A citation does not prove that the source materially contributed to the answer; answer absorption does not prove that a user clicked; referral traffic does not prove durable discoverability. These must remain separate constructs.

### 4.2 AEO evidence: preserve the effect estimate and its uncertainty

Watanabe & Nakayashiki (2026) use an on-domain treated/control design for a large page corpus. Their interrupted-time-series model estimates a 1.82× level shift (95% CI 1.31–2.54; HAC p=0.001), but the conservative placebo-in-time permutation test is p=0.16. The authors call the effect suggestive, not conclusive. The intervention is a bundle and the study is one domain / one dominant answer engine; it does not establish a universal AEO playbook.

### 4.3 The bibliometric paper's search window

Zurmühlen & Weber's article was published on 6 November 2026, but its underlying search was run on 8 December 2025 and covers publications from 2015–2025. All records had to include an AI-related term, while SEO was one of multiple alternatives in the search block. The authors acknowledge this can bias the observed SEO-specific share and contribute to the limited presence of GEO terms. Use the paper as a map of a bounded corpus, not as proof that no other research exists.

### 4.4 DIO taxonomy is not a universal error classifier

The four DIO reconstruction-failure branches and eight leaves are a conceptual diagnostic taxonomy. They do not establish prevalence, causal probabilities or validated detection performance. Do not treat generic RAG errors (hallucination, retrieval failure, factual error, provenance errors) as synonyms of DIO failure modes.

### 4.5 DIO-MF is not a composite index

No metric should be presented as validated or operational. Metric configurations, element-level evidence, distributions, provenance and cross-metric relationships are the research objects. CMPA is an analysis layer, not a thirteenth metric and not a composite DIO score.

## 5. Required source locators before ORKG materialization

This matrix is ready for editorial review but **not ready for ORKG import**. Before creating or updating any Contribution:

1. Verify the existing v1 source locators for the 10 original dimensions against Beránek (2026), v1.1.0, Chapter 2, pp. 4–7.
2. Add section/page locators for every MVDIO, Crisis, Reconstruction Failure Modes, Reference Model and DIO-MF claim.
3. For each independent paper, record the study type and exact section/figure/table where the comparison value is supported.
4. Distinguish the paper's publication date from its data-collection/search date.
5. Where a cell is marked NS, keep that wording unless a specific source establishes otherwise.
6. Have a final editorial pass for non-overlap among the 15 dimensions and the five profile levels.

## 6. Core references

### DIO/ODI primary sources

- Beránek, D. (2026). *Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search*, v1.1.0. https://doi.org/10.5281/zenodo.23305929
- Beránek, D. (2026). *The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions*, v1.1.0. https://doi.org/10.5281/zenodo.22416026 (original primary PDF also archived in v1.0.0: https://doi.org/10.5281/zenodo.22257504)
- Beránek, D. (2026). *Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity*. https://doi.org/10.5281/zenodo.23226205
- Beránek, D. (2026). *From Entity Resolution Anomalies to Reconstruction Failure Modes: A Taxonomic Note Following Minimum Viable DIO*. https://doi.org/10.5281/zenodo.23269323
- Beránek, D. (2026). *DIO/ODI Reference Model*, v0.9.0. Concept DOI: https://doi.org/10.5281/zenodo.23272897; version DOI: https://doi.org/10.5281/zenodo.24085589
- Beránek, D. (2026). *DIO Measurement Methodology*, v0.1.0. Concept DOI: https://doi.org/10.5281/zenodo.25141903; version DOI: https://doi.org/10.5281/zenodo.25141904

### Independent SEO / GEO / AEO / technical sources

- Veglis, A., & Giomelakis, D. (2020). Search Engine Optimization. *Future Internet*, 12(1), 6. https://doi.org/10.3390/fi12010006
- Alcaraz-Martínez, R. (2024). Identification of Positioning Factors in Academic SEO (ASEO) through a Scoping Review. https://doi.org/10.1344/bid2024.53.02
- Aggarwal, P., et al. (2024). GEO: Generative Engine Optimization. *KDD 2024*. https://doi.org/10.1145/3637528.3671900
- Zurmühlen, L.-A., & Weber, P. (2026). Positioning SEO in the Research Field of AI in Web Search. *Future Internet*, 18(11), 610. https://doi.org/10.3390/fi18110610
- Schulte, A., Bleeker, M., & Kaufmann, M. (2026). Don't Measure Once. https://arxiv.org/abs/2604.07585
- Zhang, J., He, Z., & Yao, Y. (2026). From Citation Selection to Citation Absorption. https://arxiv.org/abs/2604.25707
- Watanabe, K., & Nakayashiki, K. (2026). Disentangling Answer Engine Optimization from Platform Growth. https://arxiv.org/abs/2606.04362
- Martinez, O. (2026). Optimizing Visibility in Generative Engines: A Critical Survey of GEO (2023–2026). https://arxiv.org/abs/2607.14035
- Vishwakarma, A., Kumar, V., & Jamidar, A. (2026). What Gets Cited: Competitive GEO in AI Answer Engines. *SIGIR '26*. https://doi.org/10.1145/3805712.3808445
- Moslemi, M. H., et al. (2026). Heterogeneity in Entity Matching: A Survey and Experimental Analysis. *Data & Knowledge Engineering*, 164, 102575. https://doi.org/10.1016/j.datak.2026.102575
- Li, X., et al. (2023). Entity Alignment for Temporal Knowledge Graphs via Adaptive Graph Networks. *Knowledge-Based Systems*, 274, 110631. https://doi.org/10.1016/j.knosys.2023.110631
- Noy, N. F., et al. (2019). Industry-Scale Knowledge Graphs: Lessons and Challenges. *Queue*, 17(2), 48–75. https://doi.org/10.1145/3329781.3332266
