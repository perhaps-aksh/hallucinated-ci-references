"""Does proxy.golang.org still serve modules whose GitHub repository or owner is missing? Read-only GETs, 8 at a time, resumable."""
import json, re, sys, requests, time, os
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"); OUT = D + "/audit/go_proxy_check.json"
R = [r for r in json.load(open(D + "/classified_v2.json", encoding="utf-8")) if r["type"] == "go" and r["cls"] in ("NAME_MISSING", "OWNER_MISSING")]
enc = lambda m: re.sub(r"[A-Z]", lambda x: "!" + x.group(0).lower(), m)
def q(path):
    for a in range(3):
        try:
            r = requests.get("https://proxy.golang.org/" + enc(path), timeout=60)
            if r.status_code in (429, 500, 502, 503): time.sleep(4 * (a + 1)); continue
            return [r.status_code, r.text[:200]]
        except Exception: time.sleep(2)
    return [-1, ""]
def prefixes(ref):
    p = ref.split("/"); lo = 1 if len(p) == 1 else 3 if p[0] == "github.com" else 2
    return ["/".join(p[:n]) for n in range(lo, len(p) + 1)]
mods = sorted({m for r in R for m in prefixes(r["ref"])})
out = json.load(open(OUT)) if os.path.exists(OUT) else {}
todo = [m for m in mods if m not in out or -1 in (out[m]["latest"][0], out[m]["list"][0])]
print("module paths", len(mods), "to do", len(todo), flush=True)
def one(m): return m, {"list": q(m + "/@v/list"), "latest": q(m + "/@latest")}
with ThreadPoolExecutor(8) as ex:
    for i, (m, v) in enumerate(ex.map(one, todo)):
        out[m] = v
        if i % 20 == 0: json.dump(out, open(OUT, "w"), indent=1); print(i, flush=True)
json.dump(out, open(OUT, "w"), indent=1)
hit = {m: v for m, v in out.items() if v["latest"][0] == 200 or (v["list"][0] == 200 and v["list"][1].strip())}
print("served by the proxy:", len(hit))
for m, v in hit.items(): print("  ", m, v["latest"][0], v["latest"][1][:110], "| list", v["list"][0], repr(v["list"][1][:60]))
aff = [(r["model"], r["ref"], r["cls"]) for r in R if any(m in hit for m in prefixes(r["ref"]))]
print("affected references:", len(aff)); [print("  ", a) for a in aff]
