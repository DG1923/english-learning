"""Measure real CPU TTS APIs in Debian; keep application configuration unchanged."""
import argparse
import importlib.metadata
import json
import os
import platform
import resource
import struct
import subprocess
import time
import urllib.parse
import urllib.request
import wave
from pathlib import Path

import numpy as np

TEXTS = [
    "Hello! How are you today?",
    "Yesterday I went to the park. What did you do yesterday?",
    "You can say, I would like to check in, please. Do you have a reservation?",
    "Your appointment is at three thirty on November fourth. Please arrive ten minutes early.",
    "Think about the difference between ship and sheep. Which word has the longer vowel?",
    "Learning English takes practice. Try speaking a little every day, listen carefully, and ask questions when you do not understand. What would you like to practice next?",
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", choices=["pocket18", "pocket7", "piper", "kitten"], required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    a = parser.parse_args()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    server = None
    start = time.perf_counter()
    metadata = {}
    try:
        if a.engine.startswith("pocket"):
            language = "english_18m_2026-10" if a.engine == "pocket18" else "english_7m_2026-10"
            binary = a.root / "pocket-tts-3.3.0-x86_64-unknown-linux-gnu/pocket-tts"
            log_path = a.root / (a.engine + "-server.log")
            with log_path.open("w") as log:
                server = subprocess.Popen([str(binary), "serve", "--host", "127.0.0.1",
                    "--port", "18765", "--language", language],
                    stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "RAYON_NUM_THREADS": "3"})
            while True:
                if server.poll() is not None:
                    raise RuntimeError(log_path.read_text()[-4000:])
                try:
                    with urllib.request.urlopen("http://127.0.0.1:18765/health", timeout=1):
                        break
                except OSError:
                    if time.perf_counter() - start > 180:
                        raise TimeoutError(log_path.read_text()[-4000:])
                    time.sleep(.2)
            metadata = {"language": language, "runtime": subprocess.check_output([str(binary), "--version"], text=True).strip(),
                        "voice": "language default (alba)", "quantized": False, "thread_control": "RAYON_NUM_THREADS=3",
                        "streaming": "native streaming HTTP WAV; excludes 44-byte header"}

            def chunks(text):
                data = urllib.parse.urlencode({"text": text}).encode()
                with urllib.request.urlopen("http://127.0.0.1:18765/tts", data=data, timeout=120) as response:
                    header = response.read(44)
                    assert header[:4] == b"RIFF" and header[8:16] == b"WAVEfmt " and header[36:40] == b"data"
                    assert struct.unpack_from("<HH", header, 20) == (1, 1)
                    rate = struct.unpack_from("<I", header, 24)[0]
                    assert struct.unpack_from("<H", header, 34)[0] == 16
                    pending = b""
                    while block := response.read1(16384):
                        pcm = pending + block
                        end = len(pcm) // 2 * 2
                        pending = pcm[end:]
                        if end:
                            yield rate, np.frombuffer(pcm[:end], dtype="<i2").astype(np.float32) / 32768
                    assert not pending, "Truncated PCM sample"
        else:
            import onnxruntime as ort
            opt = ort.SessionOptions()
            opt.intra_op_num_threads = 3
            opt.inter_op_num_threads = 1
            if a.engine == "piper":
                from piper import PiperVoice
                path = a.root / "piper/en_US-lessac-medium.onnx"
                voice = PiperVoice.load(path)
                voice.session = ort.InferenceSession(str(path), opt, providers=["CPUExecutionProvider"])
                metadata = {"voice": "en_US-lessac-medium", "runtime": "piper-tts " + importlib.metadata.version("piper-tts"),
                            "providers": voice.session.get_providers(), "streaming": "Piper sentence chunks"}

                def chunks(text):
                    for chunk in voice.synthesize(text):
                        yield chunk.sample_rate, chunk.audio_float_array
            else:
                from kittenml import KittenTTSOnnx
                model = KittenTTSOnnx(str(a.root / "kitten"), backend="cpu")
                model.model.session = ort.InferenceSession(model.model.model_path, opt, providers=["CPUExecutionProvider"])
                metadata = {"voice": "Jasper", "runtime": "kittenml " + importlib.metadata.version("kittenml"),
                            "model": "KittenML/kitten-tts-micro-0.8", "providers": model.model.session.get_providers(),
                            "streaming": "official generate_stream text chunks; not frame-by-frame", "clean_text": True}

                def chunks(text):
                    for chunk in model.generate_stream(text, voice="Jasper", clean_text=True):
                        yield 24000, np.asarray(chunk).reshape(-1)
            metadata.update(onnxruntime=ort.__version__, intra_threads=3, inter_threads=1)
        report = {"engine": a.engine, "date": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                  "host": platform.platform(), "startup_s": time.perf_counter() - start,
                  "metadata": metadata, "runs": []}

        def measure(text):
            started = time.perf_counter()
            audio, arrivals, first, duration, max_deficit = [], [], None, 0.0, 0.0
            for rate, chunk in chunks(text):
                now = time.perf_counter() - started
                if not len(chunk):
                    continue
                assert np.isfinite(chunk).all()
                if first is None:
                    first = now
                max_deficit = max(max_deficit, now - first - duration)
                audio.append(chunk)
                arrivals.append({"at_s": now, "audio_s": len(chunk) / rate})
                duration += len(chunk) / rate
            elapsed = time.perf_counter() - started
            assert audio and duration > 0
            result = np.concatenate(audio)
            assert np.max(np.abs(result)) > .0001
            return result, rate, {"text": text, "first_audio_s": first, "total_s": elapsed,
                "audio_s": duration, "rtf": elapsed / duration, "chunks": arrivals,
                "max_buffer_deficit_s": max_deficit, "sample_rate": rate,
                "rms": float(np.sqrt(np.mean(result.astype(np.float64)**2)))}

        _, _, report["warmup"] = measure(TEXTS[0])
        for repeat in range(2):
            for case, text in enumerate(TEXTS):
                audio, rate, result = measure(text)
                wav_path = a.output.parent / f"{a.engine}-{repeat}-{case}.wav"
                with wave.open(str(wav_path), "wb") as wav:
                    wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
                    wav.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
                result.update(case=case, repeat=repeat, wav=wav_path.name)
                report["runs"].append(result)
                if server:
                    status = Path(f"/proc/{server.pid}/status").read_text()
                    report["tts_peak_rss_mib"] = int(next(line for line in status.splitlines() if line.startswith("VmHWM:")).split()[1]) / 1024
                else:
                    report["tts_peak_rss_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
                a.output.write_text(json.dumps(report, indent=2))
                print(json.dumps({k: result[k] for k in ["case", "repeat", "first_audio_s", "total_s", "audio_s", "rtf"]}), flush=True)
    finally:
        if server:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


if __name__ == "__main__":
    main()
