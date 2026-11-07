# PLAN — Tích hợp voice LiveKit lên web (production, không tai nghe)

Status: proposed (chờ user duyệt rồi mới implement)
Branch: feature/livekit-web-integration (từ origin/main @8810949, cây sạch)
Stash giữ hộ: `lk-2 VoicePage work parked 2026-11-01` trên branch cũ
  (LiveKit join + AEC + mic publish + WS gating — tái dùng từng phần, KHÔNG merge nguyên)

## Stack chốt (đã đo, không đoán)

| Lớp | Chọn | Bằng chứng |
|---|---|---|
| Transport/media | LiveKit Cloud room (auto-join, room = session_id, user không thấy) | Spike JOIN_OK + worker publish OK |
| STT | Web Speech browser (hiện tại) → deepgram LiveKit Inference (sau, khi cần) | faster-whisper local 100%/0.3s đo được nhưng cần mic server; browser STT đủ cho v1 |
| LLM | Ollama local `qwen3:0.6b` (`LLM_API_URL=http://127.0.0.1:11434/v1`) | Trả lời đúng format tutor + dùng target phrase, ~2.8s, $0 |
| TTS | edge-tts (server synthesizes, base64/WS như hiện tại) | first-audio ~0.6-1.5s; kokoro local bị loại (first-audio 4.8-5.8s) |
| Chống echo | R1: `echoCancellation` + suspend STT khi AI nói + drop final +300ms | Bắt buộc vì production không tai nghe |

## Slice triển khai (mỗi slice ≤ 1 session, slice 1 pass end-to-end)

- **Slice 1 — Backend sẵn sàng:** `LLM_API_*` trỏ Ollama + `POST /livekit/token` + worker data-channel (STT browser → Ollama local; 9router/mistral giữ làm fallback khi đổi env). Acceptance: `POST /livekit/token` 200; `pytest -q -k voice_http` xanh.
- **Slice 2 — Web auto-join (viết mới trên branch sạch, không cherry-pick):** Start practice → token ngầm → join room → publish mic + data; audio agent qua track; R1 suspend/drop; WS turn gating khi livekit. Acceptance: no-headphone protocol (nói 1 câu → reply → im 10s → 0 turn ma).
- **Slice 3 — LLM cutover (DONE 2026-11-01, chốt `qwen2.5:0.5b`):** `handle_turn` dùng Ollama (`LLM_API_MODEL=qwen2.5:1.5b`, `max_tokens:80`, bỏ fallback reasoning). qwen3:0.6b bị loại (rỗng/cụt 2/6, trễ 1.5-2.8s); qwen2.5:1.5b warm ~0.6-0.8s, 0/3 rỗng, đúng format tutor + follow-up. Acceptance: `websocket_turn` xanh không cần 9router.
- **Slice 4 — E2E + đóng:** Playwright smoke xanh trên Firefox/Chrome; load 1×200+99×409; reviewer Accept → squash merge.

## Chuẩn code bắt buộc (user chốt 2026-11-01, áp dụng mọi slice)

- Settings tập trung qua `pydantic-settings` (`BaseSettings` + env prefix); cấm đọc `os.environ` rải rác từng file.
- DRY: config chung bằng dataclass/OOP Python (property cho giá trị suy ra), tuân SOLID; không duplicate logic parse env.
- Reviewer kiểm tra điểm này ở mỗi slice (import-direction + no-dup-config).

## Gate chuẩn bị commit (chạy 2026-11-01, branch feature/livekit-web-integration)

- `uv lock --check` OK (lock đồng bộ sau khi thêm `edge-tts` + `langchain-openai`).
- `turbo run check`: 4/4 successful (lint/typecheck/build web + contracts).
- Backend pytest: 146 passed, 8 failed = đúng 8 fail có sẵn trên origin/main sạch (translate 6 incl. 2 layer-import, xray 2) — verify bằng stash: cùng 8 fail, không fail mới.
- Web: `vite build` pass, `vitest` 13 passed, Playwright smoke **2/2 passed** (backend :8000 + vite :5173 + Ollama local qwen2.5:0.5b).
- E2E từng đỏ vì môi trường (không phải code): vite proxy thiếu route (đã fix rewrite strip) + uvicorn worker mồ côi giữ port (kill worker trực tiếp, chạy foreground không `--reload`).

## Không làm (đợt này)

Deepgram STT server-side, auto-dispatch worker (chạy tay), xóa WS path, RAG/X-Ray trong turn, Safari/mobile, kokoro (đã loại có số đo).

## Slice 5 — Docker self-host trong WSL Debian (thêm 2026-11-01, user chốt)

- Scope: `docker-compose.yml` (web nginx :80 + backend :8000 + livekit 7880/7881/7882 + ollama :11434 tự pull model) + `apps/backend|web/Dockerfile` + `apps/web/nginx.conf` + `deploy/livekit.yaml` + `deploy/.env.example`. Chạy trong WSL Debian, browser/mic ở Windows qua localhost forward.
- Ràng buộc RAM: `.wslconfig` đang cap 2GB cho MỌI distro — full stack sẽ chật/OOM. Khi chạy compose trong WSL: tạm nâng `memory=8GB` + `wsl --shutdown`, đo xong trả về 2GB (giữ mock VPS nguyên).
- Acceptance: `docker compose --env-file .env.docker up --build` lên đủ 4 services healthy; browser Windows mở `http://localhost/` → Start practice → 1 turn round-trip qua LiveKit self-host (không qua *.livekit.cloud).
- Không làm ở Slice 5: TLS production (Caddy/Traefik + certs vào livekit.yaml), tách VPS riêng — khi chốt VPS thật.

## Rủi ro mở

- Slot 1 phiên (T0/ADR-0005): test song song ăn 409 — test nối tiếp + cleanup sau mỗi test.
- Backend ma giữ port (đã gặp 3 lần): kill TRỰC TIẾP uvicorn worker (`multiprocessing.spawn` child) — kill reloader/parent không ăn thua vì orphan vẫn listen; chạy backend foreground KHÔNG `--reload` để tránh đẻ orphan.
- **R-future (đã confirm khả thi 2026-11-01, để phase sau):** endpointing động theo LLM — vd chế độ "chuẩn bị 1 phút": (1) LiveKit có sẵn mode `dynamic` (tự học độ dài pause của buổi, không cần code); (2) LLM-driven: hook/tool call đặt `max_delay` dài cho turn thuyết trình rồi trả về ngắn, hoặc chuyển sang manual commit (`commit_user_turn`/`cancel_turn`); (3) trần kỹ thuật: STT buffer mặc định `max_buffered_speech=60s` — monologue dài hơn phải nâng. Chưa làm vì cần thiết kế UX ("take your time" mode) + đo số trước.
- LiveKit Inference metered: chỉ bật khi Slice 2 chứng minh browser STT không đủ (hiện chưa cần).

## Evidence (2026-11-01, branch feature/livekit-web-integration)

- Backend Slice 1+3: `pytest test_livekit_token + test_share_tts_llm` 23 passed; `pytest -q -k voice_http` 7/7 (qua 9router mistral); full suite: 8 failed = đúng 8 fail có sẵn trên origin/main sạch (translate/xray), không do patch.
- Web Slice 2: `vite build` pass, `vitest` 13 passed, **Playwright smoke 2/2 pass**.
- E2E từng đỏ vì 2 lý do môi trường (không phải code): (1) vite proxy thiếu route `/api/(voice|livekit)` — đã thêm rewrite strip; (2) uvicorn worker mồ côi chiếm :8000 giữ slot kẹt — dọn bằng cách kill worker trực tiếp, chạy foreground không `--reload`.
- Chưa làm: live round-trip mic thật (acceptance LK-1 #2 / LK-2 #2) — cần user + worker + mic.
- DONE Slice 1+3 backend (2026-11-01, branch feature/livekit-web-integration): settings pydantic triệt để (env > .env > yaml > default, đã verify thứ tự), DI qua `AppContainer` dataclass, LLM qua LangChain (`LangChainLlm`, bỏ `HttpLlm`, bỏ fallback reasoning, SSE-tolerant, max_tokens=80). Evidence: unit/token 23 passed; `voice_http` 7/7 với Ollama qwen3:0.6b local ("Hi there!" ~2.8s); full suite 8 failed = đúng 8 fail có sẵn trên origin/main sạch (translate×6 incl. 2 layer-lint, xray×2), 0 fail mới.
