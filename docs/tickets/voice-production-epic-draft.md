## Mục tiêu

Hoàn thiện production pilot voice speaking coach theo `docs/documents/voice-speaking-coach-production-spec-v2.md` v2.0.2-draft và các quyết định của chủ sản phẩm: chỉ dùng Qwen 2.5 0.5B qua Ollama; dùng LangChain/LangGraph cho API, orchestration và tracing thay vì provider SDK.

## Phạm vi và nghiệm thu

- Thực hiện các workstream A–D theo thứ tự phụ thuộc; duy trì rollback cho đường text.
- Đáp ứng requirement VOICE, CONV, COACH, PLATFORM và AC-01–AC-20 theo spec v2.0.2-draft (2026-11-07): AC-14 là single fixed model Qwen 2.5 0.5B via Ollama; runtime/model switching acceptance cũ removed (history trong spec).
- G0–G4 chỉ PASS khi có bằng chứng theo spec, bao gồm full-duplex, barge-in, kiểm thử thiết bị thực, chất lượng hội thoại, bảo mật, privacy và recovery. Không suy ra PASS từ test giả lập hoặc HTTP 200.
- G5 public GA là quyết định và gate riêng.
- Mỗi issue con phải có dependency, requirement ID, test/evidence, rollback và definition of done; cập nhật `progress.md` và handoff khi cần.

## Bối cảnh

Các issue #4–#9 và #12 phản ánh yêu cầu trước spec v2; cần đối chiếu, liên kết và giữ lại lịch sử. Workspace hiện có thay đổi chưa commit của người dùng. Nhánh đích: `feature/livekit-web-integration`.
