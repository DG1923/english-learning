# Agent SDLC Instructions — Superpowers + pstack + Search-Before-Build

**Mục tiêu:** Bộ tài liệu instruction là nguồn điều hành cho coding agents trong repo. Giữ Superpowers, dùng pstack làm outer workflow, bắt buộc tra cứu giải pháp có sẵn trước khi viết code mới, và chỉ coi feature hoàn thành khi có bằng chứng độc lập.

> **Không phải** một autonomous runner được cài sẵn. Không cài Superpowers, pstack hay providers tự động; xem `docs/01-INIT-SKILLS.md`. Không có bằng chứng rằng VOICE-001 đã hoàn thành.

## Bắt đầu với repo hiện có

1. **Backup / merge**, không overwrite `AGENTS.md`, `CLAUDE.md` hoặc các skill sẵn có. Đọc `AGENTS.md` trong bộ này rồi chuyển các rule có liên quan vào root AGENTS.md. Với Codex, root AGENTS.md là entry point; với pstack, `CLAUDE.md` + `PRODUCT.md` là dữ liệu dự án.
2. Làm theo `docs/01-INIT-SKILLS.md`: kiểm tra Superpowers đang hoạt động, cài pstack skills theo host, chọn `find-skills`, `research` và optional provider. Review mã nguồn của third-party skills trước khi chạy.
3. Tạo `dump.md` theo `examples/VOICE-001/dump.md` trên nhánh làm việc của dự án và chạy `/ps-start` (**nếu repo đã có pstack, dùng `/ps-resume` / `/ps-init` để audit trước**). Không chép các example vào spec production như thể đã được phê duyệt.
4. Merge `docs/03-SKILL-ROUTING.md` + `docs/04-SEARCH-BEFORE-BUILD.md` vào section project instructions hoặc link từ AGENTS.md. Đặt `## Capabilities` thật, chạy `/ps-doctor`.
5. Chốt spec + scenarios trước khi mở `/ps-build` hay `/ps-dormammu`. TDD RED trước GREEN; reuse gate trước viết custom code. Approve real-device tests khi feature cần hardware.
6. Chạy cơ chế CI thật trên **commit SHA**, lưu evidence bundle, làm independent review. `/ps-close` là bước review/landing do owner quyết định, không phải tự merge/deploy.

## Tài liệu được tổ chức thế nào?

| Mục | Tệp |
| --- | --- |
| Hợp đồng điều hành + precedence | `AGENTS.md`, `docs/00-OPERATING-CONTRACT.md` |
| Cài & kiểm tra các skills | `docs/01-INIT-SKILLS.md` |
| 5 bước chính của pipeline | `docs/02-PIPELINE.md` |
| Ai gọi skill nào, tránh xung đột | `docs/03-SKILL-ROUTING.md` |
| Tìm và đánh giá thư viện/giải pháp | `docs/04-SEARCH-BEFORE-BUILD.md` |
| Quality gates, test và DoD | `docs/05-QUALITY-GATES.md` |
| Autonomous loop, retries, hardstops | `docs/06-AUTONOMOUS-EXECUTION.md` |
| Ví dụ good/bad mỗi bước | `docs/07-FEW-SHOTS.md` |
| Hướng dẫn rollout và kiểm tra docs | `docs/08-ADOPTION.md` |
| Bài đánh giá agent chống bypass | `docs/09-AGENT-EVALS.md` |
| Bản mẫu chuẩn | `templates/` |
| Ví dụ xuyên suốt cho voice | `examples/VOICE-001/` |
| Nguồn đã đối chiếu | `docs/REFERENCES.md` |

## Single source of truth trong repo triển khai

- `PRODUCT.md`: product goals và out of scope.
- `ROADMAP.md`: pstack phases/dependencies.
- `specs/NN-*.md`: phase-specific approved contract (source of requirements); **không thêm feature spec song song có thể mâu thuẫn**.
- `docs/acceptance/<feature-id>.md`: scenarios/thresholds đã duyệt, ref đến spec.
- `docs/research/<feature-id>.md`: reuse decision đã kiểm chứng.
- `docs/tasks/<feature-id>.md`: task DAG (nếu cần ticket chi tiết hơn trong spec).
- `STATE.md`: progress facts, không thay thế evidence.
- `evidence/<feature-id>/<commit-sha>/`: run logs, rubric, recording/metrics (không commit PII/raw private audio nếu chưa có chính sách).

Tệp trong `examples/` chỉ để học; khi triển khai, chuyển nội dung vào đường dẫn pstack thật và xin approval.

## Kiểm tra mẫu docs

```bash
python scripts/validate_docs.py
python -m unittest discover -s tests -v
```

Validator này kiểm tra **consistency tài liệu ví dụ**, không thay thế unit/E2E/CI sản phẩm hoặc chứng minh chức năng voice đã hoạt động.
