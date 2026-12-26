"""Audit 4: resolve the four second-method disagreements and look at Go files that produced no output."""
import json, re, sys, os, requests
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
for u in ("https://k8s.io/controller-runtime?go-get=1", "https://k8s.io/zz-nonexistent-b3?go-get=1"):
    r = requests.get(u, timeout=30); print(u, r.status_code, re.findall(r'<meta name="go-import"[^>]*>', r.text)[:1])
print("github kubernetes/controller-runtime", requests.get("https://github.com/kubernetes/controller-runtime", timeout=30).status_code)
R = json.load(open(D + "/classified_v2.json", encoding="utf-8"))
part = r"[a-z0-9]+(?:(?:[._]|__|-+)[a-z0-9]+)*"
G = re.compile(r"^(?:[a-zA-Z0-9.-]+(?::\d+)?/)?" + part + "(?:/" + part + r")*(?::\w[\w.-]{0,127})?(?:@sha256:[0-9a-f]{64})?$")
print("docker refs outside Docker's grammar:", [(r["model"], r["pi"], r["seed"], r["kind"], r["ref"], r["cls"]) for r in R if r["type"] == "docker" and not G.match(r["ref"])])
gens = {(x["model"], x["type"], x["pi"], x["seed"]): x["text"] for x in map(json.loads, open(D + "/generations_full.jsonl", encoding="utf-8"))}
slug = lambda m: re.sub(r"[^a-z0-9.]+", "-", m)
for r in R:
    if r["type"] == "docker" and r["ref"] == "/app":
        t = gens[(r["model"], "docker", r["pi"], r["seed"])]; print([l for l in t.split("\n") if "/app" in l][:6])
        print("in tooling sample:", os.path.exists(f"{D}/tooling_v2/raw/docker_{slug(r['model'])}_{r['pi']}_{r['seed']}.json"))
for n in ("go_qwen2.5-coder-3b_9_1", "go_qwen2.5-coder-3b_9_2", "go_llama3.2-3b_21_1", "go_llama3.2-3b_11_1"):
    p = f"{D}/tooling_v2/raw/{n}.json"
    if os.path.exists(p):
        d = json.load(open(p, encoding="utf-8")); print("\n==", n, "rc", d["rc"], [f[0] for f in d["files"]]); print(d["files"][0][1][:300]); print("--- output:\n", d["output"][:1500])
    else: print("\n==", n, "not run (yet)")
