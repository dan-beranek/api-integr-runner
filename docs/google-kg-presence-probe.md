# Google Knowledge Graph — Manifest presence probe

## Purpose

This is a manual, read-only evidence capture for the Google Knowledge Graph entity already observed by the project in Google Search.

- **Google Knowledge Graph MID:** `/g/11nvyf2y1y`
- **Expected entity name:** Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition
- **Zenodo record:** https://zenodo.org/records/21610934
- **API:** Google Knowledge Graph Search API
- **Endpoint:** `https://kgsearch.googleapis.com/v1/entities:search`
- **Lookup mode:** exact MID via the `ids` query parameter

The API is read-only and returns individual matching entities in JSON-LD. It does not expose a complete graph of all connected entities.

## Credential

The workflow reads the repository secret `GOOGLE_KG_API_KEY`. The value is not accepted as a workflow input, printed, committed, or written into the snapshot. Do not send the key in chat.

## Run

Open **Actions → Google Knowledge Graph — Manifest Presence Snapshot → Run workflow**.

The workflow:
1. Compiles the probe and runs isolated unit tests.
2. Sends a GET request for the exact MID `/g/11nvyf2y1y`.
3. Confirms the returned entity identifier and compares its name with the complete Zenodo title.
4. Stores the full API response and a small observation envelope in `artifacts/gkg/manifest-presence-snapshot.json`.
5. Uploads the file as the `google-kg-manifest-presence-snapshot` workflow artifact.

No write operations are performed against Google or any other service. The workflow does not modify the Knowledge Graph entity.

## Interpretation

| Probe status | Meaning |
| --- | --- |
| `EXACT_ID_AND_NAME_MATCH` | Exact requested MID is returned and its name equals the expected complete title. |
| `ID_FOUND_NAME_VARIANCE` | MID is returned, but the name differs; retain the raw response and review. |
| `NOT_FOUND` | The requested MID was not returned by the lookup. |
| `MULTIPLE_ID_MATCHES` | More than one result claims the same MID; manual review is required. |

The snapshot records observation time, request parameters (excluding credentials), selected matched entity, result score when present, and the complete unmodified JSON response.

A successful lookup proves that the API returned the entity for this MID at the observation time. It does **not** prove when Google first created or ingested the entity, which signals caused its inclusion, or that a DIO intervention caused the result. Those are separate causal and longitudinal questions.

## API lifecycle note

Google currently documents this endpoint as a read-only Knowledge Graph Search API and notes that it is not intended as a production-critical dependency. Google recommends Cloud Enterprise Knowledge Graph for new production integrations. This probe uses the legacy endpoint because the observed identifier is a Google KG MID and this is a bounded one-off verification, not a production dependency.
