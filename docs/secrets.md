# Secrets and credentials

## Where to add credentials

In this repository:

**Settings → Secrets and variables → Actions → Repository secrets → New repository secret**

Enter values directly in GitHub. Do not send them through chat or a GitHub issue.

## Initial secret names

| Secret | Provider | Used for |
|---|---|---|
| OPENAI_API_KEY | OpenAI | OpenAI API calls |
| GEEKFLARE_API_KEY | Geekflare | Google SERP / AI Overview data |
| PERPLEXITY_API_KEY | Perplexity | Perplexity API calls |
| SERPER_API_KEY | Serper | Classic Google SERP data; not assumed to provide AI Overview data |
| GOOGLE_KG_API_KEY | Google Knowledge Graph Search API | Read-only lookup by Google Knowledge Graph MID |
| ECOSYSTEMS_API_KEY | ecosyste.ms Science API | Scientific software project metadata; authenticated project lookup |
| TAVILY_API_KEY | Tavily Search | General-web DIO/ODI evidence discovery | 
| BRAVE_SEARCH_API_KEY | Brave Search API | Brave Web Search; also Brave Answers when the subscription has the Answers plan enabled |
| BING_WEBMASTER_API_KEY | Bing Webmaster API | Search-query performance and inbound-link reports for verified first-party properties |
| BRAVE_ADMIN_API_KEY | Brave Admin API | Optional read-only account usage telemetry; separate from the Search API key and not a search credential |
| ZENODO_API_TOKEN | Zenodo Deposit API | Create and upload the DIO-MF PDF-only preprint draft; publish only after explicit confirmation |
| SOCIOPORTAL_API_KEY | SocioPortal OntoPortal REST API | Read-only API authentication check; future ontology submission after explicit approval |\n| DIO_DISCOVERY_APP_ID | GitHub App | App ID for repository-scoped checkout/write access to `dio-odi-reference-model` |
| DIO_DISCOVERY_APP_PRIVATE_KEY | GitHub App | Private key used to mint short-lived installation tokens for `dio-odi-reference-model` |

The Zenodo personal access token should have only `deposit:write` and `deposit:actions`. The `user:email` scope is not required. The DIO-MF publisher keeps this credential in this private repository and never passes it to the DIO-MF source repository or its reusable build workflow. The token is user-reported as configured; the first live draft operation will verify authentication.

Secrets are optional until the corresponding provider is approved and connected. `ECOSYSTEMS_API_KEY` was accepted by the Science API on 2026-12-11 in a single read-only lookup of project 1667772. This verifies authentication, not billing status or rights to redistribute the returned data. `GOOGLE_KG_API_KEY` remains a separate provider credential.

The DIO Discovery App is installed only on `dan-beranek/dio-odi-reference-model` and is granted `Contents: read and write`; it does not need `Actions` permissions. Store its private key as the complete PEM text, including the `BEGIN` and `END` lines. The key is used only by the central DIO discovery workflow and must never be copied into the source repository.

## Status meanings

- **ABSENT** — no non-empty GitHub secret value was made available to the job.
- **CONFIGURED** — a non-empty value was made available to the job.
- **AUTHENTICATED** — a provider accepted a credential in a live, intentionally triggered health check.
- **BILLING VERIFIED** — billing / free quota / remaining credit / expiration conditions have been checked.
- **OFFERABLE** — authentication, billing, output suitability, geographic/language coverage, and operational handling have all been verified.

The preflight can only report ABSENT or CONFIGURED. It does not reveal the value or validate the key.

## Rotation

1. Create or rotate the key at the provider.
2. Replace the GitHub secret value under the same name.
3. Run a live provider authentication check only when its potential charge is understood.
4. Revoke the old key at the provider.
5. Record the rotation date and scope in the non-secret provider inventory.

## Access and least privilege

- Keep this repository private.
- Limit write access to trusted maintainers.
- Use repository secrets for the current single-repository setup.
- Prefer separate provider keys for test and production, where providers support it.
- Restrict provider-side keys by scope, project, IP, and budget when supported.
- Do not use a provider key for multiple unrelated applications if a narrower key is available.

## Important limitation

Repository secrets are available to workflows running in this repository; they are not a general-purpose runtime vault and are not directly readable by an assistant or by another repository. Centralized execution is the intended way to use them across projects.
