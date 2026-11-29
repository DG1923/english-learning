"""Isolated CPU CosyVoice3 ONNX experiment; never changes app configuration.

Graph contracts: https://huggingface.co/Masterx/Fun-CosyVoice3-0.5B-2512-ONNX
Host loop follows https://github.com/dahshury/WinSTT/blob/main/src-tauri/src/winstt/tts/cosyvoice3.rs
Dependencies: numpy onnxruntime tokenizers kaldi-native-fbank; ffmpeg on PATH.
"""
import argparse
import gc
import json
import platform
import resource
import subprocess
import time
import urllib.request
import wave
from pathlib import Path

EXPORT = "Masterx/Fun-CosyVoice3-0.5B-2512-ONNX"
UPSTREAM = "FunAudioLLM/Fun-CosyVoice3-0.5B-2512"
TEXTS = ["Hello! How are you today?",
         "Yesterday I went to the park. What did you do yesterday?",
         "You can say, I would like to check in, please. Do you have a reservation?"]


def download(root):
    manifest = root / "sources.json"
    sources = json.loads(manifest.read_text()) if manifest.exists() else {}
    for repo, files in [(EXPORT, ["tokenizer.json", "text_embedding_fp16.onnx",
            "speech_embedding.onnx", "llm_int8.onnx", "llm_int8.onnx.data",
            "llm_q4.onnx", "llm_q4.onnx.data", "flow_encoder.onnx", "hift.onnx",
            "voices/zh-female.wav"]), (UPSTREAM, ["campplus.onnx",
            "speech_tokenizer_v3.onnx", "flow.decoder.estimator.fp32.onnx"])]:
        revision = sources.get(repo)
        if revision is None:
            with urllib.request.urlopen("https://huggingface.co/api/models/" + repo, timeout=60) as r:
                revision = json.load(r)["sha"]
        sources[repo] = revision
        manifest.write_text(json.dumps(sources, indent=2))
        for name in files:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                print("download", name, flush=True)
                temp = target.with_suffix(target.suffix + ".part")
                with urllib.request.urlopen(f"https://huggingface.co/{repo}/resolve/{revision}/{name}", timeout=120) as src, temp.open("wb") as dst:
                    import shutil
                    shutil.copyfileobj(src, dst)
                    expected = src.headers.get("Content-Length")
                if expected:
                    assert temp.stat().st_size == int(expected), f"Incomplete download: {name}"
                temp.rename(target)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--root", type=Path, required=True)
    args.add_argument("--prepare", action="store_true")
    args.add_argument("--reference-only", action="store_true")
    args.add_argument("--variant", choices=["int8", "q4"], default="int8")
    args.add_argument("--threads", type=int, default=3)
    args.add_argument("--output", type=Path)
    args.add_argument("--repeat", type=int, default=2)
    a = args.parse_args()
    a.root.mkdir(parents=True, exist_ok=True)
    if a.prepare:
        download(a.root)
        return
    import numpy as np
    import onnxruntime as ort
    import kaldi_native_fbank as knf
    from tokenizers import Tokenizer

    def session(name):
        opt = ort.SessionOptions()
        opt.intra_op_num_threads = a.threads
        opt.inter_op_num_threads = 1
        opt.enable_cpu_mem_arena = False
        return ort.InferenceSession(str(a.root / name), opt, providers=["CPUExecutionProvider"])

    def melbank(sr, nfft, bins):
        def to_mel(hz):
            return hz / (200 / 3) if hz < 1000 else 15 + np.log(hz / 1000) / (np.log(6.4) / 27)
        mels = np.linspace(0, to_mel(sr / 2), bins + 2)
        hz = np.where(mels < 15, mels * (200 / 3), 1000 * np.exp((mels - 15) * (np.log(6.4) / 27)))
        ramps = hz[:, None] - np.fft.rfftfreq(nfft, 1 / sr)[None, :]
        fd = np.diff(hz)
        bank = np.maximum(0, np.minimum(-ramps[:-2] / fd[:-1, None], ramps[2:] / fd[1:, None]))
        return (bank * (2 / (hz[2:] - hz[:-2]))[:, None]).astype(np.float32)

    def spectrum(audio, nfft, hop, pad):
        frames = np.lib.stride_tricks.sliding_window_view(np.pad(audio, (pad, pad), mode="reflect"), nfft)[::hop]
        window = np.hanning(nfft + 1)[:-1].astype(np.float32)
        return np.abs(np.fft.rfft(frames * window, axis=1)).T.astype(np.float32)

    # Extract once, persist features so reference encoding is outside warm TTS time.
    feature_path = a.root / "reference.npz"
    prep_start = time.perf_counter()
    if not feature_path.exists():
        print("extracting bundled reference features", flush=True)
        def reference(rate):
            raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i",
                str(a.root / "voices/zh-female.wav"), "-ac", "1", "-ar", str(rate),
                "-f", "f32le", "-"])
            return np.frombuffer(raw, dtype="<f4")
        audio24, audio16 = reference(24000), reference(16000)
        power = spectrum(audio16, 400, 160, 200)[:, :-1] ** 2
        logmel = np.log10(np.maximum(melbank(16000, 400, 128) @ power, 1e-10))
        logmel = ((np.maximum(logmel, logmel.max() - 8) + 4) / 4).astype(np.float32)
        s = session("speech_tokenizer_v3.onnx")
        names = [i.name for i in s.get_inputs()]
        tokens = s.run(None, {names[0]: logmel[None], names[1]: np.array([logmel.shape[1]], dtype=np.int32)})[0].reshape(-1).astype(np.int64)
        del s
        gc.collect()
        opts = knf.FbankOptions()
        opts.frame_opts.dither = 0
        opts.frame_opts.snip_edges = True
        opts.mel_opts.num_bins = 80
        opts.mel_opts.high_freq = 0
        fb = knf.OnlineFbank(opts)
        fb.accept_waveform(16000, audio16.tolist())
        feats = np.array([fb.get_frame(i) for i in range(fb.num_frames_ready)], dtype=np.float32)
        feats -= feats.mean(axis=0, keepdims=True)
        s = session("campplus.onnx")
        embedding = s.run(None, {s.get_inputs()[0].name: feats[None]})[0]
        del s
        mel = np.log(np.maximum(melbank(24000, 1920, 80) @ spectrum(audio24, 1920, 480, 720), 1e-5))
        n = min(len(tokens), mel.shape[1] // 2)
        np.savez(feature_path, tokens=tokens[:n], mel=mel[:, :2*n], embedding=embedding)
    features = np.load(feature_path)
    ptokens, pmel, embedding = (features[k] for k in ["tokens", "mel", "embedding"])
    prep_s = time.perf_counter() - prep_start
    if a.reference_only:
        print(f"Reference features ready in {prep_s:.3f}s", flush=True)
        return
    load_start = time.perf_counter()
    print("loading synthesis graphs", flush=True)
    text_embed, speech_embed, llm, encoder, estimator, hift = [session(n) for n in [
        "text_embedding_fp16.onnx", "speech_embedding.onnx", f"llm_{a.variant}.onnx",
        "flow_encoder.onnx", "flow.decoder.estimator.fp32.onnx", "hift.onnx"]]
    tokenizer = Tokenizer.from_file(str(a.root / "tokenizer.json"))
    report = {"host": platform.platform(), "variant": a.variant, "threads": a.threads,
              "onnxruntime": ort.__version__, "providers": llm.get_providers(),
              "mode": "cross_lingual; bundled upstream zh-female reference",
              "flow": "fp32, 10 Euler steps, CFG 0.7", "reference_prep_s": prep_s,
              "load_s": time.perf_counter() - load_start, "runs": []}
    report["sources"] = json.loads((a.root / "sources.json").read_text())
    rng = np.random.default_rng(42)

    def embed(s, ids):
        return s.run(None, {"input_ids": np.array([ids], dtype=np.int64)})[0]

    def synthesize(text, token_cap=None):
        start = time.perf_counter()
        ids = tokenizer.encode("You are a helpful assistant.<|endofprompt|>" + text, add_special_tokens=False).ids
        length = len(tokenizer.encode(text, add_special_tokens=False).ids)
        inp = np.concatenate([embed(speech_embed, [6561]), embed(text_embed, ids), embed(speech_embed, [6563])], axis=1)
        kv = {i.name: np.zeros((1, 2, 0, 64), dtype=np.float32) for i in llm.get_inputs()[3:]}
        decoded, kept, silent_run, total = [], [], 0, 0
        for step in range(min(length * 20, token_cap or length * 20)):
            size = inp.shape[1]
            out = llm.run(None, {"inputs_embeds": inp, "attention_mask": np.ones((1,total+size),dtype=np.int64),
                "position_ids": np.arange(total,total+size,dtype=np.int64)[None], **kv})
            total += size
            kv = {k: v for k, v in zip(kv, out[1:])}
            scores = out[0].reshape(-1).astype(np.float64)
            if step < length * 2:
                scores[6561:] = -np.inf
            indices = np.argsort(scores)[::-1][:25]
            probs = np.exp(scores[indices] - scores[indices[0]])
            full_probs = np.exp(scores - np.max(scores))
            full_probs /= full_probs.sum()
            cutoff = min(25, np.searchsorted(np.cumsum(full_probs[indices]), .8) + 1)
            indices, probs = indices[:cutoff], probs[:cutoff]
            probs /= probs.sum()
            token = int(rng.choice(indices, p=probs))
            if decoded[-10:].count(token) >= 1:
                scores[token] = -np.inf
                full = np.exp(scores - np.max(scores))
                full /= full.sum()
                token = int(rng.choice(len(full), p=full))
            if token >= 6561:
                break
            decoded.append(token)
            silent_run = silent_run + 1 if token in {1,2,28,29,55,248,494,2241,2242,2322,2323} else 0
            if silent_run <= 5:
                kept.append(token)
            inp = embed(speech_embed, [token])
        token_s = time.perf_counter() - start
        print(f"speech tokens: {len(kept)} in {token_s:.3f}s", flush=True)
        assert kept, "No speech tokens generated"
        all_tokens = np.concatenate([ptokens, kept]).astype(np.int64)[None]
        mu, spks = encoder.run(None, {"token": all_tokens, "embedding": embedding})
        frames = mu.shape[-1]
        cond = np.zeros_like(mu)
        cond[:, :, :pmel.shape[-1]] = pmel
        x = rng.standard_normal(mu.shape).astype(np.float32)
        times = (1 - np.cos(np.linspace(0, 1, 11) * np.pi / 2)).astype(np.float32)
        flow_start = time.perf_counter()
        for i in range(10):
            v = estimator.run(None, {"x": np.concatenate([x,x]), "mask": np.ones((2,1,frames),dtype=np.float32),
                "mu": np.concatenate([mu,np.zeros_like(mu)]), "t": np.array([times[i]]*2,dtype=np.float32),
                "spks": np.concatenate([spks,np.zeros_like(spks)]), "cond": np.concatenate([cond,np.zeros_like(cond)])})[0]
            x += (times[i+1]-times[i]) * (1.7*v[:1]-.7*v[1:])
        flow_s = time.perf_counter() - flow_start
        speech_feat = x[:, :, pmel.shape[-1]:]
        voc_start = time.perf_counter()
        mag, phase = hift.run(None, {"speech_feat": speech_feat,
            "noise": rng.random((1,480*speech_feat.shape[-1],9),dtype=np.float32)})
        spec = np.minimum(mag.reshape(9,-1),100) * np.exp(1j*phase.reshape(9,-1))
        # Torch-compatible center=True iSTFT with periodic Hann and overlap normalization.
        blocks = np.fft.irfft(spec, n=16, axis=0).T
        window = np.hanning(17)[:-1]
        audio = np.zeros((len(blocks)-1)*4+16)
        norm = np.zeros_like(audio)
        for i, block in enumerate(blocks):
            audio[i*4:i*4+16] += block * window
            norm[i*4:i*4+16] += window**2
        audio = np.clip((audio / np.maximum(norm,1e-8))[8:-8], -.99, .99)
        elapsed = time.perf_counter() - start
        assert np.isfinite(audio).all() and len(audio)>0 and np.max(np.abs(audio))>1e-4
        return audio, {"text":text, "speech_tokens":len(kept), "token_s":token_s,
            "flow_s":flow_s, "vocoder_s":time.perf_counter()-voc_start,
            "total_s":elapsed, "audio_s":len(audio)/24000, "rtf":elapsed/(len(audio)/24000),
            "first_audio_s":elapsed, "streaming":False}

    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2))
    # One unscored inference warms the graphs before the measured cases.
    _, report["warmup"] = synthesize(TEXTS[0])
    # A prefix probe is a lower-cost approximation, not a streaming implementation.
    _, report["prefix_probe"] = synthesize(TEXTS[1], token_cap=28)
    report["prefix_probe"]["note"] = "At most 28 speech tokens (~1.12s); forced prefix, not full streaming."
    for repeat in range(a.repeat):
        for index, text in enumerate(TEXTS):
            audio, result = synthesize(text)
            result.update(repeat=repeat, case=index)
            wav = a.output.parent / f"cosyvoice-{a.variant}-{repeat}-{index}.wav"
            with wave.open(str(wav), "wb") as output:
                output.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
                output.writeframes((audio * 32767).astype("<i2").tobytes())
            result["wav"] = wav.name
            report["runs"].append(result)
            report["peak_rss_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
            a.output.write_text(json.dumps(report,indent=2))
            print(json.dumps(result),flush=True)


if __name__ == "__main__":
    main()
