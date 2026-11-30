# REST auth for Data 360 DevOps scripts

Scripted Connect REST calls need their own OAuth grant per org. Established July–October 2026.

## 1. One External Client App per org, client credentials

| Setting | Value |
|---|---|
| App type | External Client App |
| Flow | OAuth 2.0 **client credentials** |
| Scopes | `api`, `cdp_query_api`, `cdp_profile_api`, `cdp_ingest_api`, `refresh_token` (add `cdp_api` where the org offers it) |
| Run-as (client credentials) user | A named integration user holding the **Data Cloud Admin** permission set |

- Without a run-as user the token call answers `unsupported_grant_type`, or in some orgs `400 invalid_grant: no
  client credentials user enabled`. Fix: External Client App Manager → the app → Policies → OAuth Policies → Client
  Credentials Flow → Run As.
- Without the `api` scope, `/ssot/*` reads may work while `/services/data/...` core REST (SOQL, Tooling) answers 401.
  Add `api`.
- The run-as user's permissions are the ceiling on the whole migration. A user short of Data Cloud Admin fails part
  way through a tier, and the failure reads as an artifact problem rather than a permission problem.
- For data kit component deploys, the CLI user also needs **Data Cloud Architect**.
- On some orgs this grant is refused a segment PATCH with `EXTERNAL_RESOURCE_FORBIDDEN`. Keep an `sf` CLI session for
  the target available as a fallback for that one call, resolved by instance URL, never by alias.

This grant is separate from the `sf` CLI's. Authorising an org in the CLI does not give scripts access, and vice versa.
For a Cursor MCP connection to the hosted Data 360 MCP server (authorization code + PKCE), see
`../data360-hosted-mcp-toolkit/`.

## 2. Token request

```bash
curl -s -X POST "https://<TARGET_MY_DOMAIN>/services/oauth2/token" \
  -d grant_type=client_credentials \
  -d client_id="$D360_TARGET_CLIENT_ID" \
  -d client_secret="$D360_TARGET_CLIENT_SECRET"
# -> {"access_token": "...", "instance_url": "https://<TARGET_MY_DOMAIN>", ...}
```

Use the org's My Domain host, not `login.salesforce.com`. Then:

```
GET https://<TARGET_MY_DOMAIN>/services/data/v66.0/ssot/data-model-objects
Authorization: Bearer <access_token>
```

Re-authenticate on 401 rather than caching tokens across long runs; the batch scripts here simply fetch a new token.

## 3. Credentials file

One block per org, tagged; the tag is what every command names (`--source <tag> --target <tag>`). Template:
`templates/env.example`.

```
D360_<TAG>_INSTANCE_URL=https://<my-domain-host>
D360_<TAG>_CLIENT_ID=<consumer key>
D360_<TAG>_CLIENT_SECRET=<consumer secret>
```

- Keep it out of git (`.env` in `.gitignore`).
- Do not set an ambient default (`D360_INSTANCE_URL=$D360_<PREPROD>_INSTANCE_URL`); one project had exactly that, so a
  typo reached preprod.
- Resolve orgs from these blocks only, never from a CLI alias or default org, and print the resolved host before any
  write. A host cannot be renamed or reused; an alias can.

## 4. The `sf` CLI token trap

The access token printed by `sf org display` goes stale: direct REST calls start answering `401 INVALID_AUTH_HEADER`
while `sf` commands keep working, because the CLI refreshes its own session. Use the client-credentials app for any
script that runs longer than a few minutes. `sf api request rest` is fine for one-off calls; its `--method DELETE`
(beta) wants a body (`--body '{}'`).

## 5. JWT bearer, the other workable grant

A general migration note preferred the OAuth 2.0 JWT bearer flow for automation. It works and suits CI/CD where a
private key is easier to manage than a client secret. This toolkit's scripts use client credentials (README,
conflict 9); `scripts/d360_rest.py` accepts a token obtained any other way through `D360_<TAG>_ACCESS_TOKEN`.

App setup (Connected App or External Client App, per org):

1. Enable OAuth with scopes `api` and `refresh_token` (plus the `cdp_*` scopes in §1 for Data 360 endpoints).
2. Upload the certificate whose private key the client signs with. Callback URL is unused by this flow; any valid
   URL such as `https://login.salesforce.com/services/oauth2/success` will do.
3. OAuth Policies → Permitted Users → **Admin approved users are pre-authorised**, and assign the integration user
   through a profile or permission set.
4. Allow about ten minutes for the settings to propagate before the first token call.

Token request: an RS256-signed assertion with `iss` = consumer key, `sub` = username, `aud` = the login host,
`exp` = now + 180 s, posted as `grant_type=urn:ietf:params:oauth:grant-type:jwt-bearer&assertion=<jwt>` to
`https://<login host>/services/oauth2/token`. Use `test.salesforce.com` for sandboxes and `login.salesforce.com` for
production (or the My Domain host). Use the returned `instance_url`, not the login host, for API calls.

| Error | Cause | Fix |
|---|---|---|
| `invalid_grant` | Wrong login host (production versus sandbox) or clock skew on `exp` | Match the host to the org type; keep `exp` short and the clock right |
| `user hasn't approved this consumer` | The app is not pre-authorised for that user | Step 3 above, in that org |

Environment for JWT, one block per org, never committed:

```
D360_<TAG>_INSTANCE_URL=https://<my-domain-host>
D360_<TAG>_USERNAME=<integration user>
D360_<TAG>_CLIENT_ID=<consumer key>
D360_<TAG>_JWT_KEY_PATH=/path/outside/the/repo/<tag>.key
```

In CI/CD keep the PEM **content** as a secret and write it to a file at run time:

```yaml
# GitLab CI (GitHub Actions is the same idea with ${{ secrets.X }})
before_script:
  - mkdir -p /tmp/jwt && printf '%s' "$TARGET_JWT_PRIVATE_KEY" > /tmp/jwt/target.key && chmod 600 /tmp/jwt/*.key
variables:
  D360_TARGET_JWT_KEY_PATH: /tmp/jwt/target.key
```

Put instance URLs and usernames in CI variables, keys and client ids in CI secrets. The target-confirmation rules in
`pipeline-concepts.md` §4 apply unchanged.

## 6. Operating notes

- Tokens last about an hour by default. Fetch a new one on 401 (`scripts/d360_rest.py` does) rather than caching.
- Timeouts on the token call with valid credentials usually mean IP restrictions on the app or the user's profile, a
  VPN, or a firewall. Check the app's IP relaxation policy.
- Rotate client secrets in External Client App Manager → Manage Consumer Details; update every `.env` and CI secret
  that holds the old one.
- A hosted or local Data 360 MCP server manages its own token and refresh; it suits reads and discovery. For writes
  whose MCP tool serialises a body wrongly, call Connect REST directly with this grant.
- `sf api request rest ... -i` prints the response status and headers; use it when a one-off call fails without a
  body.

## 7. Smoke test

```bash
python3 scripts/d360_rest.py <TAG> GET data-model-objects --limit 1
```

A list means access works. A 401 means fix access before anything else; nothing downstream will work.

Endpoints confirmed reachable with the scopes above: `ssot/data-model-objects`, `ssot/data-streams`,
`ssot/data-lake-objects`, `ssot/calculated-insights`, `ssot/segments`, `ssot/identity-resolutions`, `ssot/query-sql`
(POST), `ssot/semantic/models`, core `query`/`sobjects`, `tooling/sobjects`. `ssot/data-kits` returned 500 for a
platform reason, not a permission one.
