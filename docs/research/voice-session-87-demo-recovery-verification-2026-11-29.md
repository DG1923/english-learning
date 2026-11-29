# Voice session #87 — legacy demo recovery, implementation evidence (2026-11-29)

**Scope:** issue #87 only, authorized separately from S01/S02 production. No spec,
ADR, gate, release, push or PR change. The live demo (`:5252/:8028/8118`,
`:8000/:5173`), the WSL proof and the triage stack (`:18000/:15173/:15174`) were
not touched. Earlier untracked repro evidence (`.repro87/`, `repro87-ui.mjs`,
`vite.repro87.config.ts`, `voice-session-87-triage-2026-11-29.md`) is preserved.

## Isolated verification stack

- backend `127.0.0.1:18001`, fresh DB
  `sqlite:///C:/Users/odpai/AppData/Local/Temp/opencode/verify87/verify87.db`
- web `127.0.0.1:15175` (`VITE_VOICE_TRANSPORT=ws`) and `127.0.0.1:15176`
  (default LiveKit transport), each pointing `/api` at `:18001`
- Playwright Chromium drove the **real legacy VoicePage**, not a stub.

## Root cause and fix

The triage established an unowned process-global slot: any caller could start a
409, `end` trusted a caller-supplied sid, wrote a `sessions` row for unknown ids
and could terminate another tab's session; a late 409 could remove the End
button while a session remained live.

The fix binds the single lease to an opaque per-tab capability issued by the
server at start and held in `sessionStorage` (per-tab, survives reload/nav):

1. `POST /voice/sessions` returns `owner_token`. A repeat start with the same
   capability is **idempotent** (same sid, no new application session); a
   different capability gets 409 with no session id disclosed.
2. `POST /voice/sessions/{sid}/end` verifies the capability for browser callers:
   foreign/missing capability → 403, unknown sid → 404. Neither writes a DB row
   nor changes the slot. A repeat end by the owner is a 200 no-op.
3. The pagehide/unmount beacon carries the capability in a JSON Blob, so reload
   and navigation end only this tab's own session.
4. The WebSocket join guard also requires the capability before accept, so a
   stray tab cannot issue `session_end` silently.
5. A request without `Origin` is the explicit, documented server-to-server path
   used by the existing LiveKit agent's end notification; it still works and is
   not a browser bypass (a wrong browser token is 403 in the real UI path).
6. UI recovery: rapid starts are collapsed by a synchronous guard; a busy start
   shows a clear message plus **Retry start**; an owned session keeps **End
   session** available if a later step errors; an optional scorecard failure no
   longer traps the UI in an error state after the server confirmed the end.

## Evidence (commands and results)

- RED first: `uv --directory apps/backend run python -m pytest tests/test_voice_session_87.py -q`
  → 6 failed / 1 passed before implementation (foreign/unknown end returned 200,
  duplicate row on repeat end, WS join accepted without owner).
- GREEN: same command → **7 passed**.
- `uv --directory apps/backend run python -m pytest -q` → **371 passed**
  (existing WS tests updated to present the token issued at start).
- `make check` → turbo check (4/4), `uv lock --check`, backend pytest
  **371 passed**; final run after the last UI fix also passed.
- Web E2E against the isolated stack (`playwright.verify87.config.ts`, now removed):
  `voice-lifecycle.e2e.ts` + `voice-smoke.e2e.ts` → **4 passed** on `:15175`;
  `voice-livekit.e2e.ts` → **1 passed** on `:15176`.

## Real isolated UI matrix (Playwright, 25/25 PASS)

Ordinary user actions, with slot probed after each:

| Scenario | User action | Result |
|---|---|---|
| B | Start, full reload | Start-only UI; owner-scoped JSON beacon observed; slot FREE |
| C | Start, go to `/courses`, back | Start-only UI; owner-scoped JSON beacon observed; slot FREE |
| D | Triple-click Start | **one** start request (200), End session visible, no alert; slot FREE after End |
| D2 | Tab A starts; tab B starts; A leaves `/voice`; B clicks **Retry start** | B sees busy message + Retry, no End; after retry End visible; slot FREE after End |
| E | Start with mic denied | End session visible, `Voice input: not-allowed`; slot FREE after End |
| G | Foreign owner end; guessed sid end; owner end; repeat end | 403 / 404 / 200 / 200-idempotent; slot stayed occupied until owner end |
| Recovery | Simulate lost pagehide beacon, reload, click Start | same session id reused (idempotent), End visible, no alert; slot FREE after End |

`ALL PASS` (exit 0) from `node verify87-ui.mjs` against `:18001/:15175`.

## Remaining risks / status

- Status: demo fix implemented and verified; production Voice Executor and all
  release gates unchanged. No push/PR/release.
- The owner capability is a per-tab browser capability, not an authenticated
  account identity (the demo runs with identity default-off). Account-level
  ownership remains a production-gate decision, not solved here.
- LiveKit agent cleanup is preserved via the explicit no-Origin internal path;
  it was not re-verified against WSL proof in this task.
