# CosyVoice 0.5B quantized trên CPU Debian — 2026-11-04

Đợt thử tiếp theo: [4 TTS nhẹ trên cùng CPU Debian](light-tts-cpu-2026-11-04.md); các ứng viên đều đạt tiêu chí tốc độ trong bộ mẫu mới.

**Kết luận: chưa đạt real-time trong cấu hình/pipeline đã thử.** CosyVoice3 0.5B với speech LLM INT8 có RTF median **5,23**; Q4 **5,58**. Cần RTF ≤ 1 để sinh audio kịp tốc độ phát. Giữ nguyên model LLM và TTS của ứng dụng.

## Đã thử gì

- Model: **Fun-CosyVoice3-0.5B-2512**, bản RL speech LLM trong [export ONNX cộng đồng Masterx](https://huggingface.co/Masterx/Fun-CosyVoice3-0.5B-2512-ONNX), dựa trên [CosyVoice chính hãng](https://github.com/FunAudioLLM/CosyVoice). Đây là CosyVoice3, không phải CosyVoice2.
- Quantization chỉ ở **speech LLM + speech head**: dynamic INT8 và MatMulNBits Q4. Text embedding lưu FP16; flow encoder, DiT estimator và HiFT vocoder vẫn FP32 theo export. Không gọi toàn bộ pipeline là INT8/Q4.
- Host loop Python/NumPy dựa trên graph contract và [implementation WinSTT](https://github.com/dahshury/WinSTT/blob/main/src-tauri/src/winstt/tts/cosyvoice3.rs). Đây là harness thử nghiệm, không phải engine streaming chính thức của CosyVoice.
- Debian 13.5 / WSL2, **3 vCPU, RAM 3917 MiB (~3,83 GiB), swap 2048 MiB**, giữ nguyên tài nguyên. ONNX Runtime **1.31.0**, `CPUExecutionProvider`, 3 intra-op threads / 1 inter-op thread; NumPy **2.5.4**, tokenizers **0.23.3**, kaldi-native-fbank **1.22.3**, Python **3.13.5**.
- Không đổi backend dependencies. Runtime riêng tại `/home/giap/bench-cosyvoice/runtime`, kế thừa thư viện Python sẵn có của Debian; model ở `/home/giap/bench-cosyvoice/models`. Tải model có thể qua Windows để khắc phục bước tải chậm; **toàn bộ feature extraction và inference chạy trong Debian**.
- Cross-lingual với giọng mẫu `zh-female.wav` được export đóng gói từ asset upstream, cache reference features. Chuẩn bị reference lần đầu mất **3,38 giây**, loại khỏi warm timing.
- Flow: **10 Euler steps**, cosine schedule, CFG **0,7**. Sampling RAS top-p 0,8 / top-k 25 / window 10; RNG seed 42. Không hạ số bước flow để làm đẹp tốc độ.
- Ollama và LiveKit container chạy nhưng không tạo tải hội thoại; web/backend container dừng. Đây là phép đo TTS riêng, không phải round-trip mic → AI audio.

## Phương pháp và kết quả

Mỗi precision có một request warm-up, một prefix probe và **3 câu × 2 lần lặp = 6 lượt đầy đủ**. Tổng cộng 12 lượt đo đầy đủ, 2 warm-up và 2 probe. Chạy INT8 rồi Q4 tuần tự.

RTF = thời gian sinh / độ dài audio. Timing bắt đầu khi nhận text, gồm tokenize → speech LLM → flow → vocoder/iSTFT. Loại thời gian tải model, cache reference và ghi WAV. Pipeline batch chỉ có audio sau khi hoàn tất, nên thời gian ra audio đầu tiên bằng thời gian hoàn tất trong phép thử này.

| Speech LLM precision | Load graph s | Warm tổng median s | Warm tổng min–max s | RTF median | RTF min–max | Peak RSS process MiB |
|---|---:|---:|---:|---:|---:|---:|
| INT8 | 7,43 | 16,99 | 10,30–19,75 | **5,23** | 4,18–7,58 | 2749 |
| Q4 | 8,29 | 18,53 | 10,66–24,78 | **5,58** | 4,48–7,62 | 2874 |

Ví dụ theo câu — trung bình hai lần lặp:

| Text | INT8: audio / thời gian sinh | Q4: audio / thời gian sinh |
|---|---|---|
| Hello! How are you today? | 1,46 s / 10,76 s | 1,48 s / 11,07 s |
| Yesterday I went to the park. What did you do yesterday? | 3,26 s / 16,99 s | 3,92 s / 21,87 s |
| You can say, I would like to check in, please. Do you have a reservation? | 4,60 s / 19,72 s | 4,16 s / 18,93 s |

Sampling tạo độ dài audio khác nhau, nên không coi hai precision là cùng output để so tuyệt đối tốc độ/chất lượng. Peak RSS là resident memory cao nhất của từng process, không phải riêng weights; Q4 không có peak thấp hơn trong hai run này. Một snapshot giữa INT8 ghi swap 252 MiB; giữa Q4 ghi 174 MiB. Không giám sát liên tục nên không coi đây là peak swap.

## Vì sao chưa real-time

- Flow chiếm **80,5%** tổng thời gian INT8 và **85,7%** ở Q4, tính bằng tổng flow time / tổng synthesis time của sáu lượt.
- Ví dụ INT8 câu chào: speech LLM **0,98 s**, flow **8,70 s**, vocoder khoảng **0,62 s**, tổng **10,30 s** cho **1,36 s** audio. Chỉ giảm precision speech LLM chưa giải quyết phần nặng nhất.
- Prefix probe giới hạn **28 speech tokens (~1,12 s audio)**: INT8 cần **10,56 s**, Q4 **10,13 s**. Đây là render một prefix bị cắt, **không phải triển khai streaming có cache/chunk overlap**; không dùng nó làm số đo latency của engine streaming chính thức.

Kết quả đủ để loại cấu hình này khỏi việc thay TTS hội thoại hiện tại. Không suy thành mọi engine hoặc mọi cách quantize CosyVoice đều không thể real-time. Muốn thử tiếp, cần tập trung vào flow decoder/runtime và đo lại cả chất lượng audio, thay vì chỉ quantize speech LLM sâu hơn.

## Evidence và giới hạn

- [INT8 raw timing](cosyvoice-cpu-samples/int8.json), [Q4 raw timing](cosyvoice-cpu-samples/q4.json), [môi trường + revision + SHA256](cosyvoice-cpu-environment-2026-11-04.json).
- Đã đối chiếu SHA256 **13 file model/export** với metadata Hugging Face tại revision được ghi lại trước inference.
- Đã kiểm tra 12 WAV: mono, PCM16, 24 kHz, số sample khớp duration và waveform không im lặng; timing/RTF hợp lệ, CPU-only. [Mẫu INT8](cosyvoice-cpu-samples/cosyvoice-int8-0-1.wav), [mẫu Q4](cosyvoice-cpu-samples/cosyvoice-q4-0-1.wav).
- Chưa chấm WER, naturalness hoặc speaker similarity; waveform hợp lệ không đồng nghĩa lời nói chính xác/tự nhiên. Bộ mẫu nhỏ, không random hóa thứ tự precision; CPU WSL chia sẻ host và có swap, nên không kết luận Q4 luôn chậm hơn INT8.
- Không đổi model LLM, TTS adapter, settings app, vCPU hay RAM WSL. Không stage/commit; các thay đổi có sẵn trong working tree được giữ nguyên. Chỉ thêm harness/evidence/report TTS và ghi quyết định giữ LLM vào report trước.
- Không chạy full gate app vì không sửa runtime app. Kiểm tra của task là inference thực tế, SHA256, schema số đo và WAV; harness có assert bắt waveform rỗng/không hữu hạn.

## Chạy lại trong Debian

```sh
cd /home/giap/bench-cosyvoice
OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=3 runtime/bin/python \
  /mnt/e/idea/english-learning/scripts/benchmark-cosyvoice-onnx.py \
  --root /home/giap/bench-cosyvoice/models --variant int8 --repeat 2 \
  --output /mnt/e/idea/english-learning/docs/research/cosyvoice-cpu-samples/int8.json
# Đổi --variant q4 và tên output thành q4.json cho lượt Q4.
```

Các lệnh ghi đè kết quả cùng tên. Harness có `--prepare` để tải graph theo revision trong `sources.json`; weights không lưu trong Git. Khi dựng máy khác, cài các thư viện CPU ghi ở trên và ffmpeg; không cài CUDA packages.
