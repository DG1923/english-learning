# Voice Coach — Gate-based Task DAG (DRAFT; NO EXECUTOR AUTHORIZATION)

**Source:** latest owner-approved Voice Coach Blueprint; branch source audit tree `b09af7135a502fad12b8836d374aee09432ea9fd`.
**Tech direction OWNER_SELECTED:** LiveKit + Ollama fixed Qwen2.5 0.5B + Edge TTS.
**Execution WIP:** 1. **Status:** tasks are planned, NOT_READY for production implementation.

## Dependency table

| ID | Phase | Task / surface | Depends on | Exit evidence | Approval |
|---|---|---|---|---|---|
| B-01 | Baseline | Reconcile owner Blueprint decisions 1–52, 14 OPEN policies, source precedence | none | source→requirement ledger, owner diff review | Product owner |
| B-02 | Baseline | Record repo implementation gaps: browser STT, worker, auth, telemetry | B-01 | code path+SHA+observed behavior | Reviewer |
| T-01 | Gate T | Acceptance contract requirement↔scenario matrix across ten groups | B-01 | complete traceability/real-vs-mock mapping | Owner/test reviewer |
| T-02 | Gate T | Score rubric and validity oracle (>=60 s speaking, n/6, N/A) | T-01 | agreed subcriteria weighting, benchmark acceptance | Owner |
| T-03 | Gate T | Session, interruption, pause/expiry, disconnect deterministic oracles | T-01 | event ordering tests/expected results | Owner/test reviewer |
| T-04 | Gate T | Gate50 device matrix + latency ≥200 physical turns, network and denominator | T-01 | approved test protocol; evidence manifest spec | Owner/test reviewer |
| T-05 | Gate T | Consent, 30-day opt-in retention and deletion contract | T-01 | approved UI/log/storage/deletion oracles | Owner |
| R-01 | Gate R | LiveKit capability/API inspection, version & reuse matrix | T-01 | primary API docs, functionality/license evidence | Tech reviewer |
| R-02 | Gate R | STT provenance, server VAD, browser audio alignment prototype | R-01,T-03 | isolated prototype + logs; no production changes | Tech reviewer |
| R-03 | Gate R | LangChain/LangGraph ↔ Ollama fixed-model prototype | R-01 | isolated provider/stream/cancel/error traces | Tech reviewer |
| R-04 | Gate R | Edge TTS adapter streaming/cancellation/privacy/terms prototype | R-01,T-05 | isolated audio/perf/terms report | Tech reviewer |
| R-05 | Gate R | End-to-end voice feasibility, echo/barge-in risk and reuse decision | R-02,R-03,R-04,T-04 | reviewed reuse/rejection ADR evidence | Tech reviewer |
| P-01 | Gate P | Plan foundation/auth and session identity scope | B-02,T-05,R-01 | scoped ticket, expected RED, rollback | Planner review |
| P-02 | Gate P | Plan turn/interrupt/event/state machine + timeout | T-03,R-02,R-05 | scoped ticket, expected RED, rollback | Planner review |
| P-03 | Gate P | Plan Ollama/Edge migration and coaching policy | T-02,R-03,R-04 | scoped ticket, expected RED, rollback | Planner review |
| P-04 | Gate P | Plan scoring, progress and retention deletion | T-02,T-05 | scoped ticket, expected RED, rollback | Planner review |
| P-05 | Gate P | Plan observability, physical E2E and regressions | T-04,R-05 | scoped ticket, expected RED, rollback | Planner review |
| A-01 | Architecture | Present component, sequence, state, data and failure diagrams | R-05,P-01,P-02,P-03,P-04,P-05 | ADR draft, alternatives/tradeoffs/rollback | Owner review |
| A-02 | Architecture | Independent ADR review & owner architecture decision | A-01, all required gates | explicit owner sign-off or BLOCKED | Product owner |

### Rule: conditional rather than fake READY
- T tasks require review and may remain OPEN for required numeric thresholds, scoring validity, privacy and acceptance.
- Research spikes are **isolated** and explicitly authorized; do not change production route.
- Implementation tickets are *documents only*. No RED/GREEN execution while Gate T/R/P/Architecture or explicit owner authorization is missing.
- A-02 cannot PASS via task completion or docs commit; it needs separate owner confirmation and evidence.
- Each future implementable ticket must spell out owner, surface, input/output contract, exact RED test, green criterion, verification command, risk and rollback.
