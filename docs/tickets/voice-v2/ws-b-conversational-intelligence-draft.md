# WS-B — Conversational intelligence (P0) — issue draft

Parent: parent epic `docs/tickets/voice-production-epic-draft.md` (G0–G4; G5 GA riêng).
Spec: `docs/documents/voice-speaking-coach-production-spec-v2.md` §12 Workstream B, §5, §11.3–11.4.
Trạng thái: draft, chưa file GitHub, chưa implement.
Owner: TBD (product owner assigns khi file issue).
Status: draft → review → filed.
Metrics (báo trong issue + evidence pack): human rubric scores/relevance và continuity (≥ 90% bar + CI), counts: meaningful turns, topic-drift recoveries, clarification rate; raw rows + reviewer IDs cho mọi run.

## Requirement / Acceptance ID

- Requirements: CONV-001, CONV-002, CONV-003, CONV-004.
- Acceptance: AC-08 (15-min coherence, branching), AC-10 (repeat/slower/rephrase/what-does-X-mean), AC-11 (word-search hint).
- Quality gates: QUAL-01 (≥ 90% relevant trên core cases), QUAL-04 (≥ 90% topic continuity, human-rated).
- ADR liên quan: ADR-005 (fixed Qwen 2.5 0.5B via Ollama — `adr-005-qwen-ollama-draft.md`), ADR-008 (topic default `Travel in London`, A2 pilot).

## Dependencies

- Phụ thuộc WS-A (cần audio pipeline + turn-taking hoạt động mới đo hội thoại thật).
- Chặn G2: exit khi AC-08/10/11 + QUAL-01/04 đạt.

## Phạm vi (từ spec §12)

- B1. Single shared tutor prompt/template có version + config tests (hiện dual prompt `livekit_agent.py:48-56` (PROMPT) vs `voice_application.py:141-157` (system_prompt + model branch) — cần hợp nhất, một nguồn duy nhất).
- B2. Topic state + rolling context; tránh fixed script; optional role-play/hint intents (§5.2 schema).
- B3. Branching 15-minute test; tune response length, turn-taking, correction rate.
- B4. Evaluate Qwen 2.5 0.5B via Ollama (single fixed model, ADR-005 accepted 2026-11-07) on frozen cases + strict quality gate; if it fails, the quality/release gate fails and VOICE-001 stays blocked. Do not switch models or split model roles in this scope; any future model change needs separate owner approval and an ADR.

## Tests và evidence (không suy ra PASS từ test giả lập)

- Frozen evaluation dataset §11.3 (tối thiểu 50 labeled cases, đủ các dimension: conversation, correction/no-correction, turn-taking, STT/unclear/echo, pronunciation-uncertainty, topic drift, explicit intents).
- Human rubric §11.4 (relevance, naturalness, coaching, continuity, turn-taking, evidence honesty; 0–2 mỗi chiều + critical failure override).
- Mỗi model: ≥ 50 labeled conversational turns nhiều scenario (§9 sampling); báo raw rows, CI/uncertainty, distribution/tail, cold-start riêng, excluded samples + lý do.
- Lưu kết quả + môi trường vào `docs/research/`; không gộp CPU benchmark riêng lẻ với latency E2E.

## Rollback

- Pin `prompt_version`; revert về prompt_version trước khi quality gate đỏ. Model switching remains out of scope.

## Real device gates

- Đánh giá tutor phải chạy trên cùng device/browser/network route với WS-A (Debian WSL + Tailscale + target browser); transcript-only review không thay thế audio path khi chấm turn-taking.
- Ghi `spec_version`, `prompt_version`, `model_id`, dataset revision, LiveKit SDK version, runtime config cho mỗi run (§0.1 rule 4).

## Definition of Done

- AC-08, AC-10, AC-11 đạt; QUAL-01/04 đạt ngưỡng; G2 exit.
- AC-14 uses one fixed Qwen/Ollama path. The prior llama.cpp runtime choice is superseded; B4 evaluates conversation quality on Ollama, not the runtime minilab.
