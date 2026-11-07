# WS-A — Real-time media foundation (P0) — issue draft

Parent: parent epic `docs/tickets/voice-production-epic-draft.md` (G0–G4; G5 GA riêng).
Spec: `docs/documents/voice-speaking-coach-production-spec-v2.md` §12 Workstream A, §4, §7.
Trạng thái: draft, chưa file GitHub, chưa implement.
Owner: TBD (product owner assigns khi file issue).
Status: draft → review → filed.
Metrics (báo trong issue + evidence pack): phân phối speech-end → first-audible (p50/p95 + raw rows), speech-start → audio-stop (p95 + raw rows), counts: barge-in confirmed/false-positive, echo ghost turns, stale-chunk leaks (0), endpointing early-cutoff rate.

## Requirement / Acceptance ID

- Requirements: VOICE-001, VOICE-002, VOICE-003, VOICE-004, VOICE-005, VOICE-006, VOICE-007, VOICE-008 (mic mute E2E); PLATFORM-003 (trace — WS-A là primary owner đo đạc; WS-D chỉ consume vào evidence pack), PLATFORM-004 (degraded fallback có nhãn).
- Acceptance: AC-01, AC-02, AC-03, AC-04, AC-05, AC-06, AC-07, AC-17 (WS-A là primary owner đo p50/p95 trên headset route; WS-D consume kết quả vào release evidence pack, không đo lại).
- SLO liên quan: PERF-01 (warm speech-end → first audible p50 ≤ 1.0s, p95 ≤ 1.5s, target), PERF-02 (speech-start → audio stop p95 ≤ 300ms, stretch target).
- ADR liên quan: ADR-001 (audio setup), ADR-002 (STT/VAD/turn detector), ADR-003 (interruption semantics), ADR-004 (latency SLO feasibility — target trên do WS-A chứng minh/khẳng định lại), ADR-010 (Pocket streaming/cancel).

## Dependencies

- Không có (đi đầu; B/C/D phụ thuộc A).
- Chặn G1: chỉ exit khi AC-01…07 + AC-17 pass trên supported setup đã công bố.

## Phạm vi (từ spec §12)

- A1. Đóng băng text-only path hiện tại + test; feature flag `VOICE_PIPELINE_MODE=audio_realtime|legacy_text`.
- A2. Browser publish mic audio track lên LiveKit; AgentSession nhận audio input (hiện tại `audio_input=False`, `stt=None, vad=None` — xem `livekit_agent.py:146-150`).
- A3. Tích hợp/chọn STT + VAD/turn detector trên Debian, verify language/CPU/resources.
- A4. Turn-state manager, partial/final events, xử lý pause/backchannel.
- A5. Cancellable model/TTS output, epoch queue flush, response lineage (`response_id`, `turn_id`, `generation_epoch`).
- A6. Device test + instrumentation speech-end → audible-first và barge-in → audible-stop.

## Tests và evidence (không suy ra PASS từ test giả lập hoặc HTTP 200)

- WebRTC track test + during-TTS user-audio capture trace (VOICE-001/002).
- Barge-in E2E với verified audio timestamps, không replay stale chunk (VOICE-003/006, AC-02/07).
- Echo test matrix trên approved setup; setup chưa pass ghi rõ unsupported (VOICE-004, AC-04).
- Pause/noise/filler set với early-cutoff log (VOICE-005, AC-05/06).
- Transcript/audio alignment check (VOICE-007).
- Mic mute E2E: muted state stops publication/processing as expected; UI status matches actual recognition state (VOICE-008).
- Mỗi measurement theo template Appendix A spec (run_id, case_id, spec_version, code_commit, browser/device/network, model, prompt_version, pipeline versions, raw rows, CI/uncertainty, excluded samples + lý do).

## Rollback

- Giữ legacy text path sau flag; revert flag về `legacy_text` khi audio pipeline lỗi. Text-only không được tính đạt full-duplex acceptance (§3.1).

## Real device gates (bắt buộc, không thay bằng synthetic)

- Debian WSL + Chrome/Edge desktop + wired/USB headphones, phòng yên tĩnh, route Tailscale; log ICE candidate/protocol cho mỗi benchmark.
- Speakerphone/no-headphone là gate tương thích riêng; chưa pass thì không claim.
- Định nghĩa latency theo §9 (`speech_end`, `first_audible_audio`, `audio_stop` = audible thực, không phải timestamp lệnh cancel).

## Definition of Done

- AC-01…07 và AC-17 pass trên supported setup đã công bố + measurements đính kèm; G1 exit.
