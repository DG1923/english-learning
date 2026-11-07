# 03 · Skill routing: one conductor, many specialists

## Rule

**pstack is owner of phase lifecycle**. Do not run Superpowers `subagent-driven-development` concurrently as a second DAG scheduler on the **same scope**. No duplicate spec or task artifact. One scope, one conductor.

| Stage / Situation | Primary | Supporting | Avoid |
| --- | --- | --- | --- |
| Raw idea / existing repo intake | `/ps-start` (or `/ps-resume`, `/ps-init`) | Superpowers `brainstorming` within phase | Second competing spec document |
| Researching solution reuse | `research`, `find-skills`, repo code search | `prototype`, Context7 optional | Assuming skill discovery = library validation |
| Planning phases/tickets | pstack specs + ROADMAP | Superpowers `writing-plans` for explicit low-level steps | Another issue tracker as authority |
| Implement test-first | `/ps-build` or `/ps-dormammu` | Superpowers `test-driven-development` | Double-running full orchestration |
| Complex bug / failed gate | pstack retry/repair loop | Superpowers `systematic-debugging` | Arbitrary threshold/test edits |
| Spec review / independent code review | `/ps-review` | Superpowers `requesting-code-review` only when non-overlapping add-on | Duplicate conflicting reviewers as source of truth |
| Local verification | CI/test runner + pstack mechanical gate | Superpowers `verification-before-completion` | Accepting verbal pass |
| Worktree | pstack worktree (autonomous/parallel) | Superpowers `using-git-worktrees` when pstack isn't managing it | Same ticket in two worktrees |
| Final review / landing | `/ps-close` with owner | finishing-a-development-branch if no pstack landing involved | Self-merge to main |

## Handoff contract

```yaml
feature: VOICE-001
phase_spec: specs/01-voice-barge-in.md
phase_spec_revision: approved-sha
acceptance_contract: docs/acceptance/VOICE-001.md
reuse_decision: docs/research/VOICE-001.md
ticket: T-02
allowed_surface: [web/voice, tests/voice]
requested_skills: [superpowers:test-driven-development, superpowers:systematic-debugging]
read_only: [PRODUCT.md, specs/, docs/acceptance/, ci-policy/]
expected_proof: [red-test-log, green-test-log, regression-log, diff, commit-sha]
status_on_missing_proof: BLOCKED
```

*The YAML is a handoff example, not a pstack-native config file.* Use it in the builder prompt, or map to actual pstack spec sections.

## Few-shot: preventing two conductors

**BAD:** `/ps-dormammu --parallel` và bên trong mỗi builder lại gọi một Superpowers master subagent dispatcher phân phối tất cả phase tickets, hai scheduler cùng ghi `STATE.md`.

**GOOD:** pstack chỉ giao **một phase** có `Depends on` + `Surface` cho một builder. Builder dùng Superpowers TDD/debugging, có thể nhờ một helper nghiên cứu read-only, nhưng không tạo một DAG scheduler thứ hai. Pstack nhận lại logs + artifacts, tự quyết định trạng thái.

## Few-shot: reviewer arbitration

**BAD:** code reviewer cho PASS nhưng product judge báo thiếu AC; conductor chọn PASS theo số đông.

**GOOD:** product AC là hard gate. Reviewer disagree => product judge FAIL buộc repair/contract decision; security findings cannot be averaged away.
