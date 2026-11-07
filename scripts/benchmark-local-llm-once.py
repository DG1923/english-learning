"""One cold CPU inference per local quantized model; records wall time and peak RSS."""
import json
import subprocess
import threading
import time
from pathlib import Path

PROMPT = ("You are an English tutor. Lesson: ship /ɪ/ is short, sheep /iː/ is long. "
          "Explain the difference in two short sentences, then ask one practice question.")
MODELS = [
    ("Qwen2.5-0.5B Q4_K_M", ["llama", "cli", "-m", "/home/giap/.cache/huggingface/hub/models--Qwen--Qwen2.5-0.5B-Instruct-GGUF/snapshots/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf", "-p", PROMPT, "-n", "64", "-t", "3", "-c", "2048", "--temp", "0", "--seed", "42", "--perf", "--simple-io", "--no-display-prompt"]),
    ("LFM2.5-1.2B Instruct Q4_K_M", ["llama", "cli", "-m", "/home/giap/.cache/huggingface/hub/models--LiquidAI--LFM2.5-1.2B-Instruct-GGUF/snapshots/8ed288026e23958ad9dfa92d53ed773a8eee7125/LFM2.5-1.2B-Instruct-Q4_K_M.gguf", "-p", PROMPT, "-n", "64", "-t", "3", "-c", "2048", "--temp", "0", "--seed", "42", "--perf", "--simple-io", "--no-display-prompt"]),
    ("LFM3-1.7B mixed INT4 LiteRT", ["/home/giap/bench-litert/runtime/bin/litert-lm", "run", "/home/giap/.litert-lm/cache/huggingface/litert-community/LFM3-1.7B-LiteRT/LFM3-1.7B_mixed_int4_ekv2048.litertlm", "--backend", "cpu", "--cache", "disk", "--thinking", "false", "--max-num-tokens", "2048", "--prompt", PROMPT]),
]


def main():
    output = []
    for name, command in MODELS:
        start = time.perf_counter()
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        peak = 0
        while process.poll() is None:
            try:
                status = Path(f"/proc/{process.pid}/status").read_text()
                peak = max(peak, int(next(x.split()[1] for x in status.splitlines() if x.startswith("VmRSS:"))))
            except (OSError, StopIteration, ValueError):
                pass
            time.sleep(.05)
        text = process.stdout.read()
        elapsed = time.perf_counter() - start
        record = {"model": name, "exit_code": process.returncode, "cold_wall_s": round(elapsed, 3),
                  "peak_process_rss_mib_sampled": round(peak / 1024, 1), "output_tail": text[-5000:]}
        output.append(record)
        print(json.dumps({k: record[k] for k in ("model", "exit_code", "cold_wall_s", "peak_process_rss_mib_sampled")}), flush=True)
    Path("docs/research/edge-llm-results").mkdir(parents=True, exist_ok=True)
    Path("docs/research/edge-llm-results/cold-once.json").write_text(json.dumps(output, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
