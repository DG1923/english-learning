# TTS nhẹ real-time trên CPU Debian — 2026-11-04

**Quyết định của user sau nghe mẫu: chốt Pocket 7M cho TTS.** Chưa đổi runtime app trong đợt chọn/benchmark STT tiếp theo; LLM giữ nguyên.

**Cả 4 ứng viên đều đạt tiêu chí tốc độ trong bộ mẫu này: RTF ≤ 0,5 và audio đầu tiên ≤ 500 ms.** Pocket 7M là ứng viên ưu tiên nếu cần phản xạ nhanh và ít RAM; Piper đứng đầu về throughput. Chưa đổi LLM hoặc TTS của app.

## Kết quả

6 câu tiếng Anh × 2 lần lặp × 4 model = **48 lượt đo warm**, cộng một warm-up/model. Bộ câu gồm chào hỏi, quá khứ, khách sạn, lịch hẹn, ship/sheep và đoạn hội thoại dài.

| Model / runtime | File weights thực tải MB | TTFA median / max ms | RTF median / max | Peak RSS process TTS MiB | ASR edits / 86 từ |
|---|---:|---:|---:|---:|---:|
| Pocket 18M, native Rust | 111,7 | 21,6 / 31,7 | 0,078 / 0,103 | 276 | 2 |
| **Pocket 7M, native Rust** | **66,5** | **16,5 / 27,9** | **0,058 / 0,075** | **173** | 1 |
| **Piper lessac-medium, ONNX** | **63,2** | **61,0 / 82,5** | **0,028 / 0,031** | **340** | 1 |
| Kitten Micro 0.8, ONNX | 41,4 | 184,5 / 243,6 | 0,060 / 0,064 | 322 | 0 |

MB là thập phân, RSS dùng MiB. File weights chưa gồm executable/thư viện và voice data: Pocket 18M thêm alba state ~4,16 MB, Pocket 7M thêm ~1,04 MB; tokenizer mỗi model ~0,06 MB. Kitten thêm `voices.npz` ~3,28 MB. Tên Pocket 18M/7M theo config tác giả; file tải thực tế không được suy ra chỉ từ số tham số công bố.

RTF = synthesis wall time / duration WAV. RTF 0,058 tương đương sinh nhanh khoảng 17× tốc độ phát trong bộ mẫu. Không lấy kích thước file làm RAM runtime. Pocket đo RSS của process server native, không cộng process client Python; Piper/Kitten đo process Python chứa engine. Đây là các runtime triển khai khác nhau, không phải so kiến trúc trong cùng engine.

## Môi trường và cách đo

- Debian 13.5 trên WSL2, **3 vCPU, RAM 3917 MiB (~3,83 GiB), swap 2048 MiB**, không tăng tài nguyên. CPU host Intel Core i5-13500H, VM chia sẻ host.
- Pocket: binary chính hãng `pocket-tts 3.3.0`, asset từ release GitHub `v4.0.1`, `RAYON_NUM_THREADS=3`, không quantize. Config `english_18m_2026-10` và `english_7m_2026-10`, giọng alba state có sẵn. Binary tự dùng checkpoint public `pocket-tts-without-voice-cloning`; không thử voice cloning.
- Piper: `piper-tts 1.8.0`, giọng `en_US-lessac-medium`, `PiperVoice.synthesize`.
- Kitten: `kittenml 0.9.7`, `KittenML/kitten-tts-micro-0.8`, giọng Jasper, `generate_stream(clean_text=True)`.
- ONNX Runtime 1.31.1, `CPUExecutionProvider`, 3 intra-op / 1 inter-op threads; NumPy 2.5.4, Python 3.13.5. Không cài PyTorch hoặc CUDA cho phép thử TTS này.
- Mỗi engine chạy trong process riêng, lần lượt Pocket 18M → Pocket 7M → Piper → Kitten. Không đồng thời inference nhiều model. Ollama/LiveKit container chạy idle, web/backend dừng. ASR chỉ chạy sau khi toàn bộ timing TTS đã xong.
- Runtime riêng `/home/giap/bench-light-tts/runtime`, không thêm dependency vào backend. Weights đã tải/cache trước đo. Startup bao gồm import/load graph/voice hoặc khởi động server, không gồm tải weights: Pocket 18M ~0,42 s, Pocket 7M ~0,63 s, Piper ~2,19 s, Kitten ~1,34 s.

**TTFA là thời gian tới chunk PCM không rỗng đầu tiên**, tính từ khi đưa toàn bộ text vào API. Pocket đo qua HTTP localhost `/tts`, bỏ qua WAV header 44 bytes; header tới sớm không được tính là audio. Không ép chia text từ phía benchmark. Piper/Kitten dùng API chunk của engine; đây chủ yếu là chunk theo câu/text, không đồng nghĩa decoder phát theo từng frame.

Pocket native để first-chunk buffer mặc định 0, có thêm 200 ms silence cuối stream. RTF trong bảng dùng toàn bộ WAV, gồm silence này. Nếu trừ riêng 200 ms cuối, Pocket 18M có RTF median khoảng 0,082 và Pocket 7M khoảng 0,064: vẫn đạt dư tiêu chí. Đây chưa phải latency tới âm tiết nghe được hay tới loa trình duyệt.

Không run nào có buffer deficit trong mô phỏng playback bắt đầu ngay khi chunk đầu tới, dựa vào timestamp/duration của các chunk nhận được. Chưa đo jitter qua mạng thực, load đồng thời nhiều phiên hoặc luồng mic → STT → LLM → TTS → browser audio.

## Độ đúng nội dung

Đã chạy ASR `faster-whisper 1.2.1`, model `base.en`, CPU INT8, 3 threads, beam 5, language en, VAD off, temperature 0, trên **lần lặp đầu: 24 WAV, 6 câu/model**. So với text gốc sau lowercase, bỏ dấu câu và mở rộng 3/30/4th/10. Raw transcript và số edit nằm trong `content-check.json`.

- Pocket 18M: 2/86 edits (~2,33%); Pocket 7M và Piper: 1/86 (~1,16%); Kitten: 0/86 trong mẫu.
- Một edit chung của Pocket/Piper là ASR trả `November 4` thay vì `November fourth`. Đây có thể là cách ASR viết số, không chứng minh model phát âm sai.
- Pocket 18M ở một WAV được ASR nhận `ship and sheep` thành `ship and ship`; các model khác được nhận đúng trong mẫu tương ứng. Không đủ để kết luận Pocket 18M phát âm sai hoặc Pocket 7M có chất lượng cao hơn toàn diện.
- ASR là phép kiểm tra consistency, **không phải điểm naturalness, giọng nói hay đánh giá âm vị**. Cần nghe mẫu trước khi chốt giọng cho app luyện tiếng Anh.

Các mẫu cùng câu ship/sheep để nghe đối chiếu:

- [Pocket 18M](light-tts-cpu-samples/pocket18-0-4.wav)
- [Pocket 7M](light-tts-cpu-samples/pocket7-0-4.wav)
- [Piper](light-tts-cpu-samples/piper-0-4.wav)
- [Kitten Micro](light-tts-cpu-samples/kitten-0-4.wav)

## Khuyến nghị

1. **Pocket 7M**: ưu tiên thử tích hợp nếu chọn theo độ trễ và RAM. Đạt tốc độ, transcript consistency tốt trong mẫu; nghe lại phát âm và ngữ điệu trước khi chọn mặc định.
2. **Piper**: ứng viên nếu cần throughput cao; RTF thấp nhất, model file nhỏ, TTFA vẫn dưới 100 ms trong bộ này.
3. **Kitten Micro**: ứng viên giọng cố định để nghe so sánh; TTFA chậm hơn nhưng vẫn dưới 250 ms, transcript khớp hoàn toàn trong bộ nhỏ.
4. Pocket 18M chưa cho lợi thế nội dung rõ trong bộ này so với 7M, nên không ưu tiên thêm RAM chỉ dựa vào số tham số.

Không chuyển TTS app sau benchmark. Kết quả CPU này vượt xa CosyVoice ONNX đã thử, nhưng phép thử nhỏ không đảm bảo p95 latency dưới tải production hoặc giọng phù hợp người học.

## Evidence và tái lập

- [Môi trường, versions, file sizes và SHA256](light-tts-cpu-environment-2026-11-04.json). Đã đối chiếu SHA256 7 file model/tokenizer/voice với LFS metadata của nguồn; các file khác cũng ghi local SHA256 để đối chiếu.
- Timing/chunks: [Pocket 18M](light-tts-cpu-samples/pocket18.json), [Pocket 7M](light-tts-cpu-samples/pocket7.json), [Piper](light-tts-cpu-samples/piper.json), [Kitten](light-tts-cpu-samples/kitten.json).
- [ASR consistency](light-tts-cpu-samples/content-check.json), [validation 48 WAV](light-tts-cpu-samples/validation.json).
- Harness: `scripts/benchmark-light-tts.py`; ASR: `scripts/check-light-tts-content.py`. Check WAV gồm mono PCM16, sample count/duration, RMS, timing và RTF hợp lệ; CPU-only từ metadata/runtime. Không dùng download/startup hoặc ASR time làm thời gian synthesis.

```sh
cd /home/giap/bench-light-tts
OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=3 runtime/bin/python \
  /mnt/e/idea/english-learning/scripts/benchmark-light-tts.py \
  --engine pocket7 --root /home/giap/bench-light-tts \
  --output /mnt/e/idea/english-learning/docs/research/light-tts-cpu-samples/pocket7.json
# Các engine còn lại: pocket18, piper, kitten; đổi tên output tương ứng.

OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=3 runtime/bin/python \
  /mnt/e/idea/english-learning/scripts/check-light-tts-content.py \
  --root /mnt/e/idea/english-learning/docs/research/light-tts-cpu-samples
```

Các lệnh ghi đè artifact cùng tên. Đã kiểm tra WAV/số đo và chạy ASR thực tế; không chạy full gate app vì không sửa runtime app. LLM/TTS/settings app, tài nguyên WSL và các thay đổi có sẵn trong working tree giữ nguyên; artifact mới chưa stage/commit. Server benchmark Pocket đã dừng.

Nguồn chính: [Pocket runtime/config](https://github.com/kyutai-labs/pocket-tts), [Piper API](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/API_PYTHON.md), [Piper voice](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/lessac/medium), [Kitten ONNX API](https://github.com/KittenML/KittenTTS/blob/main/docs/onnx-models.md), [Kitten Micro weights](https://huggingface.co/KittenML/kitten-tts-micro-0.8).
