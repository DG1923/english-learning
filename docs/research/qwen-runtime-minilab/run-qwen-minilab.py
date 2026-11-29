"""Qwen 0.5B Ollama vs llama.cpp minilab. Benchmark only; no app changes."""
import csv, json, math, os, random, shutil, statistics, subprocess, sys, tempfile, time, urllib.request, urllib.error
from pathlib import Path

REPO = Path("/mnt/e/idea/english-learning")
OUTDIR = REPO / "docs/research/qwen-runtime-minilab"
RAW_JSONL = OUTDIR / "raw.jsonl"
RAW_CSV = OUTDIR / "raw.csv"
REPORT = OUTDIR / "report.md"

OLLAMA_BASE = "http://127.0.0.1:11435/api"
OLLAMA_MODEL = "qwen2.5:0.5b"
LLAMA_PORT = 18082
LLAMA_URL = f"http://127.0.0.1:{LLAMA_PORT}/v1/chat/completions"
LLAMA_HEALTH = f"http://127.0.0.1:{LLAMA_PORT}/health"
LLAMA_BIN = Path("/home/giap/qwen-runtime-minilab/llamacpp-b12019/llama-b12019/llama-server")
GGUF = Path("/home/giap/qwen-runtime-minilab/qwen2.5-0.5b-ollama-exact.gguf")
RUN_ID = time.strftime("run-%Y%m%d-%H%M%S")
CASES = [
    ("hotel", "check in", "I arrived at my hotel. What should I say?"),
    ("food", "I'd like", "I want to order a vegetarian dinner. Help me say it politely."),
    ("grammar", "yesterday", "Yesterday I go to the park. Please correct my sentence."),
    ("work", "look forward to", "I have an interview tomorrow and I am nervous."),
    ("meaning", "give up", "What does give up mean? Give me a simple example."),
    ("travel", "get around", "I am visiting London without a car. How can I travel there?"),
]
SYSTEM_TMPL = ("You are an English conversation tutor. Reply in 1-2 short sentences, "
               "then ask one follow-up question. Target phrases to use: {phrase}.")

def wilson95(passes, trials):
    if trials <= 0 or passes < 0 or passes > trials:
        raise ValueError("Invalid counts")
    z = 1.959963984540054
    p = passes / trials
    d = 1 + z*z/trials
    c = (p + z*z/(2*trials)) / d
    m = z*math.sqrt(p*(1-p)/trials + z*z/(4*trials*trials)) / d
    return (max(0.0, c-m), min(1.0, c+m))

def ollama_req(path, body=None, timeout=120):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(OLLAMA_BASE + path, data=data,
                                 headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)

def ollama_chat(system, user):
    start = time.perf_counter(); first = None; chunks = []
    body = {"model": OLLAMA_MODEL, "messages": [{"role": "system", "content": system},
            {"role": "user", "content": user}], "stream": True, "keep_alive": "5m",
            "options": {"temperature": 0, "seed": 42, "num_predict": 80, "num_ctx": 2048}}
    data = json.dumps(body).encode()
    req = urllib.request.Request(OLLAMA_BASE + "/chat", data=data,
                                 headers={"Content-Type": "application/json"})
    ev = {}
    with urllib.request.urlopen(req, timeout=120) as r:
        for line in r:
            e = json.loads(line)
            c = e.get("message", {}).get("content", "")
            if c:
                if first is None: first = time.perf_counter() - start
                chunks.append(c)
            if e.get("done"): ev = e
    total = time.perf_counter() - start
    dur = ev.get("eval_duration", 0) / 1e9
    toks = ev.get("eval_count", 0) / dur if dur else 0
    return {"reply": "".join(chunks), "ttft_s": first, "total_s": total,
            "load_s": ev.get("load_duration", 0)/1e9, "tokens_s": toks,
            "eval_count": ev.get("eval_count", 0), "done_reason": ev.get("done_reason")}

def llamacpp_chat(system, user, timeout=120):
    start = time.perf_counter(); first = None; parts = []
    body = {"messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
            "stream": True, "temperature": 0, "seed": 42, "max_tokens": 80,
            "cache_prompt": False}
    data = json.dumps(body).encode()
    req = urllib.request.Request(LLAMA_URL, data, {"Content-Type": "application/json"})
    usage = {}; timings = {}
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            for raw in r:
                line = raw.decode().strip()
                if not line.startswith("data:"): continue
                payload = line[5:].strip()
                if payload == "[DONE]": break
                try: e = json.loads(payload)
                except json.JSONDecodeError: continue
                ch = e.get("choices", [{}])[0]
                for key in ("delta", "message"):
                    t = (ch.get(key) or {}).get("content", "") or ""
                    if t:
                        if first is None: first = time.perf_counter() - start
                        parts.append(t); break
                if "usage" in e: usage = e["usage"]
                if "timings" in e: timings = e["timings"]
                for k in ("timings_predicted_n", "timings_predicted_ms", "tokens_predicted",
                           "predicted_n", "predicted_ms"):
                    if k in e: timings[k] = e[k]
    except urllib.error.HTTPError as ex:
        raise RuntimeError(f"llamacpp HTTP {ex.code}: {ex.read()[:500]}")
    total = time.perf_counter() - start
    n = usage.get("completion_tokens") or timings.get("timings_predicted_n") or timings.get("tokens_predicted")
    ms = timings.get("timings_predicted_ms") or timings.get("predicted_ms")
    if n and ms: toks = n / (ms/1000.0)
    elif n: toks = n / total
    else: toks = len("".join(parts).split()) / total if total else 0
    return {"reply": "".join(parts), "ttft_s": first if first is not None else total,
            "total_s": total, "tokens_s": toks, "completion_tokens": n,
            "usage": usage, "timings": timings}

def rss_kb(pid):
    try:
        for ln in Path(f"/proc/{pid}/status").read_text().splitlines():
            if ln.startswith("VmRSS:"): return int(ln.split()[1])
    except OSError: pass
    return 0

def docker_mem(name):
    try:
        p = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{.MemUsage}}", name],
                           capture_output=True, text=True, timeout=15)
        return p.stdout.strip()
    except Exception as ex: return f"ERR:{ex}"

def free_mem():
    try:
        p = subprocess.run(["free", "-m"], capture_output=True, text=True, timeout=10)
        return p.stdout.strip().replace("\n", " | ")
    except Exception as ex: return f"ERR:{ex}"

class LlamaServer:
    def __init__(self):
        self.proc = None
    def start(self):
        self.stop()
        log = open("/home/giap/qwen-runtime-minilab/llamaserver-minilab.log", "ab")
        self.proc = subprocess.Popen(
            [str(LLAMA_BIN), "-m", str(GGUF), "-c", "2048", "-t", "3",
             "--port", str(LLAMA_PORT), "--n-gpu-layers", "0", "-n", "80"],
            stdout=log, stderr=subprocess.STDOUT)
        t0 = time.perf_counter()
        ready = False; last = ""
        for _ in range(120):
            time.sleep(1)
            try:
                with urllib.request.urlopen(LLAMA_HEALTH, timeout=5) as r:
                    if r.status == 200: ready = True; break
            except Exception as ex: last = str(ex)[:100]
            if self.proc.poll() is not None: break
        dt = time.perf_counter() - t0
        return dt, ready, last
    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try: self.proc.wait(timeout=15)
            except subprocess.TimeoutExpired: self.proc.kill()
        self.proc = None
        subprocess.run(["pkill", "-f", f"llama-server.*{LLAMA_PORT}"], capture_output=True, timeout=10)

def record(rows, **kw):
    rows.append(kw)
    with open(RAW_JSONL, "a", encoding="utf-8") as f:
        f.write(json.dumps(kw, ensure_ascii=False) + "\n")

def main():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    for p in (RAW_JSONL, RAW_CSV):
        if p.exists(): p.unlink()
    rows = []
    env = {"run_id": RUN_ID, "phase": "env",
           "ollama_version": "0.40.13", "llamacpp": "0.8.0-dev build 12019 commit 1052f7e1d",
           "gguf_sha256": "c5396e06af294bd101b30dce59131a76d2b773e76950acc870eda801d3ab0515",
           "gguf_bytes": 397807936, "quant": "Q4_K_M",
           "wsl_free": free_mem(), "ollama_mem": docker_mem("english-learning-ollama-1")}
    record(rows, **env)
    # --- harness validation ---
    sys_s = SYSTEM_TMPL.format(phrase="check in"); usr = "I arrived at my hotel. What should I say?"
    # known-pass ollama
    try:
        r = ollama_chat(sys_s, usr)
        ok = bool(r["reply"]) and (r["ttft_s"] or 0) > 0
        record(rows, run_id=RUN_ID, phase="harness", engine="ollama", check="known-pass",
               outcome="pass" if ok else "fail", ttft_s=r["ttft_s"], total_s=r["total_s"], words=len(r["reply"].split()))
        if not ok: print("HARNESS known-pass ollama FAILED", flush=True); return 2
    except Exception as ex:
        record(rows, run_id=RUN_ID, phase="harness", engine="ollama", check="known-pass",
               outcome="infra", error=str(ex)[:300]); print("HARNESS ollama infra", ex, flush=True); return 2
    # known-fail: bad model
    try:
        bad = {"model": "no-such-model-xyz", "messages": [{"role": "user", "content": "hi"}],
               "stream": True, "options": {"num_predict": 8}}
        with ollama_req("/chat", bad, timeout=30) as resp:
            for _ in resp: pass
        record(rows, run_id=RUN_ID, phase="harness", engine="ollama", check="known-fail", outcome="fail-expected-missing")
        print("HARNESS known-fail did not error", flush=True); return 2
    except urllib.error.HTTPError as ex:
        record(rows, run_id=RUN_ID, phase="harness", engine="ollama", check="known-fail",
               outcome="pass" if ex.code == 404 else "fail", http=ex.code)
        if ex.code != 404: print("HARNESS known-fail unexpected code", ex.code, flush=True); return 2
    except Exception as ex:
        record(rows, run_id=RUN_ID, phase="harness", engine="ollama", check="known-fail", outcome="infra", error=str(ex)[:200])
        print("HARNESS known-fail infra", ex, flush=True); return 2
    # outage: bad port
    try:
        urllib.request.urlopen("http://127.0.0.1:19999/v1/models", timeout=8).read()
        record(rows, run_id=RUN_ID, phase="harness", engine="none", check="outage", outcome="fail-expected-missing")
        print("HARNESS outage did not error", flush=True); return 2
    except Exception as ex:
        record(rows, run_id=RUN_ID, phase="harness", engine="none", check="outage",
               outcome="pass", error_type=type(ex).__name__)
    print("HARNESS OK", flush=True)
    # --- cold starts ---
    srv = LlamaServer()
    for i in range(3):
        with ollama_req("/generate", {"model": OLLAMA_MODEL, "keep_alive": 0}, timeout=60) as resp: resp.read()
        t0 = time.perf_counter()
        try:
            r = ollama_chat("Say hello.", "Say hello.") if False else ollama_chat("You are a helpful assistant.", "Say hello briefly.")
        except Exception as ex:
            record(rows, run_id=RUN_ID, phase="cold", engine="ollama", cold_idx=i, outcome="infra", error=str(ex)[:300]); continue
        wall = time.perf_counter() - t0
        record(rows, run_id=RUN_ID, phase="cold", engine="ollama", cold_idx=i, outcome="ok",
               load_s=r["load_s"], ttft_s=r["ttft_s"], total_s=r["total_s"], tokens_s=r["tokens_s"],
               wall_s=wall, reply=r["reply"][:500], ollama_mem=docker_mem("english-learning-ollama-1"))
        print(f"cold ollama {i}: load={r['load_s']:.3f}s total={r['total_s']:.3f}s", flush=True)
    for i in range(3):
        dt, ready, last = srv.start()
        if not ready or srv.proc is None:
            record(rows, run_id=RUN_ID, phase="cold", engine="llamacpp", cold_idx=i, outcome="infra",
                   server_ready_s=dt, error=last[:300]); continue
        pid = srv.proc.pid
        try:
            r = llamacpp_chat("You are a helpful assistant.", "Say hello briefly.")
            record(rows, run_id=RUN_ID, phase="cold", engine="llamacpp", cold_idx=i, outcome="ok",
                   server_ready_s=dt, ttft_s=r["ttft_s"], total_s=r["total_s"], tokens_s=r["tokens_s"],
                   rss_kb=rss_kb(pid), reply=r["reply"][:500])
            print(f"cold llamacpp {i}: ready={dt:.2f}s total={r['total_s']:.3f}s rss={rss_kb(pid)//1024}MiB", flush=True)
        except Exception as ex:
            record(rows, run_id=RUN_ID, phase="cold", engine="llamacpp", cold_idx=i, outcome="infra",
                   server_ready_s=dt, error=str(ex)[:300])
        srv.stop(); time.sleep(2)
    # --- warm: interleaved ---
    dt, ready, _ = srv.start()
    if not ready: print("llamacpp failed to start for warm", flush=True); return 2
    pid = srv.proc.pid
    with ollama_req("/generate", {"model": OLLAMA_MODEL, "keep_alive": "5m"}, timeout=60) as resp: resp.read()
    ollama_chat(sys_s, usr)  # warmup (not recorded as warm)
    llamacpp_chat(sys_s, usr)
    order = [((name, phrase, text), rep) for rep in range(5) for (name, phrase, text) in CASES]
    rnd = random.Random(1234); rnd.shuffle(order)
    firstflip = random.Random(999).random()
    for idx, ((name, phrase, text), repnum) in enumerate(order):
        sysp = SYSTEM_TMPL.format(phrase=phrase)
        engines = ["ollama", "llamacpp"] if (idx % 2 == 0) == (firstflip < 0.5) else ["llamacpp", "ollama"]
        for eng in engines:
            try:
                if eng == "ollama":
                    r = ollama_chat(sysp, text)
                    rec = dict(run_id=RUN_ID, phase="warm", engine=eng, case=name, phrase=phrase, repeat=repnum,
                               input=text, order_idx=idx, outcome="ok", ttft_s=r["ttft_s"],
                               total_s=r["total_s"], tokens_s=r["tokens_s"], load_s=r["load_s"],
                               eval_count=r.get("eval_count"), done_reason=r.get("done_reason"),
                               reply=r["reply"], words=len(r["reply"].split()),
                               has_question=("?" in r["reply"]), has_phrase=(phrase.lower() in r["reply"].lower()),
                               ollama_mem=docker_mem("english-learning-ollama-1"))
                else:
                    r = llamacpp_chat(sysp, text)
                    rec = dict(run_id=RUN_ID, phase="warm", engine=eng, case=name, phrase=phrase, repeat=repnum,
                               input=text, order_idx=idx, outcome="ok", ttft_s=r["ttft_s"],
                               total_s=r["total_s"], tokens_s=r["tokens_s"],
                               completion_tokens=r.get("completion_tokens"),
                               reply=r["reply"], words=len(r["reply"].split()),
                               has_question=("?" in r["reply"]), has_phrase=(phrase.lower() in r["reply"].lower()),
                               rss_kb=rss_kb(pid))
                if not rec["reply"]: rec["outcome"] = "empty"
                record(rows, **rec)
            except Exception as ex:
                record(rows, run_id=RUN_ID, phase="warm", engine=eng, case=name, phrase=phrase, repeat=repnum,
                       input=text, order_idx=idx, outcome="infra", error=str(ex)[:300],
                       error_type=type(ex).__name__)
            time.sleep(0.3)
    # repeat index backfill: derive from occurrence count per (engine,case)
    counts = {}
    for r in rows:
        if r.get("phase") == "warm" and "repeat" not in r:
            k = (r["engine"], r["case"]); counts[k] = counts.get(k, -1) + 1; r["repeat"] = counts[k]
    with open(RAW_JSONL, "w", encoding="utf-8") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    keys = sorted({k for r in rows for k in r.keys()})
    with open(RAW_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
        for r in rows: w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v) for k, v in r.items()})
    srv.stop()
    with ollama_req("/generate", {"model": OLLAMA_MODEL, "keep_alive": 0}, timeout=60) as resp: resp.read()
    print(f"DONE rows={len(rows)}", flush=True)
    return 0

if __name__ == "__main__":
    sys.exit(main())
