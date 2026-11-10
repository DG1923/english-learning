# Voice Coach v2.1 — implementation foundation slice (draft PR #15)

**Date:** 2026-11-10  
**Repo:** `DG1923/english-learning`  
**Source branch:** `implementation/voice-coach-foundation-v21-20261110`  
**Base branch:** `feature/livekit-web-integration`  
**Review status:** `DRAFT_PR__FOUNDATION_ONLY__NO_MERGE_OR_DEPLOY`  
**Owner:** explicitly asked to start coding 2026-11-10 and continued execution. This draft work does **not** self-certify T/R/Architecture/P, physical Gate V, provider legal approval or public production readiness.

## Delivered code and safety controls

1. `apps/backend/src/english_learning_api/domain/voice/session_contract.py` — pure deterministic `VoiceSessionContract` for explicit A1–B2/5-10-15min inputs, first-observed-audible timer, exactly-once logical final with owner+session+STT epoch, duplicate reject, echo needs independently confirmed intent, verified barge-in supersession via response epoch, pause/resume, 5s reconnect boundary, terminal reply fence and expiry-only visual report eligibility. **No LiveKit/audio side effects; this alone does not implement voice.**
2. `apps/backend/tests/test_voice_session_contract.py` — 20 deterministic pytest cases including 5 invalid-preflight param variants, pause/suspend, expired/reconnect and output fencing.
3. `apps/backend/src/english_learning_api/api/routers/v1/livekit_router.py` — legacy unauthenticated `/livekit/token` spike **fails closed by default** with HTTP 403, including when token secrets exist. Only explicit local research mode with two flags allows dev minting, and `ENVIRONMENT=production|prod|staging|stage` blocks it even then. **No production authenticated token endpoint has been implemented.**
4. `apps/backend/tests/test_livekit_token.py` — existing JWT success test updated for explicit local-only opt-in; 3 added denial tests: default 403, wrong opt-in 403, production opt-in 403.
5. `apps/backend/.env.example` — documents deliberately unsafe dev-only opt-in flags, commented by default. Never enable on Internet-exposed service.

## Observed verification (not overstated)

The separate container cannot clone/access this repository via HTTPS (DNS resolution failed) and the linked GitHub PR showed **zero workflow/check runs** at the point of review. We therefore reconstructed an **independent minimal Python mirror from connector-fetched branch code** at `/mnt/data/voice_foundation_verify` and ran:

```sh
cd /mnt/data/voice_foundation_verify
PYTHONPATH=. pytest -q security/test_gate.py tests/test_voice_session_contract.py
# 26 passed in 0.26s
```

- The 20 session cases mirror the committed `test_voice_session_contract.py` exactly, but were **not executed against the installed monorepo**. Unit tests use plain domain classes and no real mic, model or SDK. This is `L1_LOCAL_MIRROR_PASS` only.
- Six separate security guard permutations use an import stub for `livekit.api` and the branch's route logic, testing rejection/guard policy only. These **do not** run the repository's real `TestClient(create_app())` or verify LiveKit JWTs; full backend security tests remain **NOT RUN**. Existing GitHub test changes add three denial tests but have no actual runner evidence yet.
- No `uv sync` / `make check` / Python backend full pytest / JS Vitest / browser E2E / physical audio or latency was run against this branch. GitHub CI status must be verified before review/merge.
- No external Edge TTS calls or model changes performed.

## Known gaps before integration and production

| Concern | Observed state and next requirement |
|---|---|
| Auth security | Endpoint is fail-closed by default, **but there is no production auth/token implementation**. Also legacy voice REST endpoints may remain unauthenticated; audit all routes and ensure scoped user/session ownership before public access |
| Domain ownership | `FinalTranscript.owner_id` and `human_intent_confirmed` must originate in authenticated/verified server logic, **never blindly trusted from client JSON** |
| Real STT | Current `VoicePage.tsx` still suspends recognizer during tutor response and discards finals while agent is speaking; pluggable Chrome provider and actual echo/turn detection remain undone |
| LiveKit Turn ACK | No app-level accepted/dedupe ACK binding on pinned SDK yet. `lk.chat` send is transport receipt only; exact handler needs Gate R compatibility evidence |
| Audio + TTS | Current agent worker still references Pocket/llama.cpp-style config, while production direction is Edge TTS + fixed Ollama. Decode/cancel/terms cannot be silently assumed |
| Session control | Domain reducer not yet wired to FastAPI/LiveKit client; timer's real first-audible signal not implemented; multi-process durable session ownership pending |
| Correction/report | Coaching policy, retry UI, scoring evidence and visual-only expiry report remain future implementation slices |
| Resource/acceptance | 4GiB co-located envelope, G50 200-turn physical and 160 echo/barge-in cases, expert calibration **NOT RUN** |

## Handoff and review

**Do not merge draft PR #15 yet.** Required follow-up: run full repo test commands on actual branch in configured CI or external team workstation, then independent code/security review; close or explicitly defer T/R/Architecture/P contracts, and route integration work via the approved ticket DAG. Any owner direction to code is respected as a draft isolated branch, not an inferred Gate V PASS or production deployment authorization.

**Evidence verdict:** `FOUNDATION_PURE_DOMAIN_L1_MIRROR_VERIFIED__FULL_REPO_AND_LIVEKIT_E2E_NOT_RUN__DRAFT_NO_MERGE`.
