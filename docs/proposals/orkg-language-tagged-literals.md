# ORKG backend proposal: language-tagged RDF literals

**Status:** implementation proposal prepared from a read-only audit of the current `TIBHannover/orkg-backend` default branch.  
**Upstream status:** not submitted; the connected GitHub account has read-only access to `TIBHannover/orkg-backend`.  
**Scope:** preserve RDF 1.1 language-tagged literal identity across the ORKG REST API, domain model, Neo4j persistence, RDF import, statement deduplication and RDF export.

## 1. Problem statement

The current ORKG `Literal` model stores a lexical `label` and a `datatype`, but no language tag. The REST create/update request and representation expose the same pair. Neo4j persists the datatype but has no language property.

The RDF importer reads RDF4J's literal label and datatype, but does not copy the literal's language tag. Its statement existence check uses the literal's lexical label only. The RDF exporter serializes a literal from its label and datatype, without a language-tagged-literal branch.

This creates a loss of RDF information and a collision risk: two RDF literals with identical lexical text but different language tags are not distinguishable by the current import deduplication path.

RDF 1.1 treats a language-tagged literal as a distinct RDF literal whose datatype is `rdf:langString` and which carries a language tag. The tag is not merely display metadata.

## 2. Proposed domain invariant

Extend the domain model with an optional language tag:

```kotlin
data class Literal(
    // existing fields
    val label: String,
    val datatype: String = "xsd:string",
    val language: String? = null,
    // remaining existing fields
)
```

The exact placement and naming should follow the project's compatibility conventions. The invariant should be:

- No language tag: preserve existing datatype behavior, including the default `xsd:string`.
- Language tag present: the RDF value is a language-tagged string and its effective RDF datatype is `rdf:langString`.
- Reject a language tag combined with an incompatible explicit datatype.
- Reject `rdf:langString` without a valid language tag.
- Validate tags against BCP 47 / RFC 5646 using a standards-aware validator; do not implement a partial hand-written regex.
- Language-tag comparison is case-insensitive, as required by RDF semantics. Preserve a documented representation policy for the lexical form of the tag; do not silently conflate tag identity with display casing.

The API should distinguish an omitted datatype from an explicitly supplied datatype when a language tag is present. One compatible request strategy is to make the create DTO's datatype nullable and resolve the effective default centrally: `rdf:langString` when `language` is supplied, otherwise the existing `xsd:string`. Existing clients that omit both fields retain today's behavior.

## 3. REST/API contract

Extend `CreateLiteralRequest`, `UpdateLiteralRequest` and `LiteralRepresentation` with an optional `language` field.

Example request:

```json
{
  "label": "identity",
  "language": "en"
}
```

Expected RDF meaning:

```turtle
"identity"@en
```

Expected representation should expose the language tag explicitly and return the effective datatype consistently. For existing untagged literals, `language` is absent or null according to the API's established null-serialization convention.

Update semantics:
- The update DTO must represent three states, not just a nullable Kotlin `String?`: field absent = leave unchanged; explicit null = clear; string = set. Use the project's accepted tri-state JSON-field pattern (for example, a JSON nullable wrapper) rather than conflating absent and null during deserialization.
- Explicit null clears the language tag only if the resulting datatype is valid without it.
- Changing language or datatype must revalidate the complete resulting literal state.
- Preserve the existing authorization, modifiability and extraction-method rules.

Update the OpenAPI/schema documentation and REST JSON tests. Existing API consumers must continue to parse responses when the new optional property is present.

## 4. Domain and persistence propagation

Propagate `language` through all layers that currently carry `label` and `datatype`:

- `Literal` domain entity.
- `CreateLiteralUseCase.CreateCommand` and `UpdateLiteralUseCase.UpdateCommand`.
- `LiteralService` validation and update application.
- REST representation adapters.
- `Neo4jLiteral` mapping and `SpringDataNeo4jLiteralAdapter`.
- In-memory fixtures, entity factories, test fixtures and repository contracts.

Neo4j should store an optional `language` property on Literal nodes. Existing nodes without this property remain valid and represent untagged literals. No inferred backfill should be attempted: a missing historical tag is not evidence that a particular language was intended.

## 5. RDF import

In `RdfTripleProcessor`, propagate RDF4J's language value as well as the lexical label and datatype when constructing a Literal.

The importer must preserve the distinction between:
- plain `xsd:string` literal,
- language-tagged `rdf:langString` literal,
- other typed literals such as `xsd:date` or `xsd:anyURI`.

Do not reconstruct a language tag from the datatype URI or from the text. Read it from the RDF4J Literal API.

## 6. Statement deduplication and literal identity

The current literal-object import path searches statements by `objectLabel` only. Extend the exact-match path so literal identity includes at least:

`(lexical form, effective datatype, language tag)`

For language tags, compare case-insensitively. For untagged values, language must be null/absent. Keep `object_label` as a useful broad search filter for existing API clients, but do not use it as the sole identity check in RDF import.

Propagate the exact-match fields through:
- `StatementUseCases` and `StatementRepository` contracts,
- `StatementService`,
- Neo4j and in-memory statement adapters,
- the RDF importer.

Tests must prove that:
- `"identity"@en` and `"identity"@cs` create distinct Literal identities and statements;
- `"identity"@en` and `"identity"@EN` are treated as the same RDF literal for deduplication;
- `"identity"^^xsd:string` remains distinct from `"identity"@en`;
- repeated import of the same RDF graph is idempotent;
- existing untagged data continues to deduplicate as before.

## 7. RDF export

Export must reconstruct the RDF4J language-tagged literal when `language` is present, rather than appending a language suffix to a datatype-typed string manually.

Prefer RDF4J's `ValueFactory` and N-Triples/Turtle serializers for literal construction and escaping. This avoids separate, potentially divergent serialization rules in `RDFService.rdfModelForResource`, `GeneralStatement.toNTriple` and `serializeThing`.

For untagged literals, preserve existing datatype export behavior. For language-tagged literals, the emitted RDF must round-trip as the same lexical form, language tag and `rdf:langString` datatype.

## 8. Required test matrix

| Layer | Required coverage |
|---|---|
| REST create/read | Optional language field; backward-compatible untagged request/response |
| REST update | Set, change, clear and reject invalid language/datatype combinations |
| Validation | Valid BCP 47 tags; malformed tags; language tag with incompatible datatype |
| Domain | Effective datatype and language invariant |
| Neo4j | Persist/read optional language; legacy node without language |
| In-memory adapter | Same equality and lookup behavior as Neo4j |
| RDF import | Preserve RDF4J language and datatype |
| Deduplication | Distinct languages; case-insensitive tag identity; idempotent repeated import |
| RDF export | N-Triples and RDF model export preserve language tags |
| Round trip | RDF input → ORKG graph → RDF output retains lexical form, language and datatype |

## 9. Implementation sequence

1. Agree on the domain invariant and API field contract.
2. Add the optional field to the domain model, commands, REST DTOs and representation.
3. Add Neo4j mapping and backward-compatible persistence tests.
4. Extend literal-object exact matching through repository contracts and both adapters.
5. Update RDF import to carry language.
6. Update RDF export to construct and serialize language-tagged RDF4J literals.
7. Add end-to-end round-trip and repeated-import idempotency tests.
8. Update API documentation and release notes.

## 10. DIO/ODI relevance and scope boundary

DIO/ODI's currently approved ORKG projection is English-only. Its 85 canonical lexical annotations remain language-tagged `@en` in the authoritative SKOS vocabulary, while the current ORKG definition projection deliberately stores the English lexical value as `xsd:string`. Therefore this backend proposal is not a blocker for the approved 32-definition publication plan.

The extension is nevertheless important for general ORKG RDF fidelity and for future multilingual or other language-tagged research vocabularies. The DIO/ODI integration must not pretend that the current ORKG `xsd:string` projection preserves RDF language tags.

## 11. Read-only source audit

The proposal was checked against the current default branch of `TIBHannover/orkg-backend`, including:

- `graph/graph-adapter-input-rest-spring-mvc/.../LiteralController.kt`
- `graph/graph-adapter-input-representations/.../LiteralRepresentationAdapter.kt`
- `graph/graph-adapter-input-representations/.../Representations.kt`
- `graph/graph-core-model/.../Literal.kt`
- `graph/graph-ports-input/.../LiteralUseCases.kt`
- `graph/graph-core-services/.../LiteralService.kt`
- `graph/graph-adapter-output-spring-data-neo4j/.../Neo4jLiteral.kt`
- `graph/graph-adapter-output-spring-data-neo4j/.../SpringDataNeo4jLiteralAdapter.kt`
- `graph/graph-ports-input/.../StatementUseCases.kt`
- `graph/graph-ports-output/.../StatementRepository.kt`
- `graph/graph-adapter-output-spring-data-neo4j/.../SpringDataNeo4jStatementAdapter.kt`
- `data-import/data-import-core-services/.../RdfTripleProcessor.kt`
- `data-export/data-export-core/.../RDFService.kt`

This document is a proposal, not an upstream implementation or an accepted ORKG design decision.
