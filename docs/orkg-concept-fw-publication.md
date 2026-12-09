# ORKG Concept FW publication

## Scope

The first production write is deliberately small:

- one Paper for the intellectual work Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search;
- primary identifier: Zenodo Concept DOI `10.5281/zenodo.21839422`;
- all five supplied version / repository identifiers stored as related DOI identifiers on the same Paper;
- one research field: Information Science (`R278`);
- one Contribution with class `Contribution`;
- one framework resource with class `C123080` (theoretical framework);
- one statement using the existing predicate `P20115` (introduces).

No additional vocabulary, comparison, or Observatory is created.

## Publication safeguards

The publisher:

1. verifies the Zenodo v1.1 metadata and Concept DOI;
2. authenticates to production ORKG;
3. verifies the required research field, class IDs, and predicate;
4. repeats exact-title and all DOI duplicate lookups immediately before writing;
5. checks whether an exact DIO framework resource already exists;
6. creates the Paper, Contribution and (when needed) framework resource in a single `POST /api/papers` request;
7. fetches the Paper, Contribution and framework resource back and checks the DOI list, research field, class, and `introduces` relation.

The script never retries the create request automatically. If a POST succeeds but read-back verification fails, the workflow reports the Paper ID (when available) and instructs the operator to check the DOI/title before any retry.

## DOI set

Primary Concept DOI:

- `10.5281/zenodo.21839422`

Related version / repository DOIs:

- `10.5281/zenodo.21839423`
- `10.2139/ssrn.7247578`
- `10.13140/RG.2.2.17127.41120`
- `10.6084/m9.figshare.33260481`
- `10.5281/zenodo.23305929`

## Extraction provenance

The Paper is marked `AI_GENERATED`: its bibliographic fields are derived from Zenodo metadata and the structured Contribution is machine-prepared from the paper's stated framework. It is not labelled as manually reviewed.
