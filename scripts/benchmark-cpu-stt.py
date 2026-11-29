"""CPU STT screening, <=100M parameters. No application settings are changed."""
import argparse
import hashlib
import io
import json
import platform
import resource
import runpy
import time
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 16000
PARAMETERS = {"moonshine": 34_000_000, "zipformer": 66_110_931,
              "whisper-tiny": 39_000_000, "whisper-base": 74_000_000}


def prepare(root):
    import pyarrow.parquet as pq
    candidates = {}
    parquet = root / "test-clean.parquet"
    for batch in pq.ParquetFile(parquet).iter_batches(batch_size=64, columns=["audio", "text", "speaker_id", "id"]):
        for row in batch.to_pylist():
            speaker = str(row["speaker_id"])
            if speaker in candidates:
                continue
            info = sf.info(io.BytesIO(row["audio"]["bytes"]))
            if 4 <= info.duration <= 10:
                candidates[speaker] = row
    rng = np.random.default_rng(20261104)
    speakers = sorted(candidates)
    chosen = rng.choice(speakers, size=20, replace=False)
    corpus = root / "corpus"
    corpus.mkdir(exist_ok=True)
    rows = []
    for speaker in chosen:
        row = candidates[speaker]
        audio, rate = sf.read(io.BytesIO(row["audio"]["bytes"]), dtype="float32")
        assert rate == SR and audio.ndim == 1
        noisy = audio + rng.standard_normal(len(audio)).astype(np.float32) * np.sqrt(np.mean(audio**2)) / 10**(15/20)
        for condition, values in [("clean", audio), ("noise15", noisy)]:
            path = corpus / f"{row['id']}-{condition}.wav"
            sf.write(path, values, SR, subtype="PCM_16")
            rows.append({"id": row["id"], "speaker": speaker, "condition": condition,
                "text": row["text"], "wav": str(path), "audio_s": len(audio)/SR,
                "sha256": hashlib.file_digest(path.open("rb"), "sha256").hexdigest()})
    report = {"dataset": "openslr/librispeech_asr clean/test", "seed": 20261104,
        "selection": "first 4-10 second clip per speaker; random 20 distinct speakers",
        "parquet_sha256": hashlib.file_digest(parquet.open("rb"), "sha256").hexdigest(),
        "noise": "Gaussian white noise, 15dB SNR using whole-clip RMS; deterministic shared files", "samples": rows}
    (root / "corpus.json").write_text(json.dumps(report, indent=2))
    print(f"Prepared {len(rows)} clips, {len(chosen)} speakers", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", choices=["prepare", *PARAMETERS], required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    a = parser.parse_args()
    if a.engine == "prepare":
        prepare(a.root)
        return
    assert PARAMETERS[a.engine] <= 100_000_000
    scoring = runpy.run_path(str(Path(__file__).with_name("check-light-tts-content.py")))
    words, distance = scoring["words"], scoring["distance"]
    corpus = json.loads((a.root / "corpus.json").read_text())
    samples = [(r, sf.read(r["wav"], dtype="float32")[0]) for r in corpus["samples"]]
    started = time.perf_counter()
    metadata = {}
    if a.engine == "moonshine":
        from moonshine_voice import Transcriber, ModelArch
        path = a.root / "moonshine/download.moonshine.ai/model/tiny-streaming-en/quantized_26_08_21"
        model = Transcriber(path, ModelArch.TINY_STREAMING, update_interval=.2, options={"ort_providers": "CPU"})
        metadata = {"path": str(path), "precision": "SDK quantized_26_08_21", "threads": "native SDK default; 3 vCPU process budget", "provider": "CPU"}

        def decode(audio):
            transcript = model.transcribe_without_streaming(audio.tolist(), SR)
            return " ".join(line.text for line in transcript.lines).strip()
    elif a.engine == "zipformer":
        import sherpa_onnx
        path = a.root / "zipformer"
        model = sherpa_onnx.OnlineRecognizer.from_transducer(
            tokens=str(path/"tokens.txt"), encoder=str(path/"encoder-epoch-99-avg-1-chunk-16-left-128.int8.onnx"),
            decoder=str(path/"decoder-epoch-99-avg-1-chunk-16-left-128.onnx"),
            joiner=str(path/"joiner-epoch-99-avg-1-chunk-16-left-128.int8.onnx"),
            num_threads=3, sample_rate=SR, provider="cpu", decoding_method="greedy_search",
            enable_endpoint_detection=True, rule2_min_trailing_silence=.7)
        metadata = {"precision": "INT8 encoder/joiner, FP32 decoder", "threads": 3,
            "provider": "CPU", "decoding": "greedy_search", "tail_pad_s": .5, "endpoint_rule2_s": .7}

        def decode(audio):
            stream = model.create_stream()
            stream.accept_waveform(SR, np.concatenate([audio, np.zeros(SR//2,dtype=np.float32)]))
            stream.input_finished()
            while model.is_ready(stream):
                model.decode_stream(stream)
            return model.get_result(stream).strip()
    else:
        from faster_whisper import WhisperModel
        size = "tiny.en" if a.engine == "whisper-tiny" else "base.en"
        model = WhisperModel(size, device="cpu", compute_type="int8", cpu_threads=3, num_workers=1)
        metadata = {"model": size, "precision": "INT8", "threads": 3, "provider": "CPU",
            "beam_size": 5, "vad_filter": True, "condition_on_previous_text": False}

        def decode(audio):
            segments, _ = model.transcribe(audio, language="en", beam_size=5, temperature=0,
                vad_filter=True, condition_on_previous_text=False)
            return " ".join(s.text.strip() for s in segments)
    report = {"engine": a.engine, "parameters": PARAMETERS[a.engine], "host": platform.platform(),
        "load_s": time.perf_counter()-started, "metadata": metadata, "runs": []}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    decode(samples[0][1])  # Warm models and optional VAD before timing.
    for ref, audio in samples:
        start = time.perf_counter()
        text = decode(audio)
        elapsed = time.perf_counter()-start
        expected, actual = words(ref["text"]), words(text)
        report["runs"].append({**ref, "transcript": text, "elapsed_s": elapsed,
            "rtf": elapsed/ref["audio_s"], "edits": distance(expected,actual), "words": len(expected)})
        a.output.write_text(json.dumps(report,indent=2))
        print(a.engine,ref["id"],ref["condition"],f"{elapsed:.3f}s",text,flush=True)
    rng = np.random.default_rng(42)
    report["silence_checks"] = []
    for name, audio in [("silence",np.zeros(10*SR,dtype=np.float32)),
                        ("noise_only",rng.normal(0,.005,10*SR).astype(np.float32))]:
        start = time.perf_counter()
        text = decode(audio)
        report["silence_checks"].append({"name":name,"transcript":text,"elapsed_s":time.perf_counter()-start})
    if a.engine in {"moonshine","zipformer"}:
        # Pace 20ms chunks at real-time rate. Keep this separate from bulk RTF.
        audio = samples[0][1]
        probe = {"id":samples[0][0]["id"],"audio_s":len(audio)/SR,"chunk_s":.02,"events":[]}
        if a.engine == "moonshine":
            stream = model.create_stream(update_interval=.2)
            def listener(event):
                line = getattr(event,"line",None)
                if line is not None and line.text:
                    probe["events"].append({"at_s":time.perf_counter()-clock,"kind":type(event).__name__,"text":line.text})
            stream.add_listener(listener)
            stream.start()
        else:
            stream = model.create_stream()
        clock = time.perf_counter()
        padded = np.concatenate([audio,np.zeros(int(1.5*SR),dtype=np.float32)])
        last_text = ""
        for begin in range(0,len(padded),320):
            end = min(begin+320,len(padded))
            time.sleep(max(0,clock+end/SR-time.perf_counter()))
            chunk = padded[begin:end]
            if a.engine == "moonshine":
                stream.add_audio(chunk.tolist(),SR)
            else:
                stream.accept_waveform(SR,chunk)
                while model.is_ready(stream):
                    model.decode_stream(stream)
                text = model.get_result(stream).strip()
                if text and text != last_text:
                    probe["events"].append({"at_s":time.perf_counter()-clock,"kind":"partial","text":text})
                    last_text = text
                if model.is_endpoint(stream) and "first_endpoint_s" not in probe:
                    probe["first_endpoint_s"] = time.perf_counter()-clock
        if a.engine == "moonshine":
            final = stream.stop()
            probe["final_text"] = " ".join(line.text for line in final.lines) if final else ""
            stream.close()
        else:
            stream.input_finished()
            while model.is_ready(stream):
                model.decode_stream(stream)
            probe["final_text"] = model.get_result(stream)
        probe["wall_s"] = time.perf_counter()-clock
        report["stream_probe"] = probe
    report["peak_rss_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    a.output.write_text(json.dumps(report,indent=2))
    print("DONE",a.engine,report["peak_rss_mib"],flush=True)


if __name__ == "__main__":
    main()
