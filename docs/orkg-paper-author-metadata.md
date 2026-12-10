# ORKG native Paper author metadata

## Purpose

ORKG Paper records expose author information through the native Paper v2 authors field. A generic graph statement using wikidata:P50 is not a substitute for that field: it does not populate the author list returned by GET /api/papers/{id} or the author profile's works listing.

The official ORKG Python client documents updates through PUT /api/papers/{id}, using the application/vnd.orkg.paper.v2+json media type. Its papers.update() method accepts authors as a replaceable Paper metadata field. This publisher follows that contract and reads the Paper back after every update.

## Canonical author record

All DIO/ODI Paper records use the existing ORKG author resource R2000438 (Daniel Beránek), with the identifiers already present in Conceptual Framework Paper R2000437:

- ORCID: 0009-0004-0050-0264
- Google Scholar: rCv4X9UAAAAJ
- LinkedIn: danielberanek
- ResearchGate: Daniel-Beranek
- Homepage: https://danielberanek.cz/

The synchronizer does not create an author resource. It accepts a Paper only when its current author list is empty or already equals this canonical record. A different non-empty author list stops the run before writes.

## Migration scope

| Paper | ORKG ID | Expected action |
| --- | --- | --- |
| Conceptual Framework | R2000437 | Verify only |
| Crisis of Entity Resolution | R2000463 | Add native author metadata |
| MVDIO | R2000482 | Add native author metadata |
| Taxonomic Note | R2000524 | Add native author metadata |

The Manifest Dataset R2000442 is not a Paper and is intentionally excluded. Its wikidata:P50 graph relation remains unchanged.

## Write safety

- Preflight checks all four Paper IDs, titles, types, permissions and current author lists before the first update.
- Each update changes only the native authors field. The official v2 update payload leaves title, research fields, identifiers, publication info, organizations, observatories and SDGs null.
- Each Paper is read back and its author list compared with the canonical author object.
- The operation is idempotent: a rerun skips Paper records already carrying the canonical author.
- No graph statements, DOI literals, visibility settings, contributions or research fields are changed.
- Production execution is manual only; merging this PR does not run the workflow.

## Maintenance

The Crisis, MVDIO and Taxonomic Note publishers call the shared author synchronizer so future reruns preserve native Paper metadata. The Conceptual Framework creator includes the author resource ID and verifies the native author list in its creation read-back.
