# What & why
Real-time English tutor trong web; học viên cần tương tác liên tục ở chủ đề du lịch London và cải thiện cách nói tự nhiên. Hiện tại browser STT -> `lk.chat` -> LiveKit AgentSession text+TTS -> local LLM -> Pocket TTS hoạt động ở mức code path, nhưng giả thuyết barge-in vẫn bị chặn ở client. Đây là **design context từ tài liệu dự án ngày 2026-11-06**, không phải vừa đo code live.

# What done looks like
- Khi tutor đang nói mà learner phát biểu, tutor ngừng phát audio và learner turn mới đi vào chính xác session.
- Không tạo lượt người học giả do tiếng loa tutor (negative test) — hoặc hạn chế rõ headphone-only nếu được owner duyệt.
- Session phục hồi listening sau interruption, 5 lượt hội thoại liên tiếp bình thường; chuyển tab không tự end session.
- Có real-device E2E + logs tách rời mock tests; số đo speech-start->audio-stop và speech-end->first-audio đủ mẫu theo ngưỡng owner duyệt.
- AI không bịa phoneme error chỉ từ text transcript.

# What's already known
- Ở bản draft hiện tại browser Web Speech finalization là endpoint heuristic; server AgentSession có `stt=None`, `vad=None`, `audio_input=False` (cần xác minh lại repo live).
- Existing design notes highlight `shouldDropFinalTranscript` while `agentSpeaking` as a blocker.
- Không triển khai RAG hoặc đa topic trong phase này.
- Về performance draft từng đề xuất warm p50<=1.0s/p95<=1.5s end-of-speech->first-audio trên >=20 turns/model, **chưa phải số đo đạt và chưa được tự động approved**.
- Hãy tìm LiveKit native features / installed source trước khi đề xuất custom interrupt/VAD.
