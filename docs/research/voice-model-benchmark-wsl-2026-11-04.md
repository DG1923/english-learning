# Voice LLM — benchmark WSL Debian, 2026-11-04

**Quyết định sau benchmark:** user chốt giữ nguyên model LLM hiện tại. Các ứng viên bên dưới là kết quả khảo sát, không phải quyết định đổi model.

## Cập nhật: chỉ model không lớn hơn Qwen hiện tại

Đợt đo mới dùng cùng Debian/Ollama Docker, 3 vCPU / 3917 MiB RAM, CPU-only. Trần chọn model: không quá ~0,5B tham số và file không quá 397.821.319 bytes của Qwen2.5 0.5B Q4. Đã chạy 9 model × 6 tình huống × 2 lần lặp = **108 response warm**, cộng 9 request nạp. Giữ nguyên prompt và options của đợt đầu; Qwen Q3/Q4 được chạy lại trong cùng đợt. Số đo bên dưới thay thế so sánh tốc độ ở phần lịch sử.

| Model | File MB | Bộ nhớ model MB | TTFT median ms | Hoàn tất median ms | Hoàn tất max ms | Có dấu hỏi /12 | Có phrase /12 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B Q4_K_M | 397,8 | 458,8 | 133 | 385 | 1002 | 0 | 6 |
| Qwen2.5 0.5B Q3_K_M | 355,5 | 416,5 | 89 | 410 | 916 | 4 | 8 |
| **LFM2.5 350M Q4_K_M** | **229,3** | **293,3** | **84** | **350** | **641** | **10** | **10** |
| LFM2.5 350M Q8_0 | 379,2 | 443,3 | 113 | 426 | 761 | 12 | 12 |
| Granite4 350M hybrid Q8_0 | 366,2 | 422,2 | 153 | 437 | 1090 | 4 | 4 |
| SmolLM2 135M Q4_K_M | 105,5 | 168,5 | 51 | 372 | 565 | 3 | 2 |
| SmolLM2 360M Q4_K_M | 270,6 | 380,6 | 80 | 353 | 1009 | 4 | 5 |
| Gemma3 270M IT QAT (Q4_0) | 241,4 | 274,0 | 44 | 379 | 746 | 6 | 2 |
| Gemma3 270M Q8_0 | 291,6 | 324,1 | 85 | 262 | 321 | 0 | 2 |

MB thập phân; bộ nhớ là Ollama `/api/ps.size`, không phải RSS hay peak container. Tất cả model báo `size_vram=0`. Cột dấu hỏi/phrase là kiểm tra chuỗi, không phải điểm chất lượng. Hai lần lặp cùng câu hỏi không tạo thành 12 tình huống độc lập. Nội dung và độ dài khác nhau nên tốc độ hoàn tất không chứng minh model nhanh hơn ở chất lượng ngang nhau.

### Chất lượng và lựa chọn sau đợt mới

Đọc thủ công sáu tình huống ở lần lặp đầu:

- **LFM Q4:** sửa đúng “Yesterday I went to the park”, có hỏi tiếp; nhưng lặp hai câu hỏi, có nhãn “follow-up question”. Câu khách sạn chỉ “Check in. What would you like to do next?” nên chưa dạy được một câu khách nên nói. Câu gọi món tạo được “I'd like to place an order for a vegetarian dinner”, nhưng câu hỏi tiếp “What ingredients do you have in stock?” chưa đúng vai. Câu London chuyển sang đi từ London ra các vùng khác thay vì đi lại trong thành phố. Định nghĩa “give up” vẫn một phần vòng quanh chính cụm đó.
- **LFM Q8:** 12/12 có phrase và dấu hỏi, không lượt nào quá 35 từ. Câu London đưa được walking/public transport/taxi và hỏi sở thích; định nghĩa “give up” là “stop doing something” phù hợp hơn. Tuy nhiên câu khách sạn vẫn cụt, câu gọi món đổi thành “order ... for you”, câu phỏng vấn dùng “Look forward to your answers tomorrow!” không tự nhiên. Sửa ngữ pháp đổi “I” sang “you”, nên chưa giữ nguyên câu học viên. Chưa thể chấm Q8 tốt hơn toàn diện chỉ bằng số đếm.
- **Granite Q8:** sửa đúng ngữ pháp, gợi ý câu gọi món đúng; câu khách sạn và phỏng vấn chung chung. Không có lợi thế tốc độ/bộ nhớ so với LFM Q4 trong mẫu này.
- **SmolLM2 135M:** không sửa “Yesterday I go”; từ chối giúp gọi món dù đây là bài luyện tiếng Anh; đưa giá phương tiện vô căn cứ. 6/12 quá 35 từ, 2/12 bị cắt vì token limit. Loại khỏi shortlist tutor dù nhỏ nhất.
- **Gemma QAT:** TTFT tốt nhất nhưng thường chỉ hứa giúp thay vì thực hiện; không trả câu sửa ngữ pháp. Tổng độ trễ gần Qwen Q4 vì vẫn sinh nhiều nội dung chung. Chưa phù hợp tutor.
- **Qwen Q3/Q4 và SmolLM2 360M:** các lỗi chính giống đợt đầu. Q3 vẫn sửa được quá khứ nhưng chưa làm tutor ổn định.

**Khuyến nghị cập nhật:** ưu tiên **LFM2.5 350M Q4_K_M** làm ứng viên thay thế; giữ **Qwen Q3** làm baseline. LFM Q4 giảm file ~42%, bộ nhớ model ~36%, TTFT ~37%, hoàn tất median ~9% so với Qwen Q4 trong cùng đợt. So với Qwen Q3, giảm bộ nhớ model ~30%, hoàn tất median ~15%. LFM Q8 là ứng viên phụ nếu câu trả lời ngắn và bám phrase được ưu tiên hơn RAM/latency.

Qwen Q3 có TTFT tốt hơn Q4 nhưng tổng median lần này **410 ms so với 385 ms**, trong khi lần trước là 380 vs 392 ms. Do đó chỉ nên kết luận lợi thế TTFT/RAM; chưa có bằng chứng tổng độ trễ giảm ổn định. Bộ test nhỏ và chạy theo nhóm model, chưa random hóa thứ tự.

Chưa đổi cấu hình app. Trước khi chọn mặc định, cần thử LFM Q4 trên bộ tình huống rộng hơn và hội thoại nhiều lượt, kiểm tra giữ vai tutor, giữ nghĩa khi sửa câu, chỉ hỏi một câu đúng ngữ cảnh; sau đó đo mic → audio. App hiện chờ LLM hoàn tất nên TTFT chưa trực tiếp là thời gian phát tiếng.

### Nguồn model và evidence mới

- [LiquidAI GGUF chính hãng](https://huggingface.co/LiquidAI/LFM2.5-350M-GGUF): pull trực tiếp qua `hf.co`, Q4_K_M và Q8_0. Không dùng alias `lfm2:latest` vì đó có thể là model lớn.
- [Granite tags](https://ollama.com/library/granite4/tags): dùng `granite4:350m-h-q8_0`, không dùng `350m` mặc định BF16 708 MB.
- [SmolLM2 tags](https://ollama.com/library/smollm2/tags): dùng `135m-instruct-q4_K_M`.
- [Gemma QAT](https://ollama.com/library/gemma3:270m-it-qat): variant instruction-tuned QAT, runtime báo Q4_0.

Raw mới: `voice-model-small-wsl-2026-11-04.json`, lưu digest, response và timing từng lượt. Metadata: `voice-model-small-wsl-2026-11-04-environment.json`. Kết quả cũ giữ nguyên để đối chiếu. Script thêm `--models` để chạy đúng shortlist, không sửa runtime app.

```powershell
wsl -d Debian -- sh -lc 'cd /mnt/e/idea/english-learning && python3 scripts/benchmark-voice-models.py --base http://127.0.0.1:11435/api --output docs/research/voice-model-small-wsl-2026-11-04.json --models qwen2.5:0.5b qwen2.5:0.5b-instruct-q3_K_M hf.co/LiquidAI/LFM2.5-350M-GGUF:Q4_K_M hf.co/LiquidAI/LFM2.5-350M-GGUF:Q8_0 granite4:350m-h-q8_0 smollm2:135m-instruct-q4_K_M smollm2:360m-instruct-q4_K_M gemma3:270m-it-qat gemma3:270m'
```

Đã tải thêm 5 variant vào Docker Ollama Debian, giữ để tái lập và unload sau đo. Không đổi tài nguyên WSL/settings app hoặc khởi động backend/web. Không stage/commit; các thay đổi có sẵn giữ nguyên. Kiểm tra evidence: đủ 9 model, 108 response không rỗng, timing hợp lệ, CPU-only và tất cả file trong trần Qwen. Script đã chạy thành công trên Debian; không chạy full gate app vì không sửa runtime app.

## Lịch sử: đợt đầu, 4 model

Kết luận: trên đúng Ollama Docker trong Debian, SmolLM2 360M Q4_K_M tiết kiệm bộ nhớ model 17% và giảm thời gian tới nội dung đầu tiên 42% so với Qwen2.5 0.5B Q4_K_M. Tổng thời gian trả lời chỉ giảm khoảng 2,5%. Chất lượng chưa đủ để chuyển mặc định của tutor.

## Môi trường và phép đo

- Debian GNU/Linux 13.5 (trixie), kernel WSL2 6.6.87.2, 3 vCPU, RAM 3917 MiB (~3,83 GiB), swap 2048 MiB. Giữ nguyên tài nguyên, không nâng RAM.
- Chạy Python benchmark bên trong Debian; gọi `http://127.0.0.1:11435/api`, trỏ vào container `english-learning-ollama-1`, image `ollama/ollama:latest`, Ollama 0.40.13. Không gọi Ollama Windows hoặc native Debian ở cổng 11434.
- Container không có giới hạn RAM/CPU riêng: cgroup `memory.max=max`, `cpu.max=max 100000`; chia sẻ tài nguyên WSL. Ollama báo `size_vram=0` cho tất cả model: CPU.
- LiveKit container đang chạy; web/backend container đang dừng. Đây là benchmark riêng LLM trong môi trường server, chưa phải full-stack load test.
- 6 tình huống × 2 lần lặp × 4 model = 48 lượt warm, thêm một câu chào nạp mỗi model. Hai lần lặp không phải 12 tình huống độc lập.
- Cùng system prompt `ApplicationVoice.handle_turn`, yêu cầu tutor trả lời ngắn + hỏi tiếp + dùng target phrase. Không chỉnh prompt theo model, không lịch sử hội thoại.
- `num_ctx=2048`, `num_predict=80`, temperature 0, seed 42. Chạy tuần tự, unload model sau mỗi nhóm; đo nạp là unload/reload, không xóa disk cache.
- TTFT tính tới chunk nội dung đầu tiên, tổng tính tới event kết thúc. Chỉ LLM, chưa gồm STT/TTS/LiveKit. Giới hạn 2048 context được cố định cho phép so sánh, không đại diện mọi cấu hình app.

## Số đo trên Debian

| Model | File MB | Bộ nhớ model MB | Nạp s | Warm TTFT median ms | Warm tổng median ms | Warm tổng max ms | Token/s median |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B Q4_K_M | 397,8 | 458,8 | 1,034 | 129 | 392 | 1046 | 52,8 |
| SmolLM2 360M Instruct Q4_K_M | 270,6 | 380,6 | 0,513 | 74 | 382 | 999 | 66,7 |
| Gemma3 270M Q8_0 | 291,6 | 324,1 | 0,778 | 83 | 283 | 326 | 79,0 |
| Qwen2.5 0.5B Instruct Q3_K_M | 355,5 | 416,5 | 0,781 | 89 | 380 | 831 | 67,3 |

MB hệ thập phân; bộ nhớ model là `/api/ps.size`, không phải RSS hay toàn bộ RAM container. Một snapshot `docker stats` giữa benchmark ghi Ollama 1,41 GiB, CPU 194,67%; đây chỉ là snapshot không gắn model, không phải peak được lấy mẫu liên tục. Do đó không dùng cột bộ nhớ model để kết luận full stack chạy đủ trong RAM 2 GiB. Trước và sau benchmark, swap đang dùng đều 0; không có giám sát swap liên tục.

SmolLM2 giảm file ~32%, bộ nhớ model ~17%, TTFT ~42%, tổng median ~2,5% so với Qwen Q4. Qwen Q3 giảm bộ nhớ ~9%, TTFT ~31%, tổng median ~3%. Nội dung/độ dài trả lời khác nhau; mẫu nhỏ nên chênh lệch vài phần trăm chưa đủ kết luận tốc độ ổn định.

## Chất lượng thực tế

| Model | Có dấu hỏi /12 | Có nguyên chuỗi phrase /12 | Quá 35 từ /12 |
|---|---:|---:|---:|
| Qwen Q4 | 0 | 6 | 2 |
| SmolLM2 Q4 | 4 | 5 | 2 |
| Gemma3 Q8 | 0 | 2 | 0 |
| Qwen Q3 | 4 | 8 | 2 |

48/48 trả lời không rỗng. Dấu hỏi và phrase chỉ là kiểm tra chuỗi: câu mẫu có dấu hỏi không đồng nghĩa tutor đã hỏi tiếp đúng ngữ cảnh. Không dùng các số này làm điểm chất lượng tổng hợp.

Đọc thủ công lần lặp đầu:

- **Qwen Q4:** sửa đúng “Yesterday I go” thành “Yesterday I went”, nhưng không hỏi tiếp; định nghĩa “give up” lặp chính cụm đó; câu khách sạn không dùng “check in”.
- **SmolLM2 Q4:** sửa đúng câu quá khứ, giải thích “give up” khá rõ. Câu gọi món chỉ trả “I'd like to say it politely.”; câu khách sạn đóng vai nhân viên, câu phỏng vấn dài và hỏi lan sang đời sống chung.
- **Gemma3 Q8:** nhiều câu “Okay, I'm ready” hoặc lời dẫn chung; không sửa lỗi ngữ pháp ở mẫu đã hỏi. Chưa phù hợp tutor dù hoàn tất nhanh.
- **Qwen Q3:** sửa đúng câu quá khứ, nhưng câu phỏng vấn hỏi chung chung; khách sạn đóng vai nhân viên. Ví dụ “give up” gợi ý bỏ học vì khó, không phù hợp mục tiêu luyện tập.

## Quyết định

- Giữ nguyên cấu hình app; chưa model nào đủ bằng chứng đáp ứng hành vi tutor hiện tại.
- Nếu ưu tiên RAM và TTFT: tiếp tục thử SmolLM2 360M Q4_K_M. Tuy nhiên app hiện gọi LLM hoàn tất mới xử lý tiếp, nên TTFT tốt hơn không tự động giảm thời gian người dùng nghe được audio.
- Qwen Q3 là lựa chọn tiết kiệm vừa phải, chưa có lợi ích tổng độ trễ đủ lớn để chuyển ngay.
- Bước tiếp theo trước khi triển khai: kiểm tra prompt đơn giản hơn, hội thoại nhiều lượt và mic → audio với đầy đủ backend/web/LiveKit. Không suy kết quả máy WSL 3 vCPU/3,83 GiB thành kết quả VPS có cấu hình khác.

## Evidence và tái lập

Raw: `voice-model-benchmark-wsl-2026-11-04.json`. Metadata trước chạy: `voice-model-benchmark-wsl-2026-11-04-environment.json`. Đã xác minh đủ 4 model, 12 response/model, nội dung không rỗng và TTFT dương.

```powershell
wsl -d Debian -- sh -lc 'cd /mnt/e/idea/english-learning && python3 scripts/benchmark-voice-models.py --base http://127.0.0.1:11435/api --output docs/research/voice-model-benchmark-wsl-2026-11-04.json'
```

Đã pull ba model còn thiếu vào Ollama Docker Debian. Sau đo đã unload các model; không đổi settings app, giới hạn WSL hay trạng thái backend/web. Chỉ bổ sung tùy chọn endpoint/output cho script benchmark và các file evidence/report, giữ nguyên kết quả Windows để đối chiếu. Chưa stage/commit; các thay đổi có sẵn trong working tree được giữ nguyên. Không chạy lại full gate app vì không sửa runtime app; script đã thực thi thành công trên Debian.
