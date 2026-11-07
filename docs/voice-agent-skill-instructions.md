# Voice agent: hướng dẫn chọn skill

Áp dụng khi đánh giá, lập kế hoạch, phát triển hoặc kiểm thử voice agent. Trước mỗi nhiệm vụ, đọc `AGENTS.md`, kiểm tra skill đang có trong môi trường của agent và đọc `SKILL.md` của skill được chọn. Chỉ dùng các skill phù hợp với công việc; nếu skill không có, ghi rõ và dùng tài liệu chính thức hoặc skill tương đương. Không tự động cài skill.

Đọc [handoff voice agent](superpowers/plans/2026-11-06-voice-agent-completion-handoff.md) để nắm quyết định và các việc còn mở. Kiểm tra code và runtime hiện tại trước khi xem handoff hoặc report cũ là sự thật; tài liệu có thể đã lỗi thời.

## Chọn skill theo việc

| Khi cần | Skill | Cách dùng / kết quả cần có |
|---|---|---|
| Định nghĩa yêu cầu, tính năng hoặc thay đổi hành vi | `brainstorming` | Làm rõ mục tiêu, ràng buộc và tiêu chí nghiệm thu trước khi thiết kế. |
| Lập kế hoạch nhiều bước | `superpowers:writing-plans`, nếu có | Chia việc theo thứ tự phụ thuộc, file liên quan và cách kiểm chứng. |
| Tìm hiểu API LiveKit | `reading-livekit-docs` | Tra phiên bản SDK và tài liệu LiveKit hiện hành trước khi kết luận hoặc sửa code. |
| Đánh giá chất lượng hội thoại, prompt hoặc model | `agent-evaluation` | Tạo bộ tình huống có kết quả mong đợi; so sánh model/prompt, lưu input, output, cấu hình và kết quả. |
| Kiểm thử từng lượt LiveKit Agent | `testing-livekit-agents` | Kiểm tra sự kiện và phản hồi theo tình huống; ghi rõ đây là test text, không phải bằng chứng chất lượng audio. |
| Điều tra lỗi hoặc latency | `diagnose` | Tái hiện, khoanh vùng STT/LLM/TTS/transport/session, sửa nguyên nhân và kiểm tra lại. |
| Review thay đổi | `code-review-expert` | Đối chiếu yêu cầu, code và bằng chứng; báo lỗi theo mức độ ảnh hưởng và nêu phần chưa kiểm tra. |
| Điều phối Pi hoặc OpenCode qua Orca | `orchestration` | Giao một task rõ phạm vi, file và bằng chứng; tuân thủ WIP = 1. Xác nhận worker thực sự dùng model được chọn trước khi kết luận. |
| Tìm nguồn domain hoặc API | `research` | Ưu tiên tài liệu chính thức và lưu nguồn, ngày, giới hạn của kết luận. |

`brainstorming`, `diagnose`, `code-review-expert`, `orchestration` và `research` đã được phát hiện trong `C:/Users/odpai/.agents/skills` khi viết tài liệu này. Sự hiện diện của plugin Superpowers tùy phiên. Ba skill chuyên biệt dưới đây là **đề xuất, chưa được xác nhận đã cài**:

```powershell
npx skills add livekit/agent-skills@reading-livekit-docs
npx skills add livekit/agent-skills@testing-livekit-agents
npx skills add sickn33/agentic-awesome-skills@agent-evaluation
```

## Vòng đánh giá voice agent

1. Xác định phạm vi, phiên bản code/model và bộ tình huống trước khi chạy. Dùng `agent-evaluation` nếu có; ghi kết quả mong đợi và cách chấm cho từng tình huống.
2. Kiểm tra từng tầng: nhận dạng giọng nói, nội dung tutor, tổng hợp giọng, điều phối lượt nói và vòng đời session. Dùng `testing-livekit-agents` cho phần phù hợp và `diagnose` khi có lỗi.
3. Kiểm thử toàn luồng bằng mic/loa thật và trình duyệt mục tiêu qua Tailscale; server và model chạy trong Debian WSL. Ghi transcript, độ trễ từ kết thúc lời nói đến âm thanh đầu tiên, khả năng chen ngang, lỗi và phục hồi session.
4. Review với `code-review-expert`: liên kết từng kết luận với code, lệnh hoặc kết quả thực nghiệm. Tách rõ đã đạt, chưa đạt và chưa kiểm chứng; không suy ra trải nghiệm thật từ test giả lập hoặc benchmark từng model.
5. Sắp ưu tiên, sửa từng việc và chạy lại cùng các tình huống để so sánh. Lưu kết quả và môi trường vào `docs/research/`.

Chỉ đánh giá lỗi phát âm của người học khi có bằng chứng âm thanh phù hợp; transcript STT không đủ chứng minh lỗi âm vị. RAG chờ kết quả đánh giá voice tutor một chủ đề theo handoff hiện tại. Thiết kế lại UI chờ mẫu người dùng cung cấp.

## Blueprint-first workflow update (2026-11-07)

Before relying on older voice handoffs, open `docs/voice-coach/README.md` and its `PHASE-PLAN.md`, `ARCHITECTURE-ADR.DRAFT.md`, `BRANCH-GAPS.md` and `SDLC-AND-DOCS-POLICY.md`. Owner has selected **LiveKit + Ollama + Edge TTS**. Prefer LiveKit-supported hands-free media, turn-taking, barge-in and cancellation mechanisms to new bespoke pipelines. Preserve Gate T/R/P/ADR and physical test evidence; a built-in capability is not evidence it was integrated correctly. Old handoffs and research provide history only when reconciled with the newer Blueprint. No production code execution until owner-approved gates.
