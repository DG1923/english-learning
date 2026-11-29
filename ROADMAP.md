# Voice Speaking Coach Roadmap

**Feature:** VOICE-001  
**Requirements source:** `docs/documents/voice-speaking-coach-production-spec-v2.md`  
**Current revision:** v2.0.4-draft  
**Decision input:** `docs/documents/DECISIONS.md`  
**State:** Owner marked Spec/Gate A complete and advanced to Gate T on 2026-11-07. Acceptance remains in progress; no implementation phase is authorized.

| Phase | Gate | State | Evidence / exit condition |
|---|---|---|---|
| Request / Spec | A | Owner-approved complete for transition | Gate 30 and Gate 36 are resolved by owner amendment; Gate 50 product choice is recorded: Chrome Desktop Stable; browser STT cloud processing is allowed. Current observed test host: Windows 11 x64 build 26200. Physical evidence and acceptance details remain open in Gate T. Edge TTS is the selected direction; service/privacy/streaming validation remains for Gate R. Scoring eligibility/`n=0`, transcript retention, latency and timer/disconnect details remain open; raw audio/video persistence is prohibited. See `docs/decisions/GATES-23-52-OWNER-REVIEW.md`. |
| Acceptance | T | In progress; draft, not frozen | `docs/acceptance/VOICE-001.md` references v2.0.4-draft and adds an Overall `n/6` case. AC-01…23 now map to E2E scenarios and QA catalog cases, including new timer, level, retry and scoring cases. Gate T remains draft until owner approves unresolved oracle details, mock/real boundaries, environment and thresholds. |
| Reuse research | R | Conditional; blocked by Gate T and required spikes | `docs/research/VOICE-001.md`; LiveKit 1.8.10 LLM interface was inspected. LangChain/LangGraph → LiveKit stream/cancel/error/trace, Edge TTS online stream/cancel/privacy, and selected Chrome browser-STT behavior remains unverified. |
| Planner | P | Conditional draft | `docs/tasks/VOICE-001.md`; one serial DAG. Revalidate after Gate A/T/R pass; do not mark tickets READY before then. |
| Executor | E | Not started / gated | Start only after A/T/R/P pass. WIP=1; assign one ready local ticket at a time. Verify OpenCode uses Muse 1.3 before dispatch. |
| E2E / Review | V | Not started; target G4 private pilot | Run the cumulative G0–G4 QA pack on the exact candidate SHA; real mic/WebRTC/device evidence and independent review required. G5 verification starts only after G4 passes and needs separate owner approval. Mocks do not satisfy L3/L4. |

## Capability audit (2026-11-07)

- Superpowers, `find-skills`, and `research` are available in the current Codex host.
- The global skill catalog includes `poteto-mode` and `setup-pstack` (`C:/Users/odpai/.agents/skills/{poteto-mode,setup-pstack}/SKILL.md`); `Test-Path` confirmed both files. `Get-Command pstack,ps-start,ps-resume,ps-doctor` returned no commands, and neither the global nor project `.agents/skills` contains `ps-*`. Use installed mode skills for their documented playbooks; keep project phase state in local artifacts and do not claim `/ps-start`, `/ps-resume`, or `/ps-doctor` ran.
- Orca CLI is available. OpenCode/Muse assignment is deferred until an Executor ticket is READY; verify the selected model with the orchestration run result before work starts.
- `code-review-design` is not present in the current skill catalog; review can use available `code-review-expert` + `code-review` unless that requested skill becomes available.
- Current dirty source changes are user/worker-owned and have not been treated as verified baseline evidence.
- `DECISIONS.md` records owner choices, not implementation approval. Gates 30 and 36 are resolved; Gate 50 product choice is recorded; further acceptance details and physical evidence remain pending. See the owner-review artifact before freezing Gate T.

## Work breakdown

See `docs/tasks/VOICE-001.md` for ticket dependencies and the local issue order. GitHub issue creation is not part of this workflow.
