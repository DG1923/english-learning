# Repository-level Agent Instructions — Superpowers + pstack

> Mẫu để **merge** với root `AGENTS.md` của dự án (đặc biệt giữ bridge `AGENTS.md -> CLAUDE.md` do pstack tạo). Không ghi đè instruction hiện có mà không review.

## Read order on every task

1. Read this `AGENTS.md` and `CLAUDE.md` if present (including pstack `## Capabilities`).
2. Read `PRODUCT.md`, `ROADMAP.md`, the **specific** phase `specs/NN-*.md`, `STATE.md` and relevant approved acceptance scenarios.
3. Read `docs/00-OPERATING-CONTRACT.md`, `docs/02-PIPELINE.md`, `docs/03-SKILL-ROUTING.md`, `docs/04-SEARCH-BEFORE-BUILD.md`, `docs/05-QUALITY-GATES.md`, `docs/06-AUTONOMOUS-EXECUTION.md` (when these docs are installed in target repo).
4. Read relevant ADRs, baseline tests, package versions and implementation files. Do not assume prior agent claims are evidence.

## Skills ownership (NON-NEGOTIABLE)

- **pstack is outer conductor**: `/ps-start` for intake/spec, `/ps-build` or `/ps-dormammu` for a phase, `/ps-review` for independent review, `/ps-close` for landing, `/ps-resume` and `/ps-checkpoint` for continuity, `/ps-doctor` for capability audit. Do not start competing orchestration or duplicate planning systems.
- **Superpowers is the inner engineering discipline**: `test-driven-development`, `systematic-debugging`, `verification-before-completion`, `using-git-worktrees` where not already owned by pstack. Use `brainstorming` and `writing-plans` only when pstack phase design needs detail; output MUST update canonical phase spec/tickets, never a second conflicting backlog. `subagent-driven-development` only if pstack has explicitly delegated one task and **one** coordinator owns scheduling; never nest competing conductors.
- **Search before build** using `find-skills`, selected `research` skill, repository search, installed source, and official docs. A research skill is not a runtime library: evaluate existing libraries and provider built-ins separately. Record comparison/reuse decision **before writing custom implementation**. Source code/official docs trump blog posts and examples.
- If a requested skill/provider is not available, record a capability gap in `CLAUDE.md`; no false claims. If lookup is impossible and decision depends on it => `BLOCKED`.

## Approved contracts and change control

Precedence: explicit owner-approved product intent > approved phase spec/AC/NFR > accepted ADR > approved tickets > repo conventions. On contradiction, `BLOCKED` and request an owner decision. Human approval required to change contract, thresholds, real-device scope or exclusions. A failure cannot be made green by changing the target.

## Stop rules

- Do not silently change or delete acceptance tests, weaken thresholds, disable lint/typecheck/CI, skip required gates, or count mocks as real-device proof.
- Do not claim `VERIFIED` from self-report; only independent gate run on the exact SHA + accepted evidence + review.
- Do not add new dependencies without assessing license, maintenance, security, compatibility, runtime/performance and migration risks.
- Stop for security/privacy sensitive actions, production deploy, secret access, destructive migration, external purchase, or resource exposure until authorized.
- Stop and mark `BLOCKED` after 3 failed repairs for the same root cause, or when required hardware/network/human approval is unavailable.
- Work in a dedicated branch/worktree; do not directly merge/deploy. Recompute evidence after every code commit.

## Every handoff/report MUST contain

Feature ID; phase/ticket; approved spec revision; AC/scenario IDs; reuse decision; commit SHA; commands & exit codes; environment; judge findings; remaining risks; status `DRAFT | READY | IN_PROGRESS | VERIFYING | VERIFIED | BLOCKED | PR_READY`; next action.

## Required behavior example

**BAD:** "Barge-in done: unit test passed; I suppressed recognition while tutor speaks." (contradicts product.)

**GOOD:** "AC-VOICE-01 still FAILS: client drops transcripts while tutor speaks. Integration tests pass for existing path but genuine interruption is UNVERIFIED. Added RED acceptance case; evaluating LiveKit interruption support before custom design. Status BLOCKED/IN_PROGRESS, not VERIFIED."
