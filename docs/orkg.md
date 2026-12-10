# ORKG integration

## Purpose

This integration verifies that the API Integration Runner can authenticate as the configured ORKG account and reach that account's profile through the production API.

The first workflow is read-only. It does not create papers, contributions, resources, comparisons, or any other graph data.

## Authentication

The current ORKG REST API documentation describes OpenID Connect authentication using the token endpoint:

`https://accounts.orkg.org/realms/orkg/protocol/openid-connect/token`

The documented client ID is `orkg-client`. The documented grant is `password`, with the account email and password sent as form-encoded fields. The returned access token is then sent as a Bearer token to protected API endpoints.

This is not an API key. The integration therefore requires the account email and password to be stored as GitHub Actions repository secrets:

- `ORKG_EMAIL`
- `ORKG_PASSWORD`

Do not put either value in source code, workflow inputs, issues, pull requests, chat, logs, or artifacts.

**Security consideration:** this documented flow requires storing the ORKG account password as a secret. Keep this repository private and restrict write access to trusted maintainers. If ORKG later provides a delegated authorization-code flow, personal access token, or service-account credential, prefer that over long-lived password-based automation.

## Production endpoints

- Identity provider token endpoint: `https://accounts.orkg.org/realms/orkg/protocol/openid-connect/token`
- Production API base: `https://orkg.org`
- Authenticated-user check: `GET https://orkg.org/api/user`

The API documentation examples often use the incubating instance. This integration deliberately targets production because successful authentication against an incubating or sandbox instance would not prove access to the persistent production graph.

## Setup

1. Open this repository's **Settings → Secrets and variables → Actions → Repository secrets**.
2. Add `ORKG_EMAIL` with the email address used for the ORKG account.
3. Add `ORKG_PASSWORD` with that account's password.
4. Open **Actions → ORKG authentication check → Run workflow**.
5. A successful run reports `AUTHENTICATED`.

The check keeps the access token in memory only. It does not write it to a file, cache, artifact, or workflow output. It does not print the account email, password, token, or response body.

## DOI policy for ORKG paper records

For a work with Zenodo versioning, use the Zenodo **Concept DOI** as the primary DOI in the ORKG Paper record when the ORKG record represents the intellectual work across versions. Keep version-specific DOIs as related identifiers or version references where the ORKG model supports them.

For the DIO Conceptual Framework paper:

- Primary Concept DOI: `10.5281/zenodo.21839422`
- Zenodo version DOI (earlier record): `10.5281/zenodo.21839423`
- Zenodo version DOI (v1.1.0): `10.5281/zenodo.23305929`
- Other repository identifiers: SSRN `10.2139/ssrn.7247578`, ResearchGate `10.13140/RG.2.2.17127.41120`, Figshare `10.6084/m9.figshare.33260481`

Zenodo's Concept DOI resolves to the latest version and represents all versions; version DOIs identify fixed snapshots. The selected ORKG primary DOI should therefore be the Concept DOI, while we preserve version/repository identifiers as relationships if supported by the ORKG paper model.

## Next stage

After the authentication check succeeds, implement the write path separately:

1. Look up an existing paper by DOI to avoid duplicates.
2. Create or update the paper metadata only where appropriate.
3. Add structured contribution statements using existing ORKG predicates and resources where possible.
4. Read the resulting paper back from production and verify all created relationships.

Actual publication should be a separate, explicitly invoked workflow. Authentication success alone never triggers a write.

## MCP software publication

The ORKG representation of the DIO/ODI MCP software work and its three archived Zenodo releases is prepared by [the MCP software publisher](orkg-mcp-software-publication.md). The publisher is manual-only and verifies versioned Zenodo metadata, existing ORKG identities, and every graph edge before and after writing.
