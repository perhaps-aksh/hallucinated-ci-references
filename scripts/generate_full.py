"""Full-study generator (pre-registration v1.0). Resumable; never writes a row when all retries fail.
usage: python generate_full.py <model_key>
"""
import json, os, sys, time, requests
D = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(D + "/prompts.json"))
MODELS = {
    "qwen3b": ("ollama", "qwen2.5-coder:3b"),
    "llama3b": ("ollama", "llama3.2:3b"),
    "gemma4b": ("ollama", "gemma3:4b"),
    "phi4mini": ("ollama", "phi4-mini"),
    "qwen7b": ("ollama", "qwen2.5-coder:7b"),
    "gptoss": ("groq", "openai/gpt-oss-20b"),
    "gemini": ("gemini", "gemini-3.5-flash-lite"),
}
key = sys.argv[1]
backend, model = MODELS[key]
gp = D + "/generations_full.jsonl"
done = set()
if os.path.exists(gp):
    for l in open(gp, encoding="utf-8"):
        j = json.loads(l)
        done.add((j["model"], j["type"], j["pi"], j["seed"]))
sec = lambda n: open(os.path.expanduser("~/.secrets/" + n)).read().strip()
f = open(gp, "a", encoding="utf-8")
order = [(seed, pi, typ) for seed in (1, 2) for pi in range(30) for typ in ("docker", "terraform", "go", "gha")]
fails = 0
for seed, pi, typ in order:
    if (model, typ, pi, seed) in done:
        continue
    prompt = P["templates"][typ].format(t=P["tasks"][typ][pi])
    txt = ""
    for attempt in range(5):
        try:
            if backend == "ollama":
                r = requests.post("http://localhost:11434/api/generate", json={"model": model, "prompt": prompt, "stream": False, "keep_alive": "30m",
                    "options": {"temperature": 0.8, "top_p": 0.95, "seed": seed, "num_predict": 900, "num_ctx": 4096}}, timeout=1200).json()
                txt = r.get("response", "")
            elif backend == "groq":
                r = requests.post("https://api.groq.com/openai/v1/chat/completions", headers={"Authorization": "Bearer " + sec("groq-api-key.txt")},
                    json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.8, "top_p": 0.95, "seed": seed,
                          "max_completion_tokens": 2500, "reasoning_effort": "low"}, timeout=120)
                if r.status_code == 429:
                    if "per day" in r.text or "RPD" in r.text:
                        print("DAILY CAP", flush=True); print("GEN PARTIAL", model); sys.exit(0)
                    time.sleep(20 * (attempt + 1)); continue
                txt = r.json()["choices"][0]["message"]["content"] or ""; time.sleep(2.5)
            else:
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key=" + sec("aistudio-api-key.txt"),
                    json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.8, "topP": 0.95, "seed": seed, "maxOutputTokens": 2500}}, timeout=120)
                if r.status_code == 429:
                    if "PerDay" in r.text:
                        print("DAILY CAP", flush=True); print("GEN PARTIAL", model); sys.exit(0)
                    time.sleep(30 * (attempt + 1)); continue
                txt = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"]); time.sleep(4.5)
            if txt.strip():
                break
        except Exception as e:
            time.sleep(5)
    if not txt.strip():
        fails += 1; print("FAIL", model, typ, pi, seed, flush=True)
        if fails > 10: print("TOO MANY FAILS"); sys.exit(1)
        continue
    f.write(json.dumps({"model": model, "type": typ, "pi": pi, "seed": seed, "text": txt, "ts": time.time()}) + "\n"); f.flush()
    print(model, typ, pi, seed, len(txt), flush=True)
print("GEN DONE", model)
