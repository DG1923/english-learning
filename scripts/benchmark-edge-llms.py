"""Compare two downloaded GGUF tutor models through a local llama.cpp server."""
import json
import statistics
import time
import urllib.request
from pathlib import Path

URL = "http://127.0.0.1:18081/v1/chat/completions"
DOC = ("For ship /ɪ/ the vowel is short, as in sit. Sheep /iː/ has a longer vowel, as in seat. "
       "To practice, alternate ship, sheep, sit, seat; keep /ɪ/ relaxed and short.")
CASES = [
    ("ship sheep", "How do I pronounce ship and sheep?", "ship sheep"),
    ("grammar", "Yesterday I go to the park. Correct my sentence and explain briefly.", "yesterday"),
    ("topic", "Let's talk about travel. I want to visit London. Ask me one question.", "london"),
    ("retrieval", "What is the difference between ship and sheep? Give one practice tip.", "short"),
]


def run(messages):
    body = json.dumps({"messages": messages, "stream": True, "temperature": 0,
                       "max_tokens": 64, "seed": 42}).encode()
    req = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    start, first, content = time.perf_counter(), None, []
    with urllib.request.urlopen(req, timeout=120) as response:
        for line in response:
            line = line.decode().strip()
            if not line.startswith("data: ") or line == "data: [DONE]":
                continue
            event = json.loads(line[6:])
            part = event["choices"][0].get("delta", {}).get("content", "") or ""
            if part:
                first = first or time.perf_counter()
                content.append(part)
    end = time.perf_counter()
    return {"ttft_s": (first or end) - start, "total_s": end - start,
            "reply": "".join(content), "words": len("".join(content).split())}


def main():
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--output", required=True)
    args = p.parse_args()
    results = []
    run([{"role": "user", "content": "Say hello briefly."}])
    for repeat in range(3):
        for name, query, instruction in CASES:
            messages = [
                {"role": "system", "content": "You are a concise English conversation and pronunciation tutor. Use the supplied lesson when relevant; correct grammar while keeping the learner's meaning. Ask at most one follow-up question."},
                {"role": "user", "content": f"Retrieved lesson:\n{DOC}\n\nTopic: travel and English pronunciation. Learner: {query}"},
            ]
            r = run(messages)
            r.update(case=name, repeat=repeat)
            results.append(r)
    data = {"model": args.model, "context": "2048", "threads": 3,
            "prompt_kind": "fixed short retrieved lesson + tutor prompt", "runs": results,
            "median_ttft_s": statistics.median(x["ttft_s"] for x in results),
            "median_total_s": statistics.median(x["total_s"] for x in results),
            "median_words": statistics.median(x["words"] for x in results)}
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: data[k] for k in ("model", "median_ttft_s", "median_total_s", "median_words")}))


if __name__ == "__main__":
    main()
