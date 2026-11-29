# Voice coach decision resolution and remaining questions

**Updated:** 2026-11-07  
**Decision source:** [`DECISIONS.md`](../documents/DECISIONS.md)  
**Status (2026-11-07):** Gates 30, 36, and 50 have owner product decisions. Owner has approved transition from Spec/Gate A to Gate T; Gate T remains open for acceptance details and physical evidence.

`DECISIONS.md` is the owner-choice source. Resolutions are recorded there first, then reconciled into the production spec and acceptance contract. This file tracks the specific conflicts and details still needed; it does not pass a full SDLC gate.

## Gate 30 — Overall Speaking score — RESOLVED

**Owner decision (2026-11-07):** Average the valid, validated skill scores available in the report and state how many of six skills were included. A skill marked `N/A` is excluded. The no-valid-score case has no defined mean; showing Overall as `N/A` is the draft acceptance interpretation and must be reviewed at Gate T.

This resolves the earlier conflict between equal averaging, Gate 25 `N/A`, and Gate 28's deferred pronunciation score. Do not average unvalidated values or imply all six skills contributed when some are unavailable.

The formula is approved as product direction only. Rubric validation, evidence sufficiency, and calibration remain release gates.

## Gate 36 — Difficulty control — RESOLVED

**Owner decision (2026-11-07):** B — learner controls difficulty completely; the AI may suggest a level but never changes it automatically, including during a session.

This later decision supersedes Gate 6's earlier automatic adaptation behavior. Gate 6 still means the learner chooses the initial self-estimated level and begins without a placement test. No hybrid adaptation is approved.

## Gate 50 — Physical acceptance browser matrix — OWNER DECISION RECORDED

**Owner amendment (2026-11-07):** Desktop Chrome Stable; Chrome browser-provided free STT may use the browser provider cloud. Use Edge TTS and Qwen 2.5 0.5B via Ollama. The current observed test host is Windows 11 Home x64 build 26200. The exact Chrome version is captured for each run because Stable is a rolling channel. Other browsers are out of the initial acceptance matrix.

The owner-selected browser/STT scope and cost boundary are resolved. The Windows 11 Home x64 build 26200 row is the observed test host, not a separate owner decision. For each Gate T physical run, record the full Chrome version, Windows build, STT language and observed processing mode/provider, and microphone/speaker route. If Chrome does not expose working speech recognition for the tested setup, fail the capability check visibly; do not substitute a transcript or an unapproved STT engine.

Gate T must still freeze the run protocol and pass/fail oracle for this selected matrix:

- Browser-hosted remote STT is accepted as a product choice; the user notice must disclose that audio/transcript may be processed by the browser provider. Exact provider behavior and privacy disclosure remain to be validated.
- Required primary row: Windows 11 x64 + Chrome Desktop Stable; record actual version/build and both headset and speakerphone routes. Other browsers are not in initial acceptance scope.
- Required language and user-visible failure behavior remain acceptance details to freeze. No silent fallback is allowed.

Evidence context: Chrome has on-device Web Speech recognition, but the owner accepts browser-hosted cloud STT as well. Browser feature availability and actual provider behavior still need to be recorded in the selected Chrome Stable run.

Gate 48 separately requires both headset and speakerphone echo tests. Keep both setups unless the owner changes that decision. The linked Chrome `chrome.tts` documentation is for a Chrome extension TTS API; it does not establish web-app STT support.

## Other pending details

The Gate 50 product choice alone did not pass Gate A; owner later explicitly approved the Spec phase and advanced to Gate T. That phase sign-off does not freeze Gate T. `DECISIONS.md` still lists pending per-skill rubric and calibration, minimum speaking duration, privacy/retention parameters, latency protocol, safe timer/handoff details, architecture ADRs, and QA/release approvals. Resolve or explicitly defer each before freezing affected acceptance criteria or marking a ticket `READY`.
