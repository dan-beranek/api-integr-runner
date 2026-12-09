# ORKG Manifest Dataset publication

## Purpose

This publisher registers the canonical Zenodo archival edition of the DIO/ODI Manifest as an ORKG Dataset resource. It does not create a second Paper record and does not create separate canonical works for the language projections.

Canonical source:

- Title: Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition
- DOI: 10.5281/zenodo.21610934
- Zenodo record: https://zenodo.org/records/21610934
- Resource type: Dataset
- Publication date: 2026-07-27
- Author: Daniel Beránek (ORCID 0009-0004-0050-0264)

## Graph model

One ORKG resource is created with class Dataset. It is connected to established resources and literals through explicit statements:

| Subject | Predicate | Object |
| --- | --- | --- |
| Manifest Dataset | P26 — doi | 10.5281/zenodo.21610934 (string literal) |
| Manifest Dataset | url | DOI resolver URL (anyURI literal) |
| Manifest Dataset | wikidata:P50 — author | existing Author resource R2000438 |
| Manifest Dataset | P30 — research field | existing Information Science resource R278 |
| Manifest Dataset | wikidata:P577 — publication date | 2026-07-27 (date literal) |
| Concept FW Paper R2000437 | wikidata:P144 — based on | Manifest Dataset |

The final edge mirrors the Zenodo relation Is derived from declared by the Concept FW record. It is intentionally represented once as based on, rather than duplicated with a generic citation predicate.

## Publication safeguards

The publisher:

1. verifies the canonical Zenodo title, DOI, resource type, publication date, and creator;
2. authenticates to production ORKG using repository secrets;
3. verifies the existing Dataset class, predicates, author, research field, and Concept FW Paper;
4. checks for an exact-label Dataset resource and an exact DOI literal;
5. reuses existing Author and ResearchField resources;
6. creates any missing Dataset resource, literals, and statements one at a time;
7. reads each created statement and the Dataset resource back from production and verifies the exact triples.

The workflow is workflow_dispatch only. Merging this code does not itself write to production ORKG; the workflow must be started deliberately.

The publisher is idempotent at the resource/literal/statement level and never automatically retries a POST. If a run is interrupted after a write, a later run reuses verified existing entities and continues with missing graph edges. If a write response is ambiguous, inspect ORKG by exact Manifest title and DOI before any manual retry.

## Provenance

The Manifest record metadata is sourced from Zenodo. The author node and Information Science research-field node are reused from the existing Concept FW entry. The based on edge reflects the Concept FW record's declared Is derived from relation to the Manifest.
