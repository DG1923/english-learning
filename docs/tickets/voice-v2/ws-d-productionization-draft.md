# WS-D — Productionization (P0/P1) — issue draft

Parent: parent epic `docs/tickets/voice-production-epic-draft.md` (G0–G4; G5 GA riêng, public path là gate riêng).
Spec: `docs/documents/voice-speaking-coach-production-spec-v2.md` §12 Workstream D, §7.5, §8, §10, §11.2.
Trạng thái: draft, chưa file GitHub, chưa implement.
Owner: TBD (product owner assigns khi file issue).
Status: draft → review → filed.
Metrics (báo trong issue + evidence pack): stale-409 recurrence (= 0 sau fix, không restart API), unauthorized-access bypass (= 0), soak stats (sessions completed, reconnect success, latency tails), a11y audit pass/fail per criterion, retention/deletion job runs.

## Requirement / Acceptance ID

- Requirements: VOICE-009 (visible stop/end session + explicit statuses; status display verified on device route in WS-A AC-17 tests, full UI/a11y sign-off here), PLATFORM-001 (session lease/cleanup), PLATFORM-002 (server authz), PLATFORM-005 (a11y), PLATFORM-006 (privacy/retention); PLATFORM-003 consume-only (số đo do WS-A sở hữu; WS-D chỉ đưa vào evidence pack); PLATFORM-004 (retry/degraded fallback).
- Acceptance: AC-13 (close/pagehide/disconnect/reopen, no stale-409), AC-14 single fixed model (spec v2.0.2-draft 2026-11-07: server ack Qwen/Ollama; reject unsupported-model request with clear message and no alternate provider routing; replacement tests: single-model ack + unsupported-model rejection incl. legacy LFM/`model_select` payload), AC-15 (permission loss/UDP loss/STT-LLM-TTS errors), AC-16 (unauthorized room/token/session ops rejected + audited), AC-17 consume-only (WS-A owns p50/p95 measurements; WS-D uses them for release sign-off), AC-18 (second tailnet device + clean restart), AC-19 (keyboard/screen-reader), AC-20 (retention/notice/recording audit matches implementation).
- Gates: REL-01 (no permanent stale-409, critical), SEC-01 (0 critical bypasses, critical), PRIV-01 (notice/consent/retention 100%, critical).
- ADR liên quan: ADR-006 (session registry: lease + LiveKit reconciliation vs durable registry), ADR-007 (retention days + deletion owner), ADR-009 (public network: Tailscale pilot trước, public ICE/TURN/auth là gate G5 riêng).

## Dependencies

- Phụ thuộc WS-A (lifecycle/media route) + WS-B (summary để xác định retention scope). Ngoại lệ song song: D2 (scoped auth/token audit/privacy notice/retention policy) và phần policy/audit của D4 không cần audio pipeline, có thể triển khai song song WS-A; D1/D3/D5 chờ WS-A.
- Liên kết issue hiện có: #4 (S1 session lifecycle) — đối chiếu/tái sử dụng, không duplicate; #12 (fake LLM cho test WS).

## Phạm vi (từ spec §12)

- D1. Session lease/reconciliation + abnormal disconnect cleanup (hiện in-memory `active_session_id`, beacon best-effort; stale-409 đã từng kẹt — cần lease/TTL + LiveKit presence reconciliation + idempotent end).
- D2. Scoped auth, token audit, privacy notice + retention policy (hiện `/livekit/token` dev-only no-auth — `livekit_router.py:54-60`; room = session UUID bearer; TTL 6h; cần auth/room-mapping trước production + retention days/deletion owner theo ADR-007).
- D3. Second-device media route, ICE/TURN diagnostics, resource/capacity benchmark (ports/config theo `deploy/livekit.yaml` phải verify thực tế 7880/7881/50000–60000/7882; signaling success ≠ media reachability; concurrency limit 1 tới khi đo xong).
- D4. Error recovery matrix (§8.2), keyboard/a11y (§8.3, WCAG 2.2 AA audit trước khi claim), monitoring/alerts (§10.4), rollback path với honest labeling.
- D5. Pilot soak (15–30 min sessions, repeated start/end, memory + latency tails) + release evidence pack; GA cần G5 go/no-go riêng.

## Tests và evidence

- Backend voice HTTP tests + lifecycle E2E: normal end và abrupt-disconnect path đều mở session mới được, không restart API/agent.
- Security integration tests: mọi unauthorized token/session operation bị reject; audit trail đầy đủ.
- Failure injection: permission denied, lost UDP, STT/LLM/TTS timeout — recoverable UX, không fake listening/speaking state.
- Stop/end session UI E2E (VOICE-009): visible stop control + explicit statuses work on target device; keyboard/screen-reader pass covered in D4 a11y audit.
- A11y audit thật (keyboard-only pass, screen reader, transcript text equivalent, autoplay control).
- Privacy/data flow audit: notice trước mic grant, default không persist raw audio/transcript quá session nếu chưa opt-in (§10.2), retention/deletion job + owner.

## Rollback

- Rollback về stable mode (text path sau flag) với nhãn trung thực; degraded mode phải báo rõ, không silent.

## Real device gates (xương sống của workstream này)

- AC-18 bắt buộc: second Tailscale device hoàn thành full flow 1–7 của handoff + clean restart.
- Mọi benchmark ghi ICE candidate/protocol, packet loss/jitter/RTT, WSL resources, commit, model runtime.
- Tab switch/minimize phải giữ session (§7.5); chỉ `pagehide`/close mới end (best-effort + backend expiry, không phụ thuộc mỗi `sendBeacon`).

## Definition of Done

- AC-13…20 đạt theo AC-14 mới (single-model ack + unsupported-model rejection); switching acceptance cũ removed khỏi normative scope; REL-01/SEC-01/PRIV-01 đạt; G4 exit; evidence pack đủ cho pilot sign-off.
