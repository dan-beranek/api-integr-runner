# ORKG DIO/ODI interoperability export

The canonical v2.0.0 builder and its pinned inputs are being integrated from the reproducible export package. The workflow is manual-only and read-only with respect to ORKG: it downloads existing GitHub Actions artifacts, checks out two source repositories at fixed commits, builds RDF serializations, validates graph boundaries and source consistency, and uploads the resulting archive.

No ORKG API credentials are used. No ORKG writes, external catalogue submissions, or publication actions are performed.

## Source pins

- ORKG audit: run 50264378650, artifact `orkg-dio-graph-audit`
- SKOS note publication result: run 50262359765, artifact `orkg-dio-odi-skos-note-publication-result`
- DIO-MF ORKG import result: run 49615405181, artifact `orkg-dio-mf-metric-graph-result`
- Reference Model: `2affca69eddbdcdda8d9b8612f53becb042dd878`
- DIO-MF: `4ce97b93df727e95aa44f843b8d4ef18656b2e20`

The workflow must remain blocked until the exact v2.0.0 builder and dependency pin are present under `scripts/orkg-export/`. Do not replace the builder with a newly written approximation.
