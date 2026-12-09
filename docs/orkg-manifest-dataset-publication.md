# ORKG Manifest Dataset publication

## Purpose

This publisher registers the canonical Zenodo archival edition of the DIO/ODI Manifest as an ORKG Dataset resource and models its three secondary distribution layers as separate DCAT Distribution resources. It does not create a second Paper record, assign DOI identifiers to platform pages, or create separate canonical works for the language projections.

## Canonical archival source

- Title: Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition
- DOI: 10.5281/zenodo.21610934
- Zenodo record: https://zenodo.org/records/21610934
- Resource type: Dataset
- Publication date: 2026-07-27
- Author: Daniel Beránek (ORCID 0009-0004-0050-0264)

The Zenodo record remains the only canonical archival and citable identity. The Hugging Face dataset card explicitly identifies itself as a secondary distribution layer, not a new canonical publication:
https://huggingface.co/datasets/danielberanek/manifest-digital-identity-optimization

## Graph model

The canonical Manifest is one ORKG resource with class Dataset. It has five metadata statements and three explicit Distribution relationships.

| Subject | Predicate | Object |
| --- | --- | --- |
| Manifest Dataset | P26 — doi | 10.5281/zenodo.21610934 (string literal) |
| Manifest Dataset | url | Zenodo DOI resolver (anyURI literal) |
| Manifest Dataset | wikidata:P50 — author | existing Author resource R2000438 |
| Manifest Dataset | P30 — research field | existing Information Science resource R278 |
| Manifest Dataset | wikidata:P577 — publication date | 2026-07-27 (date literal) |
| Manifest Dataset | P188081 — distribution | Hugging Face Distribution |
| Manifest Dataset | P188081 — distribution | Kaggle Distribution |
| Manifest Dataset | P188081 — distribution | ResearchGate Distribution |
| Concept FW Paper R2000437 | wikidata:P144 — based on | Manifest Dataset |

Each distribution node uses the ORKG class C124009 (Distribution), mapped to http://www.w3.org/ns/dcat#Distribution. Each node has a url statement with an xsd:anyURI landing-page literal and a description statement with an xsd:string literal.

### Distribution nodes

| Distribution resource | Role and metadata | Access page |
| --- | --- | --- |
| Manifest DIO/ODI — Hugging Face distribution layer | Dataset layer for machine learning; dataset card, metadata, viewer, and programmatic access. Version 1.0.3. | https://huggingface.co/datasets/danielberanek/manifest-digital-identity-optimization |
| Manifest DIO/ODI — Kaggle interactive data layer | Interactive layer for browsing, searching, and basic structural comparison of 16 language versions and one hub document. | https://kaggle.com/datasets/seocopydanielberanek/digital-identity-optimization-dio-manifest |
| Manifest DIO/ODI — ResearchGate scholarly distribution layer | Secondary distribution for the academic community. | https://www.researchgate.net/publication/410907212_Manifest_of_Digital_Identity_Optimization_DIO_and_Ontology_of_Digital_Identity_ODI_Canonical_Multilingual_Edition |

The pages above are platform landing pages, not direct binary file URLs. The publisher therefore uses the established ORKG url predicate for those access pages; it does not mislabel them as direct download url values. If direct file endpoints become relevant later, they can be added as separate metadata.

The P188081 distribution predicate is repeatable and is intended for linking a Dataset to its available Distribution resources. ORKG's C124009 class maps to the W3C DCAT Distribution class. This lets each platform layer become an independently addressable graph node.

The final based on edge mirrors the Zenodo relation Is derived from declared by the Concept FW record. It is intentionally represented once rather than duplicated with a generic citation predicate.

## Publication safeguards

The publisher:

1. verifies the canonical Zenodo title, DOI, resource type, publication date, and creator;
2. authenticates to production ORKG using repository secrets;
3. verifies the existing Dataset and DCAT Distribution classes, predicates, Author, ResearchField, and Concept FW Paper;
4. checks exact-label resources, DOI literals, distribution URLs, and any pre-existing distribution metadata before the first write;
5. reuses existing Author and ResearchField resources;
6. creates any missing Dataset/Distribution resources, literals, and statements one at a time;
7. reads every created statement and every Distribution resource back from production and verifies the exact graph triples.

The workflow is workflow_dispatch only. Merging this code does not itself write to production ORKG; the workflow must be started deliberately.

The publisher is idempotent at the resource/literal/statement level and never automatically retries a POST. If a run is interrupted after a write, a later run reuses verified existing entities and continues with missing graph edges. If a write response is ambiguous, inspect ORKG by exact Manifest title, DOI, and the affected distribution labels before any manual retry.

## Provenance

The Manifest record metadata is sourced from Zenodo. The Hugging Face distribution description is grounded in its public dataset card. The Kaggle and ResearchGate roles and URLs are taken from the canonical Manifest's coordinated distribution-layer description. The Author and Information Science resources are reused from the existing Concept FW entry. The based on edge reflects the Concept FW record's declared Is derived from relation to the Manifest.
