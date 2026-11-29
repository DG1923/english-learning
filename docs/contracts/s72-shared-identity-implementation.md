# S01 `#72` — Shared application identity (implementation evidence)

**Status:** implemented on `voice-72`, default-off, **not** a Voice production gate pass and **not** a PR. Branch base: `cfc9b4a` merged into `voice-72` as `4e95b53` (published history preserved). Owner authorization: issue #72 "Implementation authorized by owner" (the earlier planning-only paragraph is historical). Production Voice/review routes, sessions, deployment, billing and external tenant signup are untouched.

## 1. What landed

One optional, configurable OIDC relying-party path shared by future `#23` (Voice/LiveKit) and `#35` (owner-scoped review) callers:

| Layer | File | Role |
|---|---|---|
| Settings | `apps/backend/src/english_learning_api/shared/settings/identity.py` | `IDENTITY_*` env config; default off; fail-closed validation; non-secret `public_dict()` |
| Domain | `domain/identity/{models,ports}.py` | `Principal(owner_id, issuer, subject)`, `SessionIdentity`, pending login, ports |
| Application | `application/identity_application.py` | Login/callback/current-session/logout/rotation orchestration; never reads caller-supplied owner fields |
| Infra | `infra/identity/{oidc_client,session_store}.py` | Authlib OIDC client + opaque SQLAlchemy server-side sessions |
| HTTP | `api/helpers/identity_deps.py`, `api/routers/v1/auth_router.py` | `get_current_principal`, `get_current_owner_id`, same-origin guard; `/api/v1/auth/{config,login,callback,me,logout,rotate}` |
| DB | `infra/db/models.py` | Additive tables `identity_owners`, `identity_sessions`, `identity_pending_logins` |
| Web | `features/identity/*`, `App.tsx` | Sign-in / owner chip / sign-out control; hidden when identity is off |
| Dependency | `apps/backend/pyproject.toml`, `uv.lock` | `authlib>=1.6,<2` (BSD-licensed; no paid overage) |

**Reused, not reinvented:** Authlib `httpx_client.OAuth2Client` for `create_authorization_url` / `fetch_token`, `authlib.oidc.core.CodeIDToken` + `joserfc` for signed claim validation, the existing SQLAlchemy session factory and FastAPI DI/router conventions. Source citations are in `infra/identity/oidc_client.py` docstring.

Security properties (OIDC Core §2/§3.1.3.7; RFC 9700 §2.1.1/§2.1/§2.3/§2.4; Authlib client docs):

- Authorization Code + **S256 PKCE**, per-login `state` and `nonce`, single-use pending transaction.
- Fixed callback: exact redirect URI from config; derived `allowed_origin`; same-origin `Origin`/`Sec-Fetch-Site` guard on state-changing requests.
- ID token: RS256/ES/PS/EdDSA only (no `none`/HMAC), `iss` exact match, `aud` contains `client_id`, `exp`/`iat` with bounded skew, `nonce` equality, `azp` handling via Authlib.
- Opaque server-side sessions: only SHA-256 digests stored; rotate/revoke/expire; HttpOnly always, Secure by default, SameSite `lax` default. `cookie_secure=false` is accepted **only** for a literal http loopback dev origin (`127.0.0.1`, `localhost`, `[::1]`); any non-loopback HTTPS app origin fails closed at startup.
- Single-use pending login and session revoke/rotate are atomic conditional writes (`UPDATE … WHERE` with active/expiry guards and affected-row check / `RETURNING`), so concurrent callers get one consume winner, at most one rotation winner, and the replaced token is invalid immediately. Concurrent first-owner resolution converges on the `UNIQUE(issuer, subject)` row instead of an integrity error.
- No ID/access/refresh token, credential or caller-selected owner in cookies, request bodies used as identity, or trace logs.
- Enabled-but-misconfigured startup raises `ValueError` (fail closed); default-off app starts and public Shadowing/catalog routes are unchanged.

## 2. Contract for downstream `#23` / `#35`

```python
from english_learning_api.api.helpers.identity_deps import (
    get_current_principal,   # -> Principal(owner_id, issuer, subject)
    get_current_owner_id,    # -> str, same stable owner id
)
```

Downstream must use this dependency only. Caller-supplied `user_id` / `owner` / `subject` / `account_id` remains unacceptable as proof of identity. Owner mapping is `(issuer, subject) -> own_<hex>`, created once and never reassigned.

## 3. Reproducible setup (synthetic, local, no real credentials)

Backend test configuration is **explicitly provided by the operator**; auth is off unless `IDENTITY_ENABLED=true`.

```sh
# 1) isolated synthetic issuer (two accounts: a, b) on 127.0.0.1:8001
uv --directory apps/backend run python scripts/run_local_test_issuer.py

# 2) backend on a free port (8000 may be taken by another worktree)
$env:IDENTITY_ENABLED='true'
$env:IDENTITY_ISSUER='http://127.0.0.1:8001'
$env:IDENTITY_CLIENT_ID='s01-app'
$env:IDENTITY_CLIENT_SECRET='synthetic-fixture-secret'
$env:IDENTITY_REDIRECT_URI='http://127.0.0.1:5174/api/v1/auth/callback'
$env:IDENTITY_COOKIE_SECURE='false'      # loopback dev fixture only
$env:IDENTITY_COOKIE_SAMESITE='lax'
uv --directory apps/backend run python -m uvicorn english_learning_api.api.main:app --host 127.0.0.1 --port 8010

# 3) frontend on the fixed callback origin (Vite /api/v1 -> backend port)
corepack pnpm --filter web exec vite --port 5174 --strictPort --host 127.0.0.1
```

`IDENTITY_CLIENT_SECRET` above is a **synthetic fixture value only** — never a production secret. The committed `vite.config.ts` still targets the normal backend port 8000; when using 8010, point `/api/v1` at 8010 locally and revert before commit (this evidence run did so and reverted).

## 4. Evidence (recorded on this tree)

### Focused tests — PASS

```
uv --directory apps/backend run --frozen --group dev pytest -q \
  tests/test_identity_settings.py tests/test_identity_concurrency.py tests/test_identity_flow.py
# 37 passed
```

The flow suite uses the real local issuer (RS256-signed claims) and the real Authlib client; coverage: two-account isolation and stable owner across reload, logout, rotation, expiry/revocation, caller-supplied owner ignored, wrong `state`/`nonce`/audience/issuer/expired claims, origin guard, cookie flags, no tokens in cookies/logs, default-off startup, fail-closed startup, non-loopback `Secure=false` rejection and default `Secure` cookie attributes. The concurrency suite uses real file-backed SQLite and threads for one consume winner, one rotation winner with old-token invalidation, revoke/rotate ordering and four-way owner-resolution convergence.

Frontend client tests: `corepack pnpm --filter web run test` (60 passed overall), covering config/session/logout calls.

### Repo gate — PASS

`make check` — turbo lint/test/build (4/4 tasks) + `uv lock --check` + full backend pytest **280 passed**, process exit code **0** (re-run via `cmd /c` to avoid PowerShell's native-stderr error-record artifact). Final result recorded as PASS at the committed SHA (see handoff message).

### Browser (Orca embedded browser, synthetic accounts, no secrets)

URL: `http://127.0.0.1:5174/`. Steps and observed UI state:

1. Open app → "Sign in" link visible in the identity control; Shadowing page unchanged.
2. Click **Sign in** → redirect to synthetic issuer `/authorize` showing an S256 `code_challenge`, per-login `state` and `nonce`, fixed `redirect_uri`.
3. Click **Sign in as a** → callback completes; app shows owner chip **`own_1c396d72`** and **Sign out**.
4. Reload page → same owner chip `own_1c396d72` (persistence across reload).
5. Click **Sign out** → returns to "Sign in" (session revoked).
6. Sign in again and click **Sign in as b** → different owner chip **`own_32addf0e`** (account separation).

Sign-in, reload persistence, logout and two-account separation: **PASS**. Expiry/revocation and negative auth/callback/state/nonce and same-origin behavior are covered by the focused backend suite (browser negative UI was not separately driven).

## 5. Gate status / non-goals

- Voice Gate T/R/P, Architecture, Gate E and Gate V remain unchanged; this ticket grants none of them. No PR opened, no merge.
- No production issuer/tenant provisioning, real credentials, secret creation in production, deployment or billing.
- No raw learner audio persistence and no change to public Shadowing/catalog behavior.
- Generated caches (`.turbo`, `.pytest_cache`, `.venv`, `.env*`, DB files) and secret files are intentionally unstaged.
