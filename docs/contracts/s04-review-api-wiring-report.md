# S04 #35/#62 — authenticated review API wiring (no PR)

**Status:** `READY_FOR_REVIEW` — endpoint wired behind the #72 identity and a default-off runtime flag; production rollout/UI mapping remain owner/Codex steps.

## What landed

- `api/routers/v1/review_router.py` — guarded `POST /api/v1/vocabulary/review`, `GET /api/v1/vocabulary/review` (bounded list) and `GET /api/v1/vocabulary/review/{word_id}`. POST depends on the merged `verify_same_origin` and `get_current_principal`; all routes derive `VerifiedOwner` from the verified #72 principal only. 201 for first commit, 200 for exact replay, 409 typed conflict, owner-scoped 404, deterministic 422 for caller-supplied owner fields, 401 unauthenticated/cross-site. `Z`-suffixed UTC timestamps.
- `api/helpers/review_deps.py` — moves domain shape imports and the owner-field guard out of the router so existing router layering guards stay green.
- `shared/settings/review.py` + root `Settings.review` — `REVIEW_ENABLED` default-off flag (rollback switch). Routes are omitted when disabled; when identity is disabled the dependencies still fail closed with 401.
- `shared/dependencies.py` — composition root builds `ApplicationReview` from the real catalog repository, `SqliteReviewStore` and injected `SystemUtcClock`; `api/app.py` stores it on `app.state` and mounts the router only when flagged.
- `infra/db/db.py` — imports the additive review table so `init_db_schema()` registers it through the existing Base metadata path.
- No change to unrelated app paths, auth code, schema of other tables, frontend or UI mapping (#64).

## Verification

`uv --directory apps/backend run --frozen --group dev pytest -q tests/api/test_review_http.py` → 8 passed.
Focused set (HTTP + application + adapter + domain + fixture + identity flow + import guards) → 109 passed.
Full backend suite → 364 passed, 1 pre-existing Starlette deprecation warning.
`make check` is executed on this exact HEAD; the result is recorded in the coordinator handoff.

HTTP tests use an isolated file-backed SQLite DB and the real #72 signed local OIDC issuer with two synthetic accounts: unauthenticated/cross-site denial, 201/200/409/404/422 status mapping, caller-supplied owner rejection, two independent logins and same-key independence, cross-account read denial, bounded list, same-owner/key race convergence, restart persistence, fail-closed identity and flag-disabled rollback.

## Local run (distinct ports; never reuses Codex 5174/8010/8001)

Issuer on 8103 and backend on 8012 with an isolated DB:

```
uv --directory apps/backend run python -m uvicorn english_learning_api.api.main:app --host 127.0.0.1 --port 8012
```

Set `REVIEW_ENABLED=true`, `IDENTITY_ENABLED=true`, `IDENTITY_ISSUER=http://127.0.0.1:8103`,
`IDENTITY_CLIENT_ID=s01-app`, `IDENTITY_CLIENT_SECRET=synthetic-fixture-secret`,
`IDENTITY_REDIRECT_URI=http://127.0.0.1:8012/api/v1/auth/callback`,
`IDENTITY_COOKIE_SECURE=false`, `DATABASE_URL=sqlite:///<isolated path>`; serve the
`tests/fixtures/local_issuer.py` ASGI app on 8103 configured with the same issuer,
client id/secret and redirect URI. Black-box acceptance: `GET /api/v1/auth/config`,
`GET /api/v1/auth/login` → pick synthetic account `a` or `b` → callback sets the
session cookie; `POST /api/v1/vocabulary/review` with
`{"word_id":"s04-b1-agenda","rating":"got_it","idempotency_key":"<uuid v4>"}`
and `Origin: http://127.0.0.1:8012` → 201; replay → 200 with identical dates;
same key different rating → 409; other account reading the word → 404.

No PR, merge, deployment, external provider, real credentials or paid overage.
