# 01 · INIT — cài skills và kiểm tra capabilities

> Đây là danh mục *khuyến nghị đã kiểm tra theo upstream 2026-11-07*; version/CLI có thể thay đổi. Các lệnh cần chạy **ở máy của bạn** sau khi review nguồn, không được coi là đã cài chỉ vì tài liệu này tồn tại. Nếu dùng Windows/PowerShell, đường dẫn và shell command cần điều chỉnh.

## Nhóm cần có

| Priority | Capability | Source/skill | Vì sao | Khi nào gọi |
| --- | --- | --- | --- | --- |
| P0 | Execution discipline | **Superpowers** (đã có, kiểm tra) | TDD, debugging, verification, worktrees | Mọi ticket code |
| P0 | Outer lifecycle | **pstack** `ps-*` | Spec/phases/dormammu/review/doctor | Toàn feature |
| P0 | Find available skills | **Vercel `find-skills`** | Tìm chuyên môn/specialist skills, không phải thay tìm runtime libraries | Trước task/technology chưa rõ |
| P0 | Primary-source research | **mattpocock `research`** (chỉ một skill hoặc subset pstack) | Lưu research với nguồn kiểm chứng vào repo | Trước Build-vs-Buy/Reuse |
| P1 | Craft | `prototype`, `diagnosing-bugs`, `domain-modeling`, `resolving-merge-conflicts` | Spike/diagnose khi có uncertainty | Chọn lọc, tránh trùng TDD/review |
| Optional | Version-specific docs | Context7 MCP/CLI | Hỗ trợ lookup nhanh sau installed source/official docs | Cần library API docs |
| Optional | Browser visual check | chrome-devtools-mcp | UI inspection, không thay real-mic E2E | Chỉ repo có frontend |
| Required checks (not skills) | CI lint/type/test/performance + browser/hardware tests | Dự án đang dùng | Bằng chứng thực thi | Mechanical gates |

**Quan trọng:** `find-skills` tìm hướng dẫn cho coding agent. Để reuse **code sản phẩm**, phải tìm trong codebase, dependencies, official docs, source OSS và kiểm tra library thực tế — skill discovery không đủ.

## 1) Kiểm tra Superpowers, không cài đè

Codex App/CLI: mở `/plugins`, tìm `Superpowers` và kiểm tra đã cài/active. Claude Code: nếu chưa cài, dùng `/plugin install superpowers@claude-plugins-official` theo README upstream. Không cài cùng một bộ theo hai đường trùng lắp trong cùng host. Mở agent mới và yêu cầu nó tìm `test-driven-development` + `verification-before-completion`.

## 2) Cài pstack cho Codex hoặc Claude Code

```bash
# in a reviewable local directory
git clone https://github.com/phthomas/pstack.git /tmp/pstack-source
# inspect LICENSE, versions and skills contents before copying

# Codex, project scoped (run from target project root)
mkdir -p .agents/skills
cp -r /tmp/pstack-source/.agents/skills/ps-* .agents/skills/

# Claude Code, project scoped (only if you use Claude)
mkdir -p .claude/skills
cp -r /tmp/pstack-source/.claude/skills/ps-* .claude/skills/
```

Trong Windows PowerShell có thể dùng `Copy-Item -Recurse` thay `cp -r`. Không copy root `AGENTS.md`/`CLAUDE.md` từ repo pstack vào dự án một cách mù quáng. pstack có bridge `AGENTS.md -> CLAUDE.md`; merge rule đó vào root existing `AGENTS.md`. Restart agent và xác minh `/ps-doctor`, `/ps-start`, `/ps-build`, `/ps-dormammu` nhận diện. Nếu skill path thay đổi theo phiên bản Codex, kiểm tra docs của phiên bản đang chạy.

## 3) Cài skill tìm kiếm

```bash
# Search for skills and inspect source/reputation first
npx skills find research
npx skills find "realtime voice"

# Dedicated meta skill discovery (choose target agent interactively)
npx skills add vercel-labs/skills --skill find-skills

# Research skill — selective; no duplicate TDD/code-review installed
npx skills add mattpocock/skills --skill research
```

Nếu muốn đủ craft subset đúng khuyến nghị pstack:

```bash
npx skills add mattpocock/skills \
  --skill prototype \
  --skill diagnosing-bugs \
  --skill resolving-merge-conflicts \
  --skill domain-modeling \
  --skill research
```

Thêm `-a codex` hoặc `-a claude-code` nếu CLI hỗ trợ host đó; thêm `-g` chỉ khi muốn global. **Không cài full repo mattpocock/skills** vì có TDD/review và ticket orchestration trùng với pstack/Superpowers. Audit skill prompt và mọi `postinstall` trước khi tin cậy. `npx skills list` để kiểm tra, restart agent.

## 4) Optional Context7 và browser eyes

Context7 chính chủ hướng dẫn `npx ctx7@latest setup` (sẽ cần đăng nhập) hoặc plugin marketplace của Codex, kiểm tra `https://context7.com/docs/installation`. Dùng sau `node_modules`/venv installed code và official documentation, không thay việc đọc API của version cụ thể. Không bắt buộc; nếu tool lookup không có thì dùng official docs và báo capability trong report.

Trong repo có frontend, chrome-devtools-mcp có thể được thêm theo hướng dẫn dự án pstack/Chrome DevTools. Tránh bật MCP browser cho backend-only. UI screenshot không xác minh tương tác mic/loa vật lý.

## 5) Init đúng cách và verify

1. `npx skills list`: xác nhận `find-skills`, `research`, craft đã chọn trong đúng agent scope.
2. Kiểm tra Superpowers active và không trùng bản cài.
3. Agent thấy pstack `/ps-doctor`, chạy doctor để cập nhật **`## Capabilities` trong `CLAUDE.md`** dựa trên những gì thật sự có.
4. Nếu bắt đầu mới: tạo `dump.md` và `/ps-start`. Nếu repo đã có pstack: `/ps-resume`, `/ps-init` khi drift, rồi `/ps-doctor`.
5. Kiểm tra chạy được lint, typecheck, unit, integration, E2E, benchmark, và hardware runner trước khi cho autonomous mode.
6. Pin dependency versions; log version/commit của skills, packages, model và test environment để reproducible.

## Example capability map (minh họa, không tự nhận là đã cài)

```md
## Capabilities
- workflow: pstack skills | verified via /ps-doctor
- engineering: Superpowers | verified in current Codex host
- skill-discovery: find-skills | run `npx skills list`
- primary-source-research: mattpocock/research | run `npx skills list`
- library-documentation: installed source -> official docs -> Context7 optional
- browser-eyes: chrome-devtools-mcp | unavailable until configured
- physical voice acceptance: real mic/speaker + supported browser + tailnet | manual/hardware runner required
- mechanical-gates: repo CI commands | must be configured, cannot be inferred
```

**Bad init:** "All capability checks passed" chỉ vì copy template. **Good init:** báo từng capability `PRESENT / MISSING / DEGRADED`, method/version và impact tới gating.
