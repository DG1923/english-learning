# S01 `#72` — Shared Verified-Identity Prerequisite (planning only)

**Status:** `DRAFT_FOR_OWNER_CHOICE` · branch `voice-72` · 2026-11-29.
**Type:** shared planning/decision input for S01 `#23` (session + LiveKit access) and S04 `#35` (account-scoped review). **Not an owner decision, not a spec approval, not an implementation authorization.**

**Boundary.** Docs only. No code, migration, schema, credentials, secrets, new service, deployment, paid resource or overage is created here. No Executor is authorized. The S04 `#61` contract lives in its own worktree (`s04-catalog/docs/contracts/s04-review.md`) and is **not edited** by this document; its review-endpoint block is preserved. Voice Gate statuses from [Voice Coach README](../voice-coach/README.md) and [root AGENTS](../../AGENTS.md) are unchanged: Gate T/R/P **pending**, Architecture ADR **draft / owner approval required**, Gate E **NOT AUTHORIZED**, Gate V **NOT RUN**. Full gates: [DECISIONS](../../docs/documents/DECISIONS.md) is the owner-decision log; this file adds no decision.

## 1. Local evidence — verified principal is absent

A verified caller principal does **not** exist in this repository today. Evidence (all paths verified on this branch):

| Evidence | Observation | Trusted for auth? |
|---|---|---|
| [`livekit_router.py`](../../apps/backend/src/english_learning_api/api/routers/v1/livekit_router.py) `POST /livekit/token` | `user_id` and `room` are taken from the JSON body; docstring says "No auth by design in LK-1 … LK-3 must add auth/room-mapping before any production use"; mints a 6 h LiveKit join JWT. | **No** |
| [`voice_router.py`](../../apps/backend/src/english_learning_api/api/routers/v1/voice_router.py) `POST /voice/sessions` | `user_id` read from body with `"default"` fallback; WS join guard checks only an app-global active session ID. | **No** |
| [`datatypes.py`](../../libs/db/src/db/datatypes.py), [`memory_sqlite.py`](../../apps/backend/src/english_learning_api/infra/memory/memory_sqlite.py) | `user_id: str` column and filtering only; schema keying, no verification. | **No** |
| [`exceptions.py`](../../apps/backend/src/english_learning_api/shared/exception/exceptions.py) → [`exception_handler.py`](../../apps/backend/src/english_learning_api/api/helpers/exception_handler.py) | `UnauthorizedException` → HTTP `401` mapping exists and is reusable. | Error mapping only |
| [`s04-vocabulary-catalog.md`](s04-vocabulary-catalog.md) §3, §6 and the `#61` fixture verdict | "NO reusable caller authentication primitive exists"; no `Depends(get_current_user_id)` or bearer verifier. | **No** |
| [`nginx.conf`](../../apps/web/nginx.conf) + [`docker-compose.yml`](../../docker-compose.yml) | nginx is a plain `/api` and `/voice` forwarder with `X-Forwarded-*` headers, **no signed identity validation**; backend `:8000` is published directly, so direct backend bypass exists. | **No verified gateway** |

Conclusion: there is no present, verified issuer/subject mapping and no trusted proxy identity. Caller-supplied `user_id` is **rejected as authentication** in every option below; it may never seed an owner, a room, or a token.

## 2. Deployment options supported by repo + primary docs — tradeoffs and fit

All three options require the same server-owned internal owner mapping (§3). No provider/vendor is selected by this document.

| Option | Fit with current repo | Tradeoff / burden | Status |
|---|---|---|---|
| **A. Managed OIDC**, Authorization Code + **S256 PKCE** | No OIDC/auth library is declared in `apps/backend/pyproject.toml`; Identity Provider, redirect URI and HTTPS termination must be configured outside the repo. Maps cleanly to a verified `(iss, sub)` pair because OIDC Core §2 makes `iss`, `sub`, `aud`, `exp`, `iat` required ID-token claims and §3.1 returns tokens from the token endpoint, not the user agent. | Avoids the app owning password storage and recovery, but adds provider/project configuration, HTTPS + callback/redirect maintenance, key/issuer validation and token lifecycle work. RFC 9700 §2.1.1: public clients **MUST** use PKCE, confidential clients **RECOMMENDED**; **S256 is the only method that does not expose the verifier**; §2.3 audience-restrict tokens; §2.4 the password grant **MUST NOT** be used. | **Research-recommended candidate, NOT owner-approved.** Provider/tenant and legal/service terms remain OPEN; no compliance or production-support claim is made. |
| **B. Existing trusted reverse gateway** (forward-auth / signed identity header) | Would be the lightest option **only if** proven deployed infrastructure exists: signed identity validation at the proxy, no direct backend bypass, and an authenticated header bound to the request. Local evidence does **not** prove any of this (§1: nginx forwards only; backend port published). | Lower credential ownership, but high verification burden: must prove signature validation, header stripping/spoof resistance, TLS termination and that no route reaches the backend directly. | **BLOCKED unless owner supplies proof of deployed infrastructure.** Not available from current repo evidence. |
| **C. App-managed credentials** (self-issued session/opaque token) | Fits the existing FastAPI dependency shape (`Depends(get_current_user_id)`) and keeps ownership inside the app; no external provider configuration. | Highest ownership and operational burden: credential issuance, rotation, recovery, storage protection and revocation. RFC 9700 §2.4 forbids the resource-owner password grant; any such design still needs owner approval and must not accept caller-supplied identity. | **Alternative only, owner choice required.** Not assumed. |

Primary sources consulted (no legal or production-support conclusion inferred): [OIDC Core 1.0 errata set 2](https://openid.net/specs/openid-connect-core-1_0.html) §2, §3.1, §16.17; [RFC 9700 / BCP 240](https://www.rfc-editor.org/rfc/rfc9700) §2.1.1, §2.1.2, §2.2, §2.3, §2.4, §2.6.

## 3. Common server-owned identity for review and LiveKit

**Invariant:** one verified principal → one **server-owned internal owner ID**, derived from a validated issuer + subject mapping, used by both consumers:

- `#35` review: idempotency scope is `(verified_owner, idempotency_key)`; owner read from the credential only. Cross-owner use of the same UUID is independent; foreign resources return non-disclosing owner-scoped `404`, never `403`.
- `#23` / LiveKit: the same internal owner authorizes session creation and room/token mapping. A join token is minted only after the owner is verified and the room is server-associated with that owner. No caller-supplied `user_id`, `owner`, `subject`, `account_id`, room name or identity string is accepted as proof of ownership.

The mapping itself is the owner choice in §8 (issuer allowlist, subject stability, never-reassigned internal ID). The `Depends(get_current_user_id)` shape is a technical placeholder only; the credential type behind it is **not** assumed.

## 4. Fail-closed behavior (required in any option)

- Missing, malformed, expired, wrong-audience or wrong-issuer credential → `UnauthorizedException` → HTTP `401`; no anonymous/"default" fallback, no token mint, no session start.
- Single-use artifacts only: a reused authorization code or ID-token `nonce` is rejected (OIDC Core §3.1; RFC 9700 §2.1.1). **Valid application sessions and bearer credentials are intentionally reusable until expiration or revocation**; presenting a valid token twice is not by itself a replay. No arbitrary bearer-replay detection is promised unless a sender-constraining mechanism (RFC 9700 §2.2) is selected — that remains an owner choice (§8), not an assumption here.
- Caller-supplied owner fields in a request body (`user_id`, `owner`, `subject`, `account_id`) → deterministic `422`; never silently ignored, never used as owner (matches `#61` §1.1/§3.6).
- Cross-account read/write of another owner's record → owner-scoped `404` (existence not disclosed); cross-account room/token use → denied.
- Verification or mapping failure outranks all business validation; the request does not proceed to a write, a review commit, or a LiveKit join.
- Direct-to-backend requests that bypass the trusted gateway must be denied (requires owner proof that the bypass is closed before option B can pass).

## 5. Session / claims lifecycle

- Verify `iss` against the chosen allowlist, `aud` against this relying party, `exp`/`iat` with a small documented clock skew, and the **single-use** authorization code / ID-token `nonce` (OIDC Core §2, §3.1; RFC 9700 §2.1.1); honor `auth_time`/`max_age` if the owner requires re-authentication. An otherwise valid application session or bearer token stays reusable until `exp` or revocation and is not treated as replayed merely because it is presented again.
- Map verified `(iss, sub)` to the internal owner once; derive all ownership checks from that value, never from request text.
- Short-lived application session/credential and refresh policy are **owner choices** (§8). Existing LiveKit `TOKEN_TTL_SECONDS = 6*3600` is dev evidence only, not an approved production TTL.
- Reconnect/resume stays inside the existing 5 s grace contract in the canonical spec; identity and room ownership must be re-verified, not inferred from a prior connection.
- No raw learner audio persistence; no JWTs or content in logs, per the canonical spec's trace/privacy rules.

## 6. Cross-account test matrix (definitions only; not run)

| Case | Expected result |
|---|---|
| A and B both verified; same `idempotency_key` value | Two independent `201` commits, scoped per owner |
| A retries own exact key/payload | `200` replay, original timestamps, no write |
| A reuses own key with different payload | `409` |
| Shared catalog word `s04-b1-agenda`: only B has progress; A reads | `404` (owner-scoped, non-disclosing), never `403` |
| Same shared catalog word, both A and B have progress; A reads | A receives only A's own `rating`/`reviewed_at`/`due_at`; B's record is never returned |
| A uses B's room or join identity | Denied; no LiveKit join |
| Body carries `user_id`/`owner`/`subject`/`account_id` | `422`, no owner derived from body |
| Missing / invalid / expired token | `401`, no session, no token minted |
| Wrong `iss` / wrong `aud` / reused single-use authorization code or nonce | `401` |
| No credential, direct backend request | `401` (and gateway bypass denied if option B chosen) |

All rows are planned negative/positive acceptance cases. Execution is **NOT RUN**; independent QA sign-off required.

## 7. Safe scope for staging and rollback

- Staging only, synthetic/test accounts, default-off feature flag (pattern: `VOCABULARY_CATALOG__ENABLED=false` in [`s04-vocabulary-catalog.md`](s04-vocabulary-catalog.md) §2), no real learner audio, no real credentials or secrets committed.
- No new service, no migration, no schema change, no production deploy, no paid tier or overage. Rollback = flag off + keep any already-written records for inspection; re-enable only after the owner choice and gates are satisfied.
- The dev-only unauthenticated token and session endpoints stay non-production; the review endpoint block in `#61` stays in force until the prerequisite is actually landed and gates pass.

## 8. Exact unresolved owner choices

1. **Credential option** A / B / C above. If A: provider + tenant/project and redirect/callback origin. If B: owner-supplied proof of signed validation and no backend bypass. If C: issuer of the app credential and recovery/rotation authority.
2. Issuer allowlist values and `aud`/client ID; whether subject IDs are pairwise or stable; the never-reassigned internal owner ID format.
3. Application session/credential TTL, refresh and revocation policy; whether any bearer sender-constraining / anti-replay mechanism is selected (RFC 9700 §2.2; **none assumed**); LiveKit join-token TTL and room-mapping authority (the 6 h dev value is not approved).
4. Whether the 24 h idempotency-retention floor and scheduling intervals proposed in `#61`/`#35` are accepted (their D1/D2 remain OPEN there).
5. Staging evidence acceptance: who signs off the cross-account matrix and independent security/privacy review. Provider legal/service terms and retention claims remain OPEN; none are resolved or asserted here.

## 9. What can proceed for `#23` / `#35` once authority is agreed

Only planning and test-definition work, then gated staging work — **not production Executor**:

- Fix the owner choice above and reconcile it into the canonical spec and the owner Decision Log before any code.
- Align `#23` and `#35` on one internal-owner contract and one `Depends(get_current_user_id)` shape; keep caller-supplied identity rejected at every entry point.
- Write RED acceptance cases from §6 and the `#61` contract/fixture; keep real cross-account isolation marked `BLOCKED` until the verified-owner dependency actually exists.
- Prepare (do not deploy) a default-off, flag-gated staging slice; execute negative/positive cases in staging with synthetic accounts and independent review.
- Production implementation still requires Gate T/R/P, Architecture and a separate Gate E Go/No-Go; this document grants none of them.

**No PR is opened until the owner/Codex accepts this draft.** No legal or production-support claim is made.
