# LLM cho tutor + RAG trên CPU Debian — 2026-11-04

## Kết luận

Giữ Qwen2.5 0.5B hiện tại làm baseline; chưa đổi cấu hình app. Nếu vẫn giữ trần ≤0.5B và file ≤397.8 MB, ưu tiên **thử LFM2.5-350M Q4_K_M với RAG ngắn**, không coi đó là model đã đạt chất lượng tutor. Nếu được nới kích thước, **LFM2.5-1.2B-Instruct Q4_K_M** là ứng viên lớn hơn nên thử đầu tiên: nhà phát hành khuyến nghị RAG và cung cấp GGUF cho CPU. Đây là thứ tự thử nghiệm, chưa phải kết luận thắng về chất lượng hay real time. [Model card 1.2B](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct)

Môi trường đích: WSL Debian, 3 vCPU, RAM 3917 MiB (~3.83 GiB), CPU-only. Quyết định STT/TTS trước đó: Zipformer 66M INT8 và Pocket 7M; lựa chọn model không có nghĩa app đã tích hợp chúng.

## Shortlist đã đối chiếu nguồn chính thức

| Model | File quant, MB thập phân | Phù hợp giới hạn cũ? | Đánh giá cho lần thử kế tiếp |
|---|---:|---|---|
| Qwen2.5 0.5B Q4_K_M đang dùng | 397.8, số đo local | Có | Baseline, giữ nguyên runtime hiện tại |
| LFM2.5-350M Q4_K_M | 229.3 | Có | Ưu tiên trong trần cũ; nhanh ở prompt ngắn nhưng benchmark local có lỗi giữ vai/giải thích |
| LFM2.5-1.2B-Instruct Q4_K_M | 730.9 | Không | Ưu tiên nếu nới trần; instruction model, có English, tách riêng bản Thinking |
| Qwen3.5-0.8B Q4_K_M | 532.5 | Không | Ứng viên đối chứng nhỏ hơn 1.2B; non-thinking mặc định, chưa đo CPU này |
| Qwen3-0.6B Q8_0 | 639.4 | Không | Dự phòng, vượt trần tham số; cần tắt thinking qua chat template |

Nguồn file: [LiquidAI 350M GGUF](https://huggingface.co/LiquidAI/LFM2.5-350M-GGUF/tree/main), [LiquidAI 1.2B GGUF](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct-GGUF/tree/main), [Unsloth Qwen3.5 0.8B GGUF](https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF/tree/main), [Qwen3 0.6B GGUF chính hãng](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/main). Unsloth là bên tạo bản quant, không phải nhà phát hành Qwen; nguồn này xác nhận chính artifact họ phát hành. Kích thước kiểm tra qua Hugging Face API tương ứng: 229312224, 730895168, 532517120 và 639446688 bytes. File weights không phải RSS hay tổng RAM của dịch vụ.

LFM350 là instruction model có English, context công bố 32768 token, nhưng nhà phát hành hướng tới extraction/structured output/tool use và không khuyến nghị tác vụ đòi nhiều tri thức. RAG cung cấp dữ kiện bên ngoài; nó không tự sửa được lỗi đọc hiểu hoặc suy luận của model nhỏ. [Model card 350M](https://huggingface.co/LiquidAI/LFM2.5-350M)

LFM1.2B-Instruct có 1.17B tham số thực theo model card, English trong 8 ngôn ngữ công bố, context 32768 token; Vietnamese không nằm trong danh sách đó. Dùng bản Instruct, không dùng Thinking cho đường phản hồi nhanh. Khuyến nghị RAG của tác giả là lý do đưa vào shortlist, không phải bằng chứng đã đạt mục tiêu trên Debian này. [Model card 1.2B](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct)

Qwen3.5-0.8B hỗ trợ text input và non-thinking mặc định; tác giả định vị model nhỏ cho prototype/task-specific fine-tuning và cảnh báo thinking loop ở 0.8B. Không cần vision projector cho thử nghiệm text-only. Qwen3-0.6B có hard switch `enable_thinking=False`; repo GGUF chính hãng hiện chỉ có Q8_0, không giả định có Q4 chính hãng. [Qwen3.5 card](https://huggingface.co/Qwen/Qwen3.5-0.8B), [Qwen3 card](https://huggingface.co/Qwen/Qwen3-0.6B)

Không ép Qwen0.8B xuống IQ2 chỉ để lọt giới hạn file: vẫn vượt trần tham số cũ và cần đo riêng mức giảm chất lượng. Chưa có bằng chứng cho thấy lựa chọn đó tốt hơn LFM350 Q4.

## Evidence local và giới hạn

Đợt benchmark trước trên đúng WSL ghi nhận median TTFT/hoàn tất: Qwen0.5B Q4 **133/385 ms**, LFM350 Q4 **84/350 ms**. Đây là prompt ngắn, không RAG, không nhiều lượt, độ dài câu trả lời khác nhau. Không dùng số này để hứa latency khi thêm tài liệu/history. Các model lớn hơn trong bảng chưa được chạy trong đợt research này. [Report local](voice-model-benchmark-wsl-2026-11-04.md)

Tốc độ CPU và mức RAM trong quảng cáo của hãng thuộc phần cứng/cấu hình của hãng, không phải kết quả Debian 3 vCPU. Hỗ trợ GGUF/llama.cpp cũng không đảm bảo Ollama 0.40.13 đang dùng hiểu kiến trúc mới: cần kiểm tra phiên bản runner và load thử trong runtime cô lập trước khi benchmark, không thay dịch vụ hiện tại.

## Những thiếu hụt app đã kiểm tra

- `infra/llm/llm_langchain.py`: `complete()` dùng `invoke()`, trả toàn bộ nội dung; chưa đưa token streaming sang TTS.
- `application/voice_application.py`: call LLM hiện gửi user text + mission prompt, chưa gửi lịch sử lượt trước dù context được cập nhật sau đó.
- Chưa tìm thấy retrieval/vector/embedding/FTS5 trong backend; thêm context vào prompt không tự tạo ra một hệ thống RAG.
- `infra/ipa/ipa_g2p.py` tạo IPA từ text; `PronunciationAssessment` ở domain là chỗ dự phòng, chưa có adapter chấm audio.

Các nhận xét trên là kiểm tra code hiện tại, không phải các thay đổi đã triển khai.

## Benchmark cần chạy để quyết định

1. Dùng Qwen hiện tại và LFM350 Q4 trước; chỉ thêm LFM1.2B/Qwen0.8B nếu nới giới hạn. Cố định context tổng 512/1024/2048 token, nguồn RAG 1–2 đoạn ngắn, đầu ra 30–60 token; đo cold/warm riêng và đổi thứ tự model giữa các lượt.
2. Tối thiểu 30 tình huống: hội thoại đúng vai, sửa ngữ pháp giữ nghĩa, giải thích minimal pairs từ tài liệu, truy xuất có/không có câu trả lời, dữ liệu gây nhiễu, 5–10 lượt hội thoại. Chấm đúng nội dung và bám nguồn; dấu hỏi/đếm phrase không phải điểm chất lượng. Kiểm tra riêng giải thích bằng tiếng Việt nếu sản phẩm cần.
3. Đo retrieval, prefill/TTFT, câu hoàn chỉnh đầu tiên, audio PCM đầu tiên, full response và peak RSS. Chạy cùng STT/TTS đang resident để phát hiện tranh CPU/RAM; không cộng median từ các benchmark riêng thành kết quả end-to-end.
4. Mục tiêu thử nghiệm đề xuất: retrieval p95 ≤50 ms, LLM TTFT warm p95 ≤400 ms, audio trả lời đầu tiên p50 ≤1 giây / p95 ≤1.5 giây tính từ khi học viên nói xong; không swap kéo dài. Đây là tiêu chí cần kiểm chứng, không phải số đã đạt. Probe Zipformer trước đó mất khoảng 953 ms từ cuối câu đến endpoint, nên ngân sách này rất chặt và có thể cần chỉnh chính sách kết thúc lượt. Không dùng một probe làm p95.

## Phát âm và RAG

RAG ban đầu nên truy xuất kho bài dạy English đã biên tập theo topic/âm mục tiêu, kết hợp từ khóa bằng SQLite FTS5/BM25, lấy 2–3 đoạn ngắn và giữ 2–4 lượt hội thoại gần nhất. Chưa cần một call LLM riêng để viết lại query. Đây là đề xuất tối thiểu cho thử nghiệm; hiện backend chưa có thành phần này. [SQLite FTS5](https://sqlite.org/fts5.html)

Nếu kiểm tra cho thấy từ khóa bỏ sót paraphrase, mới thêm embedding **all-MiniLM-L6-v2**, khoảng 22.7M tham số, vector 384 chiều, có artifact ONNX. Tính document vectors trước; đo riêng query embedding trên CPU. Đây là English model: query tiếng Việt cần đánh giá riêng hoặc model khác, không mặc định cross-language retrieval sẽ tốt. [Model card và artifacts](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)

Tách chấm phát âm khỏi LLM: **raw audio + câu đọc mẫu → acoustic phoneme posterior/alignment/GOP → lỗi có evidence/confidence → truy xuất cách sửa → LLM diễn đạt → Pocket 7M**. IPA từ G2P chỉ mô tả cách đọc dự kiến của chữ, không chứng minh âm học viên đã nói. Transcript STT có thể đúng ngay cả khi học viên phát âm sai.

Với trò chuyện tự do, trước tiên chỉ đánh dấu điểm chưa chắc chắn rồi yêu cầu đọc lại một câu/minimal pair có text biết trước; tránh khẳng định lỗi âm chỉ từ transcript. LLM dùng để giải thích và giao bài tập, không tự làm thước đo âm thanh. [Kaldi recipe GOP SpeechOcean762](https://github.com/kaldi-asr/kaldi/blob/master/egs/gop_speechocean762/README.md) là tham khảo triển khai phone GOP/alignment với acoustic model TDNN; đây chưa phải bằng chứng một engine assessment ≤100M chạy real time trong môi trường này. Dữ liệu người nói Mandarin trong SpeechOcean cũng không thay thế đánh giá giọng người Việt.

**Chưa xác minh được model chấm phát âm ≤100M đạt real time trên CPU này.** Cần thu audio học viên và nhãn lỗi âm để kiểm tra false positives/false negatives trước khi đưa phản hồi sửa lỗi tự động. STT WER thấp và LLM bám RAG tốt vẫn chưa đủ chứng minh phần này đạt yêu cầu.

## Phạm vi lần này

Chỉ research và ghi report; không tải weights mới, không cài runner/dependency, không đổi LLM/app. Đối chiếu model card, file listing và byte size của các artifact công bố; không có benchmark RAG mới để tuyên bố đạt real time.

## Cập nhật: Debian one-shot smoke benchmark

**Quyết định người dùng:** chốt Qwen2.5-0.5B Q4_K_M làm LLM được chọn cho bước tiếp theo. Đây là lựa chọn model, chưa phải thay đổi cấu hình app hay tích hợp runtime. Kết quả một prompt bên dưới cho thấy tốc độ decode tốt nhất trong ba model vừa thử, đồng thời cũng lộ lỗi nội dung; cần giữ kiểm tra chất lượng tutor trong bước tích hợp.

Sau khi user yêu cầu so Qwen2.5-0.5B Q4_K_M, LFM2.5-1.2B-Instruct Q4_K_M và LFM3-1.7B LiteRT mixed INT4, đã tải artifacts và chạy từng model một lần trên Debian WSL CPU. GGUF dùng llama.cpp 0.8.0-dev, 3 threads, context 2048; LiteRT dùng LiteRT-LM 0.18.1 CPU, thinking off. Prompt ngắn nhúng một ghi chú dạy *ship/sheep*. Đây là first-run smoke test, không có retrieval thực, không có lượt warm lặp, không audio/TTS.

| Model | Cold process s | Sampled peak RSS MiB | Prompt / decode tok/s | Kết quả prompt |
|---|---:|---:|---:|---|
| Qwen2.5-0.5B Q4_K_M | 3.787 | 584.5 | 40.7 / 61.9 | Nhanh nhưng trả lời sai/lặp, gọi ship/sheep là dạng ngắn/dài của chính từ đó |
| LFM2.5-1.2B Instruct Q4_K_M | 3.031 | 1237.1 | 170.2 / 37.2 | Trả lời theo vai tutor và hỏi tiếp, nhưng chưa giải thích trực tiếp thời lượng nguyên âm |
| LFM3-1.7B LiteRT mixed INT4 | 9.206 | 1819.5 | Chưa được runtime in ra | Nội dung đúng hướng, đưa bài luyện và câu hỏi tiếp |

Raw logs/output: `edge-llm-results/cold-once.json`; harness: `../../scripts/benchmark-local-llm-once.py`. Cold time bao gồm nạp model và khởi động process. RSS lấy mẫu mỗi 50 ms nên có thể hụt peak. Token rates là log của llama.cpp; LiteRT CLI không xuất timing ở lần gọi này. Một prompt/model không đủ để kết luận độ trễ p95 hoặc chất lượng. **Chưa chứng minh được RAG/end-to-end real time.**

Handoff cho phần tiếp theo: [voice-llm-benchmark-handoff-2026-11-04.md](voice-llm-benchmark-handoff-2026-11-04.md).
