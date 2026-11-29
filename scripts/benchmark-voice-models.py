"""Local Ollama comparison; writes raw evidence, leaves app settings unchanged."""
import json
import argparse
import platform
import statistics
import time
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:11434/api/"
MODELS = ["qwen2.5:0.5b", "smollm2:360m-instruct-q4_K_M", "gemma3:270m",
          "qwen2.5:0.5b-instruct-q3_K_M"]
CASES = [
    ("hotel", "check in", "I arrived at my hotel. What should I say?"),
    ("food", "I'd like", "I want to order a vegetarian dinner. Help me say it politely."),
    ("grammar", "yesterday", "Yesterday I go to the park. Please correct my sentence."),
    ("work", "look forward to", "I have an interview tomorrow and I am nervous."),
    ("meaning", "give up", "What does give up mean? Give me a simple example."),
    ("travel", "get around", "I am visiting London without a car. How can I travel there?"),
]


def request(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    return urllib.request.urlopen(urllib.request.Request(
        BASE + path, data=data, headers={"Content-Type": "application/json"}
    ), timeout=90)


def chat(model, messages):
    start = time.perf_counter()
    first = None
    chunks = []
    with request("chat", {"model": model, "messages": messages, "stream": True,
                          "keep_alive": "5m", "options": {
                              "temperature": 0, "seed": 42, "num_predict": 80,
                              "num_ctx": 2048}}) as response:
        for line in response:
            event = json.loads(line)
            content = event.get("message", {}).get("content", "")
            if content:
                if first is None:
                    first = time.perf_counter() - start
                chunks.append(content)
            if event.get("done"):
                duration = event.get("eval_duration", 0) / 1e9
                return {"reply": "".join(chunks), "ttft_s": first,
                        "total_s": time.perf_counter() - start,
                        "load_s": event.get("load_duration", 0) / 1e9,
                        "tokens_s": event.get("eval_count", 0) / duration if duration else 0,
                        "done_reason": event.get("done_reason")}
    raise RuntimeError("Missing final Ollama event")


def main():
    global BASE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=BASE)
    parser.add_argument("--output", default="docs/research/voice-model-benchmark-2026-11-04.json")
    parser.add_argument("--models", nargs="+", default=MODELS)
    args = parser.parse_args()
    BASE = args.base.rstrip("/") + "/"
    with request("tags") as response:
        tags = {m["name"]: m for m in json.load(response)["models"]}
    report = {"date": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "host": platform.platform(), "endpoint": BASE, "models": []}
    output = Path(args.output)
    for model in args.models:
        with request("generate", {"model": model, "keep_alive": 0}) as response:
            response.read()
        cold = chat(model, [{"role": "user", "content": "Say hello."}])
        with request("ps") as response:
            loaded = json.load(response)["models"]
        result = {"model": model, "size_bytes": tags[model]["size"],
                  "digest": tags[model]["digest"],
                  "details": tags[model]["details"], "cold": cold,
                  "loaded": loaded, "runs": []}
        for repeat in range(2):
            for name, phrase, text in CASES:
                # Same tutor prompt as ApplicationVoice.handle_turn.
                system = ("You are an English conversation tutor. Reply in 1-2 short sentences, "
                          "then ask one follow-up question. Target phrases to use: " + phrase + ".")
                run = chat(model, [{"role": "system", "content": system},
                                   {"role": "user", "content": text}])
                run.update(case=name, repeat=repeat, phrase=phrase, input=text)
                run["has_question"] = "?" in run["reply"]
                run["has_phrase"] = phrase.lower() in run["reply"].lower()
                run["words"] = len(run["reply"].split())
                result["runs"].append(run)
        report["models"].append(result)
        output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        runs = result["runs"]
        print(json.dumps({"model": model, "median_ttft": statistics.median(r["ttft_s"] for r in runs),
                          "median_total": statistics.median(r["total_s"] for r in runs),
                          "questions": sum(r["has_question"] for r in runs),
                          "phrases": sum(r["has_phrase"] for r in runs)}, ensure_ascii=False), flush=True)
        with request("generate", {"model": model, "keep_alive": 0}) as response:
            response.read()


if __name__ == "__main__":
    main()
