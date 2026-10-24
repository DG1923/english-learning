"""ML1 throwaway benchmark: LLM latency growth over a long session, X-Ray JSON validity, recast sample.

Stdlib only. Run on the mock VPS (WSL Debian), not the Windows host (spec section 12.1).

    LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=llama3.2 \
        python3 apps/backend/scripts/ml1_llm.py --llm-pid <pid of LLM server>

Pass/fail thresholds follow docs/superpowers/specs/2026-10-17-voice-agent-mvp-architecture-design.md section 12.1.
Recast quality is graded by a human: the script prints the recast outputs, then rerun with --recast-accepted N
(or record the grade in the evidence file). Without it the recast gate is reported as PENDING.
"""

import argparse
import json
import os
import statistics
import sys
import time
import urllib.request

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )
    llm_base_url: str = "http://localhost:11434/v1"
    llm_model: str = "llama3.2"
    llm_key: str = ""

TTFT_TURN1_MAX = 1.5
TTFT_LAST_MAX = 2.5
TTFT_GROWTH_MAX = 1.7
TOKS_MIN = 8.0
JSON_VALID_MIN = 0.95
RECAST_ACCEPTED_MIN = 3
RECAST_TOTAL = 5

SYSTEM_PROMPT = (
    "You are an English conversation tutor. Reply in one or two short sentences, "
    "then ask one follow-up question."
)
LEARNER_LINES = [
    "I go to school by bus every day.",
    "Yesterday I am watching a movie with my friend.",
    "I have been live in Hanoi for three years.",
    "She don't like coffee very much.",
    "We was late because the traffic were bad.",
    "I think the weather will be good tomorrow.",
    "Could you recommend me some good books?",
    "He has went to London last summer.",
    "I'm interesting in learning about history.",
    "They didn't came to the party last night.",
]
RECAST_LINES = [
    "Yesterday I go to the market and buy many fruit.",
    "She have two brother who lives in Canada.",
    "If I would have more time, I will travel more.",
    "The book what I read was very boring.",
    "We was discussing about the problem since morning.",
]
XRAY_SYSTEM = "You output only valid JSON. No prose, no markdown fences."
XRAY_PROMPT = (
    "Analyze this learner transcript and return ONLY a JSON object with keys: "
    '"grammar_habits" (list of strings), "pronunciation_flags" (list of strings, word-level), '
    '"fluency" (object with numeric "wpm" and numeric "hesitations"). Transcript:\n'
)
XRAY_TRANSCRIPT = (
    "um I go to the store yesterday and I buys some apple. "
    "Then, uh, I am thinking it was cheap but the seller don't agree."
)
XRAY_KEYS = ("grammar_habits", "pronunciation_flags", "fluency")


def approx_tokens(text):
    return max(1, len(text) // 4)


def prompt_tokens(messages):
    return sum(approx_tokens(m["content"]) + 4 for m in messages)


def build_prompt(history, user_text, budget):
    """Rolling window: drop oldest user/assistant pairs until the whole prompt fits the budget."""
    pairs = list(history)
    while True:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for u, a in pairs:
            messages.append({"role": "user", "content": u})
            messages.append({"role": "assistant", "content": a})
        messages.append({"role": "user", "content": user_text})
        if prompt_tokens(messages) <= budget or not pairs:
            return messages, pairs
        pairs.pop(0)


def chat_stream(base, model, messages, max_tokens, timeout, api_key=""):
    body = json.dumps(
        {
            "model": model,
            "messages": messages,
            "stream": True,
            "max_tokens": max_tokens,
            "temperature": 0,
        }
    ).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(
        base.rstrip("/") + "/chat/completions",
        data=body,
        headers=headers,
    )
    t0 = time.perf_counter()
    ttft = None
    parts = []
    chunks = 0
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            choices = json.loads(data).get("choices") or [{}]
            delta_obj = choices[0].get("delta") or {}
            delta = delta_obj.get("content") or delta_obj.get("reasoning") or delta_obj.get("reasoning_content") or ""
            if delta:
                if ttft is None:
                    ttft = time.perf_counter() - t0
                parts.append(delta)
                chunks += 1
    total = time.perf_counter() - t0
    return {"text": "".join(parts), "ttft": ttft, "total": total, "chunks": chunks}


def toks_per_s(r):
    gen = r["total"] - (r["ttft"] or r["total"])
    if r["chunks"] < 2 or gen <= 0:
        return None
    return (r["chunks"] - 1) / gen


def parse_json_object(text):
    stripped = text.strip()
    start, end = stripped.find("{"), stripped.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        obj = json.loads(stripped[start : end + 1])
    except json.JSONDecodeError:
        return None
    if not isinstance(obj, dict) or any(k not in obj for k in XRAY_KEYS):
        return None
    return obj


def peak_rss_kb(pid="self"):
    try:
        with open(f"/proc/{pid}/status", encoding="utf-8") as f:
            for line in f:
                if line.startswith("VmHWM:"):
                    return int(line.split()[1])
    except OSError:
        return None
    return None


def fmt(v, unit=""):
    return "n/a" if v is None else f"{v:.2f}{unit}"


def run_session(args, base, model, api_key=""):
    budget = args.ctx_tokens
    history = []
    rows = []
    for turn in range(1, args.turns + 1):
        user = LEARNER_LINES[(turn - 1) % len(LEARNER_LINES)]
        messages, history = build_prompt(history, user, budget)
        r = chat_stream(base, model, messages, args.max_tokens, args.timeout, api_key)
        rows.append(
            {
                "turn": turn,
                "ttft": r["ttft"],
                "tok_s": toks_per_s(r),
                "total": r["total"],
                "prompt_tokens": prompt_tokens(messages),
                "history_pairs": len(history),
            }
        )
        history = history + [(user, r["text"])]
        if turn % 25 == 0 or turn == 1:
            print(
                f"turn {turn:3d}: ttft={fmt(r['ttft'], 's')} total={r['total']:.2f}s "
                f"prompt~{rows[-1]['prompt_tokens']} tok",
                file=sys.stderr,
            )
    return rows


def run_xray(args, base, model, api_key=""):
    valid = 0
    for i in range(args.trials):
        messages = [
            {"role": "system", "content": XRAY_SYSTEM},
            {"role": "user", "content": XRAY_PROMPT + XRAY_TRANSCRIPT},
        ]
        r = chat_stream(base, model, messages, args.xray_max_tokens, args.timeout, api_key)
        ok = parse_json_object(r["text"]) is not None
        valid += ok
        print(f"xray trial {i + 1:2d}: {'valid' if ok else 'INVALID'}", file=sys.stderr)
    return valid, args.trials


def run_recasts(args, base, model, api_key=""):
    outputs = []
    for line in RECAST_LINES:
        messages = [
            {
                "role": "system",
                "content": "Recast the learner's sentence into natural, correct English. Output only the recast sentence.",
            },
            {"role": "user", "content": line},
        ]
        r = chat_stream(base, model, messages, 80, args.timeout, api_key)
        outputs.append((line, r["text"].strip()))
    return outputs


def gate(name, passed, detail):
    status = "PENDING" if passed is None else ("PASS" if passed else "FAIL")
    return f"[{status}] {name}: {detail}", passed


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--turns", type=int, default=300)
    p.add_argument("--ctx-tokens", type=int, default=1500)
    p.add_argument("--max-tokens", type=int, default=120, help="max reply tokens per session turn")
    p.add_argument("--trials", type=int, default=20)
    p.add_argument("--xray-max-tokens", type=int, default=400)
    p.add_argument("--timeout", type=float, default=300.0)
    p.add_argument("--llm-pid", help="PID of the LLM server process on this box, for its peak RSS (Linux)")
    p.add_argument("--recast-accepted", type=int, help="human-graded count of accepted recasts out of 5")
    args = p.parse_args()

    settings = Settings()
    base = settings.llm_base_url
    model = settings.llm_model
    api_key = settings.llm_key
    print(f"endpoint={base} model={model} turns={args.turns} ctx_cap={args.ctx_tokens} trials={args.trials}")

    warm_t0 = time.perf_counter()
    chat_stream(base, model, [{"role": "user", "content": "Say hi."}], 8, args.timeout, api_key)
    warmup_s = time.perf_counter() - warm_t0
    print(f"warmup (not measured, loads model): {warmup_s:.2f}s")

    rows = run_session(args, base, model, api_key)
    first, last = rows[0], rows[-1]
    tok_vals = [r["tok_s"] for r in rows if r["tok_s"] is not None]
    tok_median = statistics.median(tok_vals) if tok_vals else None
    max_prompt = max(r["prompt_tokens"] for r in rows)
    ttft_growth = (last["ttft"] / first["ttft"]) if first["ttft"] and last["ttft"] else None

    valid, trials = run_xray(args, base, model, api_key)
    valid_rate = valid / trials if trials else 0.0

    recasts = run_recasts(args, base, model, api_key)

    rss_self = peak_rss_kb()
    rss_llm = peak_rss_kb(args.llm_pid) if args.llm_pid else None

    print("\n=== ML1 results ===")
    print(f"TTFT turn 1:        {fmt(first['ttft'], 's')}")
    print(f"TTFT turn {args.turns}:      {fmt(last['ttft'], 's')}  (growth x{fmt(ttft_growth)})")
    print(f"tokens/s median:    {fmt(tok_median)}")
    print(f"max prompt tokens:  {max_prompt} (cap {args.ctx_tokens}, approx chars/4)")
    print(f"JSON valid:         {valid}/{trials} = {valid_rate:.0%}")
    print(f"peak RSS LLM pid:   {rss_llm} kB" if args.llm_pid else "peak RSS LLM pid:   not given (--llm-pid)")
    print(f"peak RSS script:    {rss_self} kB")
    print(f"warmup load time:   {warmup_s:.2f}s")
    print("\nRecast outputs for human grading (accept = natural, correct, meaning kept):")
    for src, out in recasts:
        print(f"  - in:  {src}\n    out: {out}")

    results = []
    lines = []
    for text, passed in [
        gate("TTFT turn 1", None if first["ttft"] is None else first["ttft"] <= TTFT_TURN1_MAX,
             f"{fmt(first['ttft'], 's')} <= {TTFT_TURN1_MAX}s"),
        gate(f"TTFT turn {args.turns}", None if last["ttft"] is None else last["ttft"] <= TTFT_LAST_MAX,
             f"{fmt(last['ttft'], 's')} <= {TTFT_LAST_MAX}s"),
        gate("TTFT growth", None if ttft_growth is None else ttft_growth <= TTFT_GROWTH_MAX,
             f"x{fmt(ttft_growth)} <= x{TTFT_GROWTH_MAX}"),
        gate("tokens/s", None if tok_median is None else tok_median >= TOKS_MIN,
             f"{fmt(tok_median)} >= {TOKS_MIN}"),
        gate("X-Ray JSON valid", valid_rate >= JSON_VALID_MIN,
             f"{valid_rate:.0%} >= {JSON_VALID_MIN:.0%}"),
        gate("recast accepted", None if args.recast_accepted is None else args.recast_accepted >= RECAST_ACCEPTED_MIN,
             f"{args.recast_accepted if args.recast_accepted is not None else 'ungraded'}/{RECAST_TOTAL} >= {RECAST_ACCEPTED_MIN}"),
    ]:
        lines.append(text)
        results.append(passed)

    print("\n=== ML1 gate ===")
    for line in lines:
        print(line)
    if any(r is False for r in results):
        verdict = "FAIL"
    elif any(r is None for r in results):
        verdict = "INCOMPLETE (recast grading pending)"
    else:
        verdict = "PASS"
    print(f"VERDICT: {verdict}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
