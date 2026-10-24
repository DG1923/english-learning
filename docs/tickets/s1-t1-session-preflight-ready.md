# S1-T1 — Session pre-flight + WS join + session_ready (policy)

Status: done
Owner-role: orchestrator
Traces-to: FR-01.1/FR-01.2/FR-02.1 · TC-10 · ADR-0003/ADR-0005 · BR-1.1.1/BR-1.1.2 · LLD §7.2
Branch: feature/s1-t1-session-preflight-ready
PR: (implementor điền khi mở)

## Sprint contract — S1-T1

- **Mục tiêu (1 câu, nhìn từ góc người dùng):** Mở phiên đúng 1 slot: trình duyệt biết bị từ chối khi có phiên khác, vào phiên là nhận chính sách endpointing, đóng phiên là slot được giải phóng.
- **Scope (được làm):**
  - `apps/backend/src/english_learning_api/api/routers/v1/voice_router.py`: WS join-guard (sid khác active → đóng + `SESSION_CLOSED`, không accept stray) + gửi `session_ready` đầu tiên `{session_id, protocol_version: 1, policy_version: 1, policy: {...}}` đúng LLD §7.2.2 (policy lấy từ 1 nguồn duy nhất phía server: settings hoặc `domain/voice/service`, implementor chọn trong 2 file này).
  - WS nhận `{"type":"session_end"}` → giải phóng slot như REST end (để load script phase 3 pass).
  - `apps/backend/tests/test_voice_http.py`: thêm test join-guard + `session_ready` + `session_end`-qua-WS.
- **Exclusions (KHÔNG làm):** streaming/ClauseSplitter (D1), wire `agent_clause`/binary (D2), tắt ghi audio/memory/xray (D8–D10/D17), ẩn `POST .../audio` (D15), mọi đổi frontend, mọi đổi chữ ký REST hiện có.
- **Ghi chú phạm vi (planner, sau review Revise):** diff so với main còn chứa 2 thay đổi CÓ SẴN của người dùng, KHÔNG do T1 sinh ra và T1 không được tính công/xóa: (a) khối `audio`/`audio_mime` base64-webm trong WS turn reply + `get_last_audio` ở `application/voice_application.py` — giữ nguyên hành vi, ticket D2 sẽ thay bằng `agent_clause`+binary mp3 theo LLD §7.2.3; (b) `prefix=""` ở voice_router (đồng bộ với các router còn lại — giữ vì test hiện tại dùng path không prefix). T1 chỉ sở hữu: join-guard + `session_ready` + `session_end`-qua-WS + policy const.
- **Acceptance criteria (lệnh + kết quả):**
  1. `uv --directory apps/backend run --frozen --group dev pytest -q -k voice_http` → pass (test cũ 409/end + test mới).
  2. `uv --directory apps/backend run --frozen python scripts/load_100_users.py --n 100` → `RESULT: PASS` (1×200 + 99×409, winner `session_ready`, reopen 200). Cần backend local đang chạy.
  3. `corepack pnpm --filter @repo/shared-contracts run check` → pass (không đổi contract).
- **Truy vết:** FR-01.1 (pre-flight 409), FR-01.2 (1 session), FR-02.1 (policy trong `session_ready`), TC-10.
- **Dependency:** không (refactor S0 parked). G1 RTM sai không chặn ticket này (TC-10 map đúng).
- **Rủi ro đã biết:** policy versioning (client bỏ qua field lạ) để ticket endpointing T4 lo; ticket này chỉ cần server gửi đúng shape.

## E2E scenario

- TC-10 thủ công (localhost, 2 tab): tab 1 Start → vào phiên; tab 2 Start → banner "đang có phiên khác" (cần frontend pre-flight — thuộc T-frontend sau, ticket này chỉ mở đường server).
- Load: `scripts/load_100_users.py --n 100` (acceptance 2, chạy với server local).

## Patch note (implementor ghi)

- Files đổi: `api/routers/v1/voice_router.py` (join-guard close 4408 + `session_ready` frame đầu + nhánh `session_end`), `domain/voice/service.py` (policy duy nhất: `PROTOCOL_VERSION/POLICY_VERSION/SESSION_POLICY` + `build_session_ready`, không import infra), `tests/test_voice_http.py` (3 test mới + update `test_websocket_turn` tiêu thụ `session_ready`).
- Lựa chọn policy: `domain/voice/service.py` (không đụng `shared/settings/*` đang dirty của người dùng).
- Lệnh: `pytest -q -k voice_http` → 1 failed (test cũ `websocket_turn`, WinError 10061 thiếu LLM — ngoài scope, thuộc T2), 6 passed. `grep infra trong domain/` → rỗng.
- Còn lại: tầng 3 cho Tester; ticket T2 (fake LLM) xử `websocket_turn`.

## Test + evidence (tester ghi)

- Tầng 0 static: `pytest --collect-only -q` → 152 tests collected, gồm 3 test mới T1.
- Tầng 1+2: `pytest -q -k voice_http` → 6 passed / 1 failed (`test_websocket_turn` cũ, ERROR WinError 10061 gọi LLM thật 127.0.0.1:11434; WHY môi trường thiếu LLM, code T1 không chạm `handle_turn`/LLM; FIX thuộc T2).
- Tầng 2 contract: `pnpm --filter @repo/shared-contracts run check` → pass.
- Tầng 3 E2E load (backend local :8000): `python scripts/load_100_users.py --n 100` → `RESULT: PASS` (`200=1 409=99`, winner `session_ready + session_end ok`, reopen 200). Note: 1 traceback benign `WebSocketDisconnect` ở `close()` sau `session_end` (race client đã đóng; slot vẫn giải phóng) — cân nhắc try/except ở ticket sau.
- TC-10 2-tab thủ công: không áp dụng ở T1 (cần frontend pre-flight, ticket sau).

## Review (reviewer ghi)

- VERDICT: **Revise** (rubric 6 chiều đều 1/2, không chiều nào 0 → không Block).
- Findings đã xử lý: #1/#2 (audio payload + `get_last_audio`) = code có sẵn của người dùng, ghi nhận ở Ghi chú phạm vi, chuyển D2; #3 (prefix) = đồng bộ cần thiết, ghi nhận; #5 (ticket trống) = đã điền; #6 (`websocket_turn` đỏ) = ngoài scope, track bằng T2, cấm skip/xfail.
- Còn mở: #4 (log thay vì `pass` ở nhánh `session_end`), #7 (`import base64` lên top) — giao implementor fix nhỏ rồi re-verify trước merge.
- Re-verify (reviewer, sau fix): **Accept** — 2 hunk đúng yêu cầu, không thêm hành vi/scope; `api → shared.utils` đúng chiều layer; T1 đủ điều kiện merge (evidence 4 tầng đã ghi, #6 track T2).
