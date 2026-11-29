# Plan: Hai model điều phối và nút chuyển model

**Phạm vi cập nhật:** Demo trước với LLM chạy trên Debian WSL server, sau đó mới xem xét đưa inference xuống web browser. Chỉ dùng Qwen2.5-0.5B Instruct Q4_K_M và LFM2.5-350M Q4_K_M; các model khác và benchmark CPU bổ sung nằm ngoài phạm vi. Qwen là lựa chọn ban đầu; user có thể chuyển sang LFM qua trang voice.

## Bối cảnh và số đo đã có

Trong benchmark cũ trên Debian WSL/Ollama, prompt ngắn, warm, LFM2.5-350M Q4_K_M có TTFT median **84 ms**, hoàn tất median **350 ms**, file **229,3 MB**. Qwen2.5-0.5B Q4_K_M tương ứng **133 ms / 385 ms**, file **397,8 MB**. Mỗi model có 6 tình huống × 2 lần lặp; độ dài và chất lượng câu trả lời khác nhau. Số này không chứng minh latency E2E, browser hay chất lượng tutor. [Bằng chứng và output cũ](../../research/voice-model-benchmark-wsl-2026-11-04.md).

## Thực hiện và xác minh

1. **Xác minh runtime server:** dùng Ollama trên Debian WSL, kiểm tra hai artifact quant đã có, health và kết nối backend; tải model vào server nếu thiếu. Không giả định model browser đã sẵn sàng.
2. **Nút switch:** trên trang voice hiển thị Qwen hoặc LFM đang chọn, Qwen mặc định. Chỉ cho chuyển giữa hai lượt; khi chọn model mới hiển thị server đang nạp, sẵn sàng hoặc lỗi. Nếu tải thất bại, cho retry và giữ hoặc khôi phục model hoạt động trước. Không nạp đồng thời cả hai theo mặc định; giữ chủ đề và transcript qua lần chuyển; selection phải đến đúng server inference path đang xử lý lượt.
3. **Một topic, không RAG:** dùng cùng instruction prompt về Travel in London cho hai model. Điều phối gồm ý định và câu trả lời ngắn; kiểm tra schema/action và điều khiển phiên bằng code. Không tự nhận đã nghe hoặc phát hiện lỗi âm khi chưa có bằng chứng acoustic.
4. **Thử một user trên web:** mỗi model qua cùng ít nhất 10 tình huống gồm câu trả lời thông thường, sửa ngữ pháp, câu không rõ và giữ topic. Đo thời gian server nạp model, warm end-of-speech → first audible audio, và chất lượng phản hồi. Kiểm tra switch Qwen → LFM → Qwen, transcript được giữ, lỗi tải có thể phục hồi, không chuyển giữa lượt; lưu browser, thiết bị và số lượt. Không tự suy latency web từ số WSL cũ.
5. **Truy cập qua Tailscale:** sau khi demo chạy và kiểm tra local, dùng Tailscale có sẵn để user mở web qua HTTPS và cấp quyền microphone. Kiểm tra proxy cả HTTP/WebSocket và, nếu dùng LiveKit, URL/ICE có thể truy cập từ thiết bị user; không báo thành công chỉ dựa vào trang HTML. Ghi rõ URL, phạm vi truy cập tailnet/Funnel và kết quả smoke. Không xóa hoặc ghi đè route Tailscale hiện có.
6. **Báo cáo:** lưu kết quả từng model và các lỗi, phân biệt chất lượng điều phối với chất lượng câu nói. Giữ Qwen mặc định cho tới khi user quyết định khác. Không thêm RAG trước khi thử web và xem xét kết quả theo [spec](../specs/2026-11-04-single-topic-web-voice-tutor-design.md). Browser-local LLM là giai đoạn sau, không phải điều kiện cho demo server-first.

Backend LLM, Zipformer INT8, Pocket 7M và LiveKit AgentSession chạy trong Debian WSL. Hands-free smoke trên Chromium xác nhận transcript, tutor audio, model ack và chen ngang; Funnel giữ nguyên cho web/signaling. SFU quảng bá Windows Tailscale IP và TCP ICE port 7881 được Tailscale Serve chuyển tiếp riêng trong tailnet. Còn cần user kiểm tra bằng mic/loa thật và thiết bị thứ hai trong tailnet; RAG tiếp tục chờ user đánh giá.

## Hands-free update (2026-11-04)

1. **Agent runtime:** thay raw-room worker thủ công bằng LiveKit AgentSession worker. Dùng local Silero VAD và interruption handling của LiveKit; dùng OpenAI-compatible plugin chỉ để kết nối Ollama local. Giữ switch Qwen/LFM giữa các lượt.
2. **Speech models:** chuyển audio đã endpoint bằng VAD đến Zipformer INT8 local và dùng Pocket 7M cho tiếng nói. Không thay bằng browser Web Speech, Edge TTS hoặc hosted inference.
3. **Media route:** giữ HTTPS Funnel cho trang và signaling. Quảng bá self-hosted SFU bằng Windows Tailscale IP; dùng Tailscale Serve TCP 7881 cho ICE TCP để client tailnet tới WSL. Không mở cổng media SFU ra internet công khai.
4. **Page behavior:** một lần bấm Start bật microphone liên tục. Bỏ nút thu/gửi từng lượt. Giữ mute/end, transcript, trạng thái tutor speaking và model selector; cho phép người học ngắt tutor khi đang nói.
5. **Verification:** local browser smoke đã kiểm tra turn tự động, chen ngang, Qwen/LFM switch, Pocket playback và đóng session. Còn đo first-audio riêng khỏi full-turn latency trên thiết bị thật và kiểm tra route bằng client tailnet thứ hai.
