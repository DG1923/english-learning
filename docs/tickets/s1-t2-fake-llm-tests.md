# S1-T2 — Test doubles: fake LanguageModel cho test WS (mở khóa websocket_turn)

Status: ready
Owner-role: planner-pm
Traces-to: FR-03.1 · 09-test-plan.md §9.1 ¶20 (mọi test dùng fake, cấm gọi dịch vụ thật) · SHARED.md §3 tầng 2
Branch: feature/s1-t2-fake-llm-tests
PR: (implementor điền khi mở)

## Sprint contract — S1-T2

- **Mục tiêu (1 câu, nhìn từ góc người dùng):** Không có (nội bộ). Test WS chạy xanh không cần LLM thật để `make check` xanh trên mọi máy.
- **Scope (được làm):**
  - `apps/backend/tests/test_voice_http.py`: `test_websocket_turn` (và mọi test gọi `handle_turn`) dùng fake `LanguageModel` (trả 1–2 câu cố định) thay vì LLM thật; fake đặt trong test, không sửa production.
  - Nếu composition root cần seam để inject fake mà không có → mở rộng scope tối thiểu sang `shared/dependencies.py` (ghi rõ trong patch note).
- **Exclusions (KHÔNG làm):** mọi đổi hành vi production, streaming, contract, frontend.
- **Acceptance criteria (lệnh + kết quả):**
  1. Ngắt mạng/tắt LLM local rồi chạy `uv --directory apps/backend run --frozen --group dev pytest -q -k voice_http` → 7/7 pass.
  2. `make check` (hoặc `pytest -q` full backend) → xanh, không test nào gọi `127.0.0.1:11434`/internet.
- **Truy vết:** test-plan §9.1 (test doubles bắt buộc), FR-03.1.
- **Dependency:** sau S1-T1 (test cũ được T1 update để tiêu thụ `session_ready`).
- **Rủi ro đã biết:** fake phải khớp interface `LanguageModel.complete(prompt, system=...)` hiện tại.

## E2E scenario

- Không có (ticket nội bộ). Tester re-run acceptance 1 với LLM tắt để chứng minh không còn phụ thuộc môi trường.

## Patch note (implementor ghi)

## Test + evidence (tester ghi)

## Review (reviewer ghi)
