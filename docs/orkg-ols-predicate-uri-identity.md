# ORKG OLS predicate identity representation

**Status:** implementation note; based on the ORKG backend source reviewed on 2026-12-18.

## Why `Predicate.uri = null` is not an import failure

The ORKG OLS import path does not necessarily store an imported external ontology URI in the native `Predicate.uri` field.

In the backend implementation, `ImportService.importPredicateByURI()` delegates to an external predicate service and then calls `createExternalPredicate()`. That method creates an internal Predicate using the external label, then calls `createSameAsLiteral()`. The latter creates an `xsd:anyURI` Literal containing the external URI and links it to the Predicate using the ORKG `SAME_AS` predicate.

Relevant upstream implementation:

- [ImportService.kt — importPredicateByURI / createExternalPredicate / createSameAsLiteral](https://github.com/TIBHannover/orkg-backend/blob/07187d2ced98707002bb8240681fc2d0b5e08408/graph/graph-core-services/src/main/kotlin/org/orkg/graph/domain/ImportService.kt)
- [Constants.kt — Predicates.sameAs = SAME_AS](https://github.com/TIBHannover/orkg-backend/blob/07187d2ced98707002bb8240681fc2d0b5e08408/graph/graph-core-constants/src/main/kotlin/org/orkg/graph/domain/Constants.kt)
- [Constants.kt — XSD URI datatype = xsd:anyURI](https://github.com/TIBHannover/orkg-backend/blob/07187d2ced98707002bb8240681fc2d0b5e08408/graph/graph-core-model/src/main/kotlin/org/orkg/graph/domain/Constants.kt)

Consequently, a correct external identity check accepts either:

1. a native `Predicate.uri` equal to the exact external URI; or
2. exactly one ORKG Statement:
   - subject: the Predicate ID;
   - predicate: `SAME_AS`;
   - object: a Literal whose label is the exact external URI and datatype is `xsd:anyURI` (or its full XML Schema URI).

The ORKG `SAME_AS` relation is an ORKG graph relation. It must not be silently exported as an OWL `owl:sameAs` or `owl:equivalentProperty` assertion. It records ORKG's external identifier binding; it does not establish formal equivalence between property semantics.

## Effect on the DIO/ODI SKOS note publisher

The earlier publisher incorrectly required the external URI to be returned in `Predicate.uri`. This was incompatible with the ORKG OLS import implementation.

The corrected publisher therefore:

- resolves imported predicates using both native URI lookup and the ORKG `SAME_AS` + `xsd:anyURI` representation;
- reads the Predicate by ID and verifies ID and label;
- verifies the exact external URI Literal and its datatype;
- records the verified identity mechanism in the dry-run/result output;
- retains the existing no-retry behavior and production approval guard.

The read-only Predicate inspection mode also reports the predicate's `modifiable` state and its external URI Literal/Statement links. A null native `uri` alone is not treated as an error.

## Operational boundary

This implementation note and its tests do not write to ORKG. The production note batch remains blocked until a read-only preflight and its exact expected scope have been reviewed and the user explicitly approves that exact production action.
