# progress.md — legacy workstream draft inventory (local-only)

> Current phase status: see root [`progress.md`](../../progress.md) and [`agent-sdlc-handoff.md`](agent-sdlc-handoff.md). This file keeps the original requirement-coverage inventory.

Cập nhật: 2026-11-07. Phạm vi worker: chỉ tạo/sửa file mới dưới `docs/tickets/voice-v2/`; không sửa source/spec/file người dùng, không đụng GitHub, không commit. Epic draft `docs/tickets/voice-production-epic-draft.md` (worker khác) không có finding nên giữ nguyên.

## Drafts trong thư mục này

| File | Nội dung | Trạng thái |
|---|---|---|
| `ws-a-realtime-media-foundation-draft.md` | WS-A A1–A6 (VOICE-001…008, AC-01…07/17, PERF-01/02, ADR-001…004/010, G1; AC-17 + PLATFORM-003 primary owner) | draft, findings applied |
| `ws-b-conversational-intelligence-draft.md` | WS-B B1–B4 (CONV-001…004, AC-08/10/11, QUAL-01/04, ADR-005 accepted + ADR-008, G2; single-model benchmark) | draft, findings applied |
| `ws-c-speaking-improvement-draft.md` | WS-C C1–C4 (COACH-001…004, AC-09/12, QUAL-02/03 + QUAL-05 consume-only, ADR-011, G3) | draft, findings applied |
| `ws-d-productionization-draft.md` | WS-D D1–D5 (VOICE-009, PLATFORM-001/002/005/006 + PLATFORM-003/AC-17 consume-only, AC-13…20 new AC-14, REL-01/SEC-01/PRIV-01, ADR-006/007/009, G4; D2 parallelizable) | draft, findings applied |
| `adr-005-qwen-ollama-draft.md` | Fixed model Qwen 2.5 0.5B via Ollama; runtime choice accepted by owner 2026-11-07; adapter and E2E pending | accepted-runtime-choice, implementation + benchmark pending |

Parent epic draft (worker khác, không thuộc thư mục này): `docs/tickets/voice-production-epic-draft.md`.

## Thứ tự phụ thuộc khi file + implement

A → B → C, A → D (D2 + phần policy/audit của D4 may be schedulable earlier after contract approval; WIP=1 keeps execution serial). See `docs/tasks/VOICE-001.md`; the plan is conditional on Gate R/T.

## Open items (current)

- [RESOLVED 2026-11-07] AC-14: one fixed Qwen 2.5 0.5B model, latest owner decision Ollama; earlier llama.cpp choice superseded. Spec v2.0.2-draft, ADR-005, QA catalog and drafts are aligned locally; no GitHub issue filed.
- [BLOCKED before Executor] Gate R: prove LangChain/LangGraph adapter compatibility with LiveKit Agents 1.8.10 streaming, cancellation, errors, metrics and trace lineage; review dependency security/license/versions.
- [PENDING OWNER REVIEW] Gate T: approve scenarios, mock/real boundary, support setup, performance targets, audio policy and privacy decisions before freeze.
- Historical GitHub issues #4–#9/#12 are not the active tracker; only use as read-only context if needed. Current work is local.
- Mọi gate G0–G4: chưa chạy, chưa pass; device gates (Debian WSL + Chrome/Edge + headphones + Tailscale, second device cho D) chưa verify.
- Keep local drafts in `docs/tickets/voice-v2/`; issue tracking is local only.

## Coverage counts (historical inventory; recheck against spec v2.0.2-draft before planning)

- Requirement IDs: 23 total (VOICE-001…009, CONV-001…004, COACH-001…004, PLATFORM-001…006) — all mapped: VOICE-001…008 → WS-A, VOICE-009 → WS-D, CONV → WS-B, COACH → WS-C, PLATFORM → WS-D (003 consume-only). Corrects the earlier 21-count: VOICE-008/009 were unowned and are now assigned.
- Acceptance criteria: 20 normative AC rows (AC-01…20, AC-14 rewritten) + 1 labeled history row (removed switching scenario). SLOs: PERF-01/02 → WS-A (+ADR verification), QUAL-01/04 → WS-B (05 measured A/consumed C), QUAL-02/03 → WS-C, REL-01/SEC-01/PRIV-01 → WS-D. ADRs 001…011 all referenced.

## Documentation vs implementation (tách rõ, không claim gate)

- Documentation coverage: đầy đủ theo counts trên — mọi requirement/AC/SLO/ADR đều có owner trong drafts.
- Verified implementation/release progress: none claimed. The source tree is dirty and must be re-audited before treating it as baseline. Runtime minilab exists, but no voice E2E or human quality gate has passed; G0–G4 remain unverified.

## Review findings applied (2026-11-07; skills: code-review-expert + writing-plans loaded, code-review-design unavailable — load attempt failed; prior review findings from task_474fc9ae0058)

- AC-17 + PLATFORM-003: WS-A là primary owner đo đạc, WS-D consume-only vào evidence pack (tránh double-count).
- QUAL-05: số đo do WS-A sở hữu, WS-C consume cho coaching gate.
- Owner/Status/Metrics fields: đã điền đầy đủ 4 WS drafts (Owner TBD).
- ADR-005 now records the fixed Qwen/Ollama runtime choice; AC-14 remains single-model acknowledgment + unsupported-model rejection, switching removed.
- WS-B: dual-prompt citations (`livekit_agent.py:48-56` vs `voice_application.py:141-157`).
- WS-D: ADR-006/007/009 refs; D2 + phần policy/audit của D4 song song được với WS-A; WS-A thêm ADR-004.
