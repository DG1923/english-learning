# Thử nghiệm model nhẹ cho voice — 2026-11-04

Đã có [kết quả đo trên WSL Debian](voice-model-benchmark-wsl-2026-11-04.md) đúng môi trường server. Báo cáo bên dưới giữ lại số đo Windows để đối chiếu.

Kết luận: SmolLM2 360M Q4_K_M tiết kiệm bộ nhớ model rõ nhất so với Qwen2.5 0.5B Q4_K_M, nhưng chưa chứng minh được chất lượng đủ để thay thế tutor. Qwen Q3_K_M tiết kiệm ít và tổng thời gian trả lời gần như không đổi. Giữ nguyên cấu hình app sau thử nghiệm.

## Phương pháp

- Ollama native Windows, localhost:11434; Intel Core i5-13500H (12 cores, 16 logical processors), Intel Iris Xe. Ollama báo `size_vram=0` cho cả bốn model: chạy CPU.
- 6 tình huống độc lập: khách sạn, gọi món, sửa ngữ pháp, phỏng vấn, giải thích thành ngữ, đi lại. Mỗi tình huống chạy 2 lần/model: 12 lượt/model, 48 lượt tổng. Hai lần lặp không phải 12 câu hỏi độc lập.
- Dùng nguyên mẫu system prompt của `ApplicationVoice.handle_turn`: tutor tiếng Anh, trả lời 1–2 câu ngắn rồi hỏi tiếp, kèm một target phrase theo tình huống. Không tune prompt riêng cho từng model.
- `temperature=0`, `seed=42`, `num_predict=80`, `num_ctx=2048`; không lịch sử hội thoại, gọi tuần tự, mỗi lần chỉ giữ model đang đo.
- Trước mỗi model: unload rồi đo riêng một câu chào để xác nhận nạp model; sau đó đo warm trên 12 lượt. Đây là unload/reload trong cùng phiên, không phải reboot hay xóa OS disk cache.
- TTFT: thời gian từ gửi request tới chunk nội dung đầu tiên ở client. Tổng: đến chunk kết thúc. Không tính STT, TTS, LiveKit hoặc mạng tới VPS.
- MB dùng hệ thập phân. Bộ nhớ model lấy từ Ollama `/api/ps.size`, không phải RSS của process hay tổng RAM hệ thống.

## Kết quả đo

| Model | Quant | File MB | Bộ nhớ model MB | Nạp model s | Warm TTFT median s | Warm tổng median s | Warm tổng lớn nhất s | Sinh token/s median |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B | Q4_K_M | 397.8 | 458.8 | 0.940 | 0.117 | 0.288 | 0.666 | 86.5 |
| SmolLM2 360M Instruct | Q4_K_M | 270.6 | 380.6 | 0.626 | 0.121 | 0.274 | 0.909 | 107.7 |
| Gemma3 270M | Q8_0 | 291.6 | 324.1 | 0.927 | 0.082 | 0.221 | 0.257 | 117.1 |
| Qwen2.5 0.5B Instruct | Q3_K_M | 355.5 | 416.5 | 0.920 | 0.084 | 0.281 | 0.594 | 105.6 |

SmolLM2 giảm file khoảng 32%, bộ nhớ model khoảng 17%, tổng thời gian median khoảng 5%. Qwen Q3 giảm file khoảng 11%, bộ nhớ khoảng 9%, tổng thời gian khoảng 2%. Độ dài và nội dung câu trả lời khác nhau nên tốc độ hoàn tất không phải phép so sánh chất lượng ngang nhau; chênh lệch nhỏ chưa đủ kết luận từ bộ mẫu này.

## Chất lượng

Các cột đếm dưới đây chỉ kiểm tra dấu `?`, chuỗi target phrase (không phân biệt hoa thường) và số từ. Chúng không thay thế đánh giá ngữ nghĩa; một câu có dấu hỏi có thể là câu mẫu, không phải câu hỏi tiếp theo dành cho học viên.

| Model | Có dấu hỏi /12 | Có đúng chuỗi phrase /12 | Quá 35 từ /12 | Rỗng /12 | Bị cắt do giới hạn token /12 |
|---|---:|---:|---:|---:|---:|
| Qwen Q4 | 0 | 6 | 2 | 0 | 0 |
| SmolLM2 Q4 | 2 | 5 | 2 | 0 | 0 |
| Gemma3 Q8 | 0 | 2 | 0 | 0 | 0 |
| Qwen Q3 | 4 | 8 | 2 | 0 | 0 |

Đọc thủ công 6 tình huống ở lần lặp đầu:

- Qwen Q4 sửa đúng “Yesterday I go” thành “Yesterday I went”, nhưng không hỏi tiếp. Giải thích “give up” vòng quanh chính cụm từ đó. Câu khách sạn không dùng “check in”.
- SmolLM2 Q4 sửa đúng ngữ pháp và giải thích “give up” dễ hiểu hơn trong mẫu này. Tuy nhiên câu gọi món chỉ trả “I'd like to say it politely.”, không giúp đặt món; câu phỏng vấn dài 62 từ; câu khách sạn đóng vai nhân viên thay vì giúp khách.
- Gemma3 Q8 thường trả “Okay, I'm ready” hoặc lời dẫn chung. Không sửa câu ngữ pháp; lời giải thích “give up” có liên quan nhưng phần lớn mẫu chưa thực hiện được nhiệm vụ tutor.
- Qwen Q3 vẫn sửa đúng ngữ pháp, nhưng câu phỏng vấn hỏi chung chung; câu khách sạn cũng đóng vai nhân viên. Định nghĩa “give up” vòng quanh, ví dụ khuyên bỏ học vì khó không phù hợp mục tiêu luyện tập.

Không model nào đủ bằng chứng đáp ứng đầy đủ hành vi tutor hiện tại. Bộ test chưa đo hội thoại nhiều lượt, sửa phát âm, khả năng dùng tiếng Việt hay chất lượng chấm điểm.

## Đề xuất

1. Nếu ưu tiên tiết kiệm bộ nhớ: SmolLM2 360M Instruct Q4_K_M là ứng viên tiếp tục thử; chưa đổi mặc định vì chất lượng yếu ở các tình huống đơn giản.
2. Chưa chuyển Qwen Q4 sang Q3: lợi ích tổng độ trễ quá nhỏ trong phép đo này và chưa thấy cải thiện đáng tin cậy về chất lượng.
3. Chưa chọn Gemma3 270M làm tutor dù nhanh nhất trong mẫu.
4. Trước khi chốt: thống nhất tiêu chí chất lượng rồi thử prompt ngắn, rõ yêu cầu trên cùng bộ câu hỏi và thêm hội thoại nhiều lượt. Đo lại trên VPS/WSL mục tiêu; kết quả CPU Windows này không đại diện cho giới hạn RAM 2GB hay độ trễ mic → audio.

## Evidence và chạy lại

```powershell
ollama pull smollm2:360m-instruct-q4_K_M
ollama pull qwen2.5:0.5b-instruct-q3_K_M
.venv/Scripts/python.exe scripts/benchmark-voice-models.py
```

Script cần Ollama đang chạy tại localhost:11434 và có sẵn `qwen2.5:0.5b`, `gemma3:270m`. Chạy lại sẽ ghi đè JSON kết quả. Script đã chạy thành công, đủ 4 model × 12 lượt; raw response, timing và metadata nằm trong `voice-model-benchmark-2026-11-04.json` cùng thư mục.

Đã tải thêm hai model thử nghiệm, giữ chúng trên máy để tái lập. Không đổi cấu hình LLM của app, không stage/commit; các thay đổi có sẵn trong working tree được giữ nguyên. Chỉ thêm script benchmark, JSON evidence và báo cáo này. Không chạy lại full gate ứng dụng vì không sửa runtime ứng dụng.
