# ORKG — DIO/ODI Reference Model relationships

## Scope

This publisher projects relationships from the pinned DIO/ODI Reference Vocabulary v0.2.2, stored in the repository at vocabulary/dio-odi-skos.ttl, source commit 6fbc2af4b7b4c211401a51f7a04eb3edf27a9770. The vocabulary remains the semantic source of truth.

It operates only on the 40 existing ORKG concept resources. It does not create or modify concepts, Papers, Contributions, citations, authors, or publication metadata.

## Normalized projection

The Turtle source contains 85 explicit relationship triples:

| Source predicates | Source assertions | ORKG predicate | Unique projected edges |
|---|---:|---|---:|
| skos:related | 49 | P15001 — related to | 29 |
| dcterms:hasPart + dcterms:isPartOf | 12 | P17 — has part | 6 |
| skos:broader + skos:narrower | 24 | P231048 — has subcategory | 12 |
| **Total** | **85** | | **47** |

The projection normalizes inverse/symmetric source assertions to one directed ORKG edge per conceptual pair. For hierarchy, the direction is parent to child. For part-whole relations, the direction is whole to component. The existing ORKG has part predicate documents isPartOf as its reverse property.

The 12 hierarchy edges already exist from the earlier Reconstruction Failure Taxonomy publication. They are reused, not duplicated. The expected initial delta is therefore 35 newly created edges, subject to the live preflight.

## Safety and verification

Before the first write, the publisher:

1. Fetches the pinned Turtle file and checks its vocabulary version, all 40 concept labels and the expected source relation counts.
2. Verifies all 40 exact ORKG resource IDs, labels, canonical URIs and Concept classes.
3. Verifies the three existing ORKG predicates.
4. Reads the outgoing statements for every involved concept and rejects duplicate expected edges.

It then creates only missing edges and verifies each newly created statement by read-back. Existing unrelated relationships are reported, not deleted or rewritten. The publisher is idempotent and does not retry failed writes automatically.

## Manual production run

GitHub Actions workflow: **ORKG Publish Reference Model Relationships**.

The workflow is manually dispatched by the repository owner after the code PR is merged. The publisher does not run as part of CI.
