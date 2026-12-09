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

## Next stage

After the authentication check succeeds, implement the write path separately:

1. Look up an existing paper by DOI to avoid duplicates.
2. Create or update the paper metadata only where appropriate.
3. Add structured contribution statements using existing ORKG predicates and resources where possible.
4. Read the resulting paper back from production and verify all created relationships.

Actual publication should be a separate, explicitly invoked workflow. Authentication success alone never triggers a write.
