"""ASR consistency check on the first repeat; not a naturalness/pronunciation score."""
import argparse
import json
import re
import subprocess
from pathlib import Path

import numpy as np


def words(text):
    numbers = {"3": "three", "30": "thirty", "4th": "fourth", "10": "ten"}
    return [numbers.get(w, w) for w in re.findall(r"[a-z]+(?:'[a-z]+)?|\d+(?:st|nd|rd|th)?", text.lower())]


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        next_row = [i]
        for j, y in enumerate(b, 1):
            next_row.append(min(row[j] + 1, next_row[-1] + 1, row[j-1] + (x != y)))
        row = next_row
    return row[-1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    a = parser.parse_args()
    from faster_whisper import WhisperModel
    assert distance(words("hello world"), words("hello word")) == 1
    assert words("3:30 on November 4th") == words("three thirty on November fourth")
    model = WhisperModel("base.en", device="cpu", compute_type="int8", cpu_threads=3, num_workers=1)
    output = {"asr": "faster-whisper base.en CPU int8", "beam_size": 5,
              "normalization": "lowercase; punctuation ignored; 3/30/4th/10 expanded", "models": []}
    for engine in ["pocket18", "pocket7", "piper", "kitten"]:
        benchmark = json.loads((a.root / (engine + ".json")).read_text())
        result = {"engine": engine, "samples": []}
        for r in benchmark["runs"]:
            if r["repeat"] != 0:
                continue
            # Use installed ffmpeg: PyAV 19 removed metadata_errors used by faster-whisper 1.2.1.
            pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(a.root / r["wav"]),
                "-ac", "1", "-ar", "16000", "-f", "f32le", "-"])
            segments, _ = model.transcribe(np.frombuffer(pcm, dtype="<f4"), language="en", beam_size=5,
                temperature=0, vad_filter=False, condition_on_previous_text=False)
            text = " ".join(s.text.strip() for s in segments)
            ref, hyp = words(r["text"]), words(text)
            errors = distance(ref, hyp)
            result["samples"].append({"case": r["case"], "wav": r["wav"], "reference": r["text"],
                "transcript": text, "edits": errors, "reference_words": len(ref), "wer": errors / len(ref)})
            print(engine, r["case"], text, flush=True)
        result["wer"] = sum(r["edits"] for r in result["samples"]) / sum(r["reference_words"] for r in result["samples"])
        output["models"].append(result)
        (a.root / "content-check.json").write_text(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
