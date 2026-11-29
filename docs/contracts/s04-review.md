# S04 Review API Contract (`#61`) — Sub-task of `#35`

**Status:** CONTRACT DRAFT — Executor gate NOT authorized.  
**Owner issue:** `#35` (`S04/review`).  
**Contract issue:** `#61` (this document).  
**Catalog dependency:** `#33` (`S04/catalog`) — `word_id` keying and fixture provenance.  
**Shared with:** S01 `#23`.  
**Auth dependency:** `#62` / `#64` / `#35` blocked; see §4.  
**Machine-readable fixture:** [s04-review.fixture.json](fixtures/s04-review.fixture.json).

> [!IMPORTANT]
> No migrations, no schema changes, no runtime changes, no production deployment,
> no unapproved auth/identity service. This document is docs/contract only.

---

## 1. Server-Owned Subject and Idempotency Design

### 1.1 Server-owned subject (owner identity)

The review owner is **always assigned by the server**, never supplied by the
caller. The future authenticated endpoint resolves owner from a verified bearer
credential (e.g., `Depends(get_current_user_id)`) that raises
`UnauthorizedException → 401` when absent or invalid. The request body **must
not** contain a `user_id`, `owner`, or any caller-provided identity field.

**Why:** The existing `voice_router.py` and `livekit_router.py` endpoints both
trust caller-supplied `user_id` and explicitly record this as a known risk
(LK-1 / LK-3). The review endpoint must not repeat this pattern. Owner is a
server-minted identity attached during authentication, not a client claim.

### 1.2 Ratings — `again` / `got_it`

| Rating    | Meaning                                   |
|-----------|-------------------------------------------|
| `again`   | Learner wants to see this card again soon |
| `got_it`  | Learner feels confident with this word    |

These are the two values used by the existing FE (`review.ts`, `ReviewRating`
type). No other values are accepted; unknown ratings return `422`.

### 1.3 Idempotency key (client-generated UUID v4)

The caller generates a **UUID v4** (`crypto.randomUUID()` on the browser side)
and passes it as `idempotency_key`. The server uses this key plus the
authenticated owner to determine whether a request has already been processed.
The key is **not** a substitute for auth — it is a replay-safety mechanism
only.

---

## 2. Request Shape

```
POST /api/v1/vocabulary/review
Content-Type: application/json
Authorization: Bearer <token>          ← not yet implemented; see §4
```

```jsonc
{
  "word_id": "s04-b1-agenda",
  "rating": "got_it",
  "idempotency_key": "00000000-0000-4000-8000-000000000001"
}
```

**Field rules:**

| Field             | Type   | Required | Constraints                                              |
|-------------------|--------|----------|----------------------------------------------------------|
| `word_id`         | string | yes      | `^s04-b[12]-[a-z0-9-]+$`; must match a live catalog card |
| `rating`          | string | yes      | `"again"` or `"got_it"` (exact, lowercase)               |
| `idempotency_key` | string | yes      | UUID v4 format `^[0-9a-f]{8}-…-4[0-9a-f]{3}-[89ab]…$`   |

**Fields explicitly NOT accepted in the request body:**

- `user_id`, `owner`, `subject`, `account_id`, or any caller-claimed identity.
  Presence of any such field → `422` or silently ignored (server MUST NOT use
  the value).

---

## 3. Response Shapes

### 3.1 Accepted (new review recorded) — `201 Created`

```jsonc
{
  "saved": true,
  "idempotency_key": "00000000-0000-4000-8000-000000000001",
  "word_id": "s04-b1-agenda",
  "rating": "got_it",
  "reviewed_at": "2026-11-29T01:06:00Z"
}
```

`reviewed_at` is the UTC timestamp (ISO 8601, `Z` suffix) assigned by the
server clock at the moment the record is committed. The UI clock or client
time is not used.

### 3.2 Idempotent replay (same key, same payload) — `200 OK`

Same body as the original `201` response, using the original `reviewed_at`.
Clients must treat `200` and `201` identically as "saved".

```jsonc
{
  "saved": true,
  "idempotency_key": "00000000-0000-4000-8000-000000000001",
  "word_id": "s04-b1-agenda",
  "rating": "got_it",
  "reviewed_at": "2026-11-29T01:06:00Z"
}
```

### 3.3 Conflict — `409 Conflict` (same key, different payload)

If the same `(owner, idempotency_key)` has been used previously with a
**different** `word_id` or `rating`, the server rejects the request.

```jsonc
{
  "detail": "idempotency_key already used with different payload"
}
```

### 3.4 Unknown word — `404 Not Found`

```jsonc
{
  "detail": "word_id not found in catalog: s04-b1-unknown"
}
```

### 3.5 Validation error — `422 Unprocessable Entity`

Standard FastAPI / Pydantic error envelope:

```jsonc
{
  "detail": [
    {
      "type": "...",
      "loc": ["body", "rating"],
      "msg": "...",
      "input": "..."
    }
  ]
}
```

### 3.6 Unauthenticated — `401 Unauthorized`

```jsonc
{
  "detail": "Not authenticated"
}
```

Raised by the server-side `Depends(get_current_user_id)` via the existing
`UnauthorizedException` class
(`apps/backend/src/english_learning_api/shared/exception/exceptions.py`)
mapped to HTTP 401 by
`apps/backend/src/english_learning_api/api/helpers/exception_handler.py`.

### 3.7 Cross-owner denial — `403 Forbidden`

If, in the future, a review lookup by `idempotency_key` finds a record owned
by a different authenticated subject, the server returns `403` and must not
expose the other owner's data.

```jsonc
{
  "detail": "review belongs to a different owner"
}
```

---

## 4. Idempotency Scope and Boundaries

| Scenario                                              | Key pair                        | Response     | Notes                                               |
|-------------------------------------------------------|---------------------------------|--------------|-----------------------------------------------------|
| **Same key, same payload, same owner**                | `(owner, idempotency_key)`      | `200 OK`     | Original `reviewed_at` returned; no duplicate write |
| **Same key, different payload (word_id or rating)**   | `(owner, idempotency_key)`      | `409 Conflict` | Key already committed with different intent        |
| **Different key, same word**                          | Different keys                  | `201 Created` per request | Each key is independent           |
| **Same key, different owner (concurrent or serial)**  | Same key, different owner claim | `403 Forbidden` | Server resolves owner from auth, never from body  |

**Idempotency window:** The server must retain idempotency records for at least
**24 hours** from the initial `reviewed_at` timestamp. Beyond that window the
same key **may** be accepted as a new request (product decision pending, marked
as an open decision in §6).

**Concurrency:** Under concurrent requests with the same `(owner, key)`, exactly
one request must win the commit; the loser receives the same `200 OK` body as
the winner (idempotent replay). No duplicate rows.

---

## 5. Date and Time Rules

| Rule                        | Decision                                                                      |
|-----------------------------|-------------------------------------------------------------------------------|
| **Clock authority**         | Server clock only. UTC. ISO 8601 with `Z` suffix.                            |
| **`reviewed_at` proposal**  | Server-assigned at commit time; client must not send a date/time field.       |
| **UTC reload behavior**     | On page reload the UI re-reads catalog cards; existing reviews are not shown to the learner in this phase (no `GET /reviews` endpoint in #35 scope). |
| **Due-date / scheduling**   | Out of scope for #35; spaced-repetition scheduling is deferred to a future ticket. |

---

## 6. Authentication Primitive Audit and Block Status

### 6.1 Existing principal options (audit result)

| Location | What it provides | Auth? |
|----------|-----------------|-------|
| `shared/exception/exceptions.py` → `UnauthorizedException` | Maps to HTTP 401 via `exception_handler.py` | Error class only; no auth mechanism |
| `api/routers/v1/livekit_router.py` `POST /livekit/token` | Accepts caller-supplied `user_id` from JSON body, mints LiveKit SFU JWT. Comment: "No auth by design in LK-1" | **Not trusted** — explicitly deferred to LK-3 |
| `api/routers/v1/voice_router.py` `POST /voice/sessions` | Reads `user_id` from request body, falls back to `"default"` | **Not trusted** — same antipattern |
| `libs/db/src/db/datatypes.py` `user_id: str` on `VocabCard`, `GrammarHabit`, `PronunciationRedflag`, `Session` | Schema-level owner column | Column only; no verification |
| `infra/memory/memory_sqlite.py` | Filters by `user_id` column | Filtering only; no auth |

**Conclusion (confirmed from §3 of `s04-vocabulary-catalog.md`):**  
**NO reusable trusted caller authentication primitive exists** in this repo.
No `Depends(get_current_user_id)` or equivalent bearer/session verifier is
present. Caller `user_id` is unauthenticated in every existing endpoint.

### 6.2 Recommended minimal contract boundary (no production auth required)

The smallest safe boundary that keeps #35 unblocked without introducing a
public review route or an unapproved identity service:

1. **Keep the review route absent** from the production router.  
   Register it only behind `VOCABULARY_REVIEW__ENABLED=false` (env flag),
   mirroring the catalog's `VOCABULARY_CATALOG__ENABLED` pattern.
2. **Dev/fixture mode:** When `VITE_VOCABULARY_REVIEW_FIXTURE=true`, the FE
   uses `createFixtureReviewGateway()` (already in `review.ts`) — zero backend
   calls.
3. **Future production path:** When `#62` or `#64` ships a trusted
   `Depends(get_current_user_id)`, wire it into the review router's dependency
   injection without touching the contract shapes defined here.

### 6.3 Block status

| Issue | Status    | Reason                                                      |
|-------|-----------|-------------------------------------------------------------|
| `#62` | BLOCKED   | Requires auth primitive not yet present in repo             |
| `#64` | BLOCKED   | Parked pending real `#35` identity; no trusted principal    |
| `#35` | BLOCKED on cross-user auth | Contract shape is defined here; production endpoint requires auth gate |
| `#61` | CONTRACT DEFINED | This document; no executor work, no schema change   |

---

## 7. Fixture IDs — Catalog Match Proof

The fixture file [s04-review.fixture.json](fixtures/s04-review.fixture.json)
uses `word_id` values drawn exclusively from `CURATED_CATALOG_CARDS` in
`apps/backend/src/english_learning_api/infra/db/catalog_seed.py`.

**Verification:** All fixture `word_id` values match the seed pattern
`^s04-b[12]-[a-z0-9-]+$` and are present as named constants in the seed
(confirmed by reading `catalog_seed.py` at commit `9e259e0`).

| Fixture `word_id`   | Seed entry     | CEFR | Exam tags            |
|---------------------|----------------|------|----------------------|
| `s04-b1-agenda`     | ✓ line 69      | B1   | TOEIC                |
| `s04-b1-confirm`    | ✓ line 80      | B1   | TOEIC                |
| `s04-b1-deadline`   | ✓ line 181     | B1   | TOEIC + IELTS        |
| `s04-b2-allocate`   | ✓ line 316     | B2   | TOEIC + IELTS        |
| `s04-b2-mitigate`   | ✓ line 293     | B2   | IELTS                |
| `s04-b2-consensus`  | ✓ line 327     | B2   | TOEIC + IELTS        |

Total catalog size: **24 cards** (confirmed by `test_easy_first_page_returns_curated_catalog_items`
assertion `body["total"] == 24`).

---

## 8. Open Decisions (must resolve before Executor gate)

| # | Decision required from owner | Default assumption in this contract |
|---|------------------------------|-------------------------------------|
| D1 | Idempotency window length (24 h assumed) | 24 h from `reviewed_at` |
| D2 | Whether `409` same-key/different-payload is a hard error or a silent replay | Hard `409` assumed |
| D3 | Auth ticket number that lands `Depends(get_current_user_id)` | Unknown; `#62` or `#64` or new ticket |
| D4 | Whether `GET /reviews` for the learner's own history is in `#35` scope | Assumed out of scope |
| D5 | Spaced-repetition scheduling / due-date logic | Deferred to future ticket |
