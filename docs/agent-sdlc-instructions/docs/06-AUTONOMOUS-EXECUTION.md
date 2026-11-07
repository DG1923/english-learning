# 06 · Autonomous execution and bounded recovery

## Modes and autonomy

- **Observe/Design**: `/ps-start`, `/ps-spec`, `research`, owner approval; no coding yet.
- **Guided**: `/ps-build` — build one phase under approved spec.
- **Autonomous (local harness)**: `/ps-dormammu mvp` or `N` / `N-M` as supported by installed version, `--parallel` ONLY with disjoint surfaces/dependencies and isolated worktrees. The command starts pstack's own workflow in the coding-agent environment; the instruction pack itself does not launch autonomous workers.
- **Close**: `/ps-review`, `/ps-close` with owner. Landing/merge is not covered by “autonomous permission”.

## Preflight hard gate

- Approved `PRODUCT.md`/phase spec/acceptance; no unresolved blocking OPEN.
- Research/reuse decision and any required prototype complete.
- Ticket dependencies and surfaces unambiguous, conflict check pass.
- Installed provider manifest checked with `/ps-doctor`; no false capabilities.
- Repo branch and clean baseline, locked deps, tests runnable, service endpoints/fixtures available.
- Time/cost budget, max attempts 3/root cause, allowed file scope, stop triggers known.
- Required physical E2E has an authorized runner or explicitly waits for human. Do not auto-mark VERIFED absent hardware.

## Dispatcher semantics (conceptual; pstack has its own internals)

```text
for phase in dependency-ready phases:
  if contract not approved or reuse-gate not approved: BLOCKED
  spawn fresh-context builder in isolated worktree
  builder: TDD RED -> implement -> GREEN -> mechanical gate
  if gate fails: systematic debug, bounded repairs, fresh logs
  run risk-weighted independent /ps-review
  if review blocks: repair and rerun affected + regression checks
  if critical acceptance requires physical test and missing: BLOCKED
  else if verified evidence on exact SHA and approved: VERIFIED / PR_READY
  else: IN_PROGRESS or BLOCKED with evidence
close/merge only after owner review and explicit decision
```

No parallel edits on same file/surface; dependency satisfied only after landed/verified according to pstack's real project/branch policy. Let pstack own worker scheduling (avoid writing another scheduler until pilot proves need).

## Retry and recovery

Count attempts **per failure root cause**. On first failure: reproduce and diagnose. Second: change hypothesis based on evidence, not random edits. Third: record `BLOCKED` and escalation report with root cause, logs, exact missing action. Repeated API rate-limit, permission, hardware, environment and contract failures should be escalated sooner rather than looping. Conductor can finish unrelated dependency-independent phases; it must not mark descendants as READY.

## Anti-bypass / trust boundary

An implementer might be able to edit the tests and implementation. Prevent self-certification using branch protection, mandatory CI from trusted branch, CODEOWNERS/review for `specs`, `docs/acceptance`, `.github/workflows`, `scripts/gates`, and pinned test fixtures. If protected status checks are absent, call it an **advisory automation**, not a trusted DoD gate.

No agent self-approves spec, changes test expectations to green, fabricates CLI output, writes a fake pass JSON, invents a review, invokes unsafe production actions, or overrides owner refusal.

## End-of-session handoff

```md
# Checkpoint — <feature>/<phase>
- Status: IN_PROGRESS / BLOCKED / VERIFYING / VERIFIED (evidence only)
- Source: spec path + revision; AC/SC IDs
- Reuse decision: path + summary
- Working branch/worktree: ...
- Last commit SHA: ...
- Exact tests run/outputs: ...
- Failure root cause, attempts: ...
- Open approval/physical dependency: ...
- Next atomic action: ...
```

Use `/ps-checkpoint` then `/ps-resume` with factual state; do not ask the agent to reconstruct progress from context/chat.

## Few-shot — bounded repair

**BAD:** `npm test` fail repeatedly; agent changes test expected value and re-runs until green; marks complete.

**GOOD:** Failure traced to transcript suppression. Maintain SC-01 as frozen. On 3 unsuccessful repairs, mark `BLOCKED: CAN_NOT_DISTINGUISH_REAL_SPEECH_FROM_ECHO`, attach exact logs and two architectural options; request design decision. Continue no dependent ticket; never suppress SC-01.
