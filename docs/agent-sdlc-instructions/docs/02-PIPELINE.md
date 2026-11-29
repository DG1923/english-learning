# 02 · Pipeline: request -> spec + tests -> tickets -> loop -> verified PR

## Bird's-eye view

```text
Feature Request
  |  pstack /ps-start + Superpowers brainstorming (within same artifact)
  v
1. PRODUCT / PHASE SPEC                 2. ACCEPTANCE CONTRACT
   why, scope, architecture                scenarios, metrics, failure modes
   requires owner approval                reviewed & approved before code
             \                             /
              \------- GATE A -----------/
                             |
                 RESEARCH BEFORE BUILD
             installed code -> official docs -> OSS -> reuse decision
                             | GATE R
                             v
3. TASK PLANNER (DAG, dependency, surface, test ID, owner)
                             | GATE P
                             v
4. AUTONOMOUS EXECUTION (pstack ps-build or ps-dormammu)
    RED -> implementation -> mechanical gate -> ps-review -> fix loop
                  | retry <= 3, hard-stop triggers
                             | GATE E
                             v
5. E2E PRODUCT VERIFICATION + EVIDENCE -> PR_READY -> /ps-close (owner)
```

`GATE A` và `GATE R` cần được thỏa **trước khi** build. Pstack mặc định viết test RED từ AC ngay trong ps-build; tài liệu này bổ sung việc owner duyệt hành vi mong đợi, test IDs và ranh giới mock/real trước khi chạy.

## Bước 1 — Feature Request -> Spec

**Input**: product outcome, current repo/baseline, non-goals, constraints, risks. `dump.md` là inbox pstack cho ý tưởng thô. **Tool owner**: pstack `/ps-start`; dùng Superpowers brainstorming để làm rõ *bên trong* cùng phase khi có ambiguity.

**Output**: `PRODUCT.md`, `ROADMAP.md`, `CLAUDE.md` và `specs/NN-*.md` (được pstack tạo/cập nhật); `specs/NN-*.md` phải có FR IDs, AC IDs, `Depends on`, `Surface`, threshold và out-of-scope, unknown `[OPEN: ...]` rõ ràng.

**Gate**: product owner đã duyệt behavior + không còn `[OPEN: ...]` blocking phase, architecture assumptions có ADR/spike nếu cần. **Failure**: thiếu target, định nghĩa done mơ hồ => SPEC_DRAFT, không implement.

**Few-shot**: 

> Input: “Voice Agent đang nói mà tôi cắt lời thì phải ngừng ngay và nghe lượt mới.”
>
> GOOD spec: `FR-01 User speech while tutor TTS active triggers interruption and establishes a new learner turn. AC-01 confirmed via real mic/speaker path, including echo negative control. Exact speech-start->audio-stop budget [OPEN: owner approve].`
>
> BAD spec: `When agent speaks, disable recognition; no ghost transcript = done.` Đây là behavior trái product.

## Bước 2 — Spec -> Test Contract

**Owner**: QA/spec agent tạo scenario trước code; owner phê duyệt expectation. **Output**: `docs/acceptance/VOICE-001.md` với SC IDs, given/when/then, mock eligibility, evidence fields, test layer, environment, negative cases, performance budgets. *Test code* được viết RED trong pstack/Superpowers build từ frozen contract.

**Gate**: mỗi AC có ít nhất 1 scenario; có failure/negative path; mandatory test có runner khả dụng, hoặc report `BLOCKED`. Reviewer không được dùng unit mocks thay physical E2E. **Failure**: một AC không có scenario => cannot plan.

**Few-shot**:

```gherkin
Scenario: SC-01 real interruption
  Given a session in the supported browser with mic and audible tutor TTS
  When the learner starts speaking while tutor audio is audible
  Then playback stops and the learner utterance becomes the next turn
  And listening resumes after the next response
```

GOOD: log `speech_start`, `audio_stop`, `transcript_sent`, first next-audio and replayable session test. BAD: `mockInterrupt() was called once` được ghi thành full voice E2E.

## Gate R — Search Before Build (mới thêm, bắt buộc)

**Input**: approved contract + existing source + package versions. **Output**: `docs/research/VOICE-001.md`, candidate table, primary-source references, reuse decision; xem `docs/04-SEARCH-BEFORE-BUILD.md`.

**Tool:** `research`, `find-skills`, git search, installed package source, official docs, OSS evaluation; Context7 optional. **Gate:** có ít nhất review of existing code and installed features, and either viable reuse path or documented rejection reasons. Breaking design uncertainty => `[OPEN-SPIKE: ...]` + prototype, not speculative code.

**Few-shot**: GOOD “current LiveKit text and audio interruption APIs first; confirm browser STT limitation, then compare using existing agent turn mechanism vs implementing custom speech cancellation. Need spike for echo.” BAD “Write own VAD engine; no lookup because faster.”

## Bước 3 — Spec -> Tasks / Tickets DAG

**Owner**: pstack phase planner; Superpowers writing-plans chỉ làm task detail dưới 1 source of truth. **Output**: `ROADMAP.md` phases dependency and `docs/tasks/VOICE-001.md` implementation tickets nếu phase cần granularity. Mỗi ticket có `AC`, `SC`, `Depends on`, `Surface`, `expected RED`, `verification`, `Done`.

**Gate**: DAG acyclic; dependency ready; avoid overlap of files/worktrees if parallel; no vague “fix voice” ticket. **Failure**: task yêu cầu chưa định nghĩa => return SPEC_DRAFT.

**Few-shot**:

```text
T-01 — Write RED test for true interruption, echo negative control
Depends: none; Surface: voice client tests; AC-01/02; SC-01/02
Expected RED: tutor-speaking transcript currently suppressed -> SC-01 fails
Done when: test reproduces failure and raw log stored (NOT feature done)
```

BAD: `T-01 build entire voice pipeline; done when agent says it's done`.

## Bước 4 — Autonomous execution loop

**Tool owner**: pstack `/ps-build` (hands-on) hoặc `/ps-dormammu` (unattended local agent environment). **Inner skills**: Superpowers `test-driven-development`, `systematic-debugging`, `verification-before-completion`. Pstack does scheduling, gate, independent review; **don't also start another outer subagent conductor**.

**Process**: pick only READY phase/ticket -> isolated workspace -> write RED tests -> GREEN minimal implementation -> refactor -> mechanical gate (lint, strict type, tests, benchmark) -> `/ps-review` fresh-context verdict -> repair and rerun -> append commit-linked evidence. No optional skips disguised as pass. Retry max 3 per root cause, escalate BLOCKED, no infinite loops.

**Gate**: no unauthorized edits to frozen contract/CI; mechanical gates pass on current SHA, product review approves, observed behavior matches AC. **Few-shot**: if unit pass but real mic test unavailable, correct state `VERIFYING / BLOCKED`, not `VERIFIED`.

## Bước 5 — Verified PR and human closing

**Tool owner**: pstack `/ps-review`, `/ps-close` only on approved step; CI and independent acceptance tester are arbiters. **Output**: commit SHA, requirement->scenario->test evidence matrix, logs, risk/rollback, PR summary. Real-device E2E/latency/LLM quality rubric where specified must be measured or explicitly blocked.

**Gate:** independent reviewer, protected CI, all required AC and NFR evidence. `PR_READY != MERGED != RELEASED`. **Few-shot**:

```text
Feature: VOICE-001
Commit: abc1234 (example SHA only)
AC-01 / SC-01: FAIL (real mic not yet run) -> BLOCKED
AC-02 / SC-02: PASS (echo control harness; raw artifacts linked)
Unit/integration: PASS; physical voice acceptance: NOT RUN
Conclusion: NOT VERIFIED; request device-based run
```

BAD: “all tests pass, ready to ship” khi test required chưa được chạy.

## Summary quality gates

| Gate | Decision owner | Mandatory proof |
| --- | --- | --- |
| A / spec | Product owner | Spec revision, reviewed AC/NFR, no blocking OPEN |
| T / scenario | Test/owner | AC↔SC coverage, expected result, real vs mock contract |
| R / reuse | Tech reviewer | Candidate matrix + primary-source citations/decision |
| P / tickets | Conductor | Valid DAG + affected surfaces + assigned tests |
| E / code | CI + independent reviewer | RED/GREEN, mechanical gates, approval, commit SHA |
| V / product | QA/product | Real environment tests, regression, metrics/rubric |
